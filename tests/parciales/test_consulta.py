"""Pruebas parciales de la validación de la pregunta (esquema Consulta)."""

import pytest
from pydantic import ValidationError

from servicio.esquemas import MAX_PREGUNTA, MIN_PREGUNTA, Consulta


def test_una_pregunta_normal_se_acepta():
    assert Consulta(pregunta="Cuantos reintentos hace el cliente?").pregunta == "Cuantos reintentos hace el cliente?"


def test_los_espacios_de_los_bordes_se_recortan():
    assert Consulta(pregunta="  reintentos \n").pregunta == "reintentos"


def test_los_limites_de_longitud_son_inclusivos():
    assert Consulta(pregunta="a" * MIN_PREGUNTA)
    assert Consulta(pregunta="a" * MAX_PREGUNTA)
    for invalida in ("a" * (MIN_PREGUNTA - 1), "a" * (MAX_PREGUNTA + 1), "", "   "):
        with pytest.raises(ValidationError):
            Consulta(pregunta=invalida)


def test_una_pregunta_sin_contenido_visible_se_rechaza():
    for vacia in ("​​​", "???", "\x00\x00\x00", "...", "¿¿¿"):
        with pytest.raises(ValidationError):
            Consulta(pregunta=vacia)


def test_una_pregunta_solo_con_cifras_se_acepta():
    for numerica in ("429", "3.14159", "1042"):
        assert Consulta(pregunta=numerica).pregunta == numerica


def test_contrato_acepta_texto_y_deja_un_texto_entre_los_limites():
    for texto in ("abc", "ñandú", "¿Qué es el F1?", "x" * MAX_PREGUNTA):
        salida = Consulta(pregunta=texto).pregunta
        assert isinstance(salida, str)
        assert MIN_PREGUNTA <= len(salida) <= MAX_PREGUNTA
