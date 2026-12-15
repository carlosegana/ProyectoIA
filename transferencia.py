"""Registro de la prueba de transferencia con otra persona. Autor: Carlos Egaña.

Una persona que no conoce el proyecto lo pone en marcha usando solo el README y docs/api.md,
mientras quien lo hizo la observa sin ayudarla. Aqui se anota lo que paso, no lo que se quiso
decir.

ESTADO HOY: PENDIENTE. Todavia no hay un lector real, asi que PASADAS y OBSERVACIONES estan
vacias a proposito. No se rellenan con observaciones imaginadas: la prueba solo vale si la hace
una persona. Cuando exista, se agrega la pasada y cada observacion con este formato:

    PASADAS: {"numero": 1, "minutos": 0, "preguntas_al_autor": 0, "llego_a_respuesta": True}
    OBSERVACIONES: {"id": "T-01", "pasada": 1, "momento": "...", "que_paso": "...",
                    "pregunto": False, "causa": "documentacion", "arreglo": "...",
                    "verificacion": ("docs/api.md", "frase que debe aparecer"),
                    "estado": "resuelta"}
    Una observacion de causa "producto" lleva "ref": "LIM-xx" y estado "declarada" en lugar de
    "verificacion".
"""

LECTOR = None  # nombre de la persona y su sistema operativo, cuando exista
META = {"minutos": 30, "preguntas": 0}
CAUSAS = ("documentacion", "entorno", "expectativa", "producto")
ESTADOS = ("resuelta", "declarada")

TAREAS = [
    ("Poner el servicio en marcha", "`/salud` responde `\"estado\": \"ok\"`."),
    ("Consultar que hace el cliente si hay un TimeoutError", "La respuesta trae `cliente: reintentos` en las fuentes."),
    ("Consultar el estado de una orden", "Obtiene un 200 con el estado de la orden."),
    ("Provocar un error a su eleccion", "Entiende que recibio y por que."),
    ("Hacer dos preguntas propias", "Sabe si la respuesta es correcta."),
]

PASADAS = []

OBSERVACIONES = []
