"""
Pruebas de la indexación del corpus. Usan embeddings falsos y una carpeta
temporal, así que no llaman a la API ni tocan el vectorstore real.
"""

import pytest
from langchain_core.embeddings import DeterministicFakeEmbedding

import indexar_corpus as ic
from corpus_taller import CORPUS


@pytest.fixture
def embeddings():
    return DeterministicFakeEmbedding(size=32)


class TestCorpus:
    def test_tiene_al_menos_cinco_documentos(self):
        assert len(CORPUS) >= 5

    def test_cada_documento_tiene_fuente_y_texto(self):
        for documento in CORPUS:
            assert documento["fuente"].strip()
            assert documento["texto"].strip()


class TestChunking:
    def test_cada_chunk_respeta_el_tamano(self):
        chunks = ic.crear_chunks(CORPUS)
        assert all(len(chunk.page_content) <= ic.CHUNK_SIZE for chunk in chunks)

    def test_hay_al_menos_un_chunk_por_documento(self):
        assert len(ic.crear_chunks(CORPUS)) >= len(CORPUS)

    def test_los_chunks_conservan_la_fuente(self):
        fuentes = {chunk.metadata["fuente"] for chunk in ic.crear_chunks(CORPUS)}
        assert fuentes == {documento["fuente"] for documento in CORPUS}

    def test_un_documento_largo_se_parte_en_varios_chunks(self):
        largo = [{"fuente": "largo", "texto": "Una idea completa sobre frenos. " * 40}]
        assert len(ic.crear_chunks(largo)) > 1


class TestIndexacion:
    def test_indexa_y_persiste_en_disco(self, tmp_path, embeddings):
        carpeta = str(tmp_path / "vectorstore")
        total = ic.indexar(directorio=carpeta, embeddings=embeddings)
        assert total >= len(CORPUS)
        assert (tmp_path / "vectorstore").exists()
        assert any((tmp_path / "vectorstore").iterdir())

    def test_se_reconecta_sin_reindexar(self, tmp_path, embeddings):
        carpeta = str(tmp_path / "vectorstore")
        total = ic.indexar(directorio=carpeta, embeddings=embeddings)
        recargado = ic.cargar_vectorstore(directorio=carpeta, embeddings=embeddings)
        assert recargado._collection.count() == total

    def test_reindexar_no_duplica_chunks(self, tmp_path, embeddings):
        carpeta = str(tmp_path / "vectorstore")
        total = ic.indexar(directorio=carpeta, embeddings=embeddings)
        ic.indexar(directorio=carpeta, embeddings=embeddings)
        recargado = ic.cargar_vectorstore(directorio=carpeta, embeddings=embeddings)
        assert recargado._collection.count() == total

    def test_carpeta_distinta_queda_vacia(self, tmp_path, embeddings):
        ic.indexar(directorio=str(tmp_path / "uno"), embeddings=embeddings)
        otro = ic.cargar_vectorstore(directorio=str(tmp_path / "otro"), embeddings=embeddings)
        assert otro._collection.count() == 0


class TestEmbeddings:
    def test_sin_api_key_falla_con_mensaje_claro(self, monkeypatch):
        monkeypatch.delenv("GEMINI_API_KEY", raising=False)
        with pytest.raises(ValueError, match="Falta GEMINI_API_KEY"):
            ic.crear_embeddings()
