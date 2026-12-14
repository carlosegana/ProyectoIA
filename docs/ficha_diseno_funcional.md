# Ficha de Diseño Funcional

Autor: Carlos Egaña

## 1. Problema de negocio
En un taller mecánico, el personal de mostrador y los mecánicos consultan a diario políticas de garantía, tiempos de reparación y estado de las órdenes de trabajo. Hoy esa información está repartida en documentos sueltos y en la memoria de quienes llevan más años, y cada consulta interrumpe a una persona con experiencia.

Costo actual (estimación, a validar con el taller): unas 15 consultas por día, de unos 4 minutos cada una, son cerca de 1 hora diaria de personal experto interrumpido. Además, una respuesta dada de memoria y sin respaldo documental puede prometer una garantía que el taller no ofrece.

Resultado esperado: que cualquier persona del taller obtenga en segundos una respuesta que indique de qué documento sale, o que reciba un aviso claro de que no hay respaldo, sin depender de quien esté disponible.

## 2. Requerimientos y alcance (MVP)
### Requerimientos funcionales
- RF-01: El usuario envía una pregunta por HTTP y recibe una respuesta en formato JSON con los campos respuesta y fuentes.
- RF-02: Cada respuesta entrega al menos una fuente de la documentación; si no hay respaldo, la lista de fuentes va vacía y el texto indica que no se pudo respaldar la respuesta.
- RF-03: El usuario consulta el estado de una orden de trabajo por su número (OT-1042, OT-2210) y obtiene el estado registrado en los datos simulados.
- RF-04: Antes de generar un reembolso, una persona aprueba o rechaza la operación; sin aprobación no se genera.
- RF-05: Una interfaz web con historial de conversaciones para el personal del taller.
- RF-06: Conexión al sistema real de órdenes del taller.
### Requerimientos no funcionales
- RNF-01: El servicio responde en menos de 5 segundos en al menos 9 de 10 consultas de un conjunto de prueba de 10 preguntas.
- RNF-02: Los registros de eventos no contienen el texto completo de ninguna de las 10 preguntas del conjunto de prueba.
- RNF-03: Una persona que parte del repositorio limpio levanta el servicio en un contenedor siguiendo el README en menos de 10 minutos.
### Alcance
Imprescindible: RF-01, RF-02, RF-03
Deseable: RF-04
Fuera de alcance: RF-05 (no cabe en el presupuesto de horas y no es una de las tres capas obligatorias), RF-06 (requiere datos y un sistema real que no están disponibles para el curso)

## 3. Arquitectura de la solución
Diagrama: docs/diagrama_arquitectura.png

- Modelo: Gemini (API), con generación en gemini-3.5-flash-lite y embeddings en gemini-embedding-001. Se eligió por costo bajo por consulta (del orden de 0,0002 USD en las pruebas reales del módulo 2) y porque ya está integrado y probado.
- Vector store: Chroma, con el índice persistido en disco dentro del contenedor. Se eligió porque ya contiene los 9 fragmentos del corpus y no exige un servicio aparte.
- Orquestación: Orquestación con LangChain y LangGraph, reutilizando el flujo de recuperar, generar y citar del módulo 2, con una pausa de aprobación humana para los reembolsos.
- Exposición: Servicio FastAPI con los endpoints POST /consulta y GET /ordenes/{id}, validación de entrada y errores con código HTTP explícito.
- Empaquetado: Contenedor Docker (frontera) con la imagen del servicio; la clave se inyecta por variable de entorno desde .env (clave) y nunca se copia a la imagen ni a Git.

## 4. Criterios de aceptación
- CA-01 (RF-01): Al enviar POST /consulta con la pregunta "¿Cuántas veces reintenta el cliente?", el servicio responde 200 con un JSON que tiene exactamente los campos respuesta y fuentes.
- CA-02 (RF-01): Al enviar POST /consulta con la pregunta vacía, el servicio responde 422 y no hace ninguna llamada al modelo.
- CA-03 (RF-02): Para una pregunta que el corpus cubre, la lista fuentes tiene al menos 1 elemento, por ejemplo "cliente: reintentos".
- CA-04 (RF-02): Para la pregunta "¿Cuánto cuesta el cambio de aceite en Marte?", fuentes viene vacía y la respuesta contiene "No pude respaldar la respuesta con una fuente".
- CA-05 (RF-03): GET /ordenes/OT-1042 responde 200 con el estado "en reparación, listo en 2 días".
- CA-06 (RF-03): GET /ordenes/OT-9999 responde 404 con el detalle "orden no encontrada" y no inventa ningún estado.
- CA-07 (RNF-01): Con las 10 preguntas fijas del archivo pruebas/preguntas_prueba.json, al menos 9 respuestas tardan menos de 5 segundos medidos en el cliente.
- CA-08 (RNF-02): Tras ejecutar las 10 preguntas, ninguna línea del registro de eventos contiene el texto completo de una pregunta.
- CA-09 (RNF-03): Desde un repositorio recién clonado, siguiendo el README, el comando docker compose up deja GET /salud respondiendo 200 en menos de 10 minutos.
- CA-10 (RF-04): Una solicitud de reembolso sin aprobación queda en estado "pendiente" y no se genera el reembolso; con la aprobación 1 vez se genera 1 sola vez.

## 5. Plan de construcción por hitos
Horas disponibles: 30 h
Margen de imprevistos: 6 h

- H1 (3 h): Servicio FastAPI con POST /consulta, validación de entrada y respuesta JSON. Cubre: RF-01. Se comprueba con: CA-01, CA-02.
- H2 (2 h): Fuentes en cada respuesta y respuesta de rechazo cuando no hay respaldo. Cubre: RF-02. Se comprueba con: CA-03, CA-04.
- H3 (4.5 h): Imagen Docker y docker compose con la clave inyectada por variable de entorno. Cubre: RNF-03. Se comprueba con: CA-09.
- H4 (2 h): Endpoint de estado de orden con datos simulados y error 404. Cubre: RF-03. Se comprueba con: CA-05, CA-06.
- H5 (3 h): Aprobación humana antes de generar un reembolso (solo si los hitos anteriores van en hora). Cubre: RF-04. Se comprueba con: CA-10.
- H6 (9 h): Reserva para pruebas, documentación y defensa; mide latencia y registros. Cubre: RNF-01, RNF-02. Se comprueba con: CA-07, CA-08.
