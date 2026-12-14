# Bitácora de ajustes

Autor: Carlos Egaña. Cada fila se anotó al terminar su iteración, con la cifra medida en ese momento.

Condiciones de las mediciones: API e interfaz arrancadas con uvicorn en el mismo equipo (puertos 8000 y 8080), modo simulado (embeddings y modelo falsos), sin Docker y sin Gemini. "Reconstruir" significa reiniciar el proceso afectado. El modelo simulado responde siempre igual y no lee la pregunta, así que esta bitácora mide la validación, los contratos y el recorrido interfaz a API, no la calidad de las respuestas.

Punto de partida: los 17 escenarios originales (E-01 a E-17) dieron 17 de 17. Los E-18 a E-21 no se predijeron: salieron de probar a mano la interfaz (parámetro ausente, espacios de ancho cero, signos sueltos, caracteres nulos), y con ellos la línea base fue 17 de 21. Antes de tocar nada se clasificaron las fallas con `diagnostico.py` y con `--destino api`: E-21 falla solo por la interfaz (directo a la API pasa), E-18 a E-20 pasan todos los componentes porque la validación los acepta.

| Iteración | Qué falló | Palanca | Cambio | Antes | Después | Decisión |
|---|---|---|---|---|---|---|
| 1 | E-21: sin parámetro texto, la interfaz responde con el formato de error de FastAPI y no con el de la API | configuración (parámetro de la interfaz) | `texto: str = ""` en interfaz/main.py, para que la API rechace con su propio formato | 17 de 21 | 18 de 21 | conservar |
| 2 | E-18, E-19 y E-20: preguntas sin contenido (espacios de ancho cero, signos, caracteres nulos) llegan a la cadena y reciben respuesta | configuración (regla de validación) | exigir al menos una letra en Consulta (`isalpha`) | 18 de 21 | 21 de 21 | conservar |
| 3 | E-22 y E-23 (control, escritos después de la iteración 2): "429" y "3.14159" son rechazadas aunque son preguntas válidas | configuración (regla de validación) | aceptar letras o números (`isalnum` en lugar de `isalpha`) | 22 de 24 | 24 de 24 | conservar |

Lecturas:

- La iteración 2 mejoró la cifra de los 21 escenarios y a la vez dejó una regla demasiado estrecha. Lo vio el control, no los escenarios con los que se ajustó. Con `isalpha` en lugar de `isalnum` se habría dado por terminado el trabajo con 21 de 21.
- E-22, E-23 y E-24 se escribieron después de la iteración 2. Dejaron de ser controles en cuanto se usaron para la iteración 3: la próxima ronda necesita controles nuevos.
- No hay filas descartadas. Ninguna iteración empeoró la cifra. No se inventó una para llenar la tabla.
