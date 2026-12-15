"""Pruebas del ensayo de la demo. Autor: Carlos Egaña.

No arrancan servidores: prueban las funciones puras y que, si el servicio no arranca,
ningun paso pasa en vacio.
"""

import ensayo_demo as e
import medir_guion


def paso(**cambios):
    base = {"id": "PASO-X", "estado": 200, "contiene": ["hola"]}
    base.update(cambios)
    return base


def test_un_paso_con_la_respuesta_esperada_pasa():
    ok, _ = e.evaluar(paso(), 200, "dijo hola", 0.1)
    assert ok


def test_un_estado_distinto_falla_y_lo_dice():
    ok, evidencia = e.evaluar(paso(), 500, "dijo hola", 0.1)
    assert not ok
    assert "500" in evidencia and "200" in evidencia


def test_un_texto_ausente_falla_y_lo_nombra():
    ok, evidencia = e.evaluar(paso(), 200, "otra cosa", 0.1)
    assert not ok
    assert "hola" in evidencia


def test_una_respuesta_lenta_falla():
    ok, evidencia = e.evaluar(paso(), 200, "dijo hola", e.TOPE_DE_RESPUESTA + 1)
    assert not ok
    assert "tardo" in evidencia


def test_si_el_servicio_no_arranca_ningun_paso_pasa_en_vacio():
    resultados, _, _ = e.ensayar({"con_modelo": None, "sin_modelo": None})
    assert len(resultados) == len(e.PASOS)
    assert not any(ok for _, _, ok, _ in resultados)


def test_hablar_mas_de_la_cuenta_no_cabe():
    ok, _ = e.tiempo(habla=70, servicio=0.0)
    assert not ok
    ok, _ = e.tiempo(habla=40, servicio=0.0)
    assert ok


def test_el_teclado_cuenta_aunque_hablando_quepa():
    habla = e.MINUTOS_DE_DEMO * 60 - 1
    ok, evidencia = e.tiempo(habla=habla, servicio=0.0)
    assert not ok
    assert "de teclado" in evidencia


def test_los_pasos_tienen_ids_unicos_y_en_orden():
    ids = [p["id"] for p in e.PASOS]
    assert ids == [f"PASO-{n}" for n in range(1, len(ids) + 1)]


def test_cada_paso_apunta_a_un_servidor_conocido():
    for p in e.PASOS:
        assert p["servidor"] in e.PUERTOS


def test_el_tiempo_de_habla_usa_la_cuenta_del_medidor():
    p = e.PASOS[0]
    esperado = medir_guion.palabras(p["dices"]) / medir_guion.PALABRAS_POR_MINUTO * 60
    assert e.segundos_de_habla(p) == esperado


def test_la_huella_cambia_si_cambia_una_respuesta():
    a = [[200, "x"], [200, "y"]]
    b = [[200, "x"], [200, "z"]]
    assert e.huella(a) != e.huella(b)
    assert e.huella(a) == e.huella([[200, "x"], [200, "y"]])


def test_el_documento_del_respaldo_lista_todos_los_pasos():
    registros = [[200, "r"] for _ in e.PASOS]
    texto = e.documento(registros)
    for p in e.PASOS:
        assert f"## {p['id']} {p['titulo']}" in texto
    assert "Huella del respaldo:" in texto


def test_el_respaldo_del_repositorio_cubre_los_pasos_actuales():
    texto = e.RESPALDO.read_text(encoding="utf-8")
    for p in e.PASOS:
        assert f"## {p['id']} {p['titulo']}" in texto


def test_un_puerto_ocupado_se_detecta():
    import socket

    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        s.listen()
        puerto = s.getsockname()[1]
        assert not e.puerto_libre(puerto)
    assert e.puerto_libre(puerto)
