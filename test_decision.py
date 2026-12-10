"""
Pruebas del método de decisión de personalización.
"""

import pytest

import decision as d

CASO_CLASIFICADOR = {
    "informacion_cambia_seguido": False,
    "problema_de_formato_o_tono": True,
    "dataset_grande_y_de_calidad": True,
    "presupuesto_limitado_o_iterar_rapido": False,
    "necesita_multiples_variantes": False,
}

CASO_BOT = {
    "informacion_cambia_seguido": True,
    "problema_de_formato_o_tono": True,
    "dataset_grande_y_de_calidad": False,
    "presupuesto_limitado_o_iterar_rapido": True,
    "necesita_multiples_variantes": False,
}


def test_el_empate_se_reporta_completo():
    puntos, ganadoras = d.recomendar_estrategia(CASO_CLASIFICADOR)
    assert puntos == {"RAG": 0, "Fine-tuning completo": 3, "PEFT": 3}
    assert ganadoras == ["Fine-tuning completo", "PEFT"]


def test_ganador_claro():
    puntos, ganadoras = d.recomendar_estrategia(CASO_BOT)
    assert puntos == {"RAG": 5, "Fine-tuning completo": 1, "PEFT": 3}
    assert ganadoras == ["RAG"]


def test_mi_caso():
    puntos, ganadoras = d.recomendar_estrategia(d.RESPUESTAS_MI_CASO)
    assert puntos == {"RAG": 5, "Fine-tuning completo": 0, "PEFT": 1}
    assert ganadoras == ["RAG"]


def test_sensibilidad_del_caso_empatado_cambia_siempre():
    filas = d.analisis_de_sensibilidad(CASO_CLASIFICADOR)
    assert len(filas) == 5
    assert all(cambia for *_, cambia in filas)


def test_mi_caso_gana_rag_aunque_cambie_cualquier_respuesta():
    #en particular informacion_cambia_seguido, la única que no pude verificar mes a mes
    for _, _, ganadoras, _ in d.analisis_de_sensibilidad(d.RESPUESTAS_MI_CASO):
        assert ganadoras == ["RAG"]


def test_validar_acepta_el_caso_real():
    d.validar_respuestas(d.RESPUESTAS_MI_CASO)


def test_validar_rechaza_none_y_strings():
    mal = dict(d.RESPUESTAS_MI_CASO, necesita_multiples_variantes=None)
    with pytest.raises(ValueError):
        d.validar_respuestas(mal)
    mal = dict(d.RESPUESTAS_MI_CASO, necesita_multiples_variantes="si")
    with pytest.raises(ValueError):
        d.validar_respuestas(mal)


def test_validar_rechaza_claves_faltantes():
    mal = dict(d.RESPUESTAS_MI_CASO)
    del mal["necesita_multiples_variantes"]
    with pytest.raises(ValueError):
        d.validar_respuestas(mal)
