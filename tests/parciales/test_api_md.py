import re

import ejemplos_api
import generar_api_md as g
from servicio.main import app


def spec():
    return app.openapi()


def test_toda_operacion_tiene_al_menos_un_ejemplo():
    assert g.sin_ejemplos(spec()) == []


def test_una_operacion_sin_ejemplo_se_nombra(monkeypatch):
    sin_ordenes = [e for e in ejemplos_api.EJEMPLOS if not e["ruta"].startswith("/ordenes/")]
    monkeypatch.setattr(g, "EJEMPLOS", sin_ordenes)
    assert g.sin_ejemplos(spec()) == ["GET /ordenes/{numero_orden}"]


def test_regla_resume_longitud_y_formato():
    assert g.regla({"minLength": 3, "maxLength": 500}) == "3 a 500 caracteres"
    assert "formato" in g.regla({"pattern": "^OT-\\d{4}$"})
    assert g.regla({}) == "sin restriccion"


def test_un_ejemplo_se_documenta_bajo_su_operacion():
    assert g.ruta_de(spec(), "/ordenes/OT-1042") == "/ordenes/{numero_orden}"
    assert g.ruta_de(spec(), "/reembolsos/RB-0001/decision") == "/reembolsos/{id_reembolso}/decision"
    assert g.ruta_de(spec(), "/salud") == "/salud"


def test_el_documento_trae_la_respuesta_real_de_un_ejemplo():
    texto = g.documento()
    assert "#### E-02" in texto
    assert '"fuentes": [\n    "cliente: reintentos"' in texto


def test_los_ejemplos_cubren_los_estados_que_declara_el_contrato():
    declarados = {
        int(codigo) for metodos in spec()["paths"].values() for op in metodos.values() for codigo in op["responses"]
    }
    vistos = {int(m) for m in re.findall(r"Respuesta: estado \*\*(\d+)\*\*", g.documento())}
    assert declarados <= vistos


def test_el_documento_guardado_esta_al_dia():
    assert g.main(["--comprobar"]) == 0


def test_con_entorno_restaura_las_variables(monkeypatch):
    monkeypatch.setenv("MODO_SERVICIO", "simulado")
    monkeypatch.delenv("OTRA_VARIABLE_DE_PRUEBA", raising=False)
    with g.con_entorno({"MODO_SERVICIO": "real", "OTRA_VARIABLE_DE_PRUEBA": "x"}):
        import os
        assert os.environ["MODO_SERVICIO"] == "real"
    import os
    assert os.environ["MODO_SERVICIO"] == "simulado"
    assert "OTRA_VARIABLE_DE_PRUEBA" not in os.environ


def test_el_equivalente_en_python_no_usa_comillas_dobles_dentro():
    for ej in ejemplos_api.EJEMPLOS:
        linea = g.python_de(ej)
        assert linea.startswith('python -c "')
        assert linea.count('"') == 2
