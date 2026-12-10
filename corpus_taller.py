"""
Corpus de documentación del proyecto, para indexar en el vector store.
Cada entrada es un extracto corto de cómo funciona alguna parte del asistente.
"""

CORPUS = [
    {
        "fuente": "cliente: reintentos",
        "texto": (
            "El cliente reintenta hasta 3 veces cuando la petición falla con un TimeoutError, "
            "que cubre el límite de uso (429), los errores del servidor (5xx) y los fallos de "
            "conexión. Cada intento espera el doble que el anterior, empezando en 2 segundos."
        ),
    },
    {
        "fuente": "cliente: credenciales",
        "texto": (
            "Los errores de credencial (401, 403 o un 400 que menciona la API key) lanzan "
            "ErrorCredencial, que es un ValueError y nunca se reintenta: la ejecución se corta "
            "de inmediato porque esperar no arregla una clave inválida."
        ),
    },
    {
        "fuente": "cliente: costo",
        "texto": (
            "El costo de cada petición se calcula con los tokens de entrada (promptTokenCount) "
            "y los de salida, que incluyen los tokens de razonamiento (thoughtsTokenCount). "
            "Cada total se multiplica por el precio por token del modelo, guardado en el "
            "diccionario PRECIOS."
        ),
    },
    {
        "fuente": "decisión de arquitectura: modelo",
        "texto": (
            "El modelo elegido es gemini-3.5-flash-lite. En la comparación tuvo 1.36 segundos "
            "de latencia promedio frente a 12.83 de gemini-3.6-flash, y un costo de $0.000182 "
            "por petición contra $0.002478."
        ),
    },
    {
        "fuente": "agente: herramientas",
        "texto": (
            "El agente del taller decide por sí mismo qué herramienta usar según el docstring "
            "de cada una: consultar_estado_orden, calcular_presupuesto_servicio y "
            "generar_reembolso. Recuerda la conversación usando un session_id por cliente."
        ),
    },
    {
        "fuente": "agente: supervisión humana",
        "texto": (
            "generar_reembolso es la única herramienta de riesgo alto del agente. Pide "
            "aprobación humana con un límite de 300 segundos y, si nadie responde a tiempo, "
            "no se ejecuta. Cada decisión queda guardada en registro_aprobaciones."
        ),
    },
    {
        "fuente": "enrutamiento: mensajes",
        "texto": (
            "Los mensajes de los clientes se clasifican como queja, pregunta u otro por "
            "palabras clave, y cada tipo va a una cadena distinta. La cadena de quejas tiene "
            "un fallback que devuelve una respuesta genérica si el modelo falla."
        ),
    },
    {
        "fuente": "pruebas: mocks",
        "texto": (
            "Las pruebas unitarias usan mocks y un modelo falso, así que la suite completa "
            "corre en pocos segundos y sin llamar a la API real ni gastar tokens."
        ),
    },
    {
        "fuente": "evaluación: métrica F1",
        "texto": (
            "La métrica F1 basada en palabras penaliza las respuestas largas aunque sean "
            "correctas. En la revisión manual de 10 casos todos eran factualmente correctos, "
            "por eso el F1 no se usa como única medida de calidad."
        ),
    },
]
