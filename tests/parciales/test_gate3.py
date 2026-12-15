"""Pruebas del verificador del Gate 3. Autor: Carlos Egaña.

No ejecutan ninguna fuente: tardaria y dependeria del entorno. Prueban las funciones puras
con resultados inventados.
"""

from pathlib import Path

import rubrica_gate3 as r
import verificar_gate3 as g


def perfectos():
    return {f: (1, 1) for f in g.FUENTES}


def test_los_pesos_suman_cien():
    assert sum(c["peso"] for c in r.CRITERIOS) == 100


def test_los_ocho_criterios_tienen_id_unico():
    ids = [c["id"] for c in r.CRITERIOS]
    assert ids == [f"C{n}" for n in range(1, 9)]


def test_toda_fuente_de_la_rubrica_tiene_comando_y_viceversa():
    usadas = {f for c in r.CRITERIOS for f in c["fuentes"]}
    usadas |= {f for nc in r.NO_COMPENSABLES for f in nc["fuentes"]}
    assert usadas == set(g.FUENTES)


def test_cada_comando_apunta_a_un_archivo_que_existe():
    for nombre, (orden, _) in g.FUENTES.items():
        archivos = [a for a in orden if a.endswith(".py")]
        if archivos:
            assert Path(archivos[0]).is_file(), nombre
        else:
            assert "pytest" in orden, nombre


def test_las_pruebas_de_ia_existen():
    for ruta in g.IA:
        assert Path(ruta).is_file(), ruta


def test_los_entregables_existen():
    assert g.entregables_que_faltan() == []


def test_un_entregable_ausente_se_nombra(monkeypatch):
    monkeypatch.setattr(r, "ENTREGABLES", [("Falso", ["no_existe.xyz"])])
    monkeypatch.setattr(g, "ENTREGABLES", r.ENTREGABLES)
    assert g.entregables_que_faltan() == [("Falso", ["no_existe.xyz"])]


def test_con_todo_cumplido_el_puntaje_es_cien_y_la_nota_siete():
    puntaje = sum(p for _, p, _ in g.puntuar(perfectos()))
    assert puntaje == 100
    assert g.nota(puntaje) == 7.0


def test_sesenta_puntos_dan_un_cuatro():
    assert g.nota(60) == 4.0
    assert g.nota(0) == 1.0
    assert g.nota(30) == 2.5
    assert g.nota(80) == 5.5


def test_una_fuente_a_medias_resta_solo_su_parte():
    resultados = perfectos()
    resultados["readme"] = (4, 8)
    por_id = {c["id"]: p for c, p, _ in g.puntuar(resultados)}
    assert por_id["C7"] == 5 * (0.5 + 1) / 2
    assert por_id["C1"] == 10


def test_un_criterio_sin_evidencia_vale_cero():
    resultados = {f: v for f, v in perfectos().items()
                  if f not in ("readme", "transferencia")}
    por_id = {c["id"]: p for c, p, _ in g.puntuar(resultados)}
    assert por_id["C7"] == 0


def test_un_secreto_expuesto_no_se_compensa_con_el_resto():
    resultados = perfectos()
    resultados["secretos"] = (4, 5)
    fallan = g.no_compensables_que_fallan(resultados)
    assert [nc["id"] for nc, _ in fallan] == ["NC-4"]
    assert g.decidir(95.0, fallan, [])[0] == "NO APRUEBA"


def test_un_servicio_roto_no_se_compensa_con_el_resto():
    resultados = perfectos()
    resultados["servicio"] = (10, 11)
    fallan = g.no_compensables_que_fallan(resultados)
    assert [nc["id"] for nc, _ in fallan] == ["NC-2"]


def test_sin_evidencia_de_un_no_compensable_tambien_falla():
    resultados = perfectos()
    del resultados["secretos"]
    fallan = g.no_compensables_que_fallan(resultados)
    assert "sin evidencia" in fallan[0][1]
    # lo que solo confirma el evaluador no lo decide ningun programa
    assert "NC-3" not in [nc["id"] for nc, _ in fallan]
    assert [i for i, _ in g.confirma_el_evaluador()] == ["NC-3", "NC-4"]


def test_bajo_el_umbral_no_aprueba_aunque_nada_no_compensable_falle():
    assert g.decidir(59.9, [], [])[0] == "NO APRUEBA"


