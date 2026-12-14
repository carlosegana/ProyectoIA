"""Pruebas del ejecutor de la Matriz de Pruebas, con respuestas falsas hechas a mano."""

from types import SimpleNamespace

from ejecutar_matriz import huella, motivos_de_falla


def respuesta(estado, texto, datos=None):
    def json():
        if datos is None:
            raise ValueError("no es JSON")
        return datos

    return SimpleNamespace(status_code=estado, text=texto, json=json)


def test_cumple_cuando_estado_y_contenido_coinciden():
    esperado = {"estado": 200, "contiene": ["30 dias"]}
    assert motivos_de_falla(esperado, respuesta(200, "30 dias")) == []


def test_avisa_del_estado_distinto():
    esperado = {"estado": 422, "contiene": ["numero_orden"]}
    assert motivos_de_falla(esperado, respuesta(200, "numero_orden")) == ["estado 200, se esperaba 422"]


def test_avisa_de_lo_que_falta_y_de_lo_que_sobra():
    esperado = {"estado": 200, "contiene": ["a"], "no_contiene": ["b"]}
    assert motivos_de_falla(esperado, respuesta(200, "b")) == ["falta 'a'", "no debia aparecer 'b'"]


def test_compara_las_fuentes_exactas_y_el_minimo():
    datos = {"fuentes": ["manual.pdf"]}
    assert motivos_de_falla({"estado": 200, "fuentes": []}, respuesta(200, "", datos)) == [
        "fuentes ['manual.pdf'], se esperaba []"
    ]
    assert motivos_de_falla({"estado": 200, "fuentes_minimo": 1}, respuesta(200, "", datos)) == []
    assert motivos_de_falla({"estado": 200, "fuentes_minimo": 2}, respuesta(200, "", datos))


def test_compara_las_claves_del_json_sin_importar_el_orden():
    datos = {"fuentes": [], "respuesta": "x"}
    assert motivos_de_falla({"estado": 200, "campos": ["respuesta", "fuentes"]}, respuesta(200, "", datos)) == []
    assert motivos_de_falla({"estado": 200, "campos": ["respuesta"]}, respuesta(200, "", datos))


def test_contrato_los_motivos_son_una_lista_de_textos():
    esperado = {"estado": 200, "contiene": ["x"], "fuentes": [], "fuentes_minimo": 1, "campos": ["a"]}
    for r in (respuesta(500, ""), respuesta(200, "x", {"fuentes": []}), respuesta(200, "x", ["no", "dict"])):
        motivos = motivos_de_falla(esperado, r)
        assert isinstance(motivos, list)
        assert all(isinstance(m, str) for m in motivos)


def test_la_huella_cambia_si_cambia_un_escenario():
    uno = [{"id": "MP-01", "esperado": {"estado": 200}}]
    otro = [{"id": "MP-01", "esperado": {"estado": 201}}]
    assert huella(uno) == huella(list(uno))
    assert huella(uno) != huella(otro)
