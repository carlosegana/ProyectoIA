"""Tabla de casos del servicio del taller y la función que los ejecuta. Autor: Carlos Egaña.

Los identificadores V- son casos válidos y los I- inválidos. 'contiene' guarda un
fragmento estable de la respuesta, no el texto completo. Las descripciones nombran el
criterio de aceptación de la ficha (docs/ficha_diseno_funcional.md) cuando corresponde.
"""

LARGA = "a" * 600

CASOS = [
    {"id": "V-01", "descripcion": "CA-01: consulta con respuesta y fuentes",
     "metodo": "POST", "ruta": "/consulta",
     "json": {"pregunta": "Que hace el cliente si hay un TimeoutError?"},
     "estado": 200, "contiene": '"fuentes":["'},
    {"id": "V-02", "descripcion": "CA-04: consulta fuera del corpus mantiene la forma de la respuesta",
     "metodo": "POST", "ruta": "/consulta",
     "json": {"pregunta": "Cuanto cuesta el cambio de aceite en Marte?"},
     "estado": 200, "contiene": '"fuentes":'},
    {"id": "V-03", "descripcion": "CA-05: estado de una orden en reparacion",
     "metodo": "GET", "ruta": "/ordenes/OT-1042",
     "estado": 200, "contiene": "en reparación, listo en 2 días"},
    {"id": "V-04", "descripcion": "estado de una orden entregada",
     "metodo": "GET", "ruta": "/ordenes/OT-2210",
     "estado": 200, "contiene": "entregado al cliente"},
    {"id": "V-05", "descripcion": "comprobacion de salud",
     "metodo": "GET", "ruta": "/salud",
     "estado": 200, "contiene": '"estado":"ok"'},
    {"id": "V-06", "descripcion": "CA-10: solicitud de reembolso queda pendiente",
     "metodo": "POST", "ruta": "/reembolsos",
     "json": {"numero_orden": "OT-2210", "monto": 80.5},
     "estado": 202, "contiene": "pendiente"},
    {"id": "I-01", "descripcion": "falta el campo pregunta",
     "metodo": "POST", "ruta": "/consulta", "json": {},
     "estado": 422, "contiene": "entrada_invalida"},
    {"id": "I-02", "descripcion": "CA-02: pregunta vacia",
     "metodo": "POST", "ruta": "/consulta", "json": {"pregunta": ""},
     "estado": 422, "contiene": "at least 3 characters"},
    {"id": "I-03", "descripcion": "pregunta solo con espacios",
     "metodo": "POST", "ruta": "/consulta", "json": {"pregunta": "   "},
     "estado": 422, "contiene": "at least 3 characters"},
    {"id": "I-04", "descripcion": "pregunta de 600 caracteres",
     "metodo": "POST", "ruta": "/consulta", "json": {"pregunta": LARGA},
     "estado": 422, "contiene": "at most 500 characters"},
    {"id": "I-05", "descripcion": "pregunta con tipo incorrecto",
     "metodo": "POST", "ruta": "/consulta", "json": {"pregunta": 123},
     "estado": 422, "contiene": "valid string"},
    {"id": "I-06", "descripcion": "cuerpo que no es JSON valido",
     "metodo": "POST", "ruta": "/consulta", "contenido": '{"pregunta": ',
     "estado": 422, "contiene": "JSON decode error"},
    {"id": "I-07", "descripcion": "identificador de orden mal formado",
     "metodo": "GET", "ruta": "/ordenes/ABC",
     "estado": 422, "contiene": "numero_orden"},
    {"id": "I-08", "descripcion": "CA-06: orden que no existe",
     "metodo": "GET", "ruta": "/ordenes/OT-9999",
     "estado": 404, "contiene": "orden no encontrada"},
    {"id": "I-09", "descripcion": "metodo no permitido",
     "metodo": "GET", "ruta": "/consulta",
     "estado": 405, "contiene": "metodo_no_permitido"},
    {"id": "I-10", "descripcion": "ruta que no existe",
     "metodo": "GET", "ruta": "/ruta-inexistente",
     "estado": 404, "contiene": "no_encontrado"},
    {"id": "I-11", "descripcion": "reembolso con monto negativo",
     "metodo": "POST", "ruta": "/reembolsos",
     "json": {"numero_orden": "OT-2210", "monto": -5},
     "estado": 422, "contiene": "monto"},
    {"id": "I-12", "descripcion": "decision sobre una solicitud que no existe",
     "metodo": "POST", "ruta": "/reembolsos/RB-9999/decision",
     "json": {"aprobar": True},
     "estado": 404, "contiene": "solicitud no encontrada"},
]


def ejecutar_caso(cliente, caso):
    """Envia el caso con cualquier cliente que tenga .request()."""
    if "contenido" in caso:
        r = cliente.request(
            caso["metodo"],
            caso["ruta"],
            content=caso["contenido"],
            headers={"Content-Type": "application/json"},
        )
    else:
        r = cliente.request(caso["metodo"], caso["ruta"], json=caso.get("json"))
    ok = r.status_code == caso["estado"] and caso["contiene"] in r.text
    return ok, r.status_code, r.text
