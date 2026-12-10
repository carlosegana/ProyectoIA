"""
Pruebas del registro de latencia y costo, de leer_registros y de preflight.
Usan embeddings y modelo falsos, sin llamar a la API.
"""

import json
import time

import pytest
from langchain_core.embeddings import DeterministicFakeEmbedding
from langchain_core.messages import AIMessage

import indexar_corpus as ic
import leer_registros as lr
import preflight as pf
import registro_rag as rr


class ModeloConUso:
    """Modelo falso que responde con usage_metadata, como el real."""

    def __init__(self, uso=None):
        self.uso = uso
        self.prompts = []

    def invoke(self, prompt):
        self.prompts.append(prompt)
        return AIMessage(content="Reintenta 3 veces [1].", usage_metadata=self.uso)


USO = {"input_tokens": 150, "output_tokens": 38, "total_tokens": 188}


@pytest.fixture
def embeddings():
    return DeterministicFakeEmbedding(size=32)


@pytest.fixture
def carpeta(tmp_path, embeddings):
    directorio = str(tmp_path / "vectorstore")
    ic.indexar(directorio=directorio, embeddings=embeddings)
    return directorio


class TestMedir:
    def test_registra_la_duracion_de_la_etapa(self):
        tiempos = {}
        with rr.medir(tiempos, "espera"):
            time.sleep(0.02)
        assert tiempos["espera"] >= 0.02

    def test_registra_aunque_la_etapa_falle(self):
        tiempos = {}
        with pytest.raises(RuntimeError):
            with rr.medir(tiempos, "falla"):
                raise RuntimeError("x")
        assert "falla" in tiempos


class TestCosto:
    def test_calcula_con_la_tabla_de_precios(self):
        precio_entrada, precio_salida = rr.PRECIOS[rr.MODELO_GENERACION]
        esperado = 150 * precio_entrada + 38 * precio_salida
        assert rr.costo_estimado(USO) == pytest.approx(esperado)

    def test_sin_tokens_es_none(self):
        assert rr.costo_estimado(None) is None

    def test_modelo_sin_precio_es_none(self):
        assert rr.costo_estimado(USO, modelo="modelo-inexistente") is None


class TestRegistrarConsulta:
    def test_estructura_del_registro(self, carpeta, embeddings):
        registro = rr.registrar_consulta(
            "que hace el cliente si hay un TimeoutError", directorio=carpeta, k=3,
            embeddings=embeddings, chat_model=ModeloConUso(USO),
        )
        assert set(registro) == {
            "timestamp", "pregunta", "k", "modelo", "tiempos_ms", "tiempo_total_ms", "tokens", "costo_usd",
        }
        assert set(registro["tiempos_ms"]) == {"embed_query", "busqueda_vectorial", "generacion"}
        assert registro["tokens"] == USO
        assert registro["costo_usd"] > 0

    def test_el_total_es_la_suma_de_las_etapas(self, carpeta, embeddings):
        registro = rr.registrar_consulta("algo", directorio=carpeta, embeddings=embeddings, chat_model=ModeloConUso(USO))
        assert registro["tiempo_total_ms"] == pytest.approx(sum(registro["tiempos_ms"].values()), abs=0.05)

    def test_sin_usage_metadata_guarda_null(self, carpeta, embeddings):
        registro = rr.registrar_consulta("algo", directorio=carpeta, embeddings=embeddings, chat_model=ModeloConUso(None))
        assert registro["tokens"] is None
        assert registro["costo_usd"] is None

    def test_subir_k_agranda_el_prompt(self, carpeta, embeddings):
        modelo = ModeloConUso(USO)
        rr.registrar_consulta("algo", directorio=carpeta, k=1, embeddings=embeddings, chat_model=modelo)
        rr.registrar_consulta("algo", directorio=carpeta, k=6, embeddings=embeddings, chat_model=modelo)
        assert len(modelo.prompts[1]) > len(modelo.prompts[0])
        assert "[6] " in modelo.prompts[1] and "[2] " not in modelo.prompts[0]

    def test_el_prompt_lleva_la_pregunta_y_las_instrucciones(self, carpeta, embeddings):
        modelo = ModeloConUso(USO)
        rr.registrar_consulta("pregunta exacta", directorio=carpeta, embeddings=embeddings, chat_model=modelo)
        assert "Pregunta: pregunta exacta" in modelo.prompts[0]
        assert "en vez de inventar" in modelo.prompts[0]


class TestArchivoJsonl:
    def test_una_linea_por_corrida(self, carpeta, embeddings, tmp_path):
        ruta = str(tmp_path / "registros.jsonl")
        for pregunta in ["a", "b", "c"]:
            registro = rr.registrar_consulta(pregunta, directorio=carpeta, embeddings=embeddings, chat_model=ModeloConUso(USO))
            rr.guardar_registro(registro, ruta)
        lineas = open(ruta, encoding="utf-8").read().splitlines()
        assert len(lineas) == 3
        assert [json.loads(linea)["pregunta"] for linea in lineas] == ["a", "b", "c"]

    def test_no_sobrescribe_corridas_anteriores(self, tmp_path):
        ruta = str(tmp_path / "registros.jsonl")
        rr.guardar_registro({"n": 1}, ruta)
        rr.guardar_registro({"n": 2}, ruta)
        assert len(lr.leer_registros(ruta)) == 2

    def test_leer_y_resumir(self, tmp_path):
        ruta = str(tmp_path / "registros.jsonl")
        rr.guardar_registro({"k": 3, "tiempo_total_ms": 867.33, "pregunta": "hola", "tokens": USO}, ruta)
        rr.guardar_registro({"k": 6, "tiempo_total_ms": 10.0, "pregunta": "hola", "tokens": None}, ruta)
        r1, r2 = lr.leer_registros(ruta)
        assert lr.resumir(r1) == "k=3 input_tokens=150 total=867.33 ms hola"
        assert "input_tokens=None" in lr.resumir(r2)


class TestPreflight:
    def test_todo_en_orden(self, tmp_path):
        (tmp_path / "vectorstore").mkdir()
        (tmp_path / ".gitignore").write_text(".env\nvectorstore/\n", encoding="utf-8")
        assert pf.preflight_check(str(tmp_path / "vectorstore"), str(tmp_path / ".gitignore")) == []

    def test_sin_carpeta_ni_gitignore(self, tmp_path):
        problemas = pf.preflight_check(str(tmp_path / "vectorstore"), str(tmp_path / ".gitignore"))
        assert len(problemas) == 2

    def test_carpeta_fuera_del_gitignore(self, tmp_path):
        (tmp_path / "vectorstore").mkdir()
        (tmp_path / ".gitignore").write_text(".env\n", encoding="utf-8")
        problemas = pf.preflight_check(str(tmp_path / "vectorstore"), str(tmp_path / ".gitignore"))
        assert problemas == ["vectorstore/ no está en " + str(tmp_path / ".gitignore")]

    def test_el_gitignore_real_ignora_el_indice(self):
        problemas = pf.preflight_check("vectorstore")
        assert not any(".gitignore" in p for p in problemas)
