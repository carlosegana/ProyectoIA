# Diario de fricción

Autor: Carlos Egaña. Fecha del recorrido: 2026-12-14.

## Cómo se hizo

Clon nuevo de https://github.com/carlosegana/ProyectoIA en una carpeta vacía, entorno virtual nuevo
(Python 3.13) y los pasos del README tal como estaba antes de reescribirlo. Sin Docker: el entorno
donde se hizo el recorrido no tiene demonio de Docker, así que el procedimiento de contenedores no
se recorrió y no hay fricciones registradas sobre él. El servicio se arrancó con uvicorn en el
puerto 8100.

Sesgo declarado: quien hizo el recorrido escribió el proyecto, así que conoce atajos que otro lector
no tiene. Cada fila de abajo es algo que falló o que no se pudo adivinar con el README delante; lo que
se sabía de antemano no se anotó. Una persona ajena encontrará más (ver `docs/prueba_transferencia.md`).

## Fricciones

| Nº | Qué pasó | Qué faltaba | Sección |
|----|----------|-------------|---------|
| 1 | `pip install -r requirements.txt` tardó 4 min 34 s sin imprimir avance y sin aviso previo. | El tiempo que se espera en la primera instalación. | Instalación |
| 2 | Tras instalar como decía el README, `python -m pytest -q` dijo "No module named pytest". | Qué archivo instalar para correr las pruebas: `requirements-dev.txt` trae pytest, httpx2 y PyYAML. | Instalación |
| 3 | Sin `.env`, `pytest` se interrumpió al recolectar `test_orquestacion.py` con `DefaultCredentialsError`, antes de ejecutar una sola prueba. | Que `.env` debe existir aunque sea la copia del ejemplo, o que las pruebas no lo necesiten (se corrigió con un `conftest.py` en la raíz). | Configuración |
| 4 | `python cliente.py` con el valor de ejemplo de la clave reintentó tres veces y terminó con "No se pudo conectar con el servicio". | Qué comandos exigen una clave real y qué mensaje sale sin ella. | Configuración |
| 5 | Los comandos para arrancar sin Docker estaban en la sección del servicio HTTP, lejos de los de Docker, y "Requisitos" y "Configuración" aparecían dos veces con distinto nivel. | Un solo lugar con el comando de arranque sin contenedor. | Cómo arrancar |
| 6 | El README no mostraba cómo llamar a `/consulta` desde la terminal; el cuerpo es JSON con el campo `pregunta`. | Un ejemplo de llamada con `curl` y la respuesta esperada. | Cómo comprobar |
| 7 | Un `curl -d 'pregunta=hola'` dio 422 con "Input should be a valid dictionary or object", sin decir que el cuerpo debe ser JSON. | El 422 más común, su causa y cómo corregirlo. | Problemas frecuentes |
| 8 | El README decía Python 3.11 o superior en un sitio, 3.10 o superior en otro, y el Dockerfile usa 3.12. | Una sola versión y cuál es la probada. | Requisitos |
| 9 | Las respuestas eran siempre "Según la documentación del taller... fragmento [1]" y `/salud` decía "simulado"; nada explicaba por qué. | Por qué existe el modo simulado y qué sí y qué no prueba. | Decisiones |
| 10 | "Como preparo una paella valenciana?" recibió una respuesta con la fuente `cliente: credenciales`; no se supo si era un error. | Lo que se sabe que el servicio no hace bien. | Limitaciones |
| 11 | El árbol de la raíz tenía 71 archivos `.py`; no se distinguía qué es el servicio y qué son scripts de módulos anteriores. | Qué carpeta es el servicio y qué es histórico. | Estructura |

## Qué se hizo con cada una

Cada fila se convirtió en texto del README nuevo, en una corrección de código (la 3) o en un
documento aparte (`docs/api.md` para la 6 y la 7). `python contar_friccion.py --readme README.md`
comprueba que el README tenga una sección para cada fila.
