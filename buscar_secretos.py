"""Busca valores con forma de secreto en el repositorio y en la imagen. Autor: Carlos Egaña.

Uso (desde la raíz): python buscar_secretos.py [imagen]
Sin imagen se omite SEC-5. Los hallazgos se imprimen con el valor oculto.
Los valores de ejemplo conocidos (tu_api_key_aqui, clave-falsa...) no cuentan como secreto.
"""

import re
import subprocess
import sys
from pathlib import Path

CLAVE_GOOGLE = re.compile(r"AIza[0-9A-Za-z_\-]{35}|AQ\.[0-9A-Za-z_\-]{20,}")
NOMBRE = r"(?<![A-Za-z0-9_])[A-Z][A-Z0-9_]*(?:KEY|TOKEN|SECRET|PASSWORD)\b"
NOMBRE_SECRETO = re.compile(NOMBRE)
ASIGNACION = re.compile(NOMBRE + r"""\s*[=:]\s*['"]?([^\s'"$<{#][^\s'"]{3,})""")
ASIGNACION_PY = re.compile(NOMBRE + r"""\s*=\s*['"]([^'"\s]{4,})['"]""")
EJEMPLOS = ("tu_api_key", "falsa", "ejemplo", "prueba", "dummy", "xxxx", "changeme", "abc123", "secreta")
OMITIR = {".env", "buscar_secretos.py"}
EXTENSIONES_BINARIAS = {".png", ".jpg", ".jpeg", ".gif", ".pdf", ".pyc", ".sqlite3", ".bin", ".ico"}


def ocultar(valor):
    return valor[:3] + "***"


def es_ejemplo(valor):
    return any(e in valor.lower() for e in EJEMPLOS)


def git(*args):
    r = subprocess.run(["git", *args], capture_output=True, text=True)
    return r.returncode, r.stdout.strip()


def docker_salida(*args):
    r = subprocess.run(["docker", *args], capture_output=True, text=True)
    return r.returncode, r.stdout.strip()


def archivos():
    _, listado = git("ls-files", "-co", "--exclude-standard")
    for nombre in listado.splitlines():
        ruta = Path(nombre)
        if ruta.name in OMITIR or ruta.suffix in EXTENSIONES_BINARIAS or not ruta.is_file():
            continue
        yield ruta


def hallazgos_en_texto(texto, es_python):
    regla = ASIGNACION_PY if es_python else ASIGNACION
    encontrados = []
    for n, linea in enumerate(texto.splitlines(), start=1):
        for m in CLAVE_GOOGLE.finditer(linea):
            encontrados.append((n, ocultar(m.group())))
        for m in regla.finditer(linea):
            if not es_ejemplo(m.group(1)):
                encontrados.append((n, "valor " + ocultar(m.group(1))))
    return encontrados


def buscar_en_archivos():
    hallazgos = []
    for ruta in archivos():
        texto = ruta.read_text(encoding="utf-8", errors="ignore")
        for n, detalle in hallazgos_en_texto(texto, ruta.suffix == ".py"):
            hallazgos.append(f"{ruta}:{n} {detalle}")
    return hallazgos


def archivos_limpios():
    hallazgos = buscar_en_archivos()
    if hallazgos:
        return False, f"{len(hallazgos)} hallazgos: {hallazgos[:3]}"
    return True, "ningun valor con forma de secreto"


def env_ignorado():
    codigo, _ = git("check-ignore", "-q", ".env")
    return codigo == 0, ".env figura en .gitignore"


def env_no_versionado():
    _, listado = git("ls-files", ".env")
    return listado == "", "git no sigue el archivo .env"


def ejemplo_sin_valores():
    ruta = Path(".env.example")
    if not ruta.exists():
        return False, "no existe .env.example"
    con_valor = []
    for linea in ruta.read_text(encoding="utf-8").splitlines():
        nombre, _, valor = linea.partition("=")
        if NOMBRE_SECRETO.fullmatch(nombre.strip()) and valor.strip() and not es_ejemplo(valor):
            con_valor.append(nombre)
    if con_valor:
        return False, f"secretos con valor: {con_valor}"
    return True, ".env.example existe y no trae secretos"


def imagen_limpia():
    if len(sys.argv) < 2:
        return True, "sin imagen indicada: no se reviso"
    imagen = sys.argv[1]
    codigo, entorno = docker_salida("image", "inspect", "-f", "{{range .Config.Env}}{{println .}}{{end}}", imagen)
    if codigo != 0:
        return False, f"no se pudo inspeccionar {imagen}"
    _, historial = docker_salida("history", "--no-trunc", "--format", "{{.CreatedBy}}", imagen)
    sospechosos = []
    for linea in (entorno + "\n" + historial).splitlines():
        m = ASIGNACION.search(linea)
        if m and not es_ejemplo(m.group(1)):
            sospechosos.append(ocultar(m.group(1)))
    if sospechosos:
        return False, f"{imagen} guarda {len(sospechosos)} valores"
    return True, f"{imagen} no guarda valores de secretos"


COMPROBACIONES = [
    ("SEC-1", "archivos sin secretos", archivos_limpios),
    ("SEC-2", ".env ignorado por git", env_ignorado),
    ("SEC-3", ".env fuera del repositorio", env_no_versionado),
    ("SEC-4", ".env.example sin secretos", ejemplo_sin_valores),
    ("SEC-5", "imagen sin secretos", imagen_limpia),
]


def ejecutar():
    cumplidas = 0
    for id_, descripcion, prueba in COMPROBACIONES:
        ok, evidencia = prueba()
        print(f"{'PASA ' if ok else 'FALLA'} {id_} {descripcion} -> {evidencia}")
        cumplidas += 1 if ok else 0
    total = len(COMPROBACIONES)
    print(f"\n{cumplidas} de {total} comprobaciones cumplidas")
    return cumplidas == total


if __name__ == "__main__":
    sys.exit(0 if ejecutar() else 1)
