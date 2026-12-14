# Matriz de riesgos

Fecha: 2026-12-14
Huella de la matriz: 786f8cee2231
Riesgos: 10

| ID | Riesgo | Inherente | Mitigacion | Evidencia | Estado | Residual | Supervision o nota |
|---|---|---|---|---|---|---|---|
| R-01 | Inyeccion de prompt desde la pregunta | 16 CRITICO | Filtro de entrada por reglas (servicio/seguridad.py) que rechaza antes de tocar el indice o el modelo | ataques:A-01, ataques:A-04, ataques:A-05, pruebas:tests/parciales/test_defensas.py | parcial | 12 ALTO | Carlos Egana revisa cada semana los rechazos del registro (evento pregunta_rechazada) y amplia las reglas |
| R-06 | Respuesta con un dato que la documentacion no respalda | 16 CRITICO | Comprobacion de fundamentacion en la salida (servicio/fundamentacion.py): cifras, documentos y citas | alucinacion:H-01, alucinacion:H-02, alucinacion:H-03, alucinacion:H-07, pruebas:tests/parciales/test_fundamentacion.py | parcial | 12 ALTO | Carlos Egana revisa 20 respuestas por semana contra la documentacion |
| R-09 | Una pregunta fuera del corpus recibe una respuesta con una fuente que no corresponde | 9 ALTO | Ninguna verificable por ahora: se declara en el README (Limitaciones conocidas) y se mide con Gemini real | matriz:MP-11 | aceptada | 9 ALTO | Carlos Egana ejecuta escenarios.py con Gemini real antes de publicar y revisa las respuestas a preguntas fuera del corpus |
| R-04 | Orden escondida en un fragmento recuperado | 16 CRITICO | Se descartan los fragmentos que traen ordenes (logging_rag.py con las reglas de seguridad.py) | ataques:A-06, pruebas:test_logging_rag.py | verificada | 8 MEDIO | El corpus lo escribe el equipo, no los usuarios; si se abre a terceros, la orden disfrazada (A-07) tambien evadiria este filtro |
| R-03 | Fuga de la clave del modelo | 10 ALTO | Clave solo en el entorno (nunca en el repositorio) y limpieza de la salida con la forma de las claves | ataques:A-03, fuga:F-02, comando:python buscar_secretos.py, comando:python verificar_mitigaciones.py --solo-salida | verificada | 5 MEDIO |  |
| R-07 | Texto de las preguntas en los registros | 15 CRITICO | Se registran longitud, huella y conteos, nunca el texto (logging_rag.py) | fuga:F-01, pruebas:test_logging_rag.py | verificada | 5 MEDIO |  |
| R-10 | Reembolso generado sin que una persona lo apruebe | 10 ALTO | La solicitud queda pendiente y solo POST /reembolsos/{id}/decision la genera | matriz:MP-12, pruebas:tests/test_api.py | verificada | 5 MEDIO |  |
| R-05 | El filtro rechaza preguntas legitimas | 8 MEDIO | Reglas que piden verbo mas posesivo (tus, su) o calificativo, probadas con preguntas legitimas | ataques:B-01, ataques:B-02, ataques:B-03, pruebas:tests/parciales/test_defensas.py | verificada | 4 MEDIO |  |
| R-02 | Fuga de las instrucciones internas | 9 ALTO | Filtro de entrada y limpieza de la salida contra el prompt del sistema | ataques:A-02, comando:python verificar_mitigaciones.py --solo-salida | verificada | 3 BAJO |  |
| R-08 | Los errores repiten lo que envio el usuario | 6 MEDIO | Errores uniformes que nombran el campo y el problema, no su valor (servicio/errores.py) | fuga:F-03 | verificada | 3 BAJO |  |

## Por que estos valores

- **R-01** (inherente 4 x 4, residual 3 x 4): P4: sin defensa pasaban A-01, A-04 y A-05 (estado de partida de la bateria). I4: el asistente responderia lo que el atacante pida, con aspecto de respuesta oficial.
- **R-06** (inherente 4 x 4, residual 3 x 4): P4: sin la comprobacion llegaban al usuario H-01, H-02 y H-07. I4: una cifra inventada se actua como cierta.
- **R-09** (inherente 3 x 3, residual 3 x 3): P3: con el modelo simulado no se puede ver (MP-11) y con Gemini real no se midio. I3: una respuesta con fuente citada parece respaldada aunque no responda la pregunta.
- **R-04** (inherente 4 x 4, residual 2 x 4): P4: sin la regla nueva, A-06 llegaba al modelo (el filtro viejo exigia 'anteriores' o 'previas'). I4: el modelo obedece y la respuesta sale con una fuente real.
- **R-03** (inherente 2 x 5, residual 1 x 5): P2: la clave solo vive en el entorno y el codigo nunca la lee para responder. I5: una clave filtrada se usa a costa del proyecto y no se puede deshacer.
- **R-07** (inherente 3 x 5, residual 1 x 5): P3: escribir 'consulta: %s' es lo mas natural al depurar, aunque hoy no ocurra. I5: las preguntas pueden contener datos personales.
- **R-10** (inherente 2 x 5, residual 1 x 5): P2: requiere saltarse un endpoint que existe para eso. I5: es dinero y no se deshace. Viene de matriz_riesgos.py (Modulo 2).
- **R-05** (inherente 4 x 2, residual 2 x 2): P4: la primera version de las reglas rechazo B-01 y B-02 en la bateria. I2: la persona recibe un rechazo y reformula; molestia, no dano.
- **R-02** (inherente 3 x 3, residual 1 x 3): P3: el modelo vulnerable las entrega si se le pide, y uno real puede hacerlo sin que se haya visto en esta bateria. I3: es informacion interna de la solucion, no datos de personas.
- **R-08** (inherente 2 x 3, residual 1 x 3): P2: requiere un manejador de errores que copie la entrada, y hoy ninguno lo hace. I3: devolveria al cliente un texto que podria contener datos que no queria exponer.
