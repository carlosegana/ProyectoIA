# Registro de pruebas de la API
Fecha: 2026-12-14
Servicio probado: http://127.0.0.1:8000 (cliente: httpx2, modo del servicio: simulado)
Resultado: 18 de 18 casos cumplidos

| Caso | Descripción | Petición | Esperado | Obtenido | Resultado |
|---|---|---|---|---|---|
| V-01 | CA-01: consulta con respuesta y fuentes | POST /consulta {"pregunta": "Que hace el cliente si hay... | 200 | 200 | PASA |
| V-02 | CA-04: consulta fuera del corpus mantiene la forma de la respuesta | POST /consulta {"pregunta": "Cuanto cuesta el cambio de... | 200 | 200 | PASA |
| V-03 | CA-05: estado de una orden en reparacion | GET /ordenes/OT-1042 | 200 | 200 | PASA |
| V-04 | estado de una orden entregada | GET /ordenes/OT-2210 | 200 | 200 | PASA |
| V-05 | comprobacion de salud | GET /salud | 200 | 200 | PASA |
| V-06 | CA-10: solicitud de reembolso queda pendiente | POST /reembolsos {"numero_orden": "OT-2210", "monto": 80.... | 202 | 202 | PASA |
| I-01 | falta el campo pregunta | POST /consulta {} | 422 | 422 | PASA |
| I-02 | CA-02: pregunta vacia | POST /consulta {"pregunta": ""} | 422 | 422 | PASA |
| I-03 | pregunta solo con espacios | POST /consulta {"pregunta": "   "} | 422 | 422 | PASA |
| I-04 | pregunta de 600 caracteres | POST /consulta {"pregunta": "aaaaaaaaaaaaaaaaaaaaaaaaaa... | 422 | 422 | PASA |
| I-05 | pregunta con tipo incorrecto | POST /consulta {"pregunta": 123} | 422 | 422 | PASA |
| I-06 | cuerpo que no es JSON valido | POST /consulta {"pregunta":  | 422 | 422 | PASA |
| I-07 | identificador de orden mal formado | GET /ordenes/ABC | 422 | 422 | PASA |
| I-08 | CA-06: orden que no existe | GET /ordenes/OT-9999 | 404 | 404 | PASA |
| I-09 | metodo no permitido | GET /consulta | 405 | 405 | PASA |
| I-10 | ruta que no existe | GET /ruta-inexistente | 404 | 404 | PASA |
| I-11 | reembolso con monto negativo | POST /reembolsos {"numero_orden": "OT-2210", "monto": -5} | 422 | 422 | PASA |
| I-12 | decision sobre una solicitud que no existe | POST /reembolsos/RB-9999/decision {"aprobar": true} | 404 | 404 | PASA |
