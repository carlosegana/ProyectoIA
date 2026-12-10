# Límites de autonomía: agente del taller mecánico

**Autor:** Carlos Egaña
**Código:** `agente_con_herramientas.py`

Este documento describe lo que el agente hace hoy, no lo que se quiere que haga más adelante. Donde algo todavía no está resuelto, queda dicho.

## Herramientas y nivel de riesgo

- `consultar_estado_orden`: bajo. Solo lee el estado y el historial de una orden de trabajo, no modifica nada. Si el agente la usa de más o con un número equivocado, el peor caso es una respuesta inútil.
- `calcular_presupuesto_servicio`: bajo. Solo hace una cuenta con horas y repuestos, no ejecuta ninguna acción externa. Rechaza valores negativos.
- `generar_reembolso`: alto. Mueve dinero y no se puede deshacer. Es la única herramienta con aprobación humana.

No hay ninguna herramienta de riesgo medio (escritura reversible) en este momento.

## Herramientas que requieren aprobación humana

- `generar_reembolso`: cada llamada pasa por `esperar_aprobacion()` antes de ejecutarse. El supervisor responde `s` o `n` por consola, con un límite de 300 segundos. Si no hay respuesta a tiempo, o si la lectura de la entrada estándar falla, el resultado es "no aprobado". La decisión, aprobada o no, se guarda en `registro_aprobaciones` con la herramienta, los argumentos y la hora.

Las otras dos herramientas no piden aprobación a propósito: son de solo lectura, y pedir confirmación en cada consulta haría que quien aprueba termine diciendo que sí a todo sin leer.

Limitaciones de la aprobación actual:

- Usa `select.select()` sobre `stdin`, que funciona en Linux y macOS. En Windows no sirve, y ahí el código devuelve "no aprobado" en vez de ejecutar el reembolso.
- `generar_reembolso` es una simulación: devuelve un texto, no mueve dinero real. Antes de conectarlo a un sistema de pagos, la confirmación debería venir de un panel de aprobaciones y no de la consola.
- `registro_aprobaciones` vive en memoria y se pierde al reiniciar el proceso.

## Revisión de trazas

Cada interacción hecha con `preguntar()` queda como una línea en `trazas_agente.jsonl`: sesión, entrada, herramientas usadas con sus argumentos y observaciones, y respuesta final.

- Frecuencia: una muestra pequeña cada semana, y todas las trazas donde aparezca `generar_reembolso`, sin muestrear.
- Qué se busca:
  - La misma herramienta invocada dos veces seguidas. `marcar_repeticiones_sospechosas()` lista las sesiones candidatas y la decisión final es de quien revisa.
  - `generar_reembolso` en una traza sin su registro de aprobación correspondiente. Si aparece, el flujo de supervisión no está funcionando.
  - Una respuesta final con datos de una orden que ninguna observación devolvió, señal de que el agente lo inventó.

`trazas_agente.jsonl` está en `.gitignore` porque puede contener datos de clientes.

## Qué hacer ante un comportamiento inesperado

1. Si el problema involucra `generar_reembolso`, sacar la herramienta de la lista `HERRAMIENTAS` en `agente_con_herramientas.py` y reiniciar el proceso. Con eso el agente deja de poder generar reembolsos de inmediato.
2. Buscar en `trazas_agente.jsonl` las sesiones afectadas por `session_id` y revisar qué herramienta eligió el agente y con qué argumentos.
3. Cruzar con `registro_aprobaciones` para confirmar si hubo aprobación humana en cada reembolso.
4. Si el agente eligió la herramienta equivocada, reescribir el docstring de esa herramienta para que diga cuándo usarla, y agregar un caso a `test_agente.py` que lo cubra.
5. Si el agente entra en un bucle, revisar si una observación es ambigua. El ejecutor corta a las 6 iteraciones (`max_iterations=6`), así que el bucle no es infinito.
6. Si una sesión pudo recibir datos de otra, cerrar las sesiones con `cerrar_sesion()` y correr `test_agente.py`, que incluye la prueba de aislamiento entre sesiones.

## Estado de la verificación

- La aprobación está implementada: `grep -n "esperar_aprobacion(" agente_con_herramientas.py` muestra la definición y la llamada dentro de `generar_reembolso`.
- Las pruebas de `test_agente.py` usan un modelo falso, así que cubren la lógica del agente, la memoria, la aprobación y las trazas, pero no el comportamiento del modelo real.
- Falta correr `python agente_con_herramientas.py` con una `GEMINI_API_KEY` real para generar trazas verdaderas. Hasta que eso se haga, no hay trazas reales que respalden este documento.
