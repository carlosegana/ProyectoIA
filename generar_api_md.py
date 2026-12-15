"""Genera docs/api.md ejecutando cada ejemplo contra la aplicacion. Autor: Carlos Egaña.

Uso:
    python generar_api_md.py              # escribe docs/api.md
    python generar_api_md.py --comprobar  # falla si no esta al dia
Se ejecuta desde la raiz del repositorio. Siempre en modo simulado, salvo los ejemplos que
declaran su propio entorno.
"""

import contextlib
import json
import logging
import os
import re
import sys
from pathlib import Path

from fastapi.testclient import TestClient

from ejemplos_api import EJEMPLOS, SALUD_CAMPOS
from ordenes_simuladas import ORDENES
from servicio import logica
from servicio.main import app

SALIDA = Path("docs/api.md")
BASE = "http://127.0.0.1:8000"
CORRECTA = "Respuesta correcta."
ENTORNO_BASE = {"MODO_SERVICIO": "simulado", "GEMINI_API_KEY": None, "ENTORNO": None}


def regla(esquema):
    """Resume las restricciones de un campo en una frase corta."""
    partes = []
    if "minLength" in esquema and "maxLength" in esquema:
        partes.append(f"{esquema['minLength']} a {esquema['maxLength']} caracteres")
    if "pattern" in esquema:
        partes.append(f"formato `{esquema['pattern']}`")
    if "exclusiveMinimum" in esquema or "maximum" in esquema:
        minimo = esquema.get("exclusiveMinimum")
        partes.append(f"mayor que {minimo}" + (f" y hasta {esquema['maximum']}" if "maximum" in esquema else ""))
    if esquema.get("type") == "boolean":
        partes.append("`true` o `false`")
    return ", ".join(partes) or "sin restriccion"


def esquema_de(spec, ref):
    return spec["components"]["schemas"][ref.rsplit("/", 1)[1]]


@contextlib.contextmanager
def con_entorno(entorno):
    """Fija variables de entorno y las restaura al salir."""
    antes = {n: os.environ.get(n) for n in entorno}
    for nombre, valor in entorno.items():
        if valor is None:
            os.environ.pop(nombre, None)
        else:
            os.environ[nombre] = valor
    logica.reiniciar()
    try:
        yield
    finally:
        for nombre, valor in antes.items():
            if valor is None:
                os.environ.pop(nombre, None)
            else:
                os.environ[nombre] = valor
        logica.reiniciar()


def condicion(ej):
    """Frase que dice con que variables se obtiene el ejemplo."""
    partes = [
        f"sin `{n}`" if v is None else f"con `{n}={v}`"
        for n, v in ej.get("entorno", {}).items()
    ]
    if not partes:
        return None
    return f"Se obtiene arrancando el servicio {' y '.join(partes)}."


def curl(ej):
    url = f"{BASE}{ej['ruta']}"
    if "json" in ej:
        cuerpo = json.dumps(ej["json"], ensure_ascii=False)
        return f"curl -s -X {ej['metodo']} {url} \\\n  -H \"Content-Type: application/json\" \\\n  -d '{cuerpo}'"
    return f"curl -s {url}"


def python_de(ej):
    """El mismo ejemplo como una linea de Python, sin comillas dobles (sirve en PowerShell)."""
    url = f"{BASE}{ej['ruta']}"
    if "json" in ej:
        llamada = f"httpx2.post('{url}', json={ej['json']!r})"
    else:
        llamada = f"httpx2.get('{url}')"
    return f'python -c "import httpx2; r = {llamada}; print(r.status_code, r.json())"'


def ejecutar(cliente, ej):
    r = cliente.request(ej["metodo"], ej["ruta"], json=ej.get("json"))
    return r.status_code, r.json()


def ruta_de(spec, ejemplo_ruta):
    """/ordenes/OT-1042 se documenta bajo /ordenes/{numero_orden}."""
    for plantilla in spec["paths"]:
        patron = "^" + re.sub(r"\{[^/]+\}", "[^/]+", plantilla) + "$"
        if re.match(patron, ejemplo_ruta):
            return plantilla
    return ejemplo_ruta


def seccion_ejemplo(cliente, ej):
    if "entorno" in ej:
        with con_entorno({**ENTORNO_BASE, **ej["entorno"]}):
            estado, cuerpo = ejecutar(cliente, ej)
    else:
        estado, cuerpo = ejecutar(cliente, ej)
    texto = json.dumps(cuerpo, ensure_ascii=False, indent=2)
    lineas = [f"#### {ej['id']}. {ej['titulo']}", ""]
    for frase in (condicion(ej), ej.get("nota")):
        if frase:
            lineas += [frase, ""]
    lineas += ["```", curl(ej), "```", "", "En Windows PowerShell, o si prefieres Python:", ""]
    lineas += ["```", python_de(ej), "```", "", f"Respuesta: estado **{estado}**.", ""]
    lineas += ["```json", texto, "```", ""]
    return lineas


