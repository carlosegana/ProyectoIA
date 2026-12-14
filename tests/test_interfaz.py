"""Pruebas de la interfaz con una API falsa: nunca llaman a la API real."""

import io
import json
import urllib.error

import pytest
from fastapi.testclient import TestClient

from interfaz import main as interfaz


@pytest.fixture
def cliente():
    return TestClient(interfaz.app)


def api_que_responde(monkeypatch, cuerpo, estado=200):
    """Reemplaza la llamada a la API. Devuelve la lista donde queda lo que la interfaz envió."""
    enviados = []

    def falso(peticion, timeout):
        enviados.append(json.loads(peticion.data))
        if estado != 200:
            raise urllib.error.HTTPError(peticion.full_url, estado, "x", {}, io.BytesIO(json.dumps(cuerpo).encode()))
        return io.BytesIO(json.dumps(cuerpo).encode())

    monkeypatch.setattr(interfaz.urllib.request, "urlopen", falso)
    return enviados


def test_reenvia_la_pregunta_y_devuelve_la_respuesta(cliente, monkeypatch):
    enviados = api_que_responde(monkeypatch, {"respuesta": "ok [1]", "fuentes": ["a"]})
    r = cliente.get("/preguntar", params={"texto": "hola mundo"})
    assert r.status_code == 200 and r.json() == {"respuesta": "ok [1]", "fuentes": ["a"]}
    assert enviados == [{"pregunta": "hola mundo"}]


def test_conserva_el_estado_y_el_cuerpo_de_error_de_la_api(cliente, monkeypatch):
    error = {"codigo": "entrada_invalida", "mensaje": "x", "campos": []}
    api_que_responde(monkeypatch, error, estado=422)
    r = cliente.get("/preguntar", params={"texto": "ab"})
    assert (r.status_code, r.json()) == (422, error)


def test_sin_parametro_texto_el_error_tiene_el_formato_de_la_api(cliente, monkeypatch):
    error = {"codigo": "entrada_invalida", "mensaje": "x", "campos": []}
    api_que_responde(monkeypatch, error, estado=422)
    r = cliente.get("/preguntar")
    assert r.status_code == 422
    assert r.json()["codigo"] == "entrada_invalida"
    assert "detail" not in r.json()
