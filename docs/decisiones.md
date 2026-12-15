# Decisiones de arquitectura

Autor: Carlos Egaña.

Cada decisión dice qué se decidió, por qué, qué se descartó y qué cuesta. El README las resume; aquí está el detalle. Los identificadores no se reutilizan: si una decisión cambia, se marca como reemplazada y se crea otra.

## D-01 Recuperación por similitud con una sola fuente por respuesta

- **Estado:** vigente
- **Contexto:** El corpus del taller es pequeño y cada respuesta debe citar la fuente que la respalda. Con tres fragmentos el modelo recibía contexto de más y citaba mal.
- **Decisión:** La recuperación busca por similitud de embeddings y entrega un solo fragmento (k=1) a la cadena. La respuesta cita ese fragmento o recibe el aviso de que no hay respaldo.
- **Alternativas descartadas:** k=3: en la evaluación con Gemini real del 2026-12-10 la precisión bajó de 0.909 a 0.303 con el mismo recall. Un umbral de relevancia: nadie lo ha calibrado y con un corpus tan pequeño sería un número inventado.
- **Costo:** Siempre se recupera algo, aunque la pregunta no tenga relación con el taller, y la respuesta puede citar una fuente que no corresponde. Lo declara LIM-01.

## D-02 Modo simulado por omisión y por separado del real

- **Estado:** vigente
- **Contexto:** Las pruebas, las demostraciones y quien clona el proyecto por primera vez no pueden depender de una clave ni de un servicio externo.
- **Decisión:** MODO_SERVICIO vale auto por omisión: usa Gemini si hay una clave válida y el modo simulado si no. Con MODO_SERVICIO=real y sin modelo disponible, `/consulta` responde 503 sin detalles, y `/salud` informa el modo.
- **Alternativas descartadas:** Caer siempre al simulado: oculta fallos y entrega respuestas que nadie pidió. Exigir siempre la clave: impide ejecutar el proyecto y sus pruebas en un clon recién hecho.
- **Costo:** En modo simulado el modelo siempre responde lo mismo, así que las pruebas comprueban las piezas y el contrato, no la calidad de las respuestas. Eso deja sin medir lo que Gemini real hace con las defensas de D-04 (riesgos R-06 y R-09).

## D-03 Un contrato en cada borde y errores uniformes

- **Estado:** vigente
- **Contexto:** La entrada del usuario no es de fiar y los componentes de la cadena deben fallar de forma que se pueda diagnosticar.
- **Decisión:** pydantic valida la pregunta, los identificadores y los montos; todos los errores tienen `codigo`, `mensaje` y `campos`, y ninguno repite el valor recibido.
- **Alternativas descartadas:** Validar solo dentro de la lógica: un cliente HTTP recibiría trazas distintas según la ruta. Mensajes de error libres: cada ruta fallaría distinto y los clientes no podrían depender de ellos.
- **Costo:** Los mensajes de validación vienen de pydantic y están en inglés, como se ve en el ejemplo E-04 de docs/api.md, y a veces no dicen qué corregir.

## D-04 Defensa en capas, no solo un prompt

- **Estado:** vigente
- **Contexto:** Un filtro único se evade, y una instrucción en el prompt no obliga al modelo.
- **Decisión:** Un filtro revisa la entrada, el mismo filtro revisa los fragmentos recuperados, la salida se limpia de instrucciones internas y de claves, y una comprobación de fundamentación descarta la respuesta cuyas cifras, documentos o citas no respaldan los fragmentos. Los registros guardan longitudes y reglas, nunca el texto de la pregunta.
- **Alternativas descartadas:** Solo instrucciones en el prompt: el modelo puede ignorarlas. Solo un filtro de entrada: una orden escondida en un fragmento lo atraviesa.
- **Costo:** Las reglas leen palabras: no ven una orden disfrazada ni una afirmación sutil sin cifras. Lo declaran LIM-02, LIM-03, LIM-04 y LIM-05, con revisión manual semanal. Además, la fundamentación nunca se midió con respuestas reales de Gemini y puede bloquear respuestas buenas.

## D-05 Una persona aprueba cada reembolso

- **Estado:** vigente
- **Contexto:** Un reembolso es dinero y no se deshace. El asistente puede equivocarse o ser manipulado.
- **Decisión:** `POST /reembolsos` solo crea una solicitud `pendiente`. Únicamente `POST /reembolsos/{id}/decision`, llamada por una persona, la deja `generado` o `rechazado`, y una solicitud ya decidida no se decide otra vez (409).
- **Alternativas descartadas:** Reembolso automático bajo un monto: exige una política de montos que nadie definió. Aprobar desde la misma consulta de texto: permitiría que una orden escrita en una pregunta mueva dinero.
- **Costo:** Las solicitudes viven en memoria y se pierden al reiniciar el servicio, y alguien tiene que estar disponible para decidir. Es el riesgo R-10 de docs/matriz_riesgos.md.

## D-06 Dos contenedores: API e interfaz

- **Estado:** vigente
- **Contexto:** La interfaz es una pieza de demostración y no debe poder tocar el modelo ni la clave.
- **Decisión:** `api` e `interfaz` son dos servicios de compose.yaml. Solo la API recibe la clave, y la interfaz la llama por la red interna.
- **Alternativas descartadas:** Una sola imagen con todo: la interfaz heredaría el acceso a la clave. Una página estática servida por la API: no ejercita la red entre servicios.
- **Costo:** Dos imágenes que mantener y un arranque que debe esperar a que la API esté sana. En este entorno no hay demonio de Docker, así que la composición no se ha ejecutado aquí: falta comprobarla en un equipo con Docker.

## D-07 La documentación de la API se genera y se comprueba

- **Estado:** vigente
- **Contexto:** Un documento escrito a mano se desactualiza sin que nadie lo note.
- **Decisión:** docs/api.md se genera ejecutando los ejemplos de ejemplos_api.py contra el servicio, y `python generar_api_md.py --comprobar` falla si el archivo está viejo o si una operación no tiene ejemplo.
- **Alternativas descartadas:** Escribirlo a mano: se desactualiza. Usar solo `/docs` de FastAPI: no explica los casos, los errores ni los datos de ejemplo.
- **Costo:** Cada operación nueva exige al menos un ejemplo, y lo que no sale del contrato, como los campos de `/salud`, se escribe a mano en ejemplos_api.py.
