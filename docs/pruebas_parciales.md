# Plan de pruebas parciales

Autor: Carlos Egaña. Cada defecto de la tabla se ejecutó con `verificar_defectos.py` sobre una copia del proyecto; la columna Detectado copia lo que ese script mostró (ver la sección "Comandos").

| Componente | Entrada | Salida | Doble | Archivo | Defecto introducido | Detectado |
|---|---|---|---|---|---|---|
| validación de la pregunta | texto | texto recortado, o error de validación | ninguno | tests/parciales/test_consulta.py | acepta solo letras: "429" se rechaza | sí |
| recuperar (índice) | carpeta, embeddings y pregunta | fragmentos con texto y fuente | embeddings falsos y carpeta temporal | tests/parciales/test_recuperar.py | un índice con contenido se vuelve a crear | sí |
| filtro de inyección | lista de fragmentos | pareja (limpios, descartados con sus patrones) | fragmentos escritos a mano | tests/parciales/test_filtro.py | el patrón en inglés ya no coincide | sí |
| construir_prompt | pregunta y fragmentos | dos mensajes y mapa de citas | fragmentos escritos a mano | tests/parciales/test_prompt.py | los fragmentos pierden su número | sí |
| generar (modelo simulado) | mensajes | mensaje con texto y tokens | ninguno: es el doble del modelo real | tests/parciales/test_modelo.py | la respuesta ya no cita el fragmento [1] | sí |
| empaquetar | respuesta y mapa de citas | pareja (texto, fuentes sin repetir) | citas escritas a mano | tests/parciales/test_empaquetar.py | una respuesta sin cita válida se entrega igual | sí |
| configuración | variables de entorno | entorno, clave y modo | monkeypatch con valores falsos | tests/parciales/test_config.py | el valor de ejemplo de la clave cuenta como clave | sí |
| estado de órdenes | número de orden | texto o None | ninguno: datos simulados | tests/parciales/test_ordenes.py | una orden inexistente devuelve "desconocido" | sí |

## Comandos

Los ocho comandos exactos, para repetirlos desde la raíz del repositorio:

```
python verificar_defectos.py servicio/esquemas.py 'any(c.isalnum() for c in valor)' 'any(c.isalpha() for c in valor)' tests/parciales/test_consulta.py
python verificar_defectos.py servicio_rag.py 'if vectorstore._collection.count() > 0:' 'if False:' tests/parciales/test_recuperar.py
python verificar_defectos.py logging_rag.py 'ignore\s+(?:all\s+)?(?:previous|prior)\s+instructions' 'ignore\s+(?:all\s+)?(?:previous|prior)\s+instructionz' tests/parciales/test_filtro.py
python verificar_defectos.py recuperacion.py 'lineas.append(f"[{i}] {doc.page_content}")' 'lineas.append(f"{doc.page_content}")' tests/parciales/test_prompt.py
python verificar_defectos.py servicio_rag.py 'como indica el fragmento [1].' 'como indica el fragmento.' tests/parciales/test_modelo.py
python verificar_defectos.py servicio/cadena.py 'if not fuentes:' 'if False:' tests/parciales/test_empaquetar.py
python verificar_defectos.py servicio/config.py 'if not clave or clave == VALOR_DE_EJEMPLO:' 'if not clave:' tests/parciales/test_config.py
python verificar_defectos.py servicio/logica.py 'return None if orden is None else orden["actual"]' 'return "desconocido" if orden is None else orden["actual"]' tests/parciales/test_ordenes.py
```

Cada uno termina con `DETECTADO` y código 0. El primero de estos defectos coincide con el que la iteración 3 de la bitácora corrigió.

## Lo que este plan no cubre

- El cliente real de Gemini (`registro_rag.crear_modelo`): no hay doble honesto de su comportamiento y la sandbox donde se escribió no alcanza la API. Se prueba en la ejecución real con clave.
- La capa HTTP: la cubren `tests/test_api.py` y `tests/test_interfaz.py`, que no son pruebas parciales aisladas.
