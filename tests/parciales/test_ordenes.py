"""Pruebas parciales del estado de órdenes, con los datos simulados del módulo 2."""

from servicio.logica import estado_orden


def test_orden_en_reparacion():
    assert estado_orden("OT-1042") == "en reparación, listo en 2 días"


def test_orden_entregada():
    assert estado_orden("OT-2210") == "entregado al cliente"


def test_orden_inexistente_devuelve_none():
    assert estado_orden("OT-9999") is None


def test_no_corrige_identificadores_mal_escritos():
    assert estado_orden("ot-1042") is None
    assert estado_orden(" OT-1042") is None


def test_contrato_el_estado_es_texto_o_none():
    for numero in ("OT-1042", "OT-2210", "OT-9999", "", "x"):
        estado = estado_orden(numero)
        assert estado is None or (isinstance(estado, str) and estado)
