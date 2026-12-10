"""
Pruebas del versionado de prompts, el punto de supervisión humana y la matriz de riesgos.
Sin API.
"""

import pytest

import grafo_supervision as gs
import logging_rag
import matriz_riesgos as mr
import registro_prompts as rp


class TestRegistroDePrompts:
    def test_dos_versiones_con_huellas_distintas(self):
        v1, v2 = rp.registro.versiones
        assert v1["huella"] != v2["huella"]
        assert len(v1["huella"]) == 12

    def test_ultima_devuelve_la_mas_reciente(self):
        assert rp.registro.ultima(rp.NOMBRE_PROMPT) is rp.registro.versiones[-1]

    def test_ultima_de_un_nombre_inexistente_es_none(self):
        assert rp.registro.ultima("no_existe") is None

    def test_la_huella_coincide_con_la_que_loguea_el_flujo(self):
        assert rp.registro.ultima(rp.NOMBRE_PROMPT)["huella"] == logging_rag.VERSION_PROMPT

    def test_buscar_por_huella(self):
        v2 = rp.registro.versiones[1]
        assert rp.registro.buscar(v2["huella"]) is v2
        assert rp.registro.buscar("000000000000") is None

    def test_cambiar_una_letra_cambia_la_huella(self):
        assert rp.huella_prompt("hola") != rp.huella_prompt("hola.")

    def test_guarda_autor_nota_y_modelo(self):
        for v in rp.registro.versiones:
            assert v["autor"] == "Carlos Egaña"
            assert v["nota"] and v["modelo"] and v["fecha"]

    def test_diff_muestra_lo_agregado(self):
        lineas = rp.diff_prompts("a b c", "a b c d e")
        assert "+d" in lineas and "+e" in lineas
        assert not any(l.startswith("-") and not l.startswith("---") for l in lineas)


class TestSupervision:
    @pytest.fixture
    def app(self):
        return gs.construir_app()

    def test_queda_interrumpido_y_no_activa_nada(self, app):
        config = gs.solicitar(app, "nueva", "vieja")
        assert gs.pendiente(app, config) == {
            "motivo": "aprobar nueva version de prompt en produccion",
            "huella_propuesta": "nueva",
            "huella_activa": "vieja",
        }
        assert app.get_state(config).values["huella_activa"] == "vieja"

    def test_aprobar_activa_la_version_nueva(self, app):
        config = gs.solicitar(app, "nueva", "vieja")
        resultado = gs.resolver(app, config, True)
        assert resultado["huella_activa"] == "nueva"
        assert resultado["aprobado"] is True

    def test_rechazar_mantiene_la_anterior(self, app):
        config = gs.solicitar(app, "nueva", "vieja")
        resultado = gs.resolver(app, config, False)
        assert resultado["huella_activa"] == "vieja"
        assert resultado["aprobado"] is False

    def test_no_se_puede_resolver_dos_veces(self, app):
        config = gs.solicitar(app, "nueva", "vieja")
        gs.resolver(app, config, True)
        with pytest.raises(ValueError):
            gs.resolver(app, config, True)

    def test_sin_solicitud_no_hay_nada_pendiente(self, app):
        assert gs.pendiente(app, {"configurable": {"thread_id": "no-existe"}}) is None

    def test_un_texto_no_cuenta_como_aprobacion(self, app):
        config = gs.solicitar(app, "nueva", "vieja")
        with pytest.raises(TypeError):
            gs.resolver(app, config, "no")
        #el hilo sigue pendiente
        assert gs.pendiente(app, config) is not None

    def test_dos_solicitudes_no_se_pisan(self, app):
        c1 = gs.solicitar(app, "v2", "v1")
        c2 = gs.solicitar(app, "v3", "v1")
        assert c1["configurable"]["thread_id"] != c2["configurable"]["thread_id"]
        assert gs.pendiente(app, c1)["huella_propuesta"] == "v2"
        assert gs.pendiente(app, c2)["huella_propuesta"] == "v3"
        assert gs.resolver(app, c1, True)["huella_activa"] == "v2"
        assert gs.pendiente(app, c2)["huella_propuesta"] == "v3"

    def test_el_nodo_supervisar_solo_acepta_true_real(self):
        #si se reanudara con un valor que no es True, no debe aprobar
        from langgraph.types import Command

        app = gs.construir_app()
        config = gs.solicitar(app, "nueva", "vieja")
        resultado = app.invoke(Command(resume="no"), config=config)
        assert resultado["aprobado"] is False
        assert resultado["huella_activa"] == "vieja"


class TestMatriz:
    def test_cortes_de_categoria(self):
        assert [mr.categoria_riesgo(p) for p in (1, 3, 4, 8, 9, 14, 15, 25)] == [
            "BAJO", "BAJO", "MEDIO", "MEDIO", "ALTO", "ALTO", "CRITICO", "CRITICO",
        ]

    def test_ejemplos_de_la_leccion(self):
        assert mr.puntaje_riesgo(4, 4) == 16
        assert mr.categoria_riesgo(16) == "CRITICO"
        assert mr.esta_en_el_limite(4, 4) is True
        assert mr.esta_en_el_limite(1, 1) is False

    def test_hay_al_menos_cinco_riesgos_con_los_campos_completos(self):
        assert len(mr.MIS_RIESGOS) >= 5
        for r in mr.MIS_RIESGOS:
            assert {"riesgo", "probabilidad", "impacto", "mitigacion", "supervision"} <= set(r)
            assert 1 <= r["probabilidad"] <= 5 and 1 <= r["impacto"] <= 5
            assert isinstance(r["probabilidad"], int) and isinstance(r["impacto"], int)

    def test_no_todos_los_riesgos_caen_en_la_misma_categoria(self):
        assert len({f["categoria"] for f in mr.evaluar()}) > 1

    def test_hay_al_menos_un_alto_o_critico(self):
        assert any(f["categoria"] in ("ALTO", "CRITICO") for f in mr.evaluar())

    def test_todo_alto_o_critico_tiene_supervision(self):
        assert mr.riesgos_sin_supervision(mr.evaluar()) == []

    def test_detecta_un_alto_sin_supervision(self):
        filas = mr.evaluar([{"riesgo": "x", "probabilidad": 5, "impacto": 5, "mitigacion": "m", "supervision": None}])
        assert mr.riesgos_sin_supervision(filas) == ["x"]

    def test_al_menos_dos_mitigaciones_apuntan_a_un_bloque(self):
        con_bloque = [r for r in mr.MIS_RIESGOS if "Bloque" in r["mitigacion"]]
        assert len(con_bloque) >= 2

    def test_evaluar_no_modifica_la_lista_original(self):
        mr.evaluar()
        assert all("puntaje" not in r for r in mr.MIS_RIESGOS)

    def test_ordenado_de_mayor_a_menor(self):
        puntajes = [f["puntaje"] for f in mr.evaluar()]
        assert puntajes == sorted(puntajes, reverse=True)
