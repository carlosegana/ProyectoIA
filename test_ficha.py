"""Pruebas de los verificadores de la ficha de diseño funcional. Autor: Carlos Egaña."""

import presupuesto_alcance as pa
from ficha_datos import cargar
from verificar_ficha import verificar
from verificar_ficha_completa import verificar_criterios, verificar_plan


def test_ficha_real_pasa_las_tres_primeras_secciones():
    with open("docs/ficha_diseno_funcional.md", encoding="utf-8") as f:
        errores, _ = verificar(f.read())
    assert errores == []


def test_ficha_real_es_coherente():
    ficha = cargar()
    assert verificar_criterios(ficha)[0] == []
    assert verificar_plan(ficha) == []


def test_rf_en_dos_cajones_es_error():
    texto = open("docs/ficha_diseno_funcional.md", encoding="utf-8").read()
    texto = texto.replace("Deseable: RF-04", "Deseable: RF-04, RF-01")
    errores, _ = verificar(texto)
    assert any("RF-01" in e for e in errores)


def test_rnf_sin_numero_es_error():
    texto = open("docs/ficha_diseno_funcional.md", encoding="utf-8").read()
    texto = texto.replace("en menos de 5 segundos en al menos 9 de 10 consultas de un conjunto de prueba de 10 preguntas", "rapido")
    errores, _ = verificar(texto)
    assert any("RNF-01" in e for e in errores)


def test_presupuesto_cubre_capas_y_deja_fuera_sistema_real():
    dentro, fuera, usado = pa.recortar(pa.funcionalidades)
    assert usado <= pa.presupuesto()
    assert {f["capa"] for f in dentro} >= pa.CAPAS_OBLIGATORIAS
    assert "RF-06" in [f["id"] for f, _ in fuera]