def datos_extra(ruta):
    """Tablas que el contrato no tiene y quien usa la API necesita."""
    if ruta == "/salud":
        lineas = ["**Campos de la respuesta**", "", "| Campo | Significado |", "|-------|-------------|"]
        lineas += [f"| `{n}` | {t} |" for n, t in SALUD_CAMPOS.items()]
        return lineas + [""]
    if ruta.startswith("/ordenes/"):
        lineas = ["**Ordenes que existen (datos simulados)**", "", "| Orden | Estado |", "|-------|--------|"]
        lineas += [f"| `{o}` | {d['actual']} |" for o, d in ORDENES.items()]
        return lineas + ["", "Cualquier otra orden da 404.", ""]
    return []


def seccion_operacion(cliente, spec, metodo, ruta, op):
    lineas = [f"## {metodo.upper()} {ruta}", "", op["summary"] + ".", ""]
    if op.get("description"):
        lineas += [op["description"], ""]
    for p in op.get("parameters", []):
        lineas += [
            "**Parametro de ruta**", "",
            "| Nombre | Regla | Descripcion |", "|--------|-------|-------------|",
            f"| `{p['name']}` | {regla(p['schema'])} | {p['description']} |", "",
        ]
    if "requestBody" in op:
        ref = op["requestBody"]["content"]["application/json"]["schema"]["$ref"]
        campos = esquema_de(spec, ref)["properties"]
        lineas += ["**Cuerpo (JSON)**", "", "| Campo | Regla | Descripcion |", "|-------|-------|-------------|"]
        lineas += [f"| `{n}` | {regla(e)} | {e['description']} |" for n, e in campos.items()]
        lineas.append("")
    lineas += ["**Respuestas**", "", "| Estado | Significado |", "|--------|-------------|"]
    for codigo, r in op["responses"].items():
        lineas.append(f"| {codigo} | {CORRECTA if codigo == '200' else r['description']} |")
    lineas.append("")
    lineas += datos_extra(ruta)
    lineas += ["**Ejemplos**", ""]
    for ej in EJEMPLOS:
        if ej["metodo"] == metodo.upper() and ruta_de(spec, ej["ruta"]) == ruta:
            lineas += seccion_ejemplo(cliente, ej)
    return lineas


def seccion_errores(spec):
    campos = esquema_de(spec, "#/components/schemas/ErrorRespuesta")
    lineas = [
        "## Formato de los errores", "",
        "Todos los errores tienen la misma forma y ninguno repite el valor que se envio:", "",
        "| Campo | Descripcion |", "|-------|-------------|",
    ]
    lineas += [f"| `{n}` | {e['description']} |" for n, e in campos["properties"].items()]
    return lineas + [""]


def sin_ejemplos(spec):
    """Operaciones del servicio que ningun ejemplo ilustra."""
    cubiertas = {(ej["metodo"], ruta_de(spec, ej["ruta"])) for ej in EJEMPLOS}
    return [
        f"{metodo.upper()} {ruta}"
        for ruta, metodos in spec["paths"].items()
        for metodo in metodos
        if (metodo.upper(), ruta) not in cubiertas
    ]


def documento():
    """Texto completo de docs/api.md. Silencia los registros solo mientras se generan."""
    logging.disable(logging.CRITICAL)
    try:
        return _documento()
    finally:
        logging.disable(logging.NOTSET)


def _documento():
    cliente = TestClient(app, raise_server_exceptions=False)
    spec = app.openapi()
    lineas = [
        "# Referencia de la API", "",
        "Generado por `generar_api_md.py`: cada respuesta es la que el servicio devuelve. No se edita a mano.", "",
        f"Direccion base: {BASE}", "",
        "Los ejemplos con `curl` sirven en Linux y Mac. En Windows PowerShell, `curl` es el nombre de otra "
        "orden: escribe `curl.exe`, o usa la linea de Python que acompana a cada ejemplo.", "",
    ]
    with con_entorno(ENTORNO_BASE):
        for ruta, metodos in spec["paths"].items():
            for metodo, op in metodos.items():
                lineas += seccion_operacion(cliente, spec, metodo, ruta, op)
    lineas += seccion_errores(spec)
    return "\n".join(lineas)


def main(argumentos):
    faltan = sin_ejemplos(app.openapi())
    if faltan:
        print("sin ejemplos: " + ", ".join(faltan))
        return 1
    texto = documento()
    if "--comprobar" in argumentos:
        actual = SALIDA.read_text(encoding="utf-8") if SALIDA.exists() else ""
        if actual != texto:
            print(f"{SALIDA} esta desactualizado: ejecuta python generar_api_md.py")
            return 1
        print(f"{SALIDA} esta al dia con el servicio")
        return 0
    SALIDA.write_text(texto, encoding="utf-8")
    print(f"escrito {SALIDA}: {len(EJEMPLOS)} ejemplos ejecutados")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
