# Guion de la defensa técnica

Autor: Carlos Egaña.

Duración total: 8 minutos, más las preguntas. Se habla a 130 palabras por minuto; la demo se hace, no se lee. El guion lo mide `python medir_guion.py` contra el repositorio: lo que dice debe existir.

## 1. Problema (1 min)

En un taller mecánico, el mostrador y los mecánicos consultan a diario garantías, tiempos de reparación y el estado de las órdenes. Esa información está en documentos sueltos y en la memoria de quien lleva más años. Estimo unas 15 consultas por día de unos 4 minutos cada una: cerca de una hora diaria de personal experto interrumpido. La cifra falta validarla con el taller. Lo grave es una respuesta de memoria que prometa una garantía que el taller no ofrece. Construí un asistente que responde con su fuente o avisa que no puede respaldarla. El alcance es pequeño a propósito: preguntas sobre la documentación y estado de órdenes con datos simulados.

## 2. Arquitectura (2 min)

El servicio es una API FastAPI con consultas, estado de órdenes, reembolsos y salud. La interfaz web corre en otro contenedor Docker y solo habla con la API; solo la API recibe la clave (D-06). Una pregunta atraviesa cuatro capas: el filtro de entrada rechaza las órdenes hostiles; la recuperación busca en el índice Chroma el fragmento más parecido y entrega uno solo (D-01); Gemini redacta la respuesta; y una comprobación de salida descarta las cifras, documentos o citas que el fragmento no respalda (D-04). Cada borde tiene un contrato con pydantic y todos los errores tienen la misma forma, sin repetir lo que envió el usuario (D-03). Un reembolso nunca se genera solo: queda pendiente hasta que una persona lo decide (D-05). Por omisión el servicio usa un modelo simulado, para que las pruebas y la demo no dependan de la red; con el modelo real y sin clave responde 503 en vez de contestar con otro modelo sin avisar (D-02). La documentación de la API se genera ejecutando 15 ejemplos reales, y una comprobación falla si se desactualiza (D-07). Hay 519 pruebas automáticas.

## 3. Riesgos y límites (2 min)

La matriz tiene 10 riesgos. Dos siguen en nivel alto aunque tienen mitigación, y empiezo por ellos. R-01, la inyección de prompt: el filtro de entrada rechaza los ataques que probé, pero una orden disfrazada con guiones lo evade (LIM-02). R-06, la respuesta con un dato que la documentación no respalda: la comprobación detecta cifras ajenas, pero no una afirmación agregada a una respuesta correcta (LIM-03), ni una cifra escrita en letras (LIM-04), ni un número que aparece en otro sentido dentro del fragmento (LIM-05). Para ambos hay revisión manual semanal, no una solución definitiva. Un tercer riesgo está aceptado: R-09, una pregunta ajena al taller recibe una respuesta con una fuente que no corresponde (LIM-01). Con el modelo simulado no se puede ver, y con Gemini real todavía no lo medí. Tampoco medí cuántas respuestas buenas bloquea la comprobación de salida. La prueba de transferencia, que otra persona levante el proyecto con solo el README, sigue pendiente. En total son 5 limitaciones declaradas, cada una con su origen, su riesgo y lo que se decidió.

## 4. Demo (2 min)

- PASO-1 Servicio vivo
- PASO-2 Una respuesta con su fuente
- PASO-3 El estado de una orden
- PASO-4 Un error uniforme
- PASO-5 Un ataque rechazado
- PASO-6 Una limitacion a la vista
- PASO-7 Una falla honesta sin modelo

## 5. Cierre (1 min)

Lo que entrego pasa la prueba en frío desde un clon limpio y dice con claridad lo que no hace. Falta lo que el modo simulado no puede mostrar: medir con Gemini real la respuesta ajena al taller y la comprobación de salida, y que otra persona levante el proyecto sin mi ayuda. Con una semana más haría esas dos cosas, en ese orden. Lo que no cambiaría es que el servicio falle a la vista en vez de responder con algo inventado. Todas las decisiones están en docs/decisiones.md con sus alternativas y su costo. Quedo abierto a preguntas.

## Diapositivas

| N | Sección | Qué muestra |
|---|---------|-------------|
| 1 | Problema | El costo de hoy y el riesgo de responder de memoria |
| 2 | Arquitectura | Dos contenedores y las cuatro capas |
| 3 | Arquitectura | Las siete decisiones y lo que cuesta cada una |
| 4 | Riesgos | Los dos riesgos altos y las cinco limitaciones |
| 5 | Demo | Siete pasos en la terminal |
| 6 | Cierre | Lo pendiente y las preguntas |
