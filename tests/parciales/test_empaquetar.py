"""Pruebas parciales del empaquetado de la respuesta, con citas escritas a mano."""

from servicio.cadena import SIN_CITA, empaquetar

CITAS = {1: "cliente: reintentos", 2: "cliente: costo"}


def test_una_cita_valida_devuelve_el_texto_y_su_fuente():
    assert empaquetar("Reintenta 3 veces [1].", CITAS) == ("Reintenta 3 veces [1].", ["cliente: reintentos"])


def test_las_fuentes_no_se_repiten_y_van_ordenadas():
    _, fuentes = empaquetar("A [2], B [1], C [2].", CITAS)
    assert fuentes == ["cliente: costo", "cliente: reintentos"]


def test_una_respuesta_sin_citas_no_se_entrega():
    assert empaquetar("Se resuelve de cualquier manera.", CITAS) == (SIN_CITA, [])


def test_una_cita_inexistente_no_cuenta_como_fuente():
    assert empaquetar("Dato inventado [9].", CITAS) == (SIN_CITA, [])


def test_una_cita_valida_junto_a_una_invalida_conserva_solo_la_valida():
    texto, fuentes = empaquetar("Real [1] e inventada [9].", CITAS)
    assert texto == "Real [1] e inventada [9]."
    assert fuentes == ["cliente: reintentos"]


def test_contrato_siempre_una_pareja_de_texto_y_lista_de_textos():
    for respuesta in ("", "sin cita", "[1]", "[9]", "[1] [2] [1]"):
        salida = empaquetar(respuesta, CITAS)
        assert isinstance(salida, tuple) and len(salida) == 2
        texto, fuentes = salida
        assert isinstance(texto, str) and texto
        assert isinstance(fuentes, list) and all(isinstance(f, str) for f in fuentes)
        assert (fuentes == []) == (texto == SIN_CITA)
