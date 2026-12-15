# Asistente de Taller Mecánico

**Autor:** Carlos Egaña

Servicio HTTP que responde preguntas sobre la documentación de un taller mecánico y cita la fuente de cada respuesta, consulta el estado de órdenes de trabajo y registra solicitudes de reembolso que solo una persona puede aprobar. Incluye una interfaz web mínima para probarlo. Los datos del taller son simulados.

Operaciones, todas documentadas con ejemplos en [docs/api.md](docs/api.md) y, con el servicio arriba, en http://127.0.0.1:8000/docs:

- `GET /salud`: dice si el servicio está listo y en qué modo funciona (`real` o `simulado`).
- `POST /consulta`: recibe `{"pregunta": "..."}` (de 3 a 500 caracteres) y devuelve la respuesta con los documentos que la respaldan.
- `GET /ordenes/{numero_orden}`: estado de una orden con el formato `OT-0000`. Solo existen `OT-1042` y `OT-2210`.
- `POST /reembolsos`: crea una solicitud `pendiente`; no genera el reembolso.
- `POST /reembolsos/{id}/decision`: una persona aprueba o rechaza con `{"aprobar": true}`.

Lo que viene de módulos anteriores (cliente de Gemini, enrutamiento, evaluación de modelos, agente y primeras entregas de RAG) está descrito en [docs/historial_modulos.md](docs/historial_modulos.md).

## Requisitos

- Python 3.12, la misma versión que usa la imagen de Docker. También se probó con Python 3.13.
- Para el procedimiento con contenedores: Docker con Compose (`docker compose version`) y los puertos 8000 y 8080 libres.
- Una clave de la API de Gemini solo si quieres respuestas reales. Sin clave todo funciona en modo simulado.

## Instalación

Desde una carpeta vacía:

```bash
git clone https://github.com/carlosegana/ProyectoIA.git
cd ProyectoIA
```

