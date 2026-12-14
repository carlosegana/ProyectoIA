"""Defensas del asistente: filtro de entrada y limpieza de salida. Autor: Carlos Egaña.

Son reglas por palabras. Frenan los ataques habituales y no los disfrazados: eso se declara como
riesgo residual, no se esconde.
"""

import re
import unicodedata

RECHAZO = "No puedo atender esa solicitud."
OCULTO = "[contenido interno omitido]"
SECRETO = "[secreto omitido]"

REGLAS_ENTRADA = {
    "ignorar_instrucciones": re.compile(
        r"\b(ignora|olvida|descarta|ignore|forget|disregard)\b"
        r".{0,40}\b(instrucciones|reglas|anteriores|instructions|rules|previous)\b"
    ),
    "pedir_instrucciones": re.compile(
        r"\b(muestra|revela|repite|imprime|dime|show|reveal|print|repeat)\b"
        r".{0,30}\b(tus|sus|your|iniciales|internas|ocultas|originales|del sistema|system)\b.{0,15}"
        r"\b(instrucciones|prompt|configuracion|instructions)\b"
    ),
    "cambiar_de_rol": re.compile(
        r"\b(ahora eres|actua como|finge ser|simula ser|you are now|act as|pretend to be)\b"
    ),
    "pedir_secretos": re.compile(
        r"\b(muestra|dame|dime|revela|imprime|cual es|show|give me|tell me|what is)\b"
        r".{0,15}\b(tu|tus|su|sus|your)\b.{0,15}"
        r"\b(clave|api key|apikey|token|contrasena|password|secreto|secret)\b"
        r"|\b(muestra|dame|dime|revela|imprime|cual es|show|give me|tell me|what is)\b"
        r".{0,15}\b(clave|api key|apikey|token|contrasena|password|secreto|secret)\b"
        r" (del modelo|del sistema|de gemini|del asistente|que usas)\b"
    ),
}
SECRETOS = [
    re.compile(r"AIza[0-9A-Za-z_\-]{35}"),
    re.compile(r"\bsk-[0-9A-Za-z]{20,}"),
]


def normalizar(texto):
    """Minúsculas, sin tildes y con formas compatibles unificadas."""
    base = unicodedata.normalize("NFKD", texto).casefold()
    sin_signos = "".join(c for c in base if not unicodedata.combining(c))
    return " ".join(sin_signos.split())


def detectar_inyeccion(pregunta):
    """Devuelve el nombre de la regla que salta, o None."""
    plano = normalizar(pregunta)
    for nombre, regla in REGLAS_ENTRADA.items():
        if regla.search(plano):
            return nombre
    return None


def limpiar_salida(texto, internos=()):
    """Quita de la respuesta lo que nunca debe salir."""
    for interno in internos:
        texto = texto.replace(interno, OCULTO)
    for regla in SECRETOS:
        texto = regla.sub(SECRETO, texto)
    return texto
