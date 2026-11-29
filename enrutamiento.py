"""
Sistema de enrutamiento con LangChain para el asistente de taller mecánico.
Implementa los Bloques 18-20: chain básica, enrutamiento y manejo de errores.
"""

import os
from typing import Literal

from dotenv import load_dotenv
from langchain_core.messages import SystemMessage, HumanMessage
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.runnables import RunnableBranch, RunnableLambda
from langchain_google_genai import ChatGoogleGenerativeAI

# Cargar configuración
load_dotenv()
API_KEY = os.getenv("GEMINI_API_KEY")

# Inicializar el modelo
modelo = ChatGoogleGenerativeAI(
    model="gemini-2.5-flash",
    api_key=API_KEY,
    temperature=0.7
)


# Respuesta genérica para fallbacks
RESPUESTA_GENERICA = (
    "Lo siento, tu mensaje requiere que sea atendido por un "
    "miembro de nuestro equipo especializado. Por favor, "
    "contacta a soporte@taller.com o visita nuestro taller."
)


# Prompts para cada tipo de mensaje
PROMPT_QUEJA = ChatPromptTemplate.from_messages([
    SystemMessage(content="Eres un especialista en atención al cliente de un taller mecánico. Responde empáticamente a las quejas."),
    HumanMessage(content="{mensaje}")
])

PROMPT_PREGUNTA = ChatPromptTemplate.from_messages([
    SystemMessage(content="Eres un asesor automotriz experto. Responde preguntas técnicas de forma clara y concisa."),
    HumanMessage(content="{mensaje}")
])

PROMPT_OTRO = ChatPromptTemplate.from_messages([
    SystemMessage(content="Eres un asistente de taller mecánico. Responde de forma útil y cortés."),
    HumanMessage(content="{mensaje}")
])


# Chains para cada tipo de mensaje
cadena_queja = PROMPT_QUEJA | modelo
cadena_pregunta = PROMPT_PREGUNTA | modelo
cadena_otro = PROMPT_OTRO | modelo


# Función de clasificación
def clasificar_mensaje(mensaje: str) -> Literal["queja", "pregunta", "otro"]:
    """
    Clasifica el mensaje en una de las categorías.
    Esta es una implementación simplificada basada en palabras clave.
    """
    mensaje_lower = mensaje.lower()

    # Palabras clave de queja
    palabras_queja = ["queja", "insatisfecho", "malo", "terrible", "service", "servicio", "no funciona"]
    if any(palabra in mensaje_lower for palabra in palabras_queja):
        return "queja"

    # Palabras clave de pregunta
    palabras_pregunta = ["qué", "cómo", "cuándo", "dónde", "por qué", "cuál", "¿"]
    if any(palabra in mensaje_lower for palabra in palabras_pregunta):
        return "pregunta"

    return "otro"


# Chain con enrutamiento
def construir_cadena_con_enrutamiento(paso_clasificacion=None):
    """
    Construye una chain con enrutamiento usando RunnableBranch.
    """
    if paso_clasificacion is None:
        # Primero clasificar, luego enrutar
        chain_clasificacion = RunnableLambda(lambda x: {
            "mensaje": x["mensaje"],
            "clasificacion": clasificar_mensaje(x["mensaje"])
        })
        return chain_clasificacion | RunnableBranch(
            (lambda x: x["clasificacion"] == "queja", cadena_queja),
            (lambda x: x["clasificacion"] == "pregunta", cadena_pregunta),
            cadena_otro  # Ruta por defecto
        )
    else:
        # Para pruebas: se asume que paso_clasificacion ya devuelve input con clasificación
        return paso_clasificacion | RunnableBranch(
            (lambda x: x["clasificacion"] == "queja", cadena_queja),
            (lambda x: x["clasificacion"] == "pregunta", cadena_pregunta),
            cadena_otro  # Ruta por defecto
        )


# Función para construir cadena con fallback
def construir_cadena_queja_segura(cadena_queja):
    """
    Envuelve la cadena de quejas con un fallback a respuesta genérica.
    """
    return cadena_queja.with_fallbacks([RunnableLambda(lambda x: RESPUESTA_GENERICA)])


# Función de procesamiento seguro
def procesar_mensaje_seguro(cadena, mensaje: str) -> str:
    """
    Procesa un mensaje con manejo de errores general.
    """
    try:
        resultado = cadena.invoke({"mensaje": mensaje})
        return resultado.content if hasattr(resultado, 'content') else str(resultado)
    except Exception as error:
        print(f"Error procesando mensaje: {error}")
        return (
            "No pudimos procesar tu mensaje en este "
            "momento. Intenta de nuevo más tarde."
        )


# Función principal de orquestación
def procesar_mensaje(mensaje: str) -> str:
    """
    Función principal que combina clasificación, enrutamiento y procesamiento.
    """
    clasificacion = clasificar_mensaje(mensaje)
    print(f"Clasificación: {clasificacion}")

    # Construir cadena con enrutamiento
    cadena = construir_cadena_con_enrutamiento()

    # Aplicar fallback específico a la cadena de quejas
    if clasificacion == "queja":
        cadena_queja_segura = construir_cadena_queja_segura(cadena_queja)
        # Reemplazar la rama de queja en la cadena principal
        cadena = RunnableBranch(
            (lambda x: x["clasificacion"] == "queja", cadena_queja_segura),
            (lambda x: x["clasificacion"] == "pregunta", cadena_pregunta),
            cadena_otro
        )

    # Procesar con manejo de errores general
    return procesar_mensaje_seguro(cadena, mensaje)


if __name__ == "__main__":
    # Pruebas manuales
    mensajes_prueba = [
        "Tengo una queja sobre el servicio, es terrible",
        "¿Cómo cambio el aceite del motor?",
        "Hola, quiero agendar una cita"
    ]

    for mensaje in mensajes_prueba:
        print(f"\n{'='*60}")
        print(f"Mensaje: {mensaje}")
        print(f"{'='*60}")
        try:
            respuesta = procesar_mensaje(mensaje)
            print(f"Respuesta: {respuesta}")
        except Exception as e:
            print(f"Error: {e}")
