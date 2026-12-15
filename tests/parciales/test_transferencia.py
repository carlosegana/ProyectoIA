"""Pruebas de las funciones de la prueba de transferencia.

Los datos de estas pruebas son sinteticos y solo ejercitan las reglas: no representan a ninguna
persona real. El registro verdadero esta en transferencia.py y hoy esta pendiente.
"""

import registrar_transferencia as reg
import transferencia as t
import verificar_transferencia as v

PASADA = {"numero": 1, "minutos": 20, "preguntas_al_autor": 1, "llego_a_respuesta": True}
OBSERVACION = {
    "id": "T-01", "pasada": 1, "momento": "usar la API", "que_paso": "x", "pregunto": True,
    "causa": "documentacion", "arreglo": "x", "verificacion": ("docs/api.md", "Referencia de la API"),
    "estado": "resuelta",
}


def con_datos(monkeypatch, pasadas, observaciones):
    monkeypatch.setattr(t, "PASADAS", pasadas)
    monkeypatch.setattr(t, "OBSERVACIONES", observaciones)


def test_la_meta_exige_tiempo_y_cero_preguntas():
    buena = {"llego_a_respuesta": True, "minutos": 30, "preguntas_al_autor": 0}
    assert reg.cumple(buena)
    assert not reg.cumple({**buena, "minutos": 31})
    assert not reg.cumple({**buena, "preguntas_al_autor": 1})
    assert not reg.cumple({**buena, "llego_a_respuesta": False})


def test_las_preguntas_de_cada_pasada_coinciden(monkeypatch):
    con_datos(monkeypatch, [PASADA], [OBSERVACION])
    assert v.preguntas_coherentes()[0]


def test_una_pregunta_de_mas_se_detecta(monkeypatch):
    con_datos(monkeypatch, [{**PASADA, "preguntas_al_autor": 5}], [OBSERVACION])
    ok, evidencia = v.preguntas_coherentes()
    assert not ok
    assert "pasada 1" in evidencia


def test_un_producto_sin_limitacion_no_pasa(monkeypatch):
    malo = {**OBSERVACION, "causa": "producto", "estado": "declarada"}
    con_datos(monkeypatch, [PASADA], [malo])
    ok, evidencia = v.productos_declarados()
    assert not ok
    assert "T-01" in evidencia


def test_la_huella_cambia_si_cambia_una_observacion(monkeypatch):
    con_datos(monkeypatch, [PASADA], [OBSERVACION])
    antes = reg.huella()
    con_datos(monkeypatch, [PASADA], [{**OBSERVACION, "arreglo": "otro"}])
    assert reg.huella() != antes


def test_sin_pasadas_la_prueba_no_se_da_por_buena(monkeypatch):
    con_datos(monkeypatch, [], [])
    for regla in (v.estructura, v.meta_cumplida, v.preguntas_coherentes, v.arreglos_aplicados, v.productos_declarados):
        ok, evidencia = regla()
        assert not ok
        assert "pendiente" in evidencia


def test_un_arreglo_anotado_y_ausente_se_nombra(monkeypatch):
    falso = {**OBSERVACION, "verificacion": ("docs/api.md", "frase que no existe")}
    con_datos(monkeypatch, [PASADA], [falso])
    ok, evidencia = v.arreglos_aplicados()
    assert not ok
    assert "frase que no existe" in evidencia
