"""
Revisión rápida, sin API, de lo básico del flujo RAG: que exista el índice y
que no se suba al repositorio.

Autor: Carlos Egaña
"""

import os

from indexar_corpus import CARPETA_VECTORSTORE


def preflight_check(persist_directory=CARPETA_VECTORSTORE, gitignore_path=".gitignore"):
    """Devuelve la lista de problemas encontrados (vacía si todo está en orden)."""
    problemas = []
    nombre_carpeta = os.path.basename(os.path.normpath(persist_directory))

    if not os.path.isdir(persist_directory):
        problemas.append(f"{persist_directory} no existe: corriste la indexación?")

    if os.path.exists(gitignore_path):
        with open(gitignore_path, encoding="utf-8") as archivo:
            lineas = [linea.strip().rstrip("/") for linea in archivo]
        if nombre_carpeta not in lineas:
            problemas.append(f"{nombre_carpeta}/ no está en {gitignore_path}")
    else:
        problemas.append(f"no existe {gitignore_path} en este proyecto")

    return problemas


if __name__ == "__main__":
    problemas = preflight_check()
    if problemas:
        print("Preflight con problemas:")
        for problema in problemas:
            print(" -", problema)
        raise SystemExit(1)
    print("Preflight OK: la carpeta del índice existe y está en .gitignore")
