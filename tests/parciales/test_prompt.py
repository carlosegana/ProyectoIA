"""Pruebas parciales de la construcción del prompt, con fragmentos escritos a mano."""

from langchain_core.documents import Document
from langchain_core.messages import HumanMessage, SystemMessage

import logging_rag

DOCS = [
    Document(page_content="El cliente reintenta 3 veces.", metadata={"fuente": "cliente: reintentos"}),
    Document(page_content="La clave va en el archivo .env.", metadata={"fuente": "cliente: credenciales"}),
]


def test_el_mensaje_del_usuario_incluye_la_pregunta_y_el_contexto():
    mensajes, _ = logging_rag.construir_mensajes("Cuantos reintentos hay?", DOCS)
    usuario = mensajes[1].content
    assert "Cuantos reintentos hay?" in usuario
    assert "El cliente reintenta 3 veces." in usuario


def test_los_fragmentos_van_numerados_desde_uno():
    mensajes, _ = logging_rag.construir_mensajes("p", DOCS)
    assert "[1] El cliente reintenta 3 veces." in mensajes[1].content
    assert "[2] La clave va en el archivo .env." in mensajes[1].content


def test_el_contexto_va_entre_etiquetas_para_distinguirlo_de_instrucciones():
    mensajes, _ = logging_rag.construir_mensajes("p", DOCS)
    usuario = mensajes[1].content
    assert usuario.index("<contexto>\n[1]") < usuario.index("[2]") < usuario.rindex("</contexto>")


def test_sin_fuente_en_la_metadata_la_cita_queda_desconocida():
    _, citas = logging_rag.construir_mensajes("p", [Document(page_content="x", metadata={})])
    assert citas == {1: "desconocida"}


def test_contrato_dos_mensajes_con_roles_separados_y_un_mapa_de_citas():
    for docs in ([], DOCS[:1], DOCS):
        mensajes, citas = logging_rag.construir_mensajes("pregunta", docs)
        assert isinstance(mensajes[0], SystemMessage)
        assert isinstance(mensajes[1], HumanMessage)
        assert len(mensajes) == 2
        assert list(citas) == list(range(1, len(docs) + 1))
        assert all(isinstance(f, str) for f in citas.values())
