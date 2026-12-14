"""Comportamientos del servicio que la tabla de casos no cubre. Autor: Carlos Egaña.

Todo con modelo simulado o falso: ninguna prueba llama a Gemini.
"""

import json
import logging
import time

from fastapi.testclient import TestClient
from langchain_core.messages import AIMessage

import servicio_rag
from servicio import logica
from servicio.main import app

cliente = TestClient(app, raise_server_exceptions=False)
PREGUNTA = "Que hace el cliente si hay un TimeoutError?"


class ModeloSinCita:
    def invoke(self, mensajes):
        return AIMessage(
            content="No tengo ese dato.",
            usage_metadata={"input_tokens": 10, "output_tokens": 5, "total_tokens": 15},
        )


def _con_modelo(modelo):
    directorio, embeddings, _ = servicio_rag.crear_componentes(simulado=True)
    logica._componentes = (directorio, embeddings, modelo)


def test_ca04_sin_cita_valida_no_entrega_respuesta_ni_fuentes():
    _con_modelo(ModeloSinCita())
    r = cliente.post("/consulta", json={"pregunta": "Cuanto cuesta el cambio de aceite en Marte?"})
    assert r.status_code == 200
    assert r.json()["fuentes"] == []
    assert "No pude respaldar la respuesta con una fuente" in r.json()["respuesta"]


def test_ca02_con_cita_valida_hay_al_menos_una_fuente():
    r = cliente.post("/consulta", json={"pregunta": PREGUNTA})
    assert len(r.json()["fuentes"]) >= 1


def test_pregunta_vacia_no_llama_al_modelo(monkeypatch):
    llamadas = []
    monkeypatch.setattr(logica, "responder", lambda p: llamadas.append(p))
    assert cliente.post("/consulta", json={"pregunta": ""}).status_code == 422
    assert llamadas == []


def test_error_interno_no_filtra_el_mensaje_de_la_excepcion(monkeypatch):
    def falla(pregunta):
        raise RuntimeError("clave secreta abc123")

    monkeypatch.setattr(logica, "responder", falla)
    r = cliente.post("/consulta", json={"pregunta": PREGUNTA})
    assert r.status_code == 500
    assert "abc123" not in r.text
    assert r.json()["codigo"] == "error_interno"


def test_fallo_de_gemini_en_modo_real_es_503_sin_detalles(monkeypatch):
    monkeypatch.setenv("MODO_SERVICIO", "real")

    def falla(*a, **k):
        raise RuntimeError("API key AQ.secreta rechazada")

    monkeypatch.setattr(servicio_rag, "crear_componentes", falla)
    r = cliente.post("/consulta", json={"pregunta": PREGUNTA})
    assert r.status_code == 503
    assert r.json()["codigo"] == "modelo_no_disponible"
    assert "secreta" not in r.text


def test_el_error_422_no_repite_el_valor_recibido():
    r = cliente.post("/consulta", json={"pregunta": "x" * 600})
    assert "xxxxxxxx" not in r.text


def test_rnf02_los_registros_no_contienen_la_pregunta_completa():
    preguntas = json.load(open("pruebas/preguntas_prueba.json", encoding="utf-8"))
    mensajes = []

    class Captura(logging.Handler):
        def emit(self, record):
            mensajes.append(self.format(record))

    captura = Captura()
    captura.setFormatter(servicio_rag.logging_rag.JsonFormatter())
    raiz = logging.getLogger()
    raiz.addHandler(captura)
    servicio_rag.logging_rag.logger.addHandler(captura)
    try:
        for p in preguntas:
            assert cliente.post("/consulta", json={"pregunta": p}).status_code == 200
    finally:
        raiz.removeHandler(captura)
        servicio_rag.logging_rag.logger.removeHandler(captura)
    assert mensajes, "no se capturo ningun registro"
    for p in preguntas:
        assert not any(p in m for m in mensajes), f"el registro contiene la pregunta: {p}"


def test_rnf01_en_modo_simulado_9_de_10_responden_en_menos_de_5_segundos():
    """Solo vigila que el servicio no agregue demoras propias; la latencia real depende de Gemini."""
    preguntas = json.load(open("pruebas/preguntas_prueba.json", encoding="utf-8"))
    rapidas = 0
    for p in preguntas:
        t0 = time.perf_counter()
        cliente.post("/consulta", json={"pregunta": p})
        rapidas += (time.perf_counter() - t0) < 5
    assert rapidas >= 9


def test_ca10_reembolso_sin_aprobar_queda_pendiente_y_se_genera_una_sola_vez():
    r = cliente.post("/reembolsos", json={"numero_orden": "OT-2210", "monto": 50})
    assert r.status_code == 202 and r.json()["estado"] == "pendiente"
    id_ = r.json()["id"]
    d = cliente.post(f"/reembolsos/{id_}/decision", json={"aprobar": True})
    assert d.status_code == 200 and d.json()["estado"] == "generado"
    otra = cliente.post(f"/reembolsos/{id_}/decision", json={"aprobar": True})
    assert otra.status_code == 409


def test_reembolso_rechazado_no_se_genera():
    id_ = cliente.post("/reembolsos", json={"numero_orden": "OT-1042", "monto": 10}).json()["id"]
    d = cliente.post(f"/reembolsos/{id_}/decision", json={"aprobar": False})
    assert d.json()["estado"] == "rechazado"


def test_reembolso_de_orden_inexistente_es_404():
    r = cliente.post("/reembolsos", json={"numero_orden": "OT-9999", "monto": 10})
    assert r.status_code == 404


def test_la_documentacion_arranca_sin_clave(monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.setenv("MODO_SERVICIO", "auto")
    assert cliente.get("/docs").status_code == 200
    assert cliente.get("/openapi.json").status_code == 200
