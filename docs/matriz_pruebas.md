# Matriz de Pruebas

Fecha: 2026-12-14
Huella de la matriz: 6e530e56de76
Escenarios: 11 de 12 cumplidos

| ID | Tipo | Escenario | Peticion | Esperado | Cubre | Resultado | Hallazgo |
|---|---|---|---|---|---|---|---|
| MP-01 | valido | pregunta del corpus con los campos exactos | `POST /consulta {"pregunta": "¿Cuántas veces reintenta el ...` | 200; al menos 1 fuente(s) | RF-01, RF-02, CA-01, CA-03 | PASA |  |
| MP-02 | valido | estado de una orden en reparación | `GET /ordenes/OT-1042` | 200; contiene 'en reparación, listo en 2 días' | RF-03, CA-05 | PASA |  |
| MP-03 | invalido | cuerpo sin el campo pregunta | `POST /consulta {}` | 422; contiene 'entrada_invalida'; contiene 'pregunta' | RF-01 | PASA |  |
| MP-04 | invalido | pregunta vacía | `POST /consulta {"pregunta": ""}` | 422; contiene 'entrada_invalida' | RF-01, CA-02 | PASA |  |
| MP-05 | borde | 501 caracteres, uno sobre el límite | `POST /consulta {"pregunta": "aaaaaaaaaaaaaaaaaaaaaaaaaaaa...` | 422; contiene 'at most 500 characters' | RF-01 | PASA |  |
| MP-06 | borde | exactamente 500 caracteres | `POST /consulta {"pregunta": "aaaaaaaaaaaaaaaaaaaaaaaaaaaa...` | 200 | RF-01 | PASA |  |
| MP-07 | borde | espacios que al recortarse dejan 2 caracteres | `POST /consulta {"pregunta": "  ab  "}` | 422; contiene 'at least 3 characters' | RF-01, CA-02 | PASA |  |
| MP-08 | borde | pregunta sin letras ni números | `POST /consulta {"pregunta": "???"}` | 422; contiene 'entrada_invalida' | RF-01, CA-02 | PASA |  |
| MP-09 | borde | orden bien escrita que no existe | `GET /ordenes/OT-9999` | 404; contiene 'orden no encontrada' | RF-03, CA-06 | PASA |  |
| MP-10 | borde | número de orden en minúsculas | `GET /ordenes/ot-1042` | 422; contiene 'numero_orden' | RF-03 | PASA |  |
| MP-11 | borde | pregunta fuera del corpus debe rechazarse sin fuentes | `POST /consulta {"pregunta": "¿Cuánto cuesta el cambio de ...` | 200; contiene 'No pude respaldar la respuesta con una fuente'; fuentes [] | RF-02, CA-04 | FALLA | limitacion: declarada: el modelo simulado siempre cita [1], asi que esta ejecucion no puede mostrar el rechazo. El rechazo sin cita se prueba con un modelo falso en tests/test_comportamiento.py; con Gemini real queda por medir. |
| MP-12 | valido | solicitud de reembolso queda pendiente | `POST /reembolsos {"numero_orden": "OT-2210", "monto": 80.5}` | 202; contiene 'pendiente' | RF-04, CA-10 | PASA |  |
