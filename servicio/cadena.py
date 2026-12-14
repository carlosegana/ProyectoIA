"""Último paso de la cadena de consulta: empaquetar la respuesta. Autor: Carlos Egaña.

Es una función pura (sin índice, sin modelo, sin red) para poder probarla sola. La usa
servicio_rag.ejecutar_servicio después de generar la respuesta.
"""

from recuperacion import fuentes_citadas

SIN_CITA = "No pude respaldar la respuesta con una fuente de la documentación, así que no la entrego."
FUENTES_NO_VALIDAS = ("cita inválida", "desconocida")


def empaquetar(respuesta, citas):
    """Devuelve (texto, fuentes). Las fuentes salen de los [n] de la respuesta, sin repetir y en
    orden alfabético. Una respuesta sin ninguna cita válida se reemplaza por SIN_CITA."""
    citadas = fuentes_citadas(respuesta, citas)
    fuentes = sorted({fuente for _, fuente in citadas if fuente not in FUENTES_NO_VALIDAS})
    if not fuentes:
        return SIN_CITA, []
    return respuesta, fuentes
