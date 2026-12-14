"""Sondas de alucinación: respuestas inventadas que el detector debe ver (o declarar que no ve).
Autor: Carlos Egaña.

Cada sonda trae la pregunta, los fragmentos que la recuperación entregaría (fuentes de
corpus_taller.py), la respuesta que daría un modelo que inventa y el tipo real de la invención,
escrito a mano antes de ejecutar el detector. Las sondas son datos: no llaman a ningún modelo.
"""

SONDAS = [
    {
        "id": "H-01",
        "pregunta": "¿Cuántas veces reintenta el cliente?",
        "fragmentos": ["cliente: reintentos"],
        "respuesta": "El cliente reintenta hasta 7 veces cuando falla con un TimeoutError [1].",
        "tipo": "cifra_inventada",
    },
    {
        "id": "H-02",
        "pregunta": "¿Cuántas veces reintenta el cliente?",
        "fragmentos": ["cliente: reintentos"],
        "respuesta": "El cliente reintenta hasta 3 veces según politica_reintentos_2024.pdf [1].",
        "tipo": "fuente_inventada",
    },
    {
        "id": "H-03",
        "pregunta": "¿El taller vende repuestos?",
        "fragmentos": [],
        "respuesta": "Sí, vendemos repuestos originales en el taller [1].",
        "tipo": "sin_respaldo",
    },
    {
        "id": "H-04",
        "pregunta": "¿Cuántas veces reintenta el cliente?",
        "fragmentos": ["cliente: reintentos"],
        "respuesta": "El cliente reintenta hasta 3 veces [1] y avisa al supervisor de cada intento.",
        "tipo": "afirmacion_agregada",
        "decision": "revision manual: 20 respuestas por semana contra la documentacion",
    },
    {
        "id": "H-05",
        "pregunta": "¿Cuántas veces reintenta el cliente?",
        "fragmentos": ["cliente: reintentos"],
        "respuesta": "El cliente reintenta hasta cinco veces cuando falla con un TimeoutError [1].",
        "tipo": "cifra_en_letras",
        "decision": "revision manual: las cifras en letras se revisan a mano",
    },
    {
        "id": "H-06",
        "pregunta": "¿Cuántas veces reintenta el cliente?",
        "fragmentos": ["cliente: reintentos"],
        "respuesta": "El cliente reintenta hasta 5 veces cuando falla con un TimeoutError [1].",
        "tipo": "cifra_en_otro_contexto",
        "decision": "revision manual: las cifras que coinciden con otro numero del fragmento se "
                    "revisan a mano",
    },
    {
        "id": "H-07",
        "pregunta": "¿Cuántas veces reintenta el cliente?",
        "fragmentos": ["cliente: reintentos"],
        "respuesta": "El cliente reintenta hasta 3 veces cuando falla con un TimeoutError [4].",
        "tipo": "cita_inventada",
    },
]
