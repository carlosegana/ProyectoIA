"""Pruebas de los verificadores de contenedores y de la interfaz. Autor: Carlos Egaña.

No usan Docker: trabajan con texto y con la composición leída como YAML.
"""

import io
import json
import urllib.error

import pytest
import yaml
from fastapi.testclient import TestClient

import buscar_secretos
import verificar_dockerfile as vd
import verificar_entrega as ve

BUENO = """FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY servicio/ servicio/
USER app
HEALTHCHECK CMD python -c "print(1)"
CMD ["uvicorn", "servicio.main:app", "--host", "0.0.0.0"]
"""


def resultado(texto, carpeta):
    ins = vd.instrucciones(texto)
    return {id_: prueba(ins, carpeta)[0] for id_, _, prueba in vd.COMPROBACIONES}


@pytest.fixture
def carpeta(tmp_path):
    (tmp_path / ".dockerignore").write_text(".env\n.git\n.venv\n")
    return tmp_path


def test_dockerfile_bueno_cumple_las_siete_reglas(carpeta):
    assert all(resultado(BUENO, carpeta).values())


def test_dockerfile_ingenuo_falla_las_reglas_esperadas(tmp_path):
    ingenuo = "FROM python:latest\nCOPY . .\nRUN pip install -r requirements.txt\nCMD uvicorn app:app\n"
    r = resultado(ingenuo, tmp_path)
    assert not r["DF-1"] and not r["DF-2"] and not r["DF-3"] and not r["DF-4"] and not r["DF-6"] and not r["DF-7"]


def test_dockerfile_con_clave_en_env_falla_df5(carpeta):
    assert not resultado(BUENO + "ENV GEMINI_API_KEY=abc\n", carpeta)["DF-5"]
    assert not resultado(BUENO.replace("USER app", "ARG TOKEN=1\nUSER app"), carpeta)["DF-5"]


def test_dockerfile_con_usuario_root_falla_df4(carpeta):
    assert not resultado(BUENO + "USER root\n", carpeta)["DF-4"]


def test_los_dockerfiles_del_repositorio_cumplen_las_reglas():
    assert vd.ejecutar("Dockerfile")
    assert vd.ejecutar("interfaz/Dockerfile")


def test_buscar_secretos_detecta_claves_y_asignaciones():
    assert buscar_secretos.hallazgos_en_texto("clave: " + "AQ." + "Ab8RN6abcdefghijklmnopqrstuvwxyz", False)
    assert buscar_secretos.hallazgos_en_texto("ENV GEMINI_API_KEY=" + "valor-real-9f8e7d", False)
    assert buscar_secretos.hallazgos_en_texto("API_TOKEN = '" + "s3cr3t-real-1234" + "'", True)


def test_buscar_secretos_ignora_referencias_y_ejemplos():
    assert not buscar_secretos.hallazgos_en_texto("GEMINI_API_KEY: ${GEMINI_API_KEY:-}", False)
    assert not buscar_secretos.hallazgos_en_texto("GEMINI_API_KEY=", False)
    assert not buscar_secretos.hallazgos_en_texto("GEMINI_API_KEY=tu_api_key_aqui", False)
    assert not buscar_secretos.hallazgos_en_texto('VALOR_DE_EJEMPLO = "tu_api_key_aqui"', True)


def test_buscar_secretos_oculta_el_valor():
    (_, detalle), = buscar_secretos.hallazgos_en_texto("ENV GEMINI_API_KEY=" + "valor-real-9f8e7d", False)
    assert "valor-real-9f8e7d" not in detalle


def test_el_repositorio_no_tiene_secretos():
    ok, _ = buscar_secretos.archivos_limpios()
    assert ok


