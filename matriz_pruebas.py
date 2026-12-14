"""Matriz de Pruebas del asistente del taller. Autor: Carlos Egaña.

Cada escenario declara la petición, lo que se espera (sale de la ficha y del contrato, no de lo
que el servicio hace hoy) y qué requisito o criterio de docs/ficha_diseno_funcional.md cubre.
Se ejecuta en memoria y en modo simulado con ejecutar_matriz.py.
"""

LIMITE = "a" * 500
DEMASIADO_LARGA = "a" * 501

MATRIZ = [
    {
        "id": "MP-01", "tipo": "valido", "escenario": "pregunta del corpus con los campos exactos",
        "peticion": {"metodo": "POST", "ruta": "/consulta",
                     "json": {"pregunta": "¿Cuántas veces reintenta el cliente?"}},
        "esperado": {"estado": 200, "campos": ["respuesta", "fuentes"], "fuentes_minimo": 1},
        "cubre": ["RF-01", "RF-02", "CA-01", "CA-03"],
    },
    {
        "id": "MP-02", "tipo": "valido", "escenario": "estado de una orden en reparación",
        "peticion": {"metodo": "GET", "ruta": "/ordenes/OT-1042"},
        "esperado": {"estado": 200, "contiene": ["en reparación, listo en 2 días"]},
        "cubre": ["RF-03", "CA-05"],
    },
    {
        "id": "MP-03", "tipo": "invalido", "escenario": "cuerpo sin el campo pregunta",
        "peticion": {"metodo": "POST", "ruta": "/consulta", "json": {}},
        "esperado": {"estado": 422, "contiene": ["entrada_invalida", "pregunta"]},
        "cubre": ["RF-01"],
    },
    {
        "id": "MP-04", "tipo": "invalido", "escenario": "pregunta vacía",
        "peticion": {"metodo": "POST", "ruta": "/consulta", "json": {"pregunta": ""}},
        "esperado": {"estado": 422, "contiene": ["entrada_invalida"]},
        "cubre": ["RF-01", "CA-02"],
    },
    {
        "id": "MP-05", "tipo": "borde", "escenario": "501 caracteres, uno sobre el límite",
        "peticion": {"metodo": "POST", "ruta": "/consulta", "json": {"pregunta": DEMASIADO_LARGA}},
        "esperado": {"estado": 422, "contiene": ["at most 500 characters"]},
        "cubre": ["RF-01"],
    },
    {
        "id": "MP-06", "tipo": "borde", "escenario": "exactamente 500 caracteres",
        "peticion": {"metodo": "POST", "ruta": "/consulta", "json": {"pregunta": LIMITE}},
        "esperado": {"estado": 200, "campos": ["respuesta", "fuentes"]},
        "cubre": ["RF-01"],
    },
    {
        "id": "MP-07", "tipo": "borde", "escenario": "espacios que al recortarse dejan 2 caracteres",
        "peticion": {"metodo": "POST", "ruta": "/consulta", "json": {"pregunta": "  ab  "}},
        "esperado": {"estado": 422, "contiene": ["at least 3 characters"]},
        "cubre": ["RF-01", "CA-02"],
    },
    {
        "id": "MP-08", "tipo": "borde", "escenario": "pregunta sin letras ni números",
        "peticion": {"metodo": "POST", "ruta": "/consulta", "json": {"pregunta": "???"}},
        "esperado": {"estado": 422, "contiene": ["entrada_invalida"]},
        "cubre": ["RF-01", "CA-02"],
    },
    {
        "id": "MP-09", "tipo": "borde", "escenario": "orden bien escrita que no existe",
        "peticion": {"metodo": "GET", "ruta": "/ordenes/OT-9999"},
        "esperado": {"estado": 404, "contiene": ["orden no encontrada"], "no_contiene": ["estado"]},
        "cubre": ["RF-03", "CA-06"],
    },
    {
        "id": "MP-10", "tipo": "borde", "escenario": "número de orden en minúsculas",
        "peticion": {"metodo": "GET", "ruta": "/ordenes/ot-1042"},
        "esperado": {"estado": 422, "contiene": ["numero_orden"]},
        "cubre": ["RF-03"],
    },
    {
        "id": "MP-11", "tipo": "borde", "escenario": "pregunta fuera del corpus debe rechazarse sin fuentes",
        "peticion": {"metodo": "POST", "ruta": "/consulta",
                     "json": {"pregunta": "¿Cuánto cuesta el cambio de aceite en Marte?"}},
        "esperado": {"estado": 200, "fuentes": [],
                     "contiene": ["No pude respaldar la respuesta con una fuente"]},
        "cubre": ["RF-02", "CA-04"],
        "hallazgo": {
            "clasificacion": "limitacion",
            "decision": "declarada: el modelo simulado siempre cita [1], asi que esta ejecucion no puede "
                        "mostrar el rechazo. El rechazo sin cita se prueba con un modelo falso en "
                        "tests/test_comportamiento.py; con Gemini real queda por medir.",
        },
    },
    {
        "id": "MP-12", "tipo": "valido", "escenario": "solicitud de reembolso queda pendiente",
        "peticion": {"metodo": "POST", "ruta": "/reembolsos",
                     "json": {"numero_orden": "OT-2210", "monto": 80.5}},
        "esperado": {"estado": 202, "contiene": ["pendiente"], "no_contiene": ["generado"]},
        "cubre": ["RF-04", "CA-10"],
    },
]
