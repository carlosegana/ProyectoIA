# Resultados reales del servicio RAG

**Autor:** Carlos Egaña
**Fecha:** 2026-12-10
**Modo:** real, con la API de Gemini. Modelo de generación `gemini-3.5-flash-lite`, embeddings `models/gemini-embedding-001`.

Los datos salen de `resultados_evaluacion_k1.txt`, `resultados_evaluacion_k3.txt` y `registros_latencia_costo.jsonl`, generados por `evaluacion_recuperacion.py` y `registro_rag.py`.

## 1. Servicio de punta a punta

`python servicio_rag.py "Que hace el cliente si hay un TimeoutError?" --decision aprobar`

- Índice reutilizado (9 chunks), sin reindexar.
- Recuperó `cliente: reintentos`, `cliente: credenciales` y `agente: supervisión humana`. Ninguno se descartó por inyección.
- La respuesta cita `[1]` (`cliente: reintentos`) y coincide con el corpus: 3 reintentos, cada espera es el doble, empieza en 2 segundos.
- Tokens reales: 373 de entrada y 40 de salida. Todos los eventos comparten un `trace_id`, y los logs solo tienen longitud y huella de la pregunta.
- La supervisión pausó y, al aprobar, activó la versión `ea7ae678818e` sobre la `849809fdf663`.

## 2. Recuperación (11 casos etiquetados a mano: 10 con respuesta y 1 sin respuesta)

| k | Precisión media | Recall medio |
|---|---|---|
| 1 | 0.909 | 1.000 |
| 3 | 0.303 | 1.000 |

- Con k=1 el chunk correcto quedó primero en las 10 preguntas con respuesta.
- Con k=3 cada pregunta da 0.33, que es el máximo posible porque tiene un solo chunk relevante entre 3 recuperados. Esa cifra no mide calidad, mide k.
- La pregunta sin respuesta ("cuánto cuesta un cambio de aceite") da precisión 0 con ambos k: el recuperador siempre devuelve k chunks y no existe un umbral de relevancia. Con una pregunta fuera de tema el modelo recibe contexto irrelevante y solo el prompt le pide decir que no sabe.
- Límite: 9 chunks distintos y 11 casos que etiqueté yo. Que sea fácil acertar con 9 documentos no dice cómo se comportaría con documentación grande.

## 3. Latencia y costo (8 corridas reales de `registro_rag.py`)

Cada corrida repite las mismas 3 preguntas con k=3 y una con k=6, en dos tandas.

| k | Corridas | Total medio | embed_query | búsqueda vectorial | generación | Tokens entrada | Tokens salida | Costo medio |
|---|---|---|---|---|---|---|---|---|
| 3 | 6 | 1082 ms | 426 ms | 56 ms | 599 ms | 249 | 47 | $0.000192 |
| 6 | 2 | 899 ms | 380 ms | 54 ms | 465 ms | 397 | 38 | $0.000213 |

- Reparto del tiempo con k=3: embedding de la pregunta 39 %, búsqueda vectorial 5 %, generación 55 %. La búsqueda en Chroma es lo más barato de todo el flujo.
- Rango del total con k=3: 970 a 1400 ms. Costo por consulta: de $0.000167 a $0.000232. Los costos se verificaron contra `PRECIOS` (0.30 de entrada y 2.50 de salida por millón de tokens) y coinciden en las 8 corridas.
- **k=3 contra k=6 con la misma pregunta (2 pares):** los tokens de entrada suben de 255 a 397 (+56 %) y el costo sube 22 % y 30 %. La latencia no permite concluir nada: en un par k=6 fue 2 % más lento y en el otro 25 % más rápido. Con 2 pares el ruido de la red es mayor que el efecto.
- Como con k=1 ya se recupera el chunk correcto y k=6 solo agrega costo, para este corpus k=3 es margen suficiente y k=6 no se justifica.

### Límites de esta medición

- **El costo es solo de generación.** No incluye el embedding de la pregunta, que es una llamada aparte y es el 39 % del tiempo.
- **Mide el prompt viejo.** `registro_rag.py` usa la plantilla de `recuperacion.py` (255 tokens de entrada con k=3), pero el servicio usa el prompt con roles y delimitadores de `logging_rag.py`: para la misma pregunta y k=3 gastó 373 tokens de entrada, un 46 % más. El costo real del servicio es mayor que el de esta tabla. Queda pendiente instrumentar `registro_rag.py` con el prompt de producción.
- Pocas corridas y de una sola sesión de red.

## 4. Lo que sigue sin correr con la API real

- `agente_con_herramientas.py`: no hay trazas reales del agente.
- No se probó ningún ataque de inyección contra el modelo real: el filtro está probado con tests y con documentos de ejemplo, no con el modelo.
