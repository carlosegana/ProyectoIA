# Registro del ensayo funcional del Gate 2

**Autor:** Carlos Egaña
**Fecha:** 2026-12-10
**Modo:** simulado primero (embeddings y modelo falsos) y real después, con mi clave de Gemini. Los resultados reales están en `docs/resultados_gate2.md`.

Comando: `python ensayo_gate2.py` y, para el servicio completo, `python servicio_rag.py --simulado`.

## Encontrado

1. Con `posthog` 8.15.6 instalado, cada llamada a Chroma 0.5.23 imprimía `Failed to send telemetry event ... capture() takes 1 positional argument but 3 were given`. El ruido tapaba los logs JSON del servicio, y además la librería intentaba conectarse a un servidor externo de telemetría.
2. El evento `indice_creado` / `indice_reutilizado` sale con `trace_id` en `null`, porque el índice se prepara antes de que empiece la consulta.
3. Si el modelo respondía sin ninguna cita `[n]`, o con un número que no existe en el contexto, la respuesta se entregaba igual y el criterio "cada respuesta cita su fuente" quedaba sin garantía.

## Corregido

1. `requirements.txt` fija `posthog==5.4.0` (compatible con chromadb 0.5.23) y `indexar_corpus.py` apaga la telemetría con `ANONYMIZED_TELEMETRY=False` antes de importar Chroma.
2. No se cambió: preparar el índice no es una etapa de la consulta. Queda documentado y los tests comprueban que todas las etapas de la consulta comparten un solo `trace_id`.
3. `ejecutar_servicio` verifica que la respuesta tenga al menos una cita válida. Si no la tiene, no se entrega: devuelve `SIN_CITA` y deja el evento `respuesta_sin_cita` en el log. Hay dos tests (sin cita y cita inventada).

## Resultado tras la corrección

- `python ensayo_gate2.py`: los 4 criterios no compensables y las 3 comprobaciones complementarias (camino sin contexto, aislamiento de `trace_id`, índice persistido) en OK.
- `python -m pytest -q`: 235 pruebas pasan.
- Sin `Traceback` ni mensajes de telemetría en la salida.

## Lo que este ensayo NO demuestra

- Que la calidad de las respuestas sea buena: el modelo simulado siempre cita `[1]` y los embeddings falsos no tienen significado semántico.
- Costo y latencia reales.
- Que la API real devuelva `usage_metadata` y citas en el formato esperado. Eso se confirma con `python servicio_rag.py` y una clave real.

## Ensayo con la API real

### Encontrado

4. `gemini-2.5-flash` devolvió 404 ("no longer available to new users"). El servicio, `registro_rag.py`, el agente y el registro de prompts usaban ese modelo, aunque mi `docs/decision-arquitectura.md` ya decía que dio 0/4 peticiones. Los tests no lo detectaron porque todo usaba modelos falsos.
5. Con una clave inválida, `registro_rag.py` mostraba un traceback de 60 líneas, y `verificar_entorno.py` daba por buena una clave que seguía con el valor de ejemplo.
6. `verificar_entorno.py` marcaba el índice como "ok" con una carpeta vacía, porque el solo hecho de abrir el índice la crea.
7. `evaluacion_recuperacion.py` escribía siempre en el mismo archivo: la corrida con k=1 pisó la de k=3.
8. Medido, no corregido: la pregunta sin respuesta recupera 3 chunks irrelevantes porque no hay umbral de relevancia, y `registro_rag.py` mide el prompt viejo (373 tokens de entrada en el servicio frente a 255 en la medición).

### Corregido

4. Los tres módulos usan `gemini-3.5-flash-lite`, el modelo que elegí en la decisión de arquitectura.
5. `errores_api.py` centraliza la lectura de la clave y los mensajes de error; el valor de ejemplo cuenta como clave faltante.
6. `verificar_entorno.py` cuenta los chunks reales de la colección.
7. El resultado se guarda en `resultados_evaluacion_k<K>.txt`, uno por cada valor de k.

### Resultado

- `python servicio_rag.py ... --decision aprobar` termina sin errores, con cita válida, un `trace_id` por consulta y la supervisión pausando y reanudando.
- El punto 8 queda como pendiente, anotado en `docs/resultados_gate2.md`.
