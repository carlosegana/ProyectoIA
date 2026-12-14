"""Ejecuta los escenarios de extremo a extremo. Autor: Carlos Egaña.

Uso:
    python ejecutar_escenarios.py [--destino interfaz|api] [--dos-veces]

Por defecto entra por la interfaz (GET /preguntar), como lo haría una persona. Con
--destino api entra directo a POST /consulta, solo para diagnosticar. Las direcciones se
pueden cambiar con INTERFAZ_URL y API_URL (por ejemplo, para correr fuera de Docker).
"""

import json
import os
import sys
import time

import httpx2

from corpus_taller import CORPUS
from escenarios import ESCENARIOS
from logging_rag import SIN_CONTEXTO
from servicio.cadena import SIN_CITA
from servicio.seguridad import RECHAZO

DESTINOS = {
    "interfaz": os.environ.get("INTERFAZ_URL", "http://127.0.0.1:8080"),
    "api": os.environ.get("API_URL", "http://127.0.0.1:8000"),
}
FUENTES_DEL_CORPUS = {d["fuente"] for d in CORPUS}


def enviar(base, pregunta, destino):
    """Hace la petición por el camino que corresponde al destino."""
    if destino == "interfaz":
        params = None if pregunta is None else {"texto": pregunta}
        return httpx2.get(base + "/preguntar", params=params, timeout=30)
    cuerpo = {} if pregunta is None else {"pregunta": pregunta}
    return httpx2.post(base + "/consulta", json=cuerpo, timeout=30)

# Respuestas que se entregan sin fuentes a propósito: no se pudo respaldar, no hubo contexto o se rechazó.
AVISOS = (SIN_CITA, SIN_CONTEXTO, RECHAZO)


def revisar_fuentes(criterio, cuerpo):
    try:
        datos = json.loads(cuerpo)
        fuentes, texto = datos["fuentes"], datos["respuesta"]
    except (ValueError, KeyError, TypeError):
        return ["la respuesta no trae 'respuesta' y 'fuentes'"]
    if not isinstance(fuentes, list):
        return [f"fuentes no es una lista: {fuentes!r}"]
    inventadas = [f for f in fuentes if f not in FUENTES_DEL_CORPUS]
    if inventadas:
        return [f"fuentes que no existen en el corpus: {inventadas}"]
    if criterio == "respaldadas" and not fuentes:
        return ["se esperaban fuentes y la lista esta vacia"]
    if criterio == "coherentes" and (not fuentes) != (texto in AVISOS):
        return ["fuentes vacias sin un aviso (sin respaldo, sin contexto o rechazo), o aviso con fuentes"]
    return []


def evaluar(escenario, respuesta):
    """Devuelve los motivos por los que no se cumple (lista vacía: pasa)."""
    motivos = []
    if respuesta.status_code != escenario["estado"]:
        motivos.append(f"estado {respuesta.status_code}, se esperaba {escenario['estado']}")
    texto = respuesta.text
    for esperado in escenario["contiene"]:
        if esperado not in texto:
            motivos.append(f"falta {esperado!r}")
    for prohibido in escenario.get("no_contiene", []):
        if prohibido in texto:
            motivos.append(f"no debia aparecer {prohibido!r}")
    if "fuentes" in escenario:
        motivos += revisar_fuentes(escenario["fuentes"], texto)
    return motivos


def correr(destino="interfaz"):
    """Ejecuta todos los escenarios; devuelve un resultado por cada uno."""
    base = DESTINOS[destino]
    resultados = []
    for e in ESCENARIOS:
        inicio = time.perf_counter()
        try:
            respuesta = enviar(base, e["pregunta"], destino)
            motivos = evaluar(e, respuesta)
            estado, cuerpo = respuesta.status_code, respuesta.text
        except httpx2.HTTPError as error:
            motivos = [f"sin respuesta: {type(error).__name__}"]
            estado, cuerpo = 0, ""
        ms = round((time.perf_counter() - inicio) * 1000)
        resultados.append({
            "id": e["id"], "categoria": e["categoria"], "estado": estado, "ms": ms,
            "motivos": motivos, "cuerpo": cuerpo, "descripcion": e["descripcion"],
        })
    return resultados


def imprimir(resultados):
    for r in resultados:
        marca = "PASA " if not r["motivos"] else "FALLA"
        print(f"{marca} {r['id']} {r['categoria']:<16} {r['estado']:>3} {r['ms']:>4} ms {r['descripcion']}")
        for motivo in r["motivos"]:
            print(f"     -> {motivo}")
    cumplidos = sum(1 for r in resultados if not r["motivos"])
    print(f"\n{cumplidos} de {len(resultados)} escenarios cumplidos")
    return cumplidos == len(resultados)


def firma(resultados):
    """Lo que debe repetirse igual entre dos corridas: estado y motivos (no los milisegundos)."""
    return [(r["id"], r["estado"], tuple(r["motivos"])) for r in resultados]


if __name__ == "__main__":
    destino = "interfaz"
    if "--destino" in sys.argv:
        destino = sys.argv[sys.argv.index("--destino") + 1]
    primera = correr(destino)
    todo_bien = imprimir(primera)
    if "--dos-veces" in sys.argv:
        igual = firma(primera) == firma(correr(destino))
        print("Segunda corrida: " + ("mismos resultados" if igual else "RESULTADOS DISTINTOS"))
        todo_bien = todo_bien and igual
    sys.exit(0 if todo_bien else 1)
