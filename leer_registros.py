"""
Resume registros_latencia_costo.jsonl: una línea por corrida.

Autor: Carlos Egaña
"""

import json
import sys

from registro_rag import ARCHIVO_REGISTROS


def leer_registros(ruta=ARCHIVO_REGISTROS):
    with open(ruta, encoding="utf-8") as archivo:
        return [json.loads(linea) for linea in archivo if linea.strip()]


def resumir(registro):
    tokens = registro["tokens"]
    entrada = tokens["input_tokens"] if tokens else None
    return f"k={registro['k']} input_tokens={entrada} total={registro['tiempo_total_ms']} ms {registro['pregunta'][:35]}"


if __name__ == "__main__":
    try:
        for registro in leer_registros():
            print(resumir(registro))
    except FileNotFoundError:
        raise SystemExit("Todavía no hay registros. Ejecuta primero: python registro_rag.py")
