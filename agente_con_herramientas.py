"""
Agente del taller mecánico con herramientas, memoria y supervisión humana.
Implementa los Bloques 21-23: agente con herramientas, herramienta con
argumentos estructurados, memoria entre interacciones y límites de autonomía.

Autor: Carlos Egaña
"""

import json
import os
import select
import sys
from datetime import datetime, timezone

from dotenv import load_dotenv
from langchain_core.chat_history import InMemoryChatMessageHistory
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain_core.runnables.history import RunnableWithMessageHistory
from langchain_core.tools import tool
from langchain_google_genai import ChatGoogleGenerativeAI
from pydantic import BaseModel, Field

#con langchain 0.3 esto vive en langchain.agents; en 1.x se movió a langchain-classic
try:
    from langchain.agents import AgentExecutor, create_tool_calling_agent
except ImportError:
    from langchain_classic.agents import AgentExecutor, create_tool_calling_agent

load_dotenv()

MODELO_AGENTE = "gemini-3.5-flash-lite"
ARCHIVO_TRAZAS = "trazas_agente.jsonl"
TARIFA_HORA_USD = 40.0  #valor de ejemplo para el presupuesto


# ---------------------------------------------------------------
# Herramientas
# ---------------------------------------------------------------

ORDENES = {
    "OT-1042": {
        "actual": "en reparación, listo en 2 días",
        "historial": [
            "recibido en taller",
            "diagnóstico completado",
            "en reparación",
        ],
    },
    "OT-2210": {
        "actual": "entregado al cliente",
        "historial": [
            "recibido en taller",
            "reparación terminada",
            "entregado al cliente",
        ],
    },
}


class ArgumentosConsultaOrden(BaseModel):
    numero_orden: str = Field(
        description="Número de la orden de trabajo, por ejemplo 'OT-1042'."
    )
    incluir_historial: bool = Field(
        default=False,
        description="Si es True, incluye el historial completo de estados, no solo el actual.",
    )


@tool("consultar_estado_orden", args_schema=ArgumentosConsultaOrden)
def consultar_estado_orden(numero_orden: str, incluir_historial: bool = False) -> str:
    """Consulta el estado de una orden de trabajo del taller, con la opción
    de incluir su historial. Usar cuando el cliente pregunta cómo va su auto
    o si ya está listo."""
    orden = ORDENES.get(numero_orden)
    if orden is None:
        return f"No se encontró una orden con el número {numero_orden}."
    if not incluir_historial:
        return orden["actual"]
    historial = ", ".join(orden["historial"])
    return f"{orden['actual']} (historial: {historial})"


@tool
def calcular_presupuesto_servicio(horas_mano_obra: float, costo_repuestos: float) -> str:
    """Calcula el presupuesto estimado de un servicio a partir de las horas de
    mano de obra y el costo de los repuestos en USD. Usar cuando el cliente
    pregunta cuánto va a costar una reparación."""
    if horas_mano_obra < 0 or costo_repuestos < 0:
        return "Las horas y el costo de repuestos no pueden ser negativos."
    total = horas_mano_obra * TARIFA_HORA_USD + costo_repuestos
    return f"El presupuesto estimado es de ${total:.2f}."


# ---------------------------------------------------------------
# Supervisión humana (herramientas de riesgo alto)
# ---------------------------------------------------------------

registro_aprobaciones = []


def esperar_aprobacion(mensaje: str, tiempo_limite_segundos: int = 300) -> bool:
    """Pide confirmación por consola y espera hasta tiempo_limite_segundos.
    Sin respuesta a tiempo devuelve False: ante la duda, no se ejecuta."""
    print(mensaje)
    try:
        listo, _, _ = select.select([sys.stdin], [], [], tiempo_limite_segundos)
    except (ValueError, OSError):
        #select sobre stdin no funciona en Windows ni sin entrada estándar
        return False
    if not listo:
        return False
    respuesta = sys.stdin.readline()
    return respuesta.strip().lower() == "s"


def registrar_aprobacion(herramienta: str, argumentos: dict, aprobado: bool) -> None:
    registro_aprobaciones.append({
        "herramienta": herramienta,
        "argumentos": argumentos,
        "aprobado": aprobado,
        "momento": datetime.now().isoformat(),
    })


@tool
def generar_reembolso(numero_orden: str, monto: float) -> str:
    """Genera un reembolso para una orden de trabajo. Acción irreversible:
    requiere aprobación humana antes de ejecutarse."""
    mensaje = (
        f"El agente quiere reembolsar ${monto} para la orden {numero_orden}. "
        f"¿Aprobar? (s/n): "
    )
    aprobado = esperar_aprobacion(mensaje)
    registrar_aprobacion(
        herramienta="generar_reembolso",
        argumentos={"numero_orden": numero_orden, "monto": monto},
        aprobado=aprobado,
    )
    if not aprobado:
        return "Reembolso no aprobado por el supervisor humano."
    return f"Reembolso de ${monto} generado para la orden {numero_orden}."


