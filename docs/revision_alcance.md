# Revisión del alcance

Revisor: Carlos Egaña (autorrevisión)
Fecha: pendiente, se completa el día de la revisión real (debe pasar al menos 1 día desde que se terminó la ficha, el 2026-12-14)

- Hallazgo 1 (criterio 2): RNF-01 habla de "10 preguntas de prueba" pero la ficha no dice cuáles son, así que el número no se puede repetir ni comparar.
  Decisión: aceptado. CA-07 ahora apunta a un archivo fijo, pruebas/preguntas_prueba.json, que se crea en el hito H6.
- Hallazgo 2 (criterio 1): Las cifras del problema (15 consultas por día, 4 minutos cada una) son una estimación mía sin medición del taller.
  Decisión: aceptado. Se dejan marcadas como estimación y se sustituyen por datos del taller si llegan; no se usan como argumento de ahorro en la defensa.
- Hallazgo 3 (criterio 4): CA-10 comprueba dos cosas a la vez (queda pendiente sin aprobación y se genera 1 sola vez con aprobación), y si falla no se sabe cuál.
  Decisión: aplazado. RF-04 es deseable; si H5 entra en el plan, CA-10 se divide en dos criterios antes de empezar ese hito.
