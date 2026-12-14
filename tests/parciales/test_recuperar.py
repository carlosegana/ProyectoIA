"""Pruebas parciales de la recuperación: índice Chroma temporal con embeddings falsos."""

import pytest
from langchain_core.embeddings import DeterministicFakeEmbedding

import servicio_rag
from corpus_taller import CORPUS


@pytest.fixture
def indice(tmp_path):
    embeddings = DeterministicFakeEmbedding(size=32)
    vectorstore, estado = servicio_rag.preparar_indice(str(tmp_path / "indice"), embeddings)
    return vectorstore, estado, embeddings, str(tmp_path / "indice")


def test_un_indice_vacio_se_crea_con_el_corpus(indice):
    vectorstore, estado, _, _ = indice
    assert estado == "indice_creado"
    assert vectorstore._collection.count() >= len(CORPUS)


def test_un_indice_con_contenido_se_reutiliza_sin_duplicar(indice):
    vectorstore, _, embeddings, directorio = indice
    total = vectorstore._collection.count()
    segundo, estado = servicio_rag.preparar_indice(directorio, embeddings)
    assert estado == "indice_reutilizado"
    assert segundo._collection.count() == total


def test_k_limita_la_cantidad_de_fragmentos(indice):
    vectorstore, _, _, _ = indice
    for k in (1, 2, 3):
        recuperados = vectorstore.as_retriever(search_kwargs={"k": k}).invoke("reintentos del cliente")
        assert len(recuperados) == k


def test_la_misma_pregunta_recupera_lo_mismo(indice):
    vectorstore, _, _, _ = indice
    retriever = vectorstore.as_retriever(search_kwargs={"k": 1})
    primera = [d.page_content for d in retriever.invoke("Que hace el cliente si hay un TimeoutError?")]
    segunda = [d.page_content for d in retriever.invoke("Que hace el cliente si hay un TimeoutError?")]
    assert primera == segunda


def test_contrato_cada_fragmento_trae_texto_y_fuente_del_corpus(indice):
    vectorstore, _, _, _ = indice
    fuentes_validas = {d["fuente"] for d in CORPUS}
    for pregunta in ("reintentos", "costo", "xyz sin sentido", "   "):
        for doc in vectorstore.as_retriever(search_kwargs={"k": 2}).invoke(pregunta):
            assert isinstance(doc.page_content, str) and doc.page_content
            assert doc.metadata["fuente"] in fuentes_validas
