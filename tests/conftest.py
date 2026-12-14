"""Las pruebas del servicio usan siempre el modo simulado: nunca llaman a Gemini."""

import pytest


@pytest.fixture(autouse=True)
def modo_simulado(monkeypatch):
    monkeypatch.setenv("MODO_SERVICIO", "simulado")
    from servicio import logica

    logica.reiniciar()
    yield
    logica.reiniciar()