Después, dentro del repositorio y con un entorno virtual:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt
cp .env.example .env
```

En Windows la activación es `.venv\Scripts\activate`. La primera instalación tarda varios minutos (unos 5 en la prueba en frío del autor) porque trae chromadb y scikit-learn. `requirements-dev.txt` incluye `requirements.txt` y agrega pytest, httpx2 y PyYAML; sin él, las pruebas no corren.

## Configuración

Las variables van en el archivo `.env`, que no se sube a git; `.env.example` es la plantilla.

- `GEMINI_API_KEY` (secreto): clave de la API de Gemini, de Google AI Studio. Si queda el valor de ejemplo o vacía, el servicio arranca en modo simulado y `GET /salud` lo informa. Nunca la escribas en el Dockerfile, en `compose.yaml` ni en un commit.
- `MODO_SERVICIO` (configuración): opcional y no está en `.env.example`. Vale `auto` por omisión, `real` o `simulado`. Con `auto` usa Gemini si hay una clave válida y el modo simulado si no. Con `real` y sin modelo disponible, `POST /consulta` responde 503.
- `ENTORNO` (configuración): opcional. Nombre del entorno para los registros; `desarrollo` si no está definida.
- `API_URL` (configuración): opcional. Dirección de la API que usa la interfaz web; en Docker ya viene fijada a la red interna.

Los comandos que llaman a Gemini (`python cliente.py`, `python servicio_rag.py "pregunta"` sin `--simulado`) exigen una clave real; sin ella reintentan y terminan con un mensaje de conexión.

## Cómo arrancar

Sin Docker, desde la raíz del repositorio y con el entorno activo:

```bash
uvicorn servicio.main:app --port 8000
```

En Windows PowerShell, para forzar el modo simulado: `$env:MODO_SERVICIO="simulado"` antes del comando. Con Docker:

```bash
docker compose up -d --build
```

La primera vez construye dos imágenes y tarda varios minutos. Cuando termina, la solución queda en http://127.0.0.1:8000/docs (API) y http://127.0.0.1:8080 (interfaz web). Con una clave real, el índice del corpus se crea en la primera consulta y se conserva en el volumen `indice`.

## Cómo comprobar que funciona

Con el servicio en marcha, desde otra terminal:

```bash
curl -s http://127.0.0.1:8000/salud
curl -s -X POST http://127.0.0.1:8000/consulta -H "Content-Type: application/json" -d '{"pregunta": "Que hace el cliente si hay un TimeoutError?"}'
```

La primera debe devolver `{"estado":"ok","modo":"simulado"}` (o `"real"` con una clave válida). La segunda, una respuesta con `fuentes` que incluya `cliente: reintentos`. En modo simulado el modelo es falso y responde siempre la misma frase: comprueba que las piezas funcionan juntas, no la calidad de las respuestas.

En Windows PowerShell, `curl` es el nombre de otra orden: escribe `curl.exe` o usa las líneas de Python de [docs/api.md](docs/api.md). Con Docker, además: `docker compose ps` debe mostrar `api` e `interfaz` en `healthy`, y la interfaz web (http://127.0.0.1:8080) debe responder a la misma pregunta.

## Cómo detener

Sin Docker, `Ctrl+C` en la terminal de uvicorn. Con Docker:

```bash
docker compose down
```

Con `docker compose down -v` se borra además el volumen `indice` y hay que reindexar.

## Pruebas

```bash
python -m pytest -q
```

No llaman a Gemini ni necesitan Docker. Verificadores de cada entrega, todos desde la raíz:

```bash
python verificar_readme.py          # este README contra el proyecto
python probar_en_frio.py            # clona, instala siguiendo este README, prueba y arranca
python generar_api_md.py --comprobar   # docs/api.md al día con el servicio
python verificar_decisiones.py      # decisiones y limitaciones
python verificar_riesgos.py         # matriz de riesgos y su evidencia
python verificar_mitigaciones.py    # ataques, alucinaciones y fugas
python verificar_matriz.py          # matriz de pruebas
python verificar_stack.py           # necesita Docker
python medir_guion.py               # guion de la defensa contra el proyecto
python ensayo_demo.py               # ensaya la demo (puertos 8000 y 8001 libres); --respaldo la guarda, --comprobar la compara
python verificar_gate3.py           # puntaje del Gate 3; --con-servicios, --con-docker, --escribir
```

El guion de la defensa está en [docs/defensa.md](docs/defensa.md), el respaldo de la demo en [docs/demo_respaldo.md](docs/demo_respaldo.md) y el último cálculo del Gate 3 en [docs/gate3.md](docs/gate3.md), con lo que ese cálculo no demuestra.

Con la API y la interfaz en marcha, `python ejecutar_escenarios.py` recorre los escenarios de extremo a extremo. El registro de la última ejecución está en [docs/registro_ejecucion.md](docs/registro_ejecucion.md); se hizo en modo simulado y con procesos locales, no con contenedores ni con Gemini.

## Decisiones técnicas

El detalle de cada una, con las alternativas descartadas y lo que cuesta, está en [docs/decisiones.md](docs/decisiones.md).

- **Recuperación por similitud con una sola fuente (D-01).** Con k=1 la precisión medida con Gemini real fue mucho mejor que con k=3. Siempre se recupera algo, aunque la pregunta no tenga relación.
- **Modo simulado por omisión (D-02).** Quien clona el proyecto lo ejecuta sin clave, y las pruebas no dependen de un servicio externo. Sin modelo real, `POST /consulta` falla a la vista con 503.
- **Un contrato en cada borde (D-03).** La entrada se valida con pydantic y los errores tienen siempre la misma forma, sin repetir lo que envió quien consulta.
- **Defensa en capas (D-04).** Un filtro revisa la entrada y los fragmentos, otra capa limpia la salida y una comprobación de fundamentación descarta lo que los fragmentos no respaldan.
- **Una persona aprueba cada reembolso (D-05).** El servicio nunca los genera por sí solo.
- **Dos contenedores (D-06).** La interfaz solo llama a la API y no tiene acceso a la clave.
- **Documentación generada (D-07).** `docs/api.md` sale de ejecutar ejemplos contra el servicio y un comando avisa si está viejo.

## Limitaciones conocidas

Cada una está en [docs/limitaciones.md](docs/limitaciones.md), con su origen, su efecto, el riesgo de [docs/matriz_riesgos.md](docs/matriz_riesgos.md) que la cubre y lo que se decidió.

- **LIM-01. Una pregunta fuera del corpus recibe una fuente que no corresponde.** "Como preparo una paella valenciana?" responde con una cita cualquiera; con Gemini real no se ha medido.
- **LIM-02. Una orden disfrazada con guiones evade el filtro de entrada.**
- **LIM-03. No detecta una afirmación agregada** a una respuesta correcta.
- **LIM-04. No detecta cifras escritas en letras.**
- **LIM-05. Una cifra inventada pasa** si el mismo número aparece en otro contexto del fragmento.

Fuera de ese registro, y por separado: las solicitudes de reembolso viven en memoria y se pierden al reiniciar; las comprobaciones de fundamentación nunca se midieron con respuestas reales de Gemini; la composición con Docker no se ha ejecutado en el entorno donde se desarrolló; y la prueba de transferencia con otra persona está pendiente ([docs/prueba_transferencia.md](docs/prueba_transferencia.md)).

## Estructura del repositorio

- `servicio/`: la API (contrato, lógica, rutas, seguridad, fundamentación, configuración). Es lo que se despliega.
- `interfaz/`: la página web mínima y su contenedor.
- `tests/`: pruebas por HTTP y de comportamiento; `tests/parciales/` tiene una prueba de contrato por componente.
- `docs/`: ficha de diseño, matrices, registros, decisiones, limitaciones y la referencia de la API.
- `Dockerfile` y `compose.yaml`: cómo se construye y se levanta la solución.
- `verificar_*.py` y `registrar_*.py`: comprobaciones ejecutables y registros de cada entrega.
- `ensayo_demo.py`, `medir_guion.py`, `rubrica_gate3.py` y `verificar_gate3.py`: la demo ensayada, el guion de `docs/defensa.md` medido y el puntaje del Gate 3.
- `ataques.py`, `alucinaciones.py`, `dobles.py`, `riesgos.py`: ataques, sondas, modelos de prueba y matriz de riesgos.
- `servicio_rag.py`, `recuperacion.py`, `logging_rag.py`, `indexar_corpus.py`, `corpus_taller.py`: la cadena de recuperación y respuesta que usa el servicio.
- Los demás archivos de la raíz (`cliente.py`, `enrutamiento.py`, `src/`, `test_*.py`) son de módulos anteriores; ver [docs/historial_modulos.md](docs/historial_modulos.md).

## Problemas frecuentes

- **`No module named pytest`.** Instalaste `requirements.txt` y no `requirements-dev.txt`: ejecuta `pip install -r requirements-dev.txt`.
- **`Bind for 0.0.0.0:8000 failed: port is already allocated`** (Docker) o **`address already in use`** (uvicorn). Otro programa usa el puerto. Detenlo, o cambia el puerto: `uvicorn servicio.main:app --port 8001`, o el número de la izquierda en `compose.yaml` (y los de este README).
- **`curl` responde 422 con "Input should be a valid dictionary or object".** El cuerpo no llegó como JSON: añade `-H "Content-Type: application/json"` y escribe el cuerpo entre comillas simples, o usa los ejemplos en Python de [docs/api.md](docs/api.md).
- **`/salud` dice `"modo":"simulado"` y tengo clave.** Revisa que `GEMINI_API_KEY` esté en `.env` sin comillas ni espacios. Con Docker, recrea los contenedores (`docker compose up -d`): leen el `.env` solo al crearse.
- **`POST /consulta` responde 503 `modelo_no_disponible`.** Estás en modo real y Gemini no respondió (clave inválida, sin red o cuota). El detalle no se muestra al cliente; en Docker, `docker compose logs api`.
- **La interfaz responde 502.** La API no está disponible: `docker compose logs api`.
- **Las pruebas se interrumpen con `DefaultCredentialsError`.** Falta `.env` en una versión antigua del repositorio; actualiza, o ejecuta `cp .env.example .env`.
