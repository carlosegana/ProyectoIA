"""Calcula el puntaje del Gate 3 con la evidencia del proyecto. Autor: Carlos Egaña.

Uso:
    python verificar_gate3.py                   # sin servicios ni Docker: provisional
    python verificar_gate3.py --con-servicios   # levanta la API y la interfaz con uvicorn
    python verificar_gate3.py --con-docker      # tambien lo que vive en los contenedores
    python verificar_gate3.py --escribir        # guarda docs/gate3.md
Se ejecuta desde la raiz del repositorio. Parte con los puertos 8000 y 8080 libres: la prueba
en frio y la demo necesitan el 8000. Con --con-docker el propio verificador maneja los
contenedores: la fuente "stack" levanta y apaga la solucion, y se vuelve a levantar para
"ejecucion" y "registro". Con --con-servicios levanta dos procesos uvicorn para esas dos
fuentes. Al terminar deja todo apagado.
"""

import datetime
import hashlib
import json
import os
import re
import subprocess
import sys
import textwrap
from pathlib import Path

from rubrica_gate3 import (
    CRITERIOS, ENTREGABLES, NO_COMPENSABLES, UMBRAL,
)

INFORME = Path("docs/gate3.md")
TOPE_DE_UNA_FUENTE = 300
TOPES = {"frio": 900}
PY = sys.executable
IA = [
    "tests/parciales/" + n for n in (
        "test_modelo.py", "test_fundamentacion.py", "test_recuperar.py",
        "test_prompt.py", "test_consulta.py", "test_empaquetar.py",
        "test_filtro.py", "test_defensas.py",
    )
]
# fuente -> (orden, que necesita)
# "docker": solo con --con-docker; "servicios": con --con-docker o --con-servicios.
FUENTES = {
    "ficha": ([PY, "verificar_ficha_completa.py"], None),
    "decisiones": ([PY, "verificar_decisiones.py"], None),
    "frio": ([PY, "probar_en_frio.py"], None),
    "demo": ([PY, "ensayo_demo.py"], None),
    "respaldo": ([PY, "ensayo_demo.py", "--comprobar"], None),
    "mitigaciones": ([PY, "verificar_mitigaciones.py"], None),
    "ia": ([PY, "-m", "pytest", "-q", *IA], None),
    "servicio": ([PY, "verificar_servicio.py"], None),
    "api_md": ([PY, "generar_api_md.py", "--comprobar"], None),
    "dockerfile": ([PY, "verificar_dockerfile.py"], None),
    "compose": ([PY, "verificar_entrega.py"], None),
    "pytest": ([PY, "-m", "pytest", "-q"], None),
    "matriz": ([PY, "verificar_matriz.py"], None),
    "parciales": ([PY, "verificar_parciales.py"], None),
    "riesgos": ([PY, "verificar_riesgos.py"], None),
    "secretos": ([PY, "buscar_secretos.py"], None),
    "readme": ([PY, "verificar_readme.py"], None),
    "transferencia": ([PY, "verificar_transferencia.py"], None),
    "guion": ([PY, "medir_guion.py"], None),
    "stack": ([PY, "verificar_stack.py"], "docker"),
    "ejecucion": ([PY, "verificar_ejecucion.py"], "servicios"),
    "registro": ([PY, "verificar_registro.py"], "servicios"),
}
LIMITES_DEL_INFORME = [
    "Que la presentacion se haya construido: solo se mide el guion.",
    "Que el tiempo de la demo sea el de una persona real: es una "
    "estimacion con 130 palabras por minuto y 8 segundos por paso.",
    "Que los criterios no compensables sean los definitivos: son una "
    "propuesta del equipo de diseno instruccional que el validador "
    "debe confirmar.",
    "Lo que solo confirma el evaluador (ver la seccion anterior).",
    "Lo que viva en los contenedores, si el modo no fue con Docker.",
    "La calidad de las respuestas con Gemini real: todo se ejecuta con el "
    "modelo simulado, que siempre responde lo mismo (D-02, LIM-01).",
    "La prueba de transferencia con otra persona: sigue pendiente y por eso "
    "la fuente transferencia no cumple (docs/prueba_transferencia.md).",
    "La revision cruzada con una persona real (docs/verificacion_cruzada.md).",
]
CUMPLIDAS = re.compile(
    r"(\d+) de (\d+) (?:comprobaciones|reglas|pasos)"
)


