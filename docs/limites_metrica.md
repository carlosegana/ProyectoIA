# Límites de la métrica de evaluación

## Qué mide

La métrica F1 basada en palabras compara la similitud léxica entre la respuesta generada por el modelo y una referencia de respuesta esperada. Cuenta cuántas palabras de la respuesta están presentes en la referencia (precisión) y cuántas palabras de la referencia están presentes en la respuesta (cobertura), combinándolas en un puntaje F1. No evalúa corrección factual, contexto ni estructura semántica.

## Modos de falla conocidos

- **Verbosidad del modelo penaliza injustamente:** El modelo gemini-3.5-flash-lite tiende a dar respuestas muy extensas y detalladas. Esto causa que el F1 sea bajo (0.08-0.16) incluso cuando la respuesta es factualmente correcta y completa. Ejemplo: consulta "¿Por qué la dirección se siente dura?", F1=0.08, respuesta correcta pero muy extensa comparada con la referencia breve.

- **Referencias breves vs respuestas detalladas:** Cuando la referencia es una oración concisa pero el modelo da una explicación completa con contexto adicional, el F1 no refleja que la respuesta es mejor o más útil. Ejemplo: consulta "¿Qué hace el líquido de frenos?", F1=0.16, la respuesta incluye información válida sobre lubricación y protección que no está en la referencia.

- **Sinónimos y reformulaciones no cuentan:** La métrica basada en palabras exactas no captura cuando el modelo usa sinónimos o explica el mismo concepto con palabras diferentes. Ejemplo: si la referencia dice "transmite presión" y el modelo dice "envía fuerza", las palabras no coinciden aunque el significado sea equivalente.

- **Diferencias de rango numérico:** Para preguntas con rangos (como kilómetros de cambio de aceite), si el modelo da un rango diferente pero válido (5,000-15,000 vs 5,000-10,000), el F1 será bajo aunque ambas respuestas sean correctas en diferentes contextos.

## Muestra revisada

Se revisaron manualmente 10 casos: 5 con los F1 más bajos (0.08-0.10) y 5 con los F1 más altos (0.15-0.21) de un total de 20 respuestas generadas. La selección fue intencional para cubrir el espectro completo de puntajes. Todos los casos revisados mostraron corrección factual completa, sin contradicciones, y respuestas más completas que las referencias. Los puntajes bajos se debieron exclusivamente a la verbosidad del modelo, no a errores de contenido.

## Recomendación de uso

Confiar en el número F1 solo cuando necesitas una comparación rápida y automatizada entre múltiples respuestas o modelos, y cuando las referencias tienen una longitud similar a las respuestas esperadas. Siempre revisar a mano cuando: (1) el modelo es conocido por ser verboso o detallado, (2) las referencias son oraciones muy breves, (3) necesitas evaluar corrección factual más que similitud léxica, o (4) el caso de uso requiere respuestas concisas. Para este proyecto de asistente de taller mecánico, la métrica no es confiable como única indicación de calidad debido a la naturaleza educativa y detallada de las respuestas del modelo.
