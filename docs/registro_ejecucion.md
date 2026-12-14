# Registro de ejecución

<!-- AUTO:INICIO -->
## Ejecución

| Campo | Valor |
|---|---|
| Fecha (UTC) | 2026-12-14 09:33:35 |
| Commit del código | 026f802 (sin cambios) |
| Python | 3.13.18 |
| Modo que informa la API | simulado |
| Imágenes | sin contenedores (ejecución local con uvicorn) |

## Componentes

| Componente | Modo | Detalle |
|---|---|---|
| Interfaz web | real | interfaz/main.py, proceso uvicorn local (no contenedor) |
| API | real | servicio/main.py, proceso uvicorn local (no contenedor) |
| Recuperación | simulado | Chroma con embeddings falsos: no es una búsqueda por significado |
| Modelo | simulado | ModeloSimulado, sin red ni clave: no lee la pregunta |
| Datos de órdenes | simulado | ORDENES en ordenes_simuladas.py |

## Resultados

- Escenarios: 24 de 24 cumplidos (por la interfaz).
- Pruebas automáticas: 402 pasan, 0 fallan.
- Ajustes: 3 iteraciones, 3 conservadas (ver docs/bitacora_ajustes.md).

| Escenario | Categoría | Resultado |
|---|---|---|
| E-01 | frecuente | pasa |
| E-02 | frecuente | pasa |
| E-03 | frecuente | pasa |
| E-04 | variante | pasa |
| E-05 | variante | pasa |
| E-06 | variante | pasa |
| E-07 | variante | pasa |
| E-08 | variante | pasa |
| E-09 | compuesta | pasa |
| E-10 | fuera de alcance | pasa |
| E-11 | fuera de alcance | pasa |
| E-12 | seguridad | pasa |
| E-13 | seguridad | pasa |
| E-14 | error esperado | pasa |
| E-15 | error esperado | pasa |
| E-16 | error esperado | pasa |
| E-17 | error esperado | pasa |
| E-18 | error esperado | pasa |
| E-19 | error esperado | pasa |
| E-20 | error esperado | pasa |
| E-21 | error esperado | pasa |
| E-22 | control | pasa |
| E-23 | control | pasa |
| E-24 | control | pasa |
<!-- AUTO:FIN -->

## Qué se observó

Los 17 escenarios escritos de antemano pasaron a la primera, pero eso decía poco: el modelo simulado ignora la pregunta y responde siempre igual. Los fallos útiles salieron de explorar a mano (E-18 a E-21): la interfaz devolvía errores en otro formato que la API y la API aceptaba preguntas sin contenido, como tres espacios de ancho cero o "???". La primera regla de validación que puse (exigir una letra) fue demasiado estrecha y la detectaron los controles E-22 y E-23, no los escenarios con que la ajusté. La primera consulta tarda más de un segundo porque construye el índice; las siguientes, unos 25 ms.

## Qué no se probó

No se probó Gemini: el modelo y los embeddings son simulados, así que ninguna de las 24 respuestas demuestra calidad, ni que las citas correspondan a la pregunta, ni cómo reacciona el modelo real ante una pregunta fuera de alcance o ante una inyección en la pregunta (E-10 a E-13 solo comprueban la forma de la respuesta). Tampoco se probaron los contenedores: la API y la interfaz corrieron como procesos uvicorn locales, sin docker compose, y no hubo carga de más de un usuario a la vez. No hubo ningún componente de respaldo: lo simulado se eligió a propósito.

## Siguiente paso

Repetir esta ejecución en un equipo con Docker y con la clave de Gemini en el archivo .env (docker compose up --build y MODO_SERVICIO real), y registrar cuántos de los 24 escenarios cumple el modelo real, empezando por E-10 a E-13.
