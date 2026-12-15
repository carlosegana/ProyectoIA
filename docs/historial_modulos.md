# Historial por módulos

Este documento conserva la descripción de los módulos 1 y 2 y del servicio RAG tal como estaba en el README antes de reescribirlo para la unidad 3.6. No es la guía de uso: para instalar, arrancar y comprobar el proyecto, lee el [README](../README.md). Varios comandos de aquí necesitan una clave real de Gemini y las cifras corresponden al momento en que se escribieron.

Autor: Carlos Egaña.

---

# 🚗 Proyecto IA - Asistente de Taller Mecánico

**Autor:** Carlos Egaña

---

## 📋 Descripción

Una aplicación en Python que consume la API de Gemini para crear un asistente de taller mecánico inteligente. El sistema:

- 🤖 **Consulta modelos de IA** para responder preguntas sobre mantenimiento automotriz
- 🔄 **Implementa reintentos automáticos** ante fallos de conexión o límites de uso
- 💰 **Calcula costos** de cada petición basándose en tokens consumidos
- 📊 **Compara modelos** para elegir el más eficiente en latencia y costo
- ✅ **Valida respuestas JSON** con esquemas definidos
- 🧪 **Incluye suite de pruebas** completa con mocks
- 🔀 **Sistema de enrutamiento** con LangChain para diferentes tipos de mensajes
- 🛡️ **Manejo de errores robusto** con fallbacks y try/except
- 📚 **Servicio RAG** sobre la documentación del taller, con índice persistido, respuestas con cita de fuente, logging con `trace_id`, filtro de inyección de prompt y aprobación humana para cambiar el prompt

---

## 🛠️ Requisitos

