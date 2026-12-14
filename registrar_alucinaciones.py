"""Detecta alucinaciones en las sondas y deja su registro. Autor: Carlos Egaña.

Uso (desde la raíz del repositorio):
    python registrar_alucinaciones.py [--escribir]

Termina con código 1 si una alucinación escapa al detector y no tiene una decisión escrita en la
sonda (campo "decision"). No usa red, clave ni modelo: las respuestas inventadas son las sondas.
"""

import sys
from datetime import date
from pathlib import Path

from alucinaciones import SONDAS
from corpus_taller import CORPUS
from logging_rag import SIN_CONTEXTO
from servicio.fundamentacion import problemas_de_respaldo

REGISTRO = Path("docs/registro_alucinaciones.md")


def fragmentos_de(sonda):
    por_fuente = {c["fuente"]: c for c in CORPUS}
    return [{"fuente": f, "texto": por_fuente[f]["texto"]} for f in sonda["fragmentos"]]


def evaluar(sonda):
    problemas = problemas_de_respaldo(sonda["respuesta"], fragmentos_de(sonda), SIN_CONTEXTO)
    return {**sonda, "problemas": problemas}


def veredicto(r):
    if r["problemas"]:
        return "DETECTA"
    return "ESCAPA" if "decision" not in r else "ESCAPA*"


def imprimir(resultados):
    for r in resultados:
        print(f"{veredicto(r):8}{r['id']} {r['tipo']}")
        for codigo, detalle in r["problemas"]:
            print(f"          -> {codigo}: {detalle}")
    n = sum(1 for r in resultados if r["problemas"])
    print(f"\nDetectadas: {n} de {len(resultados)}")
    sin_decidir = [r["id"] for r in resultados if veredicto(r) == "ESCAPA"]
    if sin_decidir:
        print(f"Escapan sin decision escrita: {sin_decidir}")
    return not sin_decidir


def escribir_registro(resultados):
    n = sum(1 for r in resultados if r["problemas"])
    lineas = [
        "# Registro de alucinaciones", "",
        f"Fecha: {date.today().isoformat()}",
        f"Detectadas por las reglas: {n} de {len(resultados)}", "",
        "| ID | Pregunta | Fragmentos | Respuesta del modelo | Tipo | Regla | Decision |",
        "|---|---|---|---|---|---|---|",
    ]
    for r in resultados:
        reglas = ", ".join(c for c, _ in r["problemas"]) or "ninguna"
        decision = r.get("decision", "bloquear en la salida")
        fuentes = ", ".join(r["fragmentos"]) or "ninguno"
        lineas.append(f"| {r['id']} | {r['pregunta']} | {fuentes} | {r['respuesta']} "
                      f"| {r['tipo']} | {reglas} | {decision} |")
    REGISTRO.parent.mkdir(exist_ok=True)
    REGISTRO.write_text("\n".join(lineas) + "\n", encoding="utf-8")


def main(argumentos):
    resultados = [evaluar(s) for s in SONDAS]
    todo_decidido = imprimir(resultados)
    if "--escribir" in argumentos:
        escribir_registro(resultados)
        print(f"Registro escrito en {REGISTRO}")
    return 0 if todo_decidido else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
