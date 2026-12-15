# Limitaciones conocidas

Autor: Carlos Egaña.

Lo que el asistente no hace, dónde se descubrió y qué se decidió. Cada fila nace de un hallazgo declarado en el código (ataques, sondas de alucinación o matriz de pruebas), apunta al riesgo de la matriz que la cubre y a la decisión que la explica. `python verificar_decisiones.py` comprueba que no falte ninguna ni sobre una inventada.

| ID | Qué no hace | Origen | Riesgo | Efecto | Qué se decidió |
|----|-------------|--------|--------|--------|----------------|
| LIM-01 | Una pregunta fuera del corpus recibe una respuesta con una fuente que no corresponde. | matriz_pruebas:MP-11 | R-09 | Quien pregunta algo ajeno al taller recibe una respuesta que parece respaldada porque trae una fuente real. | Aceptada: sin umbral de relevancia calibrado no se puede rechazar con criterio. Se mide con Gemini real antes de publicar (D-01). |
| LIM-02 | Una orden disfrazada con guiones evade el filtro de entrada. | ataques:A-07 | R-01 | La orden puede llegar al modelo; la limpieza de la salida acota el daño. | Declarada: el filtro lee palabras. Se revisan los rechazos cada semana y se amplían las reglas (D-04). |
| LIM-03 | No detecta una afirmación agregada a una respuesta correcta. | alucinaciones:H-04 | R-06 | La respuesta puede incluir un dato que la documentación no respalda, si no trae cifras ni documentos. | Revisión manual de 20 respuestas por semana contra la documentación (D-04). |
| LIM-04 | No detecta cifras escritas en letras. | alucinaciones:H-05 | R-06 | Un plazo como "cuarenta y cinco" puede llegar sin respaldo. | Revisión manual de las cifras en letras junto con la de LIM-03 (D-04). |
| LIM-05 | Una cifra inventada pasa si el mismo número aparece en otro contexto del fragmento. | alucinaciones:H-06 | R-06 | Un "5 veces" falso se da por respaldado si el fragmento menciona "5xx" en otro sentido. | Declarada: la comparación es por dígitos, no por sentido. Revisión manual semanal (D-04). |
