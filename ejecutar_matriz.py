"""Ejecuta una Matriz de Pruebas y deja el resultado en un registro. Autor: Carlos Egaña.

Uso:
    python ejecutar_matriz.py [--matriz matriz_pruebas] [--url http://127.0.0.1:8000] [--escribir]

Sin --url usa la aplicación en memoria (TestClient) en modo simulado: no necesita servicio, red
ni clave, y no llama nunca a Gemini. Claves de "esperado": estado, contiene, no_contiene, fuentes
(lista exacta), fuentes_minimo (cantidad mínima) y campos (claves exactas del JSON).
"""

import hashlib
import importlib
import json
import os
import sys
import time
from datetime import date
from pathlib import Path

CLASIFICACIONES = ("defecto", "expectativa", "limitacion", "entorno")


def cargar(nombre="matriz_pruebas"):
    """Importa el módulo que define MATRIZ."""
    return importlib.import_module(nombre).MATRIZ


def registro_de(nombre):
    return Path("docs") / f"{nombre}.md"


def abrir_cliente(url=None):
    """Devuelve un cliente con .request(), por red o en memoria (siempre en modo simulado)."""
    if url:
        import httpx2

        return httpx2.Client(base_url=url, timeout=30)
    os.environ["MODO_SERVICIO"] = "simulado"
    import logging

    import logging_rag
    from fastapi.testclient import TestClient

    from servicio import logica
    from servicio.main import app

    logica.reiniciar()
    logging_rag.logger.handlers = [logging.NullHandler()]  # sin el ruido de los eventos JSON por consola
    return TestClient(app)


def motivos_de_falla(esperado, respuesta):
    """Devuelve por qué no se cumple lo esperado (lista vacía: cumple)."""
    motivos = []
    if respuesta.status_code != esperado["estado"]:
        motivos.append(f"estado {respuesta.status_code}, se esperaba {esperado['estado']}")
    for texto in esperado.get("contiene", []):
        if texto not in respuesta.text:
            motivos.append(f"falta {texto!r}")
    for texto in esperado.get("no_contiene", []):
        if texto in respuesta.text:
            motivos.append(f"no debia aparecer {texto!r}")
    try:
        datos = respuesta.json()
    except ValueError:
        datos = None
    if "fuentes" in esperado:
        fuentes = datos.get("fuentes") if isinstance(datos, dict) else None
        if fuentes != esperado["fuentes"]:
            motivos.append(f"fuentes {fuentes}, se esperaba {esperado['fuentes']}")
    if "fuentes_minimo" in esperado:
        fuentes = datos.get("fuentes") if isinstance(datos, dict) else None
        if not isinstance(fuentes, list) or len(fuentes) < esperado["fuentes_minimo"]:
            motivos.append(f"fuentes {fuentes}, se esperaban al menos {esperado['fuentes_minimo']}")
    if "campos" in esperado:
        campos = sorted(datos) if isinstance(datos, dict) else None
        if campos != sorted(esperado["campos"]):
            motivos.append(f"campos {campos}, se esperaba {sorted(esperado['campos'])}")
    return motivos


def ejecutar(cliente, matriz):
    """Ejecuta cada escenario y devuelve su resultado."""
    resultados = []
    for e in matriz:
        p = e["peticion"]
        inicio = time.perf_counter()
        try:
            r = cliente.request(p["metodo"], p["ruta"], json=p.get("json"))
            motivos = motivos_de_falla(e["esperado"], r)
            estado = r.status_code
        except Exception as error:  # falló el entorno, no el servicio
            motivos = [f"sin respuesta: {type(error).__name__}"]
            estado = 0
        ms = round((time.perf_counter() - inicio) * 1000)
        resultados.append({
            "id": e["id"], "tipo": e["tipo"], "estado": estado, "ms": ms,
            "resultado": "PASA" if not motivos else "FALLA", "motivos": motivos,
            "hallazgo": e.get("hallazgo"),
        })
    return resultados


def huella(matriz):
    """Identifica la matriz: cambia si cambia cualquier escenario."""
    texto = json.dumps(matriz, sort_keys=True, ensure_ascii=True)
    return hashlib.sha256(texto.encode()).hexdigest()[:12]


def resumen(resultados):
    pasan = sum(1 for r in resultados if r["resultado"] == "PASA")
    return pasan, len(resultados)


def imprimir(resultados):
    for r in resultados:
        print(f"{r['resultado']:5} {r['id']} {r['tipo']:8} {r['estado']:3} {r['ms']:4} ms")
        for motivo in r["motivos"]:
            print(f"      -> {motivo}")
    pasan, total = resumen(resultados)
    print(f"\nEscenarios: {pasan} de {total} cumplidos")


def describir_peticion(p):
    cuerpo = ""
    if "json" in p:
        cuerpo = " " + json.dumps(p["json"], ensure_ascii=False)
    texto = f"{p['metodo']} {p['ruta']}{cuerpo}"
    return texto if len(texto) <= 60 else texto[:57] + "..."


def describir_esperado(e):
    partes = [str(e["estado"])]
    for texto in e.get("contiene", []):
        partes.append(f"contiene {texto!r}")
    if "fuentes" in e:
        partes.append(f"fuentes {e['fuentes']}")
    if "fuentes_minimo" in e:
        partes.append(f"al menos {e['fuentes_minimo']} fuente(s)")
    return "; ".join(partes)


def escribir_registro(resultados, matriz, ruta):
    pasan, total = resumen(resultados)
    por_id = {e["id"]: e for e in matriz}
    lineas = [
        "# Matriz de Pruebas", "",
        f"Fecha: {date.today().isoformat()}",
        f"Huella de la matriz: {huella(matriz)}",
        f"Escenarios: {pasan} de {total} cumplidos", "",
        "| ID | Tipo | Escenario | Peticion | Esperado | Cubre | Resultado | Hallazgo |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for r in resultados:
        e, h = por_id[r["id"]], r["hallazgo"]
        hallazgo = f"{h['clasificacion']}: {h['decision']}" if h else ""
        peticion = describir_peticion(e["peticion"]).replace("|", "\\|")
        lineas.append(
            f"| {r['id']} | {r['tipo']} | {e['escenario']} | `{peticion}` "
            f"| {describir_esperado(e['esperado'])} | {', '.join(e['cubre'])} "
            f"| {r['resultado']} | {hallazgo} |"
        )
    ruta.parent.mkdir(exist_ok=True)
    ruta.write_text("\n".join(lineas) + "\n", encoding="utf-8")


def valor(argumentos, opcion, por_omision=None):
    if opcion in argumentos:
        return argumentos[argumentos.index(opcion) + 1]
    return por_omision


def main(argumentos):
    nombre = valor(argumentos, "--matriz", "matriz_pruebas")
    matriz = cargar(nombre)
    cliente = abrir_cliente(valor(argumentos, "--url"))
    resultados = ejecutar(cliente, matriz)
    imprimir(resultados)
    if "--escribir" in argumentos:
        ruta = registro_de(nombre)
        escribir_registro(resultados, matriz, ruta)
        print(f"Registro escrito en {ruta}")
    pasan, total = resumen(resultados)
    return 0 if pasan == total else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
