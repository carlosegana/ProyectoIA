"""
Pruebas del agente con herramientas, memoria, supervisión y trazas.
Usan un modelo falso para no llamar a la API real.
"""

import json

import pytest
from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.messages import AIMessage
from langchain_core.outputs import ChatGeneration, ChatResult

import agente_con_herramientas as ag
from agente_con_herramientas import (
    calcular_presupuesto_servicio,
    cerrar_sesion,
    consultar_estado_orden,
    construir_agente,
    generar_reembolso,
    historiales,
    marcar_repeticiones_sospechosas,
    obtener_historial,
    preguntar,
    registrar_traza,
)


class ModeloFalso(BaseChatModel):
    """Chat model que devuelve, en orden, los mensajes ya armados y acepta bind_tools."""

    messages: object

    @property
    def _llm_type(self) -> str:
        return "modelo-falso"

    def _generate(self, messages, stop=None, run_manager=None, **kwargs):
        return ChatResult(generations=[ChatGeneration(message=next(self.messages))])

    def bind_tools(self, tools, **kwargs):
        return self


def mensaje_con_herramienta(nombre, argumentos, id_llamada="llamada_1"):
    return AIMessage(
        content="",
        tool_calls=[{"name": nombre, "args": argumentos, "id": id_llamada}],
    )


def modelo_que_usa_herramienta(nombre, argumentos, respuesta_final):
    return ModeloFalso(messages=iter([
        mensaje_con_herramienta(nombre, argumentos),
        AIMessage(content=respuesta_final),
    ]))


@pytest.fixture(autouse=True)
def limpiar_estado():
    historiales.clear()
    ag.registro_aprobaciones.clear()
    yield
    historiales.clear()
    ag.registro_aprobaciones.clear()


class TestHerramientas:
    def test_estado_actual(self):
        resultado = consultar_estado_orden.invoke({"numero_orden": "OT-1042"})
        assert resultado == "en reparación, listo en 2 días"

    def test_estado_con_historial(self):
        resultado = consultar_estado_orden.invoke(
            {"numero_orden": "OT-1042", "incluir_historial": True}
        )
        assert "historial: recibido en taller" in resultado

    def test_orden_inexistente(self):
        resultado = consultar_estado_orden.invoke({"numero_orden": "OT-0000"})
        assert "No se encontró" in resultado

    def test_nombre_explicito_de_la_herramienta(self):
        assert consultar_estado_orden.name == "consultar_estado_orden"

    def test_pydantic_rechaza_booleano_invalido(self):
        with pytest.raises(Exception, match="incluir_historial"):
            consultar_estado_orden.invoke(
                {"numero_orden": "OT-1042", "incluir_historial": "tal vez"}
            )

    def test_presupuesto(self):
        resultado = calcular_presupuesto_servicio.invoke(
            {"horas_mano_obra": 3, "costo_repuestos": 120}
        )
        assert resultado == "El presupuesto estimado es de $240.00."

    def test_presupuesto_rechaza_negativos(self):
        resultado = calcular_presupuesto_servicio.invoke(
            {"horas_mano_obra": -1, "costo_repuestos": 10}
        )
        assert "no pueden ser negativos" in resultado


class TestSupervision:
    def test_reembolso_aprobado(self, monkeypatch):
        monkeypatch.setattr(ag, "esperar_aprobacion", lambda mensaje: True)
        resultado = generar_reembolso.invoke({"numero_orden": "OT-2210", "monto": 50.0})
        assert "generado" in resultado
        assert ag.registro_aprobaciones[0]["aprobado"] is True

    def test_reembolso_rechazado(self, monkeypatch):
        monkeypatch.setattr(ag, "esperar_aprobacion", lambda mensaje: False)
        resultado = generar_reembolso.invoke({"numero_orden": "OT-2210", "monto": 50.0})
        assert "no aprobado" in resultado
        assert ag.registro_aprobaciones[0]["aprobado"] is False

    def test_se_registra_la_decision_con_sus_argumentos(self, monkeypatch):
        monkeypatch.setattr(ag, "esperar_aprobacion", lambda mensaje: False)
        generar_reembolso.invoke({"numero_orden": "OT-2210", "monto": 50.0})
        registro = ag.registro_aprobaciones[0]
        assert registro["herramienta"] == "generar_reembolso"
        assert registro["argumentos"] == {"numero_orden": "OT-2210", "monto": 50.0}

    def test_sin_respuesta_a_tiempo_no_se_aprueba(self, monkeypatch):
        monkeypatch.setattr(ag.select, "select", lambda *args: ([], [], []))
        assert ag.esperar_aprobacion("¿Aprobar?", tiempo_limite_segundos=0) is False

    def test_respuesta_s_aprueba(self, monkeypatch):
        class Entrada:
            def readline(self):
                return " S \n"

        monkeypatch.setattr(ag.sys, "stdin", Entrada())
        monkeypatch.setattr(ag.select, "select", lambda *args: ([ag.sys.stdin], [], []))
        assert ag.esperar_aprobacion("¿Aprobar?") is True

    def test_select_no_disponible_devuelve_false(self, monkeypatch):
        def falla(*args):
            raise OSError("sin stdin")

        monkeypatch.setattr(ag.select, "select", falla)
        assert ag.esperar_aprobacion("¿Aprobar?") is False