def cifras_de_pytest(salida):
    cuentas = {}
    for clave in ("passed", "failed", "error"):
        hallados = re.findall(rf"(\d+) {clave}", salida)
        cuentas[clave] = sum(int(n) for n in hallados)
    return cuentas["passed"], sum(cuentas.values())


def leer_cifras(salida, codigo, es_pytest=False):
    """(cumplidas, total) de lo que imprime un verificador."""
    if es_pytest:
        cumplidas, total = cifras_de_pytest(salida)
        if total:
            return cumplidas, total
    vistas = CUMPLIDAS.findall(salida)
    if vistas:
        cumplidas, total = map(int, vistas[-1])
        if codigo != 0 and cumplidas == total:
            total += 1  # algo fallo despues de la cuenta
        return cumplidas, total
    return (1, 1) if codigo == 0 else (0, 1)


def primera_causa(salida, codigo):
    """La primera linea que explica un fallo, ya sin sangrias."""
    lineas = salida.splitlines()
    for i, linea in enumerate(lineas):
        if linea.startswith(("FALLA", "FAILED")):
            causa = [linea.split(" ", 1)[1].strip()]
            for siguiente in lineas[i + 1:]:
                if not siguiente.startswith(" "):
                    break
                causa.append(siguiente.strip())
            return " ".join(causa)
    utiles = [l.strip() for l in lineas if l.strip()]
    return utiles[-1] if codigo != 0 and utiles else ""


def correr_fuente(nombre):
    """(cumplidas, total, causa del primer fallo o cadena vacia)."""
    orden, _ = FUENTES[nombre]
    tope = TOPES.get(nombre, TOPE_DE_UNA_FUENTE)
    try:
        r = subprocess.run(
            orden, capture_output=True, text=True, encoding="utf-8",
            errors="replace", env={**os.environ, "PYTHONUTF8": "1"},
            timeout=tope,
        )
    except subprocess.TimeoutExpired:
        return 0, 1, f"tardo mas de {tope} s"
    salida = r.stdout + r.stderr
    cumplidas, total = leer_cifras(
        salida, r.returncode, "pytest" in orden
    )
    causa = primera_causa(salida, r.returncode)
    return cumplidas, total, causa if cumplidas != total else ""


def puntuar(resultados):
    """[(criterio, puntos, evidencia)] con la media por fuente."""
    filas = []
    for c in CRITERIOS:
        usadas = [f for f in c["fuentes"] if f in resultados]
        if not usadas:
            filas.append((c, 0.0, "sin evidencia"))
            continue
        fracciones = [
            resultados[f][0] / resultados[f][1] for f in usadas
        ]
        puntos = c["peso"] * sum(fracciones) / len(fracciones)
        evidencia = ", ".join(
            f"{f} {resultados[f][0]}/{resultados[f][1]}"
            for f in usadas
        )
        filas.append((c, puntos, evidencia))
    return filas


def no_compensables_que_fallan(resultados):
    fallan = []
    for nc in NO_COMPENSABLES:
        if not nc["fuentes"]:
            continue  # solo lo confirma el evaluador
        usadas = [f for f in nc["fuentes"] if f in resultados]
        rotas = [
            f for f in usadas if resultados[f][0] != resultados[f][1]
        ]
        if not usadas:
            fallan.append((nc, "sin evidencia"))
        elif rotas:
            fallan.append((nc, "falla " + ", ".join(rotas)))
    return fallan


def decidir(puntaje, fallan, omitidas):
    if fallan:
        return "NO APRUEBA", "un criterio no compensable falla"
    if puntaje < UMBRAL:
        return "NO APRUEBA", f"el puntaje no llega a {UMBRAL}"
    if omitidas:
        return "PROVISIONAL", (
            "faltan las comprobaciones con Docker o con servicios: "
            + ", ".join(omitidas)
        )
    return "APRUEBA", f"puntaje de al menos {UMBRAL} y nada que falle"


def nota(puntaje):
    """Nota de 1,0 a 7,0 con 60 % de exigencia: UMBRAL puntos dan 4,0."""
    if puntaje < UMBRAL:
        return 1.0 + 3.0 * puntaje / UMBRAL
    return 4.0 + 3.0 * (puntaje - UMBRAL) / (100 - UMBRAL)


def confirma_el_evaluador():
    """[(id, que confirma)] de lo que ningun programa puede comprobar."""
    return [
        (nc["id"], nc["evaluador"])
        for nc in NO_COMPENSABLES if "evaluador" in nc
    ]


