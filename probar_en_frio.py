"""Sigue el README al pie de la letra sobre un clon limpio. Autor: Carlos Egaña.

Uso:
    python probar_en_frio.py
Se ejecuta desde la raiz del repositorio, con todo guardado en git: solo lo que esta en un
commit llega al clon. Los comandos salen del README del clon, no de una lista aparte. El puerto
de uvicorn se sustituye por uno libre para no chocar con otro servicio en marcha.
"""

import json
import os
import re
import socket
import subprocess
import sys
import tempfile
import textwrap
import time
import urllib.request
from pathlib import Path

from verificar_readme import README, cuerpo_de

WINDOWS = os.name == "nt"
PREGUNTA = "Que hace el cliente si hay un TimeoutError?"
FUENTE_ESPERADA = "cliente: reintentos"
OMITIR = ("source", ".venv\\", "git clone", "cd ")


def lineas_de_codigo(texto, clave, contiene=None):
    """Lineas de los bloques de la seccion `clave` (todos, en orden)."""
    cuerpo = cuerpo_de(texto, clave)
    lineas = []
    for bloque in cuerpo.split("```")[1::2]:
        lineas += [l.strip() for l in bloque.splitlines()[1:]]
    lineas = [l for l in lineas if l and not l.startswith("#")]
    if contiene is not None:
        lineas = [l for l in lineas if contiene in l]
    return lineas


def ejecutar(orden, carpeta, entorno):
    r = subprocess.run(
        orden, shell=True, cwd=carpeta, env=entorno, capture_output=True,
        text=True, encoding="utf-8", errors="replace",
    )
    salida = [l for l in (r.stdout + r.stderr).splitlines() if l.strip()]
    return r.returncode, (salida[-1][:110] if salida else "")


def carpeta_scripts(venv):
    """Donde el entorno virtual deja pip y uvicorn."""
    return venv / ("Scripts" if WINDOWS else "bin")


def detener(proceso):
    """Cierra el servicio y todo lo que arranco."""
    if WINDOWS:
        subprocess.run(["taskkill", "/F", "/T", "/PID", str(proceso.pid)], capture_output=True)
    else:
        proceso.terminate()
    proceso.wait()


def puerto_libre():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def pedir(puerto, ruta, cuerpo=None):
    datos = json.dumps(cuerpo).encode() if cuerpo else None
    peticion = urllib.request.Request(
        f"http://127.0.0.1:{puerto}{ruta}", data=datos, headers={"Content-Type": "application/json"}
    )
    with urllib.request.urlopen(peticion, timeout=5) as r:
        return json.load(r)


def esperar_salud(puerto):
    for _ in range(60):
        try:
            return pedir(puerto, "/salud")
        except OSError:
            time.sleep(0.5)
    return None


def paso(resultados, id_, nombre, ok, evidencia):
    resultados.append((id_, nombre, ok, evidencia))
    marca = "PASA " if ok else "FALLA"
    print(textwrap.fill(f"{marca} {id_} {nombre} -> {evidencia}", 70, subsequent_indent="    "))
    return ok


def recorrido(resultados):
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        clon = Path(tmp) / "proyecto"
        r = subprocess.run(
            ["git", "clone", "--quiet", ".", str(clon)], capture_output=True,
            text=True, encoding="utf-8", errors="replace",
        )
        archivos = subprocess.run(
            ["git", "ls-files"], cwd=clon, capture_output=True, text=True,
            encoding="utf-8", errors="replace",
        ).stdout.split()
        if not paso(resultados, "FRIO-1", "clon limpio", r.returncode == 0 and bool(archivos),
                    f"{len(archivos)} archivos llegan desde git"):
            return
        texto = (clon / README).read_text(encoding="utf-8")
        entorno = dict(os.environ)
        scripts = carpeta_scripts(clon / ".venv")
        entorno["PATH"] = f"{scripts}{os.pathsep}" + entorno["PATH"]
        for nombre in ("PYTHONPATH", "VIRTUAL_ENV", "GEMINI_API_KEY", "GOOGLE_API_KEY", "MODO_SERVICIO"):
            entorno.pop(nombre, None)
        entorno["PYTHONUTF8"] = "1"
        pasos = [l for l in lineas_de_codigo(texto, "instalacion") if not l.startswith(OMITIR)]
        if not pasos:
            paso(resultados, "FRIO-2", "instalacion", False, "el README no trae comandos de instalacion")
            return
        for orden in pasos:
            codigo, ultima = ejecutar(orden, clon, entorno)
            if codigo != 0:
                paso(resultados, "FRIO-2", "instalacion", False, f"{orden!r} termina con {codigo}: {ultima}")
                return
        paso(resultados, "FRIO-2", "instalacion", True, f"{len(pasos)} comandos del README terminaron bien")
        codigo, ultima = ejecutar("python -m pytest -q", clon, entorno)
        paso(resultados, "FRIO-3", "pruebas", codigo == 0, ultima)
        arranque = lineas_de_codigo(texto, "arrancar", "uvicorn")
        if not arranque:
            paso(resultados, "FRIO-4", "arranque", False, "el README no dice como arrancar sin Docker")
            return
        puerto = puerto_libre()
        orden = re.sub(r"--port \d+", f"--port {puerto}", arranque[0])
        servidor = subprocess.Popen(
            orden if WINDOWS else "exec " + orden, shell=True, cwd=clon, env=entorno,
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        )
        try:
            salud = esperar_salud(puerto)
            paso(resultados, "FRIO-4", "arranque", salud is not None,
                 f"/salud responde {salud}" if salud else "el servicio no respondio en 30 segundos")
            if salud:
                r = pedir(puerto, "/consulta", {"pregunta": PREGUNTA})
                paso(resultados, "FRIO-5", "consulta", FUENTE_ESPERADA in r.get("fuentes", []),
                     f"fuentes: {r.get('fuentes')}")
        finally:
            detener(servidor)


def main():
    resultados = []
    recorrido(resultados)
    cumplidas = sum(ok for _, _, ok, _ in resultados)
    print(f"\n{cumplidas} de {len(resultados)} pasos cumplidos")
    return 0 if resultados and all(ok for _, _, ok, _ in resultados) else 1


if __name__ == "__main__":
    sys.exit(main())