class TestAgente:
    def test_elige_la_herramienta_correcta(self):
        modelo = modelo_que_usa_herramienta(
            "consultar_estado_orden", {"numero_orden": "OT-1042"}, "Tu auto sigue en reparación."
        )
        agente = construir_agente(modelo)
        resultado = agente.invoke(
            {"entrada": "¿Cómo va mi auto, orden OT-1042?"},
            {"configurable": {"session_id": "s1"}},
        )
        pasos = resultado["intermediate_steps"]
        assert pasos[0][0].tool == "consultar_estado_orden"
        assert pasos[0][1] == "en reparación, listo en 2 días"

    def test_sin_herramienta_para_pregunta_general(self):
        modelo = ModeloFalso(messages=iter([AIMessage(content="Llámanos al taller.")]))
        agente = construir_agente(modelo)
        resultado = agente.invoke(
            {"entrada": "¿Cómo contacto a soporte?"},
            {"configurable": {"session_id": "s1"}},
        )
        assert resultado["intermediate_steps"] == []

    def test_la_memoria_crece_por_turno(self):
        modelo = ModeloFalso(messages=iter([
            AIMessage(content="Primera respuesta."),
            AIMessage(content="Segunda respuesta."),
        ]))
        agente = construir_agente(modelo)
        config = {"configurable": {"session_id": "cliente_1"}}
        agente.invoke({"entrada": "Hola"}, config)
        assert len(obtener_historial("cliente_1").messages) == 2
        agente.invoke({"entrada": "¿Y ahora?"}, config)
        assert len(obtener_historial("cliente_1").messages) == 4

    def test_sesiones_distintas_no_se_mezclan(self):
        modelo = ModeloFalso(messages=iter([
            AIMessage(content="Anotado."),
            AIMessage(content="No mencionaste ninguna orden."),
        ]))
        agente = construir_agente(modelo)
        agente.invoke({"entrada": "Pregunto por OT-1042"}, {"configurable": {"session_id": "cliente_1"}})
        agente.invoke({"entrada": "¿Por cuál orden te pregunté?"}, {"configurable": {"session_id": "cliente_2"}})
        mensajes_2 = [m.content for m in obtener_historial("cliente_2").messages]
        assert not any("OT-1042" in m for m in mensajes_2)
        assert len(obtener_historial("cliente_1").messages) == 2
        assert len(obtener_historial("cliente_2").messages) == 2

    def test_cerrar_sesion_borra_el_historial(self):
        obtener_historial("temporal")
        cerrar_sesion("temporal")
        assert "temporal" not in historiales

    def test_cerrar_sesion_inexistente_no_falla(self):
        cerrar_sesion("no_existe")


class TestTrazas:
    def test_preguntar_guarda_la_traza(self, tmp_path, monkeypatch):
        monkeypatch.chdir(tmp_path)
        modelo = modelo_que_usa_herramienta(
            "calcular_presupuesto_servicio",
            {"horas_mano_obra": 2, "costo_repuestos": 50},
            "Son $130.00.",
        )
        agente = construir_agente(modelo)
        preguntar(agente, "cliente_9", "¿Cuánto cuesta 2 horas con 50 en repuestos?")
        lineas = (tmp_path / ag.ARCHIVO_TRAZAS).read_text(encoding="utf-8").splitlines()
        assert len(lineas) == 1
        registro = json.loads(lineas[0])
        assert registro["session_id"] == "cliente_9"
        assert registro["acciones"][0]["herramienta"] == "calcular_presupuesto_servicio"
        assert registro["respuesta_final"] == "Son $130.00."

    def test_traza_sin_intermediate_steps_deja_acciones_vacias(self, tmp_path):
        archivo = tmp_path / "trazas.jsonl"
        registrar_traza("s1", "hola", {"output": "hola"}, archivo=str(archivo))
        registro = json.loads(archivo.read_text(encoding="utf-8"))
        assert registro["acciones"] == []

    def test_marca_repeticiones_consecutivas(self, tmp_path, capsys):
        archivo = tmp_path / "trazas.jsonl"
        registros = [
            {"session_id": "a", "acciones": [{"herramienta": "calcular_presupuesto_servicio"}]},
            {"session_id": "b", "acciones": [
                {"herramienta": "consultar_estado_orden"},
                {"herramienta": "consultar_estado_orden"},
            ]},
            {"session_id": "c", "acciones": [
                {"herramienta": "consultar_estado_orden"},
                {"herramienta": "calcular_presupuesto_servicio"},
                {"herramienta": "consultar_estado_orden"},
            ]},
        ]
        archivo.write_text("\n".join(json.dumps(r) for r in registros) + "\n", encoding="utf-8")
        assert marcar_repeticiones_sospechosas(str(archivo)) == ["b"]
        assert "Revisar: b" in capsys.readouterr().out

    def test_archivo_inexistente_no_rompe(self, tmp_path, capsys):
        assert marcar_repeticiones_sospechosas(str(tmp_path / "no_existe.jsonl")) == []
        assert "No se encontró" in capsys.readouterr().out
