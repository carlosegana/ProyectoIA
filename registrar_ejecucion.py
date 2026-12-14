"""Genera docs/registro_ejecucion.md con la evidencia de una corrida. Autor: Carlos Egaña.

Uso (con la API y la interfaz en marcha y el código confirmado en git):
    python registrar_ejecucion.py

Escribe solo la zona automática (entre AUTO:INICIO y AUTO:FIN). Lo que se escriba fuera de esa
zona se conserva. No escribe si la solución no responde o si el texto tiene forma de secreto.
"""

import datetime
import json
import platform
import re
import subprocess
import sys
from pathlib import Path

import httpx2

import ejecutar_escenarios as ee
from buscar_secretos import ASIGNACION, CLAVE_GOOGLE

REGISTRO = Path("docs/registro_ejecucion.md")
BITACORA = Path("docs/bitacora_ajustes.md")
INICIO = "<!-- AUTO:INICIO -->"
FIN = "<!-- AUTO:FIN -->"

# Lo declara quien ejecuta. Cada pieza es "real", "simulado" o "respaldo".
COMPONENTES = [
    ("Interfaz web", "real", "interfaz/main.py, proceso uvicorn local (no contenedor)"),
    ("API", "real", "servicio/main.py, proceso uvicorn local (no contenedor)"),
    ("Recuperación", "simulado", "Chroma con embeddings falsos: no es una búsqueda por significado"),
    ("Modelo", "simulado", "ModeloSimulado, sin red ni clave: no lee la pregunta"),
    ("Datos de órdenes", "simulado", "ORDENES en ordenes_simuladas.py"),
]

PARTE_MANUAL = """## Qué se observó

[COMPLETAR] Lo que viste al ejecutar y que las cifras no dicen.

## Qué no se probó

[COMPLETAR] Lo que esta ejecución no demuestra, en una o dos frases.

## Siguiente paso

[COMPLETAR] Una sola acción concreta para la próxima iteración.
"""


def comando(*args):
    try:
        r = subprocess.run(args, capture_output=True, text=True, timeout=300)
    except (OSError, subprocess.TimeoutExpired):
        return 1, ""
    return r.returncode, (r.stdout + r.stderr).strip()


def commit_del_codigo():
    codigo, hash_corto = comando("git", "rev-parse", "--short", "HEAD")
    if codigo != 0:
        return "sin repositorio git"
    _, cambios = comando("git", "status", "--porcelain", "--", ".", f":!{REGISTRO}")
    return f"{hash_corto} ({'con cambios sin confirmar' if cambios else 'sin cambios'})"


def imagenes():
    codigo, texto = comando("docker", "compose", "ps", "--format", "json")
    filas = []
    for ln in texto.splitlines():
        try:
            filas.append(json.loads(ln))
        except ValueError:
            pass
    if codigo != 0 or not filas:
        return "sin contenedores (ejecución local con uvicorn)"
    return ", ".join(f"{f['Image']} ({f.get('Health') or f['State']})" for f in filas)


def pruebas():
    _, texto = comando(sys.executable, "-m", "pytest", "-q", "--ignore=test_orquestacion.py")
    pasan = re.search(r"(\d+) passed", texto)
    fallan = re.search(r"(\d+) failed", texto)
    return (int(pasan.group(1)) if pasan else 0), (int(fallan.group(1)) if fallan else 0)


def iteraciones():
    if not BITACORA.exists():
        return 0, 0
    filas = [
        ln for ln in BITACORA.read_text(encoding="utf-8").splitlines()
        if ln.startswith("| ") and ln[2].isdigit()
    ]
    return len(filas), sum(1 for ln in filas if "| conservar |" in ln)


def zona_automatica():
    resultados = ee.correr("interfaz")
    cumplidos = sum(1 for r in resultados if not r["motivos"])
    pasan, fallan = pruebas()
    hechas, conservadas = iteraciones()
    ahora = datetime.datetime.now(datetime.timezone.utc)
    modo = httpx2.get(ee.DESTINOS["api"] + "/salud", timeout=5).json().get("modo", "desconocido")
    lineas = [
        "## Ejecución", "", "| Campo | Valor |", "|---|---|",
        f"| Fecha (UTC) | {ahora:%Y-%m-%d %H:%M:%S} |",
        f"| Commit del código | {commit_del_codigo()} |",
        f"| Python | {platform.python_version()} |",
        f"| Modo que informa la API | {modo} |",
        f"| Imágenes | {imagenes()} |",
        "", "## Componentes", "", "| Componente | Modo | Detalle |", "|---|---|---|",
    ]
    lineas += [f"| {c} | {m} | {d} |" for c, m, d in COMPONENTES]
    lineas += [
        "", "## Resultados", "",
        f"- Escenarios: {cumplidos} de {len(resultados)} cumplidos (por la interfaz).",
        f"- Pruebas automáticas: {pasan} pasan, {fallan} fallan.",
        f"- Ajustes: {hechas} iteraciones, {conservadas} conservadas (ver docs/bitacora_ajustes.md).",
        "", "| Escenario | Categoría | Resultado |", "|---|---|---|",
    ]
    for r in resultados:
        veredicto = "pasa" if not r["motivos"] else "; ".join(r["motivos"])
        lineas.append(f"| {r['id']} | {r['categoria']} | {veredicto} |")
    return "\n".join(lineas)


def con_forma_de_secreto(texto):
    return bool(CLAVE_GOOGLE.search(texto) or ASIGNACION.search(texto))


def armar(zona, previo):
    if previo and INICIO in previo and FIN in previo:
        antes, _, resto = previo.partition(INICIO)
        _, _, despues = resto.partition(FIN)
        return f"{antes}{INICIO}\n{zona}\n{FIN}{despues}"
    return f"# Registro de ejecución\n\n{INICIO}\n{zona}\n{FIN}\n\n{PARTE_MANUAL}"


def main():
    try:
        httpx2.get(ee.DESTINOS["interfaz"] + "/salud", timeout=5)
        httpx2.get(ee.DESTINOS["api"] + "/salud", timeout=5)
    except httpx2.HTTPError:
        print("La solución no responde: levanta la API y la interfaz (docker compose up -d)")
        return 1
    zona = zona_automatica()
    previo = REGISTRO.read_text(encoding="utf-8") if REGISTRO.exists() else ""
    texto = armar(zona, previo)
    if con_forma_de_secreto(texto):
        print("El registro tiene forma de secreto: no se escribio.")
        return 1
    REGISTRO.write_text(texto, encoding="utf-8")
    print(f"Registro escrito en {REGISTRO}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