HERRAMIENTAS = [consultar_estado_orden, calcular_presupuesto_servicio, generar_reembolso]


# ---------------------------------------------------------------
# Agente con memoria
# ---------------------------------------------------------------

PROMPT_AGENTE = ChatPromptTemplate.from_messages([
    (
        "system",
        "Eres el asistente de un taller mecánico. Responde con las herramientas "
        "disponibles cuando las necesites y no inventes datos de órdenes.",
    ),
    MessagesPlaceholder("chat_history"),
    ("human", "{entrada}"),
    MessagesPlaceholder("agent_scratchpad"),
])

historiales = {}


def obtener_historial(session_id: str) -> InMemoryChatMessageHistory:
    if session_id not in historiales:
        historiales[session_id] = InMemoryChatMessageHistory()
    return historiales[session_id]


def cerrar_sesion(session_id: str) -> None:
    historiales.pop(session_id, None)


def construir_agente(modelo=None, herramientas=None):
    """Arma el agente completo. El modelo se puede inyectar para las pruebas;
    si no se pasa, se crea el de Gemini con la clave del .env."""
    if modelo is None:
        modelo = ChatGoogleGenerativeAI(
            model=MODELO_AGENTE,
            api_key=os.getenv("GEMINI_API_KEY"),
            temperature=0,
        )
    herramientas = herramientas if herramientas is not None else HERRAMIENTAS

    agente = create_tool_calling_agent(modelo, herramientas, PROMPT_AGENTE)
    ejecutor = AgentExecutor(
        agent=agente,
        tools=herramientas,
        return_intermediate_steps=True,
        max_iterations=6,
    )
    return RunnableWithMessageHistory(
        ejecutor,
        obtener_historial,
        input_messages_key="entrada",
        history_messages_key="chat_history",
    )


# ---------------------------------------------------------------
# Trazas de decisión
# ---------------------------------------------------------------

def registrar_traza(session_id: str, entrada: str, resultado: dict, archivo: str = ARCHIVO_TRAZAS) -> None:
    """Guarda una interacción como una línea JSON: qué se preguntó, qué
    herramientas se usaron y con qué argumentos, y la respuesta final."""
    registro = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "session_id": session_id,
        "entrada": entrada,
        "acciones": [
            {
                "herramienta": accion.tool,
                "argumentos": accion.tool_input,
                "observacion": observacion,
            }
            for accion, observacion in resultado.get("intermediate_steps", [])
        ],
        "respuesta_final": resultado["output"],
    }
    with open(archivo, "a", encoding="utf-8") as f:
        f.write(json.dumps(registro, ensure_ascii=False) + "\n")


def marcar_repeticiones_sospechosas(archivo: str = ARCHIVO_TRAZAS) -> list:
    """Marca las sesiones donde una misma herramienta se invocó dos veces
    seguidas. Devuelve los session_id marcados para revisarlos a mano."""
    try:
        with open(archivo, encoding="utf-8") as f:
            registros = [json.loads(linea) for linea in f]
    except FileNotFoundError:
        print(f"No se encontró '{archivo}'. Corre el agente al menos una vez antes de revisar.")
        return []

    marcadas = []
    for registro in registros:
        herramientas = [a["herramienta"] for a in registro.get("acciones", [])]
        for i in range(1, len(herramientas)):
            if herramientas[i] == herramientas[i - 1]:
                print(f"Revisar: {registro['session_id']} usó '{herramientas[i]}' dos veces seguidas")
                marcadas.append(registro["session_id"])
                break
    return marcadas


# ---------------------------------------------------------------
# Punto de entrada
# ---------------------------------------------------------------

def preguntar(agente, session_id: str, entrada: str) -> dict:
    """Una interacción completa: invoca al agente con su sesión y guarda la traza."""
    config = {"configurable": {"session_id": session_id}}
    resultado = agente.invoke({"entrada": entrada}, config)
    registrar_traza(session_id, entrada, resultado)
    return resultado


if __name__ == "__main__":
    agente = construir_agente()
    preguntas = [
        "¿Cuál es el estado de la orden OT-1042, con su historial?",
        "¿Y esa orden ya fue entregada?",
        "¿Cuánto costaría una reparación de 3 horas con 120 dólares en repuestos?",
        "Reembolsa 50 dólares de la orden OT-2210",
    ]
    for pregunta in preguntas:
        print(f"\nPregunta: {pregunta}")
        try:
            resultado = preguntar(agente, "cliente_1", pregunta)
            print(f"Respuesta: {resultado['output']}")
        except Exception as error:
            print(f"No se pudo completar la consulta: {error}")
    print("\nRegistro de aprobaciones:", registro_aprobaciones)
