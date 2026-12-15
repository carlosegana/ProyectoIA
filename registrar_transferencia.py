"""Escribe docs/prueba_transferencia.md desde transferencia.py. Autor: Carlos Egaña.

Uso:
    python registrar_transferencia.py             # resumen
    python registrar_transferencia.py --escribir  # escribe el registro
Se ejecuta desde la raiz del repositorio.
"""

import hashlib
import json
import sys
from pathlib import Path

import transferencia as t

REGISTRO = Path("docs/prueba_transferencia.md")


def huella():
    datos = {"lector": t.LECTOR, "pasadas": t.PASADAS, "observaciones": t.OBSERVACIONES}
    texto = json.dumps(datos, sort_keys=True, ensure_ascii=True)
    return hashlib.sha256(texto.encode("utf-8")).hexdigest()[:12]


def cumple(pasada):
    return (
        pasada["llego_a_respuesta"]
        and pasada["minutos"] <= t.META["minutos"]
        and pasada["preguntas_al_autor"] <= t.META["preguntas"]
    )


def resumen():
    if not t.PASADAS:
        return ["prueba pendiente: todavia no hay un lector real, no hay pasadas ni observaciones"]
    lineas = []
    for p in t.PASADAS:
        veredicto = "cumple la meta" if cumple(p) else "no cumple"
        lineas.append(f"pasada {p['numero']}: {p['minutos']} min, {p['preguntas_al_autor']} preguntas, {veredicto}")
    estados = [o["estado"] for o in t.OBSERVACIONES]
    resueltas = estados.count("resuelta")
    lineas.append(f"{len(estados)} observaciones: {resueltas} resueltas, {len(estados) - resueltas} declaradas")
    return lineas


def protocolo():
    lineas = [
        "## Como se hace",
        "",
        "Una persona que no conoce el proyecto lo pone en marcha con solo el README y `docs/api.md`.",
        "Antes de sentarla: `git status --short` sin cambios, `python generar_api_md.py --comprobar` y "
        "`python probar_en_frio.py` en verde.",
        "",
        "Reglas de la sesion:",
        "",
        "- La persona usa solo el README y `docs/api.md`, sin buscar en el codigo ni preguntar al autor.",
        "- El autor no habla, no senala la pantalla ni adelanta lo que sigue.",
        "- Si pasan dos minutos sin avance, el autor anota el momento y le dice que puede preguntar: esa "
        "pregunta se cuenta.",
        f"- Meta: llegar a la primera respuesta en {t.META['minutos']} minutos o menos y con "
        f"{t.META['preguntas']} preguntas al autor.",
        "- Se anota lo que ocurre, no lo que quiso decir el documento.",
        "",
        "Tareas, en este orden, cronometradas desde que clona el repositorio:",
        "",
        "| # | Tarea | Como sabe que termino |",
        "|---|-------|-----------------------|",
    ]
    lineas += [f"| {i} | {tarea} | {listo} |" for i, (tarea, listo) in enumerate(t.TAREAS, start=1)]
    lineas += [
        "",
        "Cada observacion se clasifica por su causa: `documentacion` (falta algo o esta mal: se corrige el "
        "documento), `entorno` (depende del equipo y era previsible: se agrega la alternativa), `expectativa` "
        "(esperaba algo que el proyecto nunca prometio: se aclara) y `producto` (no hace lo que una persona "
        "razonable esperaria: se declara en `docs/limitaciones.md`).",
        "",
    ]
    return lineas


def escribir_registro():
    lineas = ["# Prueba de transferencia", "", "Autor: Carlos Egaña.", ""]
    if not t.PASADAS:
        lineas += [
            "**Estado: PENDIENTE.** Todavia no la hizo ninguna persona distinta del autor, y por eso no hay "
            "pasadas ni observaciones. Este registro no se rellena con observaciones imaginadas: cuando exista "
            "un lector real se completa `transferencia.py` y se regenera este archivo con "
            "`python registrar_transferencia.py --escribir`.",
            "",
            "Lo que si se hizo antes de buscar a esa persona es el recorrido en frio del propio autor, en "
            "`docs/diario_de_friccion.md`. Es una fuente mas pobre: quien escribio el proyecto conoce atajos.",
            "",
        ]
    lineas += [f"Lector: {t.LECTOR or 'sin asignar'}", f"Huella del registro: {huella()}", ""]
    lineas += protocolo()
    lineas += ["## Pasadas", ""]
    if t.PASADAS:
        lineas += ["| Pasada | Minutos | Preguntas al autor | Resultado |", "|--------|---------|--------------------|-----------|"]
        for p in t.PASADAS:
            lineas.append(f"| {p['numero']} | {p['minutos']} | {p['preguntas_al_autor']} | {'cumple' if cumple(p) else 'no cumple'} |")
    else:
        lineas.append("Sin pasadas.")
    lineas += ["", "## Observaciones", ""]
    if t.OBSERVACIONES:
        lineas += [
            "| ID | Pasada | Momento | Que paso | Causa | Arreglo | Estado |",
            "|----|--------|---------|----------|-------|---------|--------|",
        ]
        for o in t.OBSERVACIONES:
            lineas.append(
                f"| {o['id']} | {o['pasada']} | {o['momento']} | {o['que_paso']} | {o['causa']} | {o['arreglo']} | {o['estado']} |"
            )
    else:
        lineas.append("Sin observaciones.")
    REGISTRO.parent.mkdir(exist_ok=True)
    REGISTRO.write_text("\n".join(lineas) + "\n", encoding="utf-8")


def main(argumentos):
    for linea in resumen():
        print(linea)
    if "--escribir" in argumentos:
        escribir_registro()
        print(f"registro escrito en {REGISTRO}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