def entregables_que_faltan():
    faltan = []
    for nombre, archivos in ENTREGABLES:
        ausentes = [a for a in archivos if not Path(a).is_file()]
        if ausentes:
            faltan.append((nombre, ausentes))
    return faltan


def huella(resultados):
    texto = json.dumps(resultados, sort_keys=True)
    return hashlib.sha256(texto.encode()).hexdigest()[:12]


def informe(modo, resultados, filas, puntaje, fallan, veredicto):
    rotos = {nc["id"]: motivo for nc, motivo in fallan}
    lineas = [
        "# Informe del Gate 3", "",
        "Autor: Carlos Egaña.", "",
        f"Fecha: {datetime.date.today().isoformat()}",
        f"Modo: {modo}",
        f"Huella de la evidencia: {huella(resultados)}",
        f"Puntaje: {puntaje:.1f} de 100 (umbral {UMBRAL})",
        f"Nota: {nota(puntaje):.1f} (escala 1 a 7; {UMBRAL} puntos "
        "dan 4.0)",
        f"Resultado: {veredicto[0]}", "",
        "## Criterios", "",
        "| ID | Criterio | Peso | Puntos | Evidencia |",
        "|----|----------|------|--------|-----------|",
    ]
    for c, puntos, evidencia in filas:
        lineas.append(
            f"| {c['id']} | {c['nombre']} | {c['peso']} | "
            f"{puntos:.1f} | {evidencia} |"
        )
    lineas += [
        "", "## No compensables", "",
        "| ID | Criterio | Estado |",
        "|----|----------|--------|",
    ]
    for nc in NO_COMPENSABLES:
        sin_programa = "cumple" if nc["fuentes"] else "lo confirma el evaluador"
        sin_correr = [f for f in nc["fuentes"] if f not in resultados]
        if sin_correr:
            sin_programa = ("cumple lo ejecutado; falta comprobar "
                            + ", ".join(sin_correr))
        estado = rotos.get(nc["id"], sin_programa)
        lineas.append(f"| {nc['id']} | {nc['nombre']} | {estado} |")
    lineas += [
        "", "## Lo que confirma el evaluador", "",
        "| ID | Que confirma |",
        "|----|--------------|",
    ]
    for id_, que in confirma_el_evaluador():
        lineas.append(f"| {id_} | {que} |")
    omitidas = [f for f in FUENTES if f not in resultados]
    lineas += ["", "## Fuentes que no se ejecutaron", ""]
    if omitidas:
        lineas += [f"- {f}" for f in omitidas]
    else:
        lineas.append("Ninguna: se ejecutaron todas.")
    lineas += [
        "", "## Entregables", "",
        "| Entregable | Archivos |",
        "|------------|----------|",
    ]
    for nombre, archivos in ENTREGABLES:
        lineas.append(f"| {nombre} | {', '.join(archivos)} |")
    lineas += ["", "## Lo que este informe no demuestra", ""]
    lineas += [f"- {limite}" for limite in LIMITES_DEL_INFORME]
    return "\n".join(lineas) + "\n"


def imprimir(marca, nombre, detalle):
    linea = f"{marca} {nombre} {detalle}"
    print(textwrap.fill(linea, 70, subsequent_indent="  "))


def bajar():
    subprocess.run(
        ["docker", "compose", "down"], capture_output=True,
        text=True, encoding="utf-8", errors="replace",
    )


def levantar():
    """Vuelve a levantar la solucion; devuelve la causa si no pudo."""
    r = subprocess.run(
        ["docker", "compose", "up", "-d", "--build", "--wait",
         "--wait-timeout", "120"],
        capture_output=True, text=True, encoding="utf-8",
        errors="replace",
    )
    if r.returncode == 0:
        return ""
    lineas = [x for x in (r.stdout + r.stderr).splitlines() if x.strip()]
    return lineas[-1][:150] if lineas else "sin mensaje"


def levantar_local():
    """API (8000) e interfaz (8080) con uvicorn; devuelve los procesos."""
    import time

    import ensayo_demo

    procesos = []
    for modulo, puerto, extra in (
        ("servicio.main:app", 8000, {"MODO_SERVICIO": "simulado"}),
        ("interfaz.main:app", 8080,
         {"API_URL": "http://127.0.0.1:8000"}),
    ):
        entorno = {**os.environ, **extra}
        entorno.pop("GEMINI_API_KEY", None)
        orden = (f'"{PY}" -m uvicorn {modulo} --host 127.0.0.1 '
                 f"--port {puerto}")
        proceso = subprocess.Popen(
            orden if ensayo_demo.WINDOWS else "exec " + orden,
            shell=True, env=entorno,
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        )
        procesos.append(proceso)
        for _ in range(80):
            try:
                ensayo_demo.pedir(
                    puerto, {"metodo": "GET", "ruta": "/salud"}
                )
                break
            except OSError:
                time.sleep(0.5)
    return procesos


