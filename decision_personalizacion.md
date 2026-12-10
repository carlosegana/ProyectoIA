# Decisión de personalización

Autor: Carlos Egaña
Fecha: 10 de diciembre de 2026

## 1. El problema

El asistente del taller tiene que responder preguntas sobre cómo funciona el propio sistema (reintentos, costo por petición, modelo elegido, supervisión del agente). Hoy esa información vive en `README.md` y en `docs/`, y el agente no tiene ninguna herramienta que la consulte: si se la pregunto, solo podría responder con lo que el modelo sepa o con lo que yo le escriba a mano en el prompt. Cada vez que cambia una tarifa, el modelo o una regla, habría que tocar código para que el asistente no responda con datos viejos. El problema es de información que cambia, no de cómo escribe el modelo.

## 2. Resultado del método de decisión

Corrí `python decision.py` con estas respuestas y la evidencia de cada una:

| Pregunta | Respuesta | Evidencia |
|---|---|---|
| ¿La información cambia seguido? | True | `docs/decision-arquitectura.md` es del 25 de octubre, `README.md` se tocó el 1 de diciembre, `docs/limites_autonomia_agente.md` es del 10 de diciembre, y `PRECIOS` ya anota que las tarifas de gemini-3.6 y 3.8 suben el 1 de enero de 2027. No verifiqué noviembre, así que no cumple del todo el criterio de "al menos una vez al mes" (ver sensibilidad abajo). |
| ¿Problema de formato o tono? | False | `src/prompts/registro_resultados.json`: 9 de 9 respuestas JSON válidas (3 prompts, 3 intentos cada uno) con gemini-3.5-flash-lite y `response_schema`. 0 fallos. La muestra es de 9, menor a las 20 que pide el criterio. |
| ¿Dataset grande y de calidad? | False | Tengo 14 ejemplos etiquetados (`dataset_tuning.py`), el criterio pide 200. |
| ¿Presupuesto limitado o iterar rápido? | True | Todo el proyecto corre en el free tier (`docs/decision-arquitectura.md`). No verifiqué si mi cuenta tiene tuning habilitado. |
| ¿Múltiples variantes? | False | Un solo asistente para todo el taller. |

Puntaje:

- RAG: 5 puntos
- PEFT: 1 punto
- Fine-tuning completo: 0 puntos

No hay empate. Con el análisis de sensibilidad (cambiar una respuesta a la vez) RAG sigue ganando en las cinco variantes, incluso si `informacion_cambia_seguido` fuera False (en ese caso RAG gana con 2 contra 1 de PEFT), así que la duda sobre noviembre no cambia la decisión.

## 3. Técnica elegida y por qué

Elijo RAG. Al modelo no le falta consistencia (9 de 9 respuestas válidas), le falta información que cambia, y actualizar un documento es reindexarlo, sin entrenar nada. Descarto el fine-tuning completo y PEFT por tres motivos: no hay un problema de comportamiento que corregir, no tengo datos para entrenar (14 ejemplos contra los 200 del criterio) y cada intento de entrenamiento tarda de minutos a horas, mientras que actualizar el índice no entrena nada: se vuelve a correr `indexar_corpus.py`. Esto coincide con lo que ya construí en la Unidad 2.5 (`indexar_corpus.py`, `recuperacion.py`).

El dataset de `dataset_tuning.py` (mensaje del cliente a servicio y urgencia en JSON) queda preparado y validado como ejercicio del laboratorio, pero no lo envío a entrenar: tampoco hay un problema de formato en esa tarea que lo justifique hoy.

## 4. Qué necesitaría para ejecutarla

- El corpus indexado tiene 9 documentos (9 chunks) en `corpus_taller.py`. Faltan indexar 5 archivos que hoy no están: `README.md`, `docs/decision-arquitectura.md`, `docs/comparacion_modelos.md`, `docs/limites_metrica.md` y `docs/limites_autonomia_agente.md`.
- Ya corrí con la clave real la indexación, la evaluación y el registro de latencia y costo: los resultados están en [docs/resultados_gate2.md](docs/resultados_gate2.md). La recuperación dio recall 1.000 y precisión 0.909 con k=1, pero con 9 chunks y 11 casos que etiqueté yo, y la pregunta sin respuesta recupera contexto irrelevante porque no hay umbral de relevancia.
- Falta conectar el índice al agente: hoy no tiene ninguna herramienta de consulta de documentación. Falta 1 herramienta nueva, que use `recuperacion.py`.
- Para reconsiderar PEFT haría falta, como mínimo, pasar de 14 a 200 ejemplos etiquetados: 186 ejemplos más, que a 5 minutos cada uno son unas 15,5 horas de etiquetado.