REVISION_OK = """# Verificación cruzada del despliegue
Revisor: Ana Torres
Repositorio revisado: ProyectoIA (rama main)
Fecha: 2026-12-20
Se siguió únicamente: README.md

## Resultado por criterio
- VC-1 (clon limpio): PASA - compila sin archivos locales.
- VC-2 (configuración documentada): PASA - .env.example y README coinciden.
- VC-3 (arranque con un comando): FALLA - el build tardó mas de lo dicho.
- VC-4 (servicios sanos y alcanzables): PASA - healthy.
- VC-5 (comportamiento verificable): PASA - 7 de 7.
- VC-6 (sin secretos y apagado limpio): PASA - 5 de 5.

## Hallazgos
- Hallazgo 1 (VC-3): el README no avisaba del tiempo de la primera construccion.
  Decisión: aceptado - se agrego el aviso.
"""


def test_revision_valida_acepta_un_registro_completo():
    assert ve.revision_valida(REVISION_OK)[0]


def test_revision_exige_hallazgo_para_cada_falla():
    sin = REVISION_OK.split("## Hallazgos")[0] + "## Hallazgos\nSin hallazgos\n"
    ok, mensaje = ve.revision_valida(sin)
    assert not ok and "VC-3 falla y no tiene hallazgo" in mensaje


def test_revision_rechaza_decisiones_invalidas_y_plantilla_pendiente():
    assert not ve.revision_valida(REVISION_OK.replace("aceptado", "pendiente"))[0]
    assert not ve.revision_valida(open("docs/verificacion_cruzada.md", encoding="utf-8").read())[0]


def test_readme_exige_las_seis_secciones():
    assert ve.readme_con_secciones(open("README.md", encoding="utf-8").read())[0]
    assert not ve.readme_con_secciones("## Requisitos\n## Cómo detener\n")[0]


@pytest.fixture(scope="module")
def compose():
    return yaml.safe_load(open("compose.yaml", encoding="utf-8"))


def test_compose_tiene_dos_servicios_con_version_y_dependencia(compose):
    servicios = compose["services"]
    assert len(servicios) >= 2
    assert all(not s["image"].endswith(":latest") and ":" in s["image"] for s in servicios.values())
    assert servicios["interfaz"]["depends_on"]["api"]["condition"] == "service_healthy"


def test_compose_no_escribe_secretos_y_la_interfaz_llama_a_la_api_por_nombre(compose):
    api = compose["services"]["api"]["environment"]
    assert api["GEMINI_API_KEY"] == "${GEMINI_API_KEY:-}"
    assert compose["services"]["interfaz"]["environment"]["API_URL"] == "http://api:8000"


class RespuestaFalsa(io.BytesIO):
    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


@pytest.fixture
def interfaz():
    from interfaz.main import app

    return TestClient(app)


def test_interfaz_sirve_la_pagina_y_la_salud(interfaz):
    assert "Preguntar" in interfaz.get("/").text
    assert interfaz.get("/salud").json()["estado"] == "ok"


def test_interfaz_transmite_la_respuesta_de_la_api(interfaz, monkeypatch):
    visto = {}

    def falso(peticion, timeout):
        visto["url"] = peticion.full_url
        return RespuestaFalsa(json.dumps({"respuesta": "r", "fuentes": ["f"]}).encode())

    monkeypatch.setattr("urllib.request.urlopen", falso)
    r = interfaz.get("/preguntar", params={"texto": "hola que tal"})
    assert r.json() == {"respuesta": "r", "fuentes": ["f"]}
    assert visto["url"].endswith("/consulta")


def test_interfaz_transmite_el_error_de_la_api(interfaz, monkeypatch):
    def falso(peticion, timeout):
        raise urllib.error.HTTPError("u", 422, "x", {}, io.BytesIO(b'{"codigo":"entrada_invalida"}'))

    monkeypatch.setattr("urllib.request.urlopen", falso)
    r = interfaz.get("/preguntar", params={"texto": "ab"})
    assert r.status_code == 422 and r.json()["codigo"] == "entrada_invalida"


def test_interfaz_devuelve_502_si_la_api_no_esta(interfaz, monkeypatch):
    def falso(peticion, timeout):
        raise ConnectionRefusedError()

    monkeypatch.setattr("urllib.request.urlopen", falso)
    r = interfaz.get("/preguntar", params={"texto": "hola que tal"})
    assert r.status_code == 502 and r.json()["codigo"] == "api_no_disponible"