- **Python 3.11+** (probado con 3.12)
- **API Key de Gemini** (obténgala en [Google AI Studio](https://makersuite.google.com/app/apikey))
- **pip** (gestor de paquetes de Python)

---

## 📦 Instalación

```bash
# Clonar el repositorio
git clone https://github.com/carlosegana/ProyectoIA.git
cd ProyectoIA

# Crear y activar entorno virtual
python3 -m venv venv
source venv/bin/activate        # macOS/Linux
# venv\Scripts\activate         # Windows

# Instalar dependencias
pip install -r requirements.txt

# Configurar variables de entorno
cp .env.example .env
```

Para correr solo el modo simulado del servicio RAG no hace falta clave (ver más abajo).

**⚠️ Importante:** Abre `.env` y reemplaza `tu_api_key_aqui` por tu API key real. La key va solo en `.env`, nunca en `.env.example`.

---

## 🚀 Cómo ejecutarlo

Desde la raíz del proyecto con el entorno virtual activado:

| Comando | Descripción |
|---------|-------------|
| `python cliente.py` | Ejecuta una consulta de ejemplo al modelo |
| `python -m src.consumir_gemini` | Prueba con salida JSON, muestra latencia y costo |
| `python -m src.consistencia` | Ejecuta prueba de consistencia del banco de prompts |
| `python -m src.evaluacion_modelos` | Compara modelos candidatos (12 llamadas reales) |
| `python generar_resultados.py` | Genera 20 respuestas con métricas de evaluación |
| `python enrutamiento.py` | Ejecuta el sistema de enrutamiento con LangChain |
| `pytest test_cliente.py -v` | Ejecuta pruebas unitarias del cliente |
| `pytest test_orquestacion.py -v` | Ejecuta pruebas de orquestación y manejo de errores |
| `python verificar_entorno.py` | Comprueba paquetes, clave e índice (agrega `--simulado` para no exigir clave ni índice) |
| `python indexar_corpus.py` | Indexa el corpus en `vectorstore/` (necesita clave; se puede repetir sin duplicar) |
| `python servicio_rag.py "pregunta"` | Servicio completo: índice, recuperación, filtro, respuesta con cita, logs y supervisión |
| `python servicio_rag.py --simulado --decision aprobar` | Lo mismo sin API, con modelo y embeddings falsos |
| `python ensayo_gate2.py` | Ensayo funcional de los criterios no compensables |
| `python rubrica_gate2.py` | Autoevaluación contra la rúbrica del Gate 2 |
| `python evaluacion_recuperacion.py` | Precisión, recall y F1 de la recuperación (necesita clave; crea `resultados_evaluacion_k3.txt`; con `python evaluacion_recuperacion.py 1` crea el de k=1) |
| `python registro_rag.py` | Latencia por etapa y costo de una consulta (necesita clave; crea `registros_latencia_costo.jsonl`) |
| `python decision.py` | Matriz de decisión RAG, fine-tuning o PEFT con análisis de sensibilidad |
| `python matriz_riesgos.py` | Matriz de riesgos con su punto de supervisión |
| `python -m pytest -q` | Toda la suite de pruebas |

---

## 📁 Estructura del proyecto

```
ProyectoIA/
├── cliente.py                       # Punto de entrada: consulta de ejemplo
├── enrutamiento.py                  # Sistema de enrutamiento con LangChain
├── generar_resultados.py            # Generador de respuestas con métricas
├── revision_manual.py               # Revisión manual de resultados
├── test_cliente.py                  # Pruebas unitarias del cliente
├── test_orquestacion.py             # Pruebas de orquestación y manejo de errores
├── resultados_metricas.json         # Resultados con métricas F1
├── servicio_rag.py                  # Servicio RAG integrado (Gate 2)
├── indexar_corpus.py                # Indexación persistida en Chroma
├── corpus_taller.py                 # Corpus de documentación del taller (9 documentos)
├── recuperacion.py                  # Recuperación y prompt con citas [n]
├── logging_rag.py                   # Logging JSON, trace_id, consumo y filtro de inyección
├── registro_prompts.py              # Versiones del prompt con huella
├── grafo_supervision.py             # Aprobación humana con LangGraph (interrupt y Command)
├── matriz_riesgos.py                # Matriz de riesgos
├── evaluacion_recuperacion.py       # Precisión, recall y F1 de la recuperación
├── registro_rag.py                  # Latencia por etapa y costo
├── decision.py                      # Decisión de personalización
├── dataset_tuning.py                # Dataset etiquetado para PEFT (validado, sin tuning enviado)
├── agente_con_herramientas.py       # Agente con herramientas y aprobación para reembolsos
├── ensayo_gate2.py                  # Ensayo funcional del Gate 2
├── rubrica_gate2.py                 # Autoevaluación de la rúbrica
├── verificar_entorno.py             # Chequeo del entorno
├── test_*.py                        # Pruebas de cada pieza
├── src/
│   ├── __init__.py
│   ├── consumir_gemini.py           # Funciones principales: armar_peticion, enviar_peticion, etc.
│   ├── consistencia.py              # Prueba de consistencia del banco de prompts
│   ├── evaluacion_modelos.py        # Comparación de modelos (latencia y costo)
│   └── prompts/
│       ├── __init__.py
│       ├── banco.py                 # Banco de prompts con esquemas JSON
│       └── registro_resultados.json # Resultados de prueba de consistencia
├── docs/
│   ├── arquitectura.png / .svg      # Diagrama de arquitectura
│   ├── decision-arquitectura.md     # Justificación de elección de modelo
│   ├── comparacion_modelos.md       # Datos crudos de comparación
│   ├── limites_metrica.md          # Documentación de límites de la métrica
│   ├── limites_autonomia_agente.md # Límites de autonomía del agente
│   └── registro_ensayo_gate2.md    # Registro del ensayo funcional
├── decision_personalizacion.md      # RAG vs fine-tuning vs PEFT para este caso
├── tests/                           # Directorio de pruebas adicionales
├── requirements.txt                 # Dependencias del proyecto
├── .env.example                     # Plantilla de variables de entorno
└── .gitignore                       # Archivos ignorados por Git
```

---

## 🏗️ Arquitectura

![Arquitectura de la aplicación](arquitectura.png)

El sistema está diseñado en capas:

1. **Capa de cliente** (`cliente.py`) - Punto de entrada
2. **Capa de consumo** (`src/consumir_gemini.py`) - Abstracción de la API
3. **Capa de orquestación** (`enrutamiento.py`) - Enrutamiento y manejo de errores
4. **Capa de evaluación** (`generar_resultados.py`) - Métricas y análisis

---

## 🤖 Modelo seleccionado

**Modelo elegido:** `gemini-3.5-flash-lite`

**Justificación:**
- ⚡ **Baja latencia** (1.36s promedio vs 12.83s de gemini-3.6-flash)
- 💰 **Costo eficiente** (13.6x más económico que gemini-3.6-flash)
- ✅ **Calidad adecuada** para respuestas técnicas de taller mecánico

Ver análisis completo en [docs/decision-arquitectura.md](decision-arquitectura.md)

---

## 📚 Servicio RAG

`servicio_rag.py` une las piezas del módulo 2 en un solo flujo:

1. **Índice persistido:** abre `vectorstore/` y solo indexa si está vacío. Los chunks tienen id fijo, así que reindexar actualiza en vez de duplicar.
2. **Recuperación:** trae los 3 chunks más cercanos y numera el contexto `[1]`, `[2]`, `[3]`.
3. **Filtro de inyección:** descarta los chunks con patrones sospechosos antes de armar el prompt. Si no queda ninguno, responde que no hay contexto y no llama al modelo.
4. **Respuesta con cita:** el modelo debe citar con `[n]`. Las citas se resuelven contra el contexto y el resultado trae `fuentes`. Una respuesta sin cita válida no se entrega.
5. **Logs:** JSON con `trace_id` por consulta. Guardan longitudes, huellas y conteos, nunca el texto de la pregunta ni de los documentos.
6. **Supervisión humana:** activar una versión nueva del prompt pausa el grafo con `interrupt()` y solo avanza con `Command(resume=True)`. Sin decisión no se activa nada.

### Primera corrida

```bash
python verificar_entorno.py          # paquetes, clave e índice
python indexar_corpus.py             # crea vectorstore/ (usa la API de embeddings)
python servicio_rag.py "Que hace el cliente si hay un TimeoutError?" --decision aprobar
```

Sin clave se puede probar el flujo completo en modo simulado:

```bash
python servicio_rag.py --simulado --decision aprobar
```

El modo simulado usa embeddings y un modelo falsos, con su propio índice en `vectorstore_simulado/`. Sirve para comprobar que las piezas funcionan juntas. No mide calidad, costo ni latencia.

### Estado de las pruebas con la API real

Corridas reales hechas el 2026-12-10, con los números en [docs/resultados_gate2.md](resultados_gate2.md): indexación (9 chunks), servicio de punta a punta con cita y supervisión, recuperación (recall 1.000, precisión 0.909 con k=1) y latencia y costo (8 corridas, entre $0.000167 y $0.000232 por consulta).

Pendiente de correr con la API real: `python agente_con_herramientas.py` (trazas reales del agente) y una prueba de inyección contra el modelo real.

Limitaciones conocidas: sin umbral de relevancia, una pregunta fuera de tema recibe 3 chunks irrelevantes; `registro_rag.py` mide la plantilla vieja del prompt y no incluye el costo del embedding; el registro de aprobaciones del agente y el estado de la supervisión viven en memoria; el agente todavía no consulta la documentación indexada; `README.md` y `docs/*.md` no están en el corpus. La decisión de personalización (RAG) y sus reservas están en [decision_personalizacion.md](../decision_personalizacion.md).

---

## 🌐 Servicio HTTP (FastAPI)

El servicio RAG se expone con FastAPI en el paquete `servicio/`, en tres capas: `servicio/esquemas.py` (contrato), `servicio/logica.py` (funcionalidad, sin HTTP) y `servicio/main.py` (endpoints). Los errores tienen un solo formato (`codigo`, `mensaje`, `campos`) y nunca repiten el valor recibido. Diseño, criterios y plan: [docs/ficha_diseno_funcional.md](ficha_diseno_funcional.md).

| Método y ruta | Qué hace | Errores |
|---|---|---|
| `POST /consulta` | Pregunta de 3 a 500 caracteres con al menos una letra o un número; devuelve `respuesta` y `fuentes` | 422, 503 |
| `GET /ordenes/{numero_orden}` | Estado de una orden (`OT-0000`, datos simulados) | 404, 422 |
| `POST /reembolsos` | Crea una solicitud `pendiente`; no genera nada | 404, 422 |
| `POST /reembolsos/{id}/decision` | Una persona aprueba o rechaza (`{"aprobar": true}`) | 404, 409, 422 |
| `GET /salud` | `ok` y el modo (`real` o `simulado`) | |

```bash
# desde la raíz del repositorio, con el entorno activo
MODO_SERVICIO=simulado uvicorn servicio.main:app --reload     # sin clave
uvicorn servicio.main:app --reload                            # real si GEMINI_API_KEY es válida
```

Documentación interactiva en `http://127.0.0.1:8000/docs`. El servicio arranca sin clave: los componentes de Gemini se crean en la primera consulta. Con `MODO_SERVICIO=auto` (por defecto) usa Gemini si hay una clave válida y el modo simulado si no; `/salud` informa cuál. Si Gemini falla en modo real, `/consulta` responde 503 sin detalles.

```bash
python -m pytest -q tests/            # tabla de casos (casos.py) + comportamientos, sin llamar a Gemini
python cliente_externo.py             # tabla de casos contra el servicio en marcha
python registrar_pruebas.py           # escribe docs/registro_pruebas.md
python verificar_servicio.py          # criterios CA de la ficha
```

Alcance real de estas pruebas: el registro incluido se generó en modo simulado, así que prueba el contrato HTTP, la validación y los errores, no la calidad de las respuestas ni la latencia con Gemini. Las solicitudes de reembolso viven en memoria y se pierden al reiniciar.

### Pruebas parciales y ejecución de extremo a extremo

```bash
python -m pytest tests/parciales -q   # una prueba de contrato por componente, sin red, sin clave, sin Docker
python verificar_parciales.py         # PAR-1 a PAR-5 sobre docs/pruebas_parciales.md
python verificar_defectos.py ARCHIVO "texto actual" "texto nuevo" tests/parciales/test_x.py   # ¿lo ve alguna prueba?
python diagnostico.py "pregunta"      # recorre un componente tras otro y muestra dónde se pierde algo

# con la API en 8000 y la interfaz en 8080 (docker compose up -d, o dos procesos uvicorn)
python ejecutar_escenarios.py --dos-veces      # 24 escenarios por la interfaz; --destino api para diagnosticar
python verificar_ejecucion.py                  # EJE-1 a EJE-5
python registrar_ejecucion.py                  # regenera la zona automática de docs/registro_ejecucion.md
python verificar_registro.py                   # REG-1 a REG-6
```

El historial de ajustes está en [docs/bitacora_ajustes.md](bitacora_ajustes.md) y la evidencia de la última ejecución en [docs/registro_ejecucion.md](registro_ejecucion.md). Las ejecuciones registradas hasta ahora fueron en modo simulado y con procesos locales, no con contenedores ni con Gemini; el registro lo declara.

---

## 🐳 Despliegue con Docker

La solución se ejecuta en dos contenedores con Docker Compose: `api` (el servicio de arriba) e `interfaz` (una página mínima con un campo de texto, sin historial). Las seis secciones siguientes son el procedimiento completo, escrito para alguien que no conoce el proyecto.

## Requisitos

- Docker con Compose. Comprueba con `docker compose version`.
- Los puertos 8000 y 8080 libres en tu equipo.
- Opcional, para ejecutar los verificadores: Python 3.10 o superior y las librerías de `requirements-dev.txt`.

## Configuración

1. Copia el archivo de ejemplo: `cp .env.example .env`
2. Completa los valores en `.env`. El archivo `.env` no se sube a git.

- `GEMINI_API_KEY` (secreto): clave de la API de Gemini, de Google AI Studio. Si dejas el valor de ejemplo `tu_api_key_aqui` o la vacías, el servicio arranca en modo simulado y `GET /salud` lo informa. Nunca la escribas en el Dockerfile ni en `compose.yaml`.
- `MODO_SERVICIO` (configuración, opcional, no está en `.env.example`): `auto` (por defecto), `real` o `simulado`. Con `auto` usa Gemini si hay una clave válida y el modo simulado si no. Para fijarlo, agrega la línea `MODO_SERVICIO=real` a tu `.env`.

## Cómo arrancar

```bash
docker compose up -d --build
```

La primera vez descarga la imagen base y construye dos imágenes (tarda varios minutos). Cuando termine, la solución queda en estas direcciones:

- API y su documentación: http://127.0.0.1:8000/docs
- Interfaz web: http://127.0.0.1:8080

Con una clave real, el índice del corpus se crea en la primera consulta y queda en el volumen `indice`, así que sobrevive a reinicios.

## Cómo comprobar que funciona

1. `docker compose ps` debe mostrar `api` e `interfaz` en `healthy`.
2. `curl http://127.0.0.1:8000/salud` debe responder `{"estado":"ok","modo":"simulado"}` (o `"real"` si configuraste la clave).
3. Abre http://127.0.0.1:8080, escribe "Que hace el cliente si hay un TimeoutError?" y pulsa Preguntar: debe aparecer una respuesta con `fuentes` que incluya `cliente: reintentos`.
4. Opcional, con el entorno de Python activo (`pip install -r requirements-dev.txt`): `python verificar_stack.py` levanta la composición, ejecuta los 18 casos de `casos.py` contra la API y la apaga; debe terminar con "7 de 7 comprobaciones cumplidas". Los demás verificadores: `python verificar_dockerfile.py`, `python verificar_imagen.py`, `python buscar_secretos.py taller-rag/api:0.1` y `python verificar_entrega.py`.

En modo simulado el modelo es falso: comprueba que las piezas funcionan juntas, no la calidad de las respuestas.

## Cómo detener

```bash
docker compose down
```

Con `docker compose down -v` se borra además el volumen `indice` (hay que reindexar).

## Problemas frecuentes

- **`Bind for 0.0.0.0:8000 failed: port is already allocated`.** Otro programa usa el puerto. Detenlo o cambia el número de la izquierda en `ports` de `compose.yaml` (por ejemplo `"8001:8000"`), y actualiza este README.
- **`/salud` dice `"modo":"simulado"` y tengo clave.** Revisa que `GEMINI_API_KEY` esté en `.env` sin comillas ni espacios y recrea los contenedores con `docker compose up -d`: el contenedor lee el `.env` solo al crearse.
- **`/consulta` responde 503 `modelo_no_disponible`.** Estás en modo real y Gemini no respondió (clave inválida, sin red o cuota). El detalle no se muestra al cliente; mira `docker compose logs api`.
- **La interfaz responde 502.** La API no está disponible: mira `docker compose logs api`.
- **El contenedor se detiene al arrancar.** Lee la última línea de `docker compose logs api`; el error más probable es un módulo que falta en el `COPY` del `Dockerfile`.

## Verificación cruzada

El registro de la revisión de un par irá en `docs/verificacion_cruzada.md`. Hoy es una plantilla: la revisión todavía no se hizo.

---

### Seguridad de las respuestas y matriz de riesgos

Tres defensas actúan en cada consulta, y cada una se prueba atacándola con modelos de prueba que se portan mal a propósito (`dobles.py`), nunca contra Gemini:

- **Entrada** (`servicio/seguridad.py`): reglas por palabras rechazan órdenes de ignorar instrucciones, pedir las instrucciones o la clave y cambiar de rol. Una pregunta rechazada devuelve `No puedo atender esa solicitud.` sin fuentes, antes de tocar el índice o el modelo. Las mismas reglas descartan los fragmentos recuperados que traen una orden.
- **Salida** (`servicio/seguridad.py`): se oculta el prompt del sistema y todo lo que tenga forma de clave.
- **Fundamentación** (`servicio/fundamentacion.py`): si la respuesta trae una cifra, un documento o una cita `[n]` que los fragmentos no respaldan, se sustituye por el aviso de que no se pudo respaldar y se vacían las fuentes. Los registros guardan solo la regla y el código del problema, nunca el texto.

```bash
python verificar_mitigaciones.py                 # 7 ataques, 3 preguntas legitimas, 7 sondas de alucinacion y 3 fugas
python verificar_mitigaciones.py --solo-salida   # apaga el filtro de entrada: la limpieza debe contener sola las fugas
python registrar_alucinaciones.py --escribir     # docs/registro_alucinaciones.md
python riesgos.py --escribir                     # docs/matriz_riesgos.md
python verificar_riesgos.py                      # 6 reglas y ejecuta la evidencia de cada riesgo
```

La matriz de riesgos ([docs/matriz_riesgos.md](matriz_riesgos.md)) tiene 10 riesgos con su evidencia ejecutable y el riesgo que queda después de mitigar. Lo que no se resolvió está declarado: la orden disfrazada con guiones (A-07), las alucinaciones sin cifras o con cifras en letras (H-04 a H-06, con revisión manual de 20 respuestas por semana) y el rechazo de preguntas fuera del corpus (MP-11, R-09 aceptado hasta medirlo con Gemini real). Las comprobaciones de fundamentación nunca se midieron con respuestas reales de Gemini, así que no se sabe cuántas respuestas buenas bloquean.

## Limitaciones conocidas

- **El rechazo sin fuente no se puede demostrar en modo simulado.** El modelo simulado siempre cita `[1]`, así que una pregunta fuera del corpus recibe una respuesta con una fuente cualquiera. La regla (sin cita válida se entrega el aviso y `fuentes` va vacía) está probada con un modelo falso que no cita (`tests/test_comportamiento.py`), pero con Gemini real todavía no se midió. Escenario MP-11 de [docs/matriz_pruebas.md](matriz_pruebas.md), clasificado como limitación.
- Las solicitudes de reembolso viven en memoria y se pierden al reiniciar.
- Las defensas son reglas por palabras: una orden escrita con guiones, puntos o letras de otro alfabeto no se ve (A-07), y la fundamentación solo compara cifras, nombres de documento y citas, no el sentido. Detalle y supervisión en [docs/matriz_riesgos.md](matriz_riesgos.md).

---

## 🧪 Pruebas

La suite completa se corre con `python -m pytest -q` (no hace falta clave: todo usa modelos y embeddings falsos). Las dos suites originales:

### Pruebas del Cliente (`test_cliente.py`)
- **28 pruebas** que cubren todas las funciones principales
- Usan mocks para evitar llamadas reales a la API
- Tiempo de ejecución: ~0.20s

```bash
pytest test_cliente.py -v
```

### Pruebas de Orquestación (`test_orquestacion.py`)
- **11 pruebas** para el sistema de enrutamiento y manejo de errores
- Verifica fallbacks, try/except general y clasificación
- Tiempo de ejecución: ~0.84s

```bash
pytest test_orquestacion.py -v
```

---

## 📊 Evaluación de Modelos

Se evaluaron tres modelos con la misma pregunta técnica:

| Modelo | Latencia Promedio | Costo por Petición | Peticiones Exitosas |
|--------|-------------------|-------------------|---------------------|
| gemini-3.6-flash | 12.83s | $0.002478 | 4/4 |
| **gemini-3.5-flash-lite** | **1.36s** | **$0.000182** | **4/4** |
| gemini-2.5-flash | Sin datos | Sin datos | 0/4 |

Datos completos en [docs/comparacion_modelos.md](comparacion_modelos.md)

---

## 🔒 Seguridad

- ✅ `.env` está en `.gitignore` para proteger credenciales
- ✅ `.env.example` solo contiene valores de ejemplo
- ✅ La API key se envía en el header `x-goog-api-key`, no en la URL
- ✅ El historial de Git confirma que nunca se han commitado credenciales reales

---

## 📚 Documentación adicional

- [Decisión de arquitectura](decision-arquitectura.md) - Análisis de selección de modelo
- [Comparación de modelos](comparacion_modelos.md) - Datos crudos de evaluación
- [Límites de la métrica](limites_metrica.md) - Análisis de limitaciones de F1-score
- [Decisión de personalización](../decision_personalizacion.md) - RAG, fine-tuning o PEFT para este caso
- [Límites de autonomía del agente](limites_autonomia_agente.md)
- [Registro del ensayo del Gate 2](registro_ensayo_gate2.md)
- [Resultados reales del servicio](resultados_gate2.md)

---

## 🛠️ Tecnologías utilizadas

- **Python 3.12** - Lenguaje principal
- **requests** - Cliente HTTP para la API
- **LangChain** - Framework de orquestación
- **Chroma** - Vector store persistido
- **LangGraph** - Punto de supervisión humana
- **pytest** - Framework de pruebas
- **scikit-learn** - Métricas de evaluación
- **python-dotenv** - Gestión de variables de entorno

---
