# Prueba de transferencia

Autor: Carlos Egaña.

**Estado: PENDIENTE.** Todavia no la hizo ninguna persona distinta del autor, y por eso no hay pasadas ni observaciones. Este registro no se rellena con observaciones imaginadas: cuando exista un lector real se completa `transferencia.py` y se regenera este archivo con `python registrar_transferencia.py --escribir`.

Lo que si se hizo antes de buscar a esa persona es el recorrido en frio del propio autor, en `docs/diario_de_friccion.md`. Es una fuente mas pobre: quien escribio el proyecto conoce atajos.

Lector: sin asignar
Huella del registro: 32a418f710c6

## Como se hace

Una persona que no conoce el proyecto lo pone en marcha con solo el README y `docs/api.md`.
Antes de sentarla: `git status --short` sin cambios, `python generar_api_md.py --comprobar` y `python probar_en_frio.py` en verde.

Reglas de la sesion:

- La persona usa solo el README y `docs/api.md`, sin buscar en el codigo ni preguntar al autor.
- El autor no habla, no senala la pantalla ni adelanta lo que sigue.
- Si pasan dos minutos sin avance, el autor anota el momento y le dice que puede preguntar: esa pregunta se cuenta.
- Meta: llegar a la primera respuesta en 30 minutos o menos y con 0 preguntas al autor.
- Se anota lo que ocurre, no lo que quiso decir el documento.

Tareas, en este orden, cronometradas desde que clona el repositorio:

| # | Tarea | Como sabe que termino |
|---|-------|-----------------------|
| 1 | Poner el servicio en marcha | `/salud` responde `"estado": "ok"`. |
| 2 | Consultar que hace el cliente si hay un TimeoutError | La respuesta trae `cliente: reintentos` en las fuentes. |
| 3 | Consultar el estado de una orden | Obtiene un 200 con el estado de la orden. |
| 4 | Provocar un error a su eleccion | Entiende que recibio y por que. |
| 5 | Hacer dos preguntas propias | Sabe si la respuesta es correcta. |

Cada observacion se clasifica por su causa: `documentacion` (falta algo o esta mal: se corrige el documento), `entorno` (depende del equipo y era previsible: se agrega la alternativa), `expectativa` (esperaba algo que el proyecto nunca prometio: se aclara) y `producto` (no hace lo que una persona razonable esperaria: se declara en `docs/limitaciones.md`).

## Pasadas

Sin pasadas.

## Observaciones

Sin observaciones.
