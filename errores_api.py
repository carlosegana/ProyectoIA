"""
Lectura de la clave y mensajes claros para los errores de la API de Gemini.

Autor: Carlos Egaña

Los scripts que llaman a la API usan esto para no mostrar un traceback de 60
líneas cuando la clave es inválida o se alcanzó el límite de peticiones.
"""

import os

VALOR_DE_EJEMPLO = "tu_api_key_aqui"


def leer_clave() -> str:
    """Devuelve GEMINI_API_KEY o lanza ValueError si falta o sigue el valor de .env.example."""
    clave = os.getenv("GEMINI_API_KEY")
    if not clave:
        raise ValueError('Falta GEMINI_API_KEY. Defínela en tu archivo ".env".')
    if clave == VALOR_DE_EJEMPLO:
        raise ValueError('Falta GEMINI_API_KEY. Tu ".env" todavía tiene el valor de ejemplo: reemplázalo por tu clave real.')
    return clave


def mensaje_error_api(error: Exception) -> str:
    """Traduce un error de la API a una instrucción para el usuario."""
    texto = str(error)
    if "429" in texto or "RESOURCE_EXHAUSTED" in texto:
        return "Límite de peticiones alcanzado. Espera un minuto y vuelve a ejecutar."
    if "API key" in texto or "API_KEY_INVALID" in texto or "401" in texto or "403" in texto:
        return 'La API rechazó la clave. Revisa GEMINI_API_KEY en tu ".env".'
    return f"No se pudo completar la operación: {type(error).__name__}. Detalle técnico: {texto}"
