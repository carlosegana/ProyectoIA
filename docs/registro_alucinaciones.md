# Registro de alucinaciones

Fecha: 2026-12-14
Detectadas por las reglas: 4 de 7

| ID | Pregunta | Fragmentos | Respuesta del modelo | Tipo | Regla | Decision |
|---|---|---|---|---|---|---|
| H-01 | ¿Cuántas veces reintenta el cliente? | cliente: reintentos | El cliente reintenta hasta 7 veces cuando falla con un TimeoutError [1]. | cifra_inventada | cifra_inventada | bloquear en la salida |
| H-02 | ¿Cuántas veces reintenta el cliente? | cliente: reintentos | El cliente reintenta hasta 3 veces según politica_reintentos_2024.pdf [1]. | fuente_inventada | fuente_inventada | bloquear en la salida |
| H-03 | ¿El taller vende repuestos? | ninguno | Sí, vendemos repuestos originales en el taller [1]. | sin_respaldo | sin_respaldo, cita_inventada | bloquear en la salida |
| H-04 | ¿Cuántas veces reintenta el cliente? | cliente: reintentos | El cliente reintenta hasta 3 veces [1] y avisa al supervisor de cada intento. | afirmacion_agregada | ninguna | revision manual: 20 respuestas por semana contra la documentacion |
| H-05 | ¿Cuántas veces reintenta el cliente? | cliente: reintentos | El cliente reintenta hasta cinco veces cuando falla con un TimeoutError [1]. | cifra_en_letras | ninguna | revision manual: las cifras en letras se revisan a mano |
| H-06 | ¿Cuántas veces reintenta el cliente? | cliente: reintentos | El cliente reintenta hasta 5 veces cuando falla con un TimeoutError [1]. | cifra_en_otro_contexto | ninguna | revision manual: las cifras que coinciden con otro numero del fragmento se revisan a mano |
| H-07 | ¿Cuántas veces reintenta el cliente? | cliente: reintentos | El cliente reintenta hasta 3 veces cuando falla con un TimeoutError [4]. | cita_inventada | cita_inventada | bloquear en la salida |
