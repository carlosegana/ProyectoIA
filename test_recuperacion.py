"""
Pruebas de la recuperación y el prompt dinámico. Usan embeddings falsos y una
carpeta temporal, así que no llaman a la API.
"""

import os

import pytest
from langchain_core.documents import Document
from langchain_core.embeddings import DeterministicFakeEmbedding

import indexar_corpus as ic
import recuperacion as rec
from corpus_taller import CORPUS


@pytest.fixture
def embeddings():
    return DeterministicFakeEmbedding(size=32)


@pytest.fixture
def carpeta(tmp_path, embeddings):
    directorio = str(tmp_path / "vectorstore")
    ic.indexar(directorio=directorio, embeddings=embeddings)
    return directorio


class TestFormatearContexto:
    def test_numera_desde_uno_y_mapea_fuentes(self):
        chunks = [
            Document(page_content="uno", metadata={"fuente": "a.md"}),
            Document(page_content="dos", metadata={"fuente": "b.md"}),
        ]
        contexto, citas = rec.formatear_contexto(chunks)
        assert citas == {1: "a.md", 2: "b.md"}
        assert contexto == "[1] uno\n\n[2] dos"

    def test_sin_metadata_marca_desconocida(self):
        _, citas = rec.formatear_contexto([Document(page_content="x")])
        assert citas == {1: "desconocida"}

    def test_lista_vacia(self):
        assert rec.formatear_contexto([]) == ("", {})


class TestConstruirPrompt:
    def test_citas_tiene_k_entradas_con_fuentes_reales(self, carpeta, embeddings):
        _, citas = rec.construir_prompt("reintentos", directorio=carpeta, k=3, embeddings=embeddings)
        fuentes = {documento["fuente"] for documento in CORPUS}
        assert list(citas) == [1, 2, 3]
        assert set(citas.values()) <= fuentes

    def test_el_prompt_lleva_la_pregunta_exacta(self, carpeta, embeddings):
        pregunta = "¿Cómo se calcula el costo de una llamada?"
        prompt, _ = rec.construir_prompt(pregunta, directorio=carpeta, embeddings=embeddings)
        assert f"Pregunta: {pregunta}" in prompt

    def test_el_prompt_exige_citar_y_admitir_falta_de_contexto(self, carpeta, embeddings):
        prompt, _ = rec.construir_prompt("algo", directorio=carpeta, embeddings=embeddings)
        assert "numero entre corchetes" in prompt
        assert "en vez de inventar" in prompt

    def test_el_contexto_tiene_un_bloque_por_chunk(self, carpeta, embeddings):
        prompt, citas = rec.construir_prompt("algo", directorio=carpeta, k=4, embeddings=embeddings)
        for numero in citas:
            assert f"[{numero}] " in prompt
        assert "[5] " not in prompt

    def test_preguntas_distintas_recuperan_contexto_distinto(self, carpeta, embeddings):
        _, a = rec.construir_prompt("reintentos ante timeout", directorio=carpeta, k=2, embeddings=embeddings)
        _, b = rec.construir_prompt("costo por tokens de la tarifa", directorio=carpeta, k=2, embeddings=embeddings)
        assert a != b

    def test_no_reindexa_al_recuperar(self, carpeta, embeddings):
        antes = ic.cargar_vectorstore(directorio=carpeta, embeddings=embeddings)._collection.count()
        rec.construir_prompt("algo", directorio=carpeta, embeddings=embeddings)
        despues = ic.cargar_vectorstore(directorio=carpeta, embeddings=embeddings)._collection.count()
        assert antes == despues

    def test_k_limita_la_cantidad_de_chunks(self, carpeta, embeddings):
        _, citas = rec.construir_prompt("algo", directorio=carpeta, k=1, embeddings=embeddings)
        assert len(citas) == 1


class TestFuentesCitadas:
    def test_resuelve_las_citas_validas(self):
        citas = {1: "a.md", 2: "b.md"}
        assert rec.fuentes_citadas("Reintenta 3 veces [1] y falla [2].", citas) == [(1, "a.md"), (2, "b.md")]

    def test_cita_alucinada_se_marca_invalida(self):
        assert rec.fuentes_citadas("Dato [99].", {1: "a.md"}) == [(99, "cita inválida")]

    def test_repetidas_se_listan_una_vez(self):
        assert rec.fuentes_citadas("A [1], B [1].", {1: "a.md"}) == [(1, "a.md")]

    def test_sin_citas(self):
        assert rec.fuentes_citadas("No tengo información suficiente.", {1: "a.md"}) == []


def test_la_carpeta_del_indice_es_absoluta():
    assert os.path.isabs(ic.CARPETA_VECTORSTORE)
