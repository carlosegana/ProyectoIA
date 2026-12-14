"""Interfaz mínima del asistente del taller. Autor: Carlos Egaña.

Una página con un campo de texto que envía la pregunta a la API y muestra la respuesta.
No guarda historial (eso es RF-05 y está fuera del alcance de la ficha). Llama a la API
por la dirección de la variable API_URL; dentro de Compose es http://api:8000.
"""

import json
import os
import urllib.error
import urllib.request

from fastapi import FastAPI
from fastapi.responses import HTMLResponse, JSONResponse

API_URL = os.environ.get("API_URL", "http://api:8000")
app = FastAPI(title="Interfaz del asistente del taller")

PAGINA = """<!doctype html>
<meta charset="utf-8">
<title>Asistente del taller</title>
<h1>Asistente del taller</h1>
<input id="q" size="50" placeholder="Escribe tu pregunta">
<button onclick="preguntar()">Preguntar</button>
<pre id="r"></pre>
<script>
async function preguntar() {
  const q = encodeURIComponent(document.getElementById("q").value);
  const r = await fetch("/preguntar?texto=" + q);
  document.getElementById("r").textContent = JSON.stringify(await r.json(), null, 2);
}
</script>"""


@app.get("/", response_class=HTMLResponse)
def inicio():
    return PAGINA


@app.get("/salud")
def salud():
    return {"estado": "ok", "api": API_URL}


@app.get("/preguntar")
def preguntar(texto: str = ""):
    # sin parametro se reenvia vacio: el rechazo y su formato de error los decide la API
    datos = json.dumps({"pregunta": texto}).encode()
    peticion = urllib.request.Request(
        API_URL + "/consulta", data=datos, headers={"Content-Type": "application/json"}
    )
    try:
        with urllib.request.urlopen(peticion, timeout=30) as r:
            return json.loads(r.read())
    except urllib.error.HTTPError as e:
        return JSONResponse(json.loads(e.read()), status_code=e.code)
    except OSError:
        return JSONResponse(
            {"codigo": "api_no_disponible", "mensaje": "No se pudo contactar a la API."},
            status_code=502,
        )
