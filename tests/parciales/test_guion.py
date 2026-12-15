"""Pruebas del medidor del guion. Autor: Carlos Egaña.

Cada una parte del guion real, le provoca un fallo y comprueba que el medidor lo nombra.
No ejecutan las pruebas del proyecto: sustituyen pruebas_que_pasan por un numero.
"""

import re

import medir_guion as m

TEXTO = m.GUION.read_text(encoding="utf-8")
DICE = int(re.search(r"(\d+)\s+pruebas", TEXTO).group(1))


def test_el_guion_del_proyecto_cumple_las_reglas_baratas():
    for regla in (
        m.secciones_y_tiempo, m.palabras_por_seccion,
        m.identificadores, m.riesgos_mayores, m.diapositivas,
        m.pendientes_y_secretos, m.tecnologias, m.demo_coincide,
    ):
        ok, evidencia = regla(TEXTO)
        assert ok, evidencia


def test_el_relleno_en_el_problema_se_nombra():
    largo = TEXTO.replace(
        "## 2. Arquitectura",
        "Otra frase de relleno. " * 40 + "\n\n## 2. Arquitectura",
    )
    ok, evidencia = m.palabras_por_seccion(largo)
    assert not ok
    assert "problema:" in evidencia


def test_un_tiempo_que_no_suma_ocho_falla():
    ok, evidencia = m.secciones_y_tiempo(
        TEXTO.replace("## 2. Arquitectura (2 min)",
                      "## 2. Arquitectura (3 min)")
    )
    assert not ok
    assert "9" in evidencia


def test_una_seccion_ausente_falla():
    ok, evidencia = m.secciones_y_tiempo(
        TEXTO.replace("## 5. Cierre (1 min)", "## 5. Final (1 min)")
    )
    assert not ok
    assert "cierre" in evidencia


def test_un_identificador_inexistente_falla():
    ok, evidencia = m.identificadores(TEXTO + "\nVer D-99.\n")
    assert not ok
    assert "D-99 no existe" in evidencia


def test_ot_1042_no_se_confunde_con_un_identificador():
    # Sin limites de palabra, OT-1042 se leeria como T-10.
    assert m.citados("la orden OT-1042 y la A-07") == {"A-07"}


def test_las_observaciones_de_transferencia_no_existen_mientras_este_pendiente():
    ok, evidencia = m.identificadores(TEXTO + "\nLo descubrio T-05.\n")
    assert not ok
    assert "T-05 no existe" in evidencia


def test_no_nombrar_el_riesgo_mayor_falla():
    sin = TEXTO.replace("R-06", "R-02")
    ok, evidencia = m.riesgos_mayores(sin)
    assert not ok
    assert "R-06" in evidencia and "R-01" not in evidencia


def test_decir_una_tecnologia_que_no_se_usa_falla():
    ok, evidencia = m.tecnologias(TEXTO + "\nTambien usamos Redis.\n")
    assert not ok
    assert "Redis" in evidencia


def test_una_tecnologia_que_no_esta_en_ningun_archivo_de_codigo_falla():
    ok, evidencia = m.tecnologias("Usamos Kubernetes.")
    assert not ok
    assert "Kubernetes" in evidencia


def test_una_dependencia_declarada_pero_no_usada_no_cuenta():
    # langgraph esta en requirements.txt, pero el servicio no lo usa.
    ok, evidencia = m.tecnologias("Orquestamos con LangGraph.")
    assert not ok
    assert "LangGraph" in evidencia


def test_docker_cuenta_por_sus_archivos():
    ok, _ = m.tecnologias("Corre en Docker.")
    assert ok


def test_agregar_diapositivas_de_mas_falla():
    filas = "".join(f"| {n} | Cierre | Relleno |\n" for n in range(7, 10))
    ok, evidencia = m.diapositivas(TEXTO.rstrip("\n") + "\n" + filas)
    assert not ok
    assert "9 diapositivas" in evidencia


def test_una_seccion_sin_diapositiva_falla():
    sin = "\n".join(
        l for l in TEXTO.splitlines() if not l.startswith("| 5 |")
    )
    ok, evidencia = m.diapositivas(sin)
    assert not ok
    assert "demo" in evidencia


def test_una_marca_de_pendiente_falla():
    ok, _ = m.pendientes_y_secretos(TEXTO + "\n[COMPLETAR] algo\n")
    assert not ok


def test_una_clave_en_el_guion_falla_sin_mostrar_su_valor():
    clave = "AIza" + "x" * 35
    ok, evidencia = m.pendientes_y_secretos(TEXTO + f"\nGEMINI_API_KEY={clave}\n")
    assert not ok
    assert clave not in evidencia


def test_una_cifra_vieja_falla(monkeypatch):
    monkeypatch.setattr(m, "pruebas_que_pasan", lambda: DICE + 1)
    ok, evidencia = m.cifras(TEXTO)
    assert not ok
    assert f"dice {DICE} pruebas y hay {DICE + 1}" in evidencia


def test_las_cifras_vigentes_pasan(monkeypatch):
    monkeypatch.setattr(m, "pruebas_que_pasan", lambda: DICE)
    ok, evidencia = m.cifras(TEXTO)
    assert ok, evidencia


def test_un_guion_sin_cifras_no_pasa_en_vacio():
    ok, _ = m.cifras("Un guion sin numeros.")
    assert not ok


def test_un_numero_separado_de_su_sustantivo_por_un_salto_de_linea_se_lee(monkeypatch):
    monkeypatch.setattr(m, "pruebas_que_pasan", lambda: 5)
    ok, evidencia = m.cifras("Hay 7\nriesgos en la matriz.")
    assert not ok
    assert "dice 7 riesgos" in evidencia


def test_demo_un_paso_que_no_coincide_falla():
    texto = TEXTO.replace("PASO-3 El estado de una orden", "PASO-3 Otro titulo")
    ok, evidencia = m.demo_coincide(texto)
    assert not ok
    assert "PASO-3" in evidencia


def test_demo_un_paso_de_menos_falla():
    texto = TEXTO.replace("- PASO-7 Una falla honesta sin modelo\n", "")
    ok, evidencia = m.demo_coincide(texto)
    assert not ok
    assert "6 pasos" in evidencia


def test_demo_sin_pasos_no_pasa_en_vacio():
    ok, evidencia = m.demo_coincide(
        re.sub(r"^- PASO-\d+ .*\n", "", TEXTO, flags=re.M)
    )
    assert not ok
    assert "no lista pasos" in evidencia
