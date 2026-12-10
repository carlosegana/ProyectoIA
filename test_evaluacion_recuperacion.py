"""
Pruebas de la evaluación de recuperación. Usan embeddings falsos y una carpeta
temporal, así que no llaman a la API.
"""

import pytest
from langchain_core.documents import Document
from langchain_core.embeddings import DeterministicFakeEmbedding

import evaluacion_recuperacion as ev
import indexar_corpus as ic


class RetrieverFijo:
    """Devuelve ids predefinidos por pregunta, para probar la agregación."""

    def __init__(self, por_pregunta):
        self.por_pregunta = por_pregunta

    def invoke(self, pregunta):
        return [Document(page_content="x", id=i) for i in self.por_pregunta[pregunta]]


class TestMetricas:
    def test_precision_fraccion_de_relevantes(self):
        assert ev.precision_at_k(["a", "b", "c"], {"a"}) == pytest.approx(1 / 3)

    def test_precision_sin_recuperados_es_cero(self):
        assert ev.precision_at_k([], {"a"}) == 0.0

    def test_recall_completo(self):
        assert ev.recall_at_k(["a", "b"], {"a"}) == 1.0

    def test_recall_parcial(self):
        assert ev.recall_at_k(["a"], {"a", "b"}) == 0.5

    def test_recall_sin_relevantes_es_none(self):
        assert ev.recall_at_k(["a"], set()) is None

    def test_promediar_ignora_none(self):
        assert ev.promediar([1.0, None, 0.0]) == 0.5

    def test_promediar_vacio(self):
        assert ev.promediar([]) == 0.0
        assert ev.promediar([None]) == 0.0

    def test_f1(self):
        assert ev.f1(1 / 3, 1.0) == pytest.approx(0.5)
        assert ev.f1(0.0, 0.0) == 0.0


class TestEvaluar:
    def test_replica_el_ejemplo_de_la_leccion(self):
        casos = [
            {"pregunta": "p0", "ids_relevantes": {"doc0"}},
            {"pregunta": "p1", "ids_relevantes": {"doc1"}},
            {"pregunta": "p2", "ids_relevantes": {"doc2"}},
            {"pregunta": "p3", "ids_relevantes": {"doc3"}},
        ]
        retriever = RetrieverFijo({
            "p0": ["doc0", "doc4", "doc2"],
            "p1": ["doc2", "doc4", "doc3"],
            "p2": ["doc2", "doc0", "doc4"],
            "p3": ["doc4", "doc3", "doc1"],
        })
        resultados, p, r = ev.evaluar_recuperacion(retriever, casos, k=3)
        assert round(p, 3) == 0.25
        assert round(r, 3) == 0.75
        assert resultados[1]["recall"] == 0.0

    def test_respeta_k(self):
        casos = [{"pregunta": "p", "ids_relevantes": {"c"}}]
        retriever = RetrieverFijo({"p": ["a", "b", "c"]})
        _, _, recall = ev.evaluar_recuperacion(retriever, casos, k=2)
        assert recall == 0.0

    def test_caso_sin_relevantes_no_distorsiona_el_recall(self):
        casos = [
            {"pregunta": "p", "ids_relevantes": {"a"}},
            {"pregunta": "q", "ids_relevantes": set()},
        ]
        retriever = RetrieverFijo({"p": ["a"], "q": ["a"]})
        resultados, _, recall = ev.evaluar_recuperacion(retriever, casos, k=1)
        assert resultados[1]["recall"] is None
        assert recall == 1.0


class TestConjuntoDeEvaluacion:
    def test_tiene_entre_8_y_15_casos(self):
        assert 8 <= len(ev.CASOS_EVALUACION) <= 15

    def test_los_ids_etiquetados_existen_en_el_indice(self):
        ids_indice = {f"chunk_{i}" for i in range(len(ic.crear_chunks(ic.CORPUS)))}
        for caso in ev.CASOS_EVALUACION:
            assert caso["ids_relevantes"] <= ids_indice

    def test_ids_relevantes_son_conjuntos(self):
        assert all(isinstance(c["ids_relevantes"], set) for c in ev.CASOS_EVALUACION)

    def test_hay_al_menos_un_caso_sin_respuesta(self):
        assert any(not c["ids_relevantes"] for c in ev.CASOS_EVALUACION)


class TestConIndiceReal:
    @pytest.fixture
    def retriever(self, tmp_path):
        embeddings = DeterministicFakeEmbedding(size=32)
        carpeta = str(tmp_path / "vectorstore")
        ic.indexar(directorio=carpeta, embeddings=embeddings)
        return ic.cargar_vectorstore(carpeta, embeddings).as_retriever(search_kwargs={"k": 3})

    def test_los_chunks_recuperados_traen_id(self, retriever):
        chunks = retriever.invoke("reintentos")
        assert all(c.id and c.id.startswith("chunk_") for c in chunks)

    def test_metricas_dentro_de_rango_y_determinista(self, retriever):
        primera = ev.evaluar_recuperacion(retriever, ev.CASOS_EVALUACION, k=3)
        segunda = ev.evaluar_recuperacion(retriever, ev.CASOS_EVALUACION, k=3)
        assert primera == segunda
        for r in primera[0]:
            assert 0.0 <= r["precision"] <= 1.0
            assert r["recall"] is None or 0.0 <= r["recall"] <= 1.0

    def test_subir_k_no_baja_el_recall(self, retriever):
        _, _, r3 = ev.evaluar_recuperacion(retriever, ev.CASOS_EVALUACION, k=3)
        retriever.search_kwargs = {"k": 5}
        _, _, r5 = ev.evaluar_recuperacion(retriever, ev.CASOS_EVALUACION, k=5)
        assert r5 >= r3


class TestRegistro:
    def test_formato_del_archivo(self):
        resultados = [
            {"pregunta": "a", "precision": 1 / 3, "recall": 1.0},
            {"pregunta": "b", "precision": 0.0, "recall": None},
        ]
        texto = ev.formatear_resultados(resultados, 0.167, 1.0, k=3)
        lineas = texto.splitlines()
        assert lineas[0].startswith("Fecha: ")
        assert lineas[1] == f"Configuracion: k=3, chunk_size={ic.CHUNK_SIZE}, chunk_overlap={ic.CHUNK_OVERLAP}"
        assert "0.33 1.00 a" in lineas
        assert "0.00 n/a b" in lineas
        assert lineas[-1] == "promedio -> precision: 0.167 recall: 1.000"

    def test_guarda_en_disco(self, tmp_path):
        ruta = tmp_path / "res.txt"
        ev.guardar_resultados("hola\n", str(ruta))
        assert ruta.read_text(encoding="utf-8") == "hola\n"