def test_con_fuentes_omitidas_el_resultado_es_provisional():
    assert g.decidir(100.0, [], ["stack"])[0] == "PROVISIONAL"
    assert g.decidir(100.0, [], [])[0] == "APRUEBA"


def test_lo_no_compensable_se_mira_antes_que_el_umbral():
    fallan = [({"id": "NC-2"}, "falla servicio")]
    assert g.decidir(100.0, fallan, [])[0] == "NO APRUEBA"


def test_leer_cifras_toma_la_ultima_cuenta():
    salida = "PASA X\n6 de 7 comprobaciones cumplidas\n"
    assert g.leer_cifras(salida, 1) == (6, 7)


def test_si_el_codigo_de_salida_falla_aunque_la_cuenta_cumpla_resta_uno():
    salida = "8 de 8 comprobaciones cumplidas\nel respaldo esta viejo\n"
    assert g.leer_cifras(salida, 1) == (8, 9)


def test_sin_cuenta_manda_el_codigo_de_salida():
    assert g.leer_cifras("Ficha verificada", 0) == (1, 1)
    assert g.leer_cifras("algo fallo", 1) == (0, 1)


def test_leer_cifras_de_pytest_suma_pasadas_y_fallidas():
    salida = "2 failed, 450 passed, 3 warnings in 5s"
    assert g.leer_cifras(salida, 1, es_pytest=True) == (450, 452)


def test_la_primera_causa_recoge_las_lineas_con_sangria():
    salida = "PASA A\nFALLA B x\n  sigue aqui\nPASA C\n"
    assert g.primera_causa(salida, 1) == "B x sigue aqui"


def test_la_primera_causa_sin_fallo_queda_vacia():
    assert g.primera_causa("todo bien\n", 0) == ""


def test_una_fuente_que_no_ejecuto_no_cuenta_como_omitida_del_informe():
    resultados = perfectos()
    filas = g.puntuar(resultados)
    texto = g.informe("con Docker", resultados, filas, 100.0, [],
                      ("APRUEBA", "x"))
    assert "Ninguna: se ejecutaron todas." in texto


def test_el_informe_lista_lo_que_no_se_ejecuto_y_lo_que_no_demuestra():
    resultados = {f: v for f, v in perfectos().items() if f != "stack"}
    filas = g.puntuar(resultados)
    texto = g.informe("sin servicios ni Docker", resultados, filas, 98.0,
                      [], ("PROVISIONAL", "x"))
    assert "- stack" in texto
    assert "Lo que este informe no demuestra" in texto
    assert "lo confirma el evaluador" in texto
    assert "Resultado: PROVISIONAL" in texto


def test_el_informe_nombra_el_motivo_de_un_no_compensable_roto():
    resultados = perfectos()
    resultados["servicio"] = (10, 11)
    fallan = g.no_compensables_que_fallan(resultados)
    texto = g.informe("con Docker", resultados, g.puntuar(resultados),
                      90.0, fallan, ("NO APRUEBA", "x"))
    assert "falla servicio" in texto


def test_la_huella_depende_de_la_evidencia():
    a, b = perfectos(), perfectos()
    b["readme"] = (7, 8)
    assert g.huella(a) != g.huella(b)
    assert g.huella(a) == g.huella(perfectos())


def test_sin_servicios_se_omiten_stack_ejecucion_y_registro():
    omitidas = [n for n, (_, nec) in g.FUENTES.items()
                if not g._puede(nec, "sin")]
    assert omitidas == ["stack", "ejecucion", "registro"]


def test_con_servicios_solo_se_omite_stack():
    omitidas = [n for n, (_, nec) in g.FUENTES.items()
                if not g._puede(nec, "servicios")]
    assert omitidas == ["stack"]


def test_con_docker_no_se_omite_nada():
    assert all(g._puede(nec, "docker") for _, nec in g.FUENTES.values())


def test_un_no_compensable_con_fuentes_sin_correr_no_figura_como_cumplido_a_secas():
    resultados = {f: v for f, v in perfectos().items() if f != "stack"}
    texto = g.informe("sin Docker", resultados, g.puntuar(resultados),
                      98.0, [], ("PROVISIONAL", "x"))
    assert "| NC-1 |" in texto
    linea = [l for l in texto.splitlines() if l.startswith("| NC-1 |")][0]
    assert "falta comprobar stack" in linea
    linea4 = [l for l in texto.splitlines() if l.startswith("| NC-4 |")][0]
    assert linea4.endswith("| cumple |")