def bajar_local(procesos):
    import ensayo_demo

    for p in procesos:
        ensayo_demo.detener(p)


def correr_todas(modo):
    """modo: 'sin', 'servicios' o 'docker'."""
    resultados, omitidas = {}, []
    if modo == "docker":
        bajar()
    procesos = []
    try:
        _correr(modo, resultados, omitidas, procesos)
    finally:
        if modo == "docker":
            bajar()
        bajar_local(procesos)
    return resultados, omitidas


def _puede(necesita, modo):
    if necesita is None:
        return True
    if necesita == "docker":
        return modo == "docker"
    return modo in ("docker", "servicios")


def _correr(modo, resultados, omitidas, procesos):
    for nombre, (_, necesita) in FUENTES.items():
        if not _puede(necesita, modo):
            omitidas.append(nombre)
            imprimir("OMITE", nombre, "-> requiere Docker o servicios")
            continue
        if necesita == "servicios" and modo == "servicios" and not procesos:
            procesos.extend(levantar_local())
        cumplidas, total, causa = correr_fuente(nombre)
        resultados[nombre] = (cumplidas, total)
        marca = "PASA " if cumplidas == total else "FALLA"
        detalle = f"-> {cumplidas} de {total}"
        if causa:
            detalle += f": {causa}"
        imprimir(marca, nombre, detalle)
        if modo == "docker" and nombre == "stack":
            causa = levantar()
            if causa:
                imprimir("FALLA", "levantar", "-> " + causa)


def main(argumentos):
    # La consola de Windows no escribe todos los caracteres.
    sys.stdout.reconfigure(errors="replace")
    modo = "sin"
    if "--con-servicios" in argumentos:
        modo = "servicios"
    if "--con-docker" in argumentos:
        modo = "docker"
    faltan = entregables_que_faltan()
    if faltan:
        for nombre, ausentes in faltan:
            imprimir("FALTA", nombre, "-> " + ", ".join(ausentes))
        print(f"\n{len(faltan)} de {len(ENTREGABLES)} entregables "
              "incompletos: no hay nada que evaluar")
        return 1
    resultados, omitidas = correr_todas(modo)
    filas = puntuar(resultados)
    puntaje = sum(p for _, p, _ in filas)
    print()
    for c, puntos, _ in filas:
        print(f"{c['id']} {c['nombre']:<40} "
              f"{puntos:>4.1f} / {c['peso']}")
    print(f"\nPuntaje: {puntaje:.1f} de 100 (umbral {UMBRAL})")
    print(f"Nota: {nota(puntaje):.1f} (escala 1 a 7; {UMBRAL} puntos "
          "dan 4.0)")
    fallan = no_compensables_que_fallan(resultados)
    rotos = {nc["id"]: motivo for nc, motivo in fallan}
    for nc in NO_COMPENSABLES:
        if not nc["fuentes"]:
            continue
        motivo = rotos.get(nc["id"])
        sin_correr = [f for f in nc["fuentes"] if f not in resultados]
        detalle = nc["nombre"] + (f" -> {motivo}" if motivo else "")
        if sin_correr and not motivo:
            detalle += " (falta comprobar " + ", ".join(sin_correr) + ")"
        imprimir("FALLA" if motivo else "PASA ", nc["id"], detalle)
    for id_, que in confirma_el_evaluador():
        imprimir("EVALUA", id_, "-> " + que)
    veredicto = decidir(puntaje, fallan, omitidas)
    print()
    imprimir("Resultado:", veredicto[0], f"({veredicto[1]})")
    if "--escribir" in argumentos:
        texto = informe(
            {"sin": "sin servicios ni Docker",
             "servicios": "con servicios locales (uvicorn)",
             "docker": "con Docker"}[modo],
            resultados, filas, puntaje, fallan, veredicto,
        )
        INFORME.write_text(texto, encoding="utf-8")
        print(f"escrito {INFORME}")
    return {"APRUEBA": 0, "PROVISIONAL": 2}.get(veredicto[0], 1)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
