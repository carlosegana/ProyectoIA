"""Pruebas parciales de la generación: el modelo simulado y el registro de consumo."""

from langchain_core.messages import AIMessage, HumanMessage

import logging_rag
from servicio_rag import ModeloSimulado


def test_el_modelo_simulado_cita_el_primer_fragmento():
    assert "[1]" in ModeloSimulado().invoke([HumanMessage(content="hola")]).content


def test_el_modelo_simulado_trae_los_tres_contadores_de_tokens():
    uso = ModeloSimulado().invoke([]).usage_metadata
    assert uso["total_tokens"] == uso["input_tokens"] + uso["output_tokens"]


def test_registrar_consumo_sin_usage_metadata_no_rompe():
    logging_rag.registrar_consumo(AIMessage(content="sin metadata"))


def test_la_respuesta_no_depende_de_la_pregunta():
    modelo = ModeloSimulado()
    a = modelo.invoke([HumanMessage(content="una cosa")]).content
    b = modelo.invoke([HumanMessage(content="otra muy distinta")]).content
    assert a == b


def test_contrato_devuelve_un_mensaje_con_texto_y_uso():
    respuesta = ModeloSimulado().invoke([HumanMessage(content="x")])
    assert isinstance(respuesta, AIMessage)
    assert isinstance(respuesta.content, str) and respuesta.content
    assert set(respuesta.usage_metadata) >= {"input_tokens", "output_tokens", "total_tokens"}
    assert all(isinstance(v, int) for v in respuesta.usage_metadata.values())
