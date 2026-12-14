"""Pruebas parciales de la configuración. Nunca leen el entorno real: todo va con monkeypatch."""

import pytest

from servicio import config


def test_entorno_por_omision_es_desarrollo(monkeypatch):
    monkeypatch.delenv("ENTORNO", raising=False)
    assert config.entorno() == "desarrollo"


def test_entorno_toma_el_valor_de_la_variable(monkeypatch):
    monkeypatch.setenv("ENTORNO", "produccion")
    assert config.entorno() == "produccion"


def test_sin_clave_el_modelo_no_esta_configurado(monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    assert config.modelo_configurado() is False


def test_con_clave_el_modelo_esta_configurado(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "clave-de-prueba")
    assert config.modelo_configurado() is True


def test_clave_vacia_o_de_ejemplo_cuenta_como_ausente(monkeypatch):
    for valor in ("", "   ", "tu_api_key_aqui"):
        monkeypatch.setenv("GEMINI_API_KEY", valor)
        assert config.modelo_configurado() is False


def test_sin_clave_pedirla_falla_nombrando_la_variable(monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    with pytest.raises(config.ConfiguracionIncompleta) as error:
        config.clave_modelo()
    assert "GEMINI_API_KEY" in str(error.value)


def test_modo_pedido_manda_sobre_la_clave(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "clave-de-prueba")
    monkeypatch.setenv("MODO_SERVICIO", "simulado")
    assert config.modo() == "simulado"
    monkeypatch.delenv("GEMINI_API_KEY")
    monkeypatch.setenv("MODO_SERVICIO", "real")
    assert config.modo() == "real"


def test_modo_auto_decide_por_la_clave(monkeypatch):
    monkeypatch.setenv("MODO_SERVICIO", "auto")
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    assert config.modo() == "simulado"
    monkeypatch.setenv("GEMINI_API_KEY", "clave-de-prueba")
    assert config.modo() == "real"


def test_contrato_la_clave_es_un_texto_y_no_se_filtra_al_error(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "clave-de-prueba")
    assert isinstance(config.clave_modelo(), str)
    for valor in ("", "tu_api_key_aqui"):
        monkeypatch.setenv("GEMINI_API_KEY", valor)
        with pytest.raises(config.ConfiguracionIncompleta) as error:
            config.clave_modelo()
        assert valor == "" or valor not in str(error.value)
    assert config.modo() in config.MODOS
