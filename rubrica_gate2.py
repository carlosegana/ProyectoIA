"""
Autoevaluación del Gate 2 contra la rúbrica: promedio ponderado por dimensión y
cuatro criterios no compensables.

Autor: Carlos Egaña

Los puntajes son mi estimación de hoy, con la justificación al lado. Los cuatro
criterios no compensables NO se escriben a mano: se calculan corriendo el servicio
(ensayo_gate2.py), porque un True tipeado no prueba nada.

Uso: python rubrica_gate2.py
"""

import sys

import ensayo_gate2

UMBRAL = 80

PESOS = {
    "pipeline_funcional": 0.25,
    "recuperacion_citacion": 0.15,
    "costo_latencia": 0.10,
    "personalizacion": 0.15,
    "observabilidad": 0.15,
    "seguridad_gobernanza": 0.20,
}

#puntaje 0-100 y por qué. Lo que sube cada nota está en la columna "para subir"
MI_PUNTAJE = {
    "pipeline_funcional": (90, "corrió de punta a punta con la API real y con tests; el agente no tiene trazas reales y el filtro de inyección no se probó contra el modelo real", "python agente_con_herramientas.py y una prueba de inyección con el modelo real"),
    "recuperacion_citacion": (80, "recall 1.000 y precisión 0.909 con k=1 sobre 11 casos etiquetados, respuesta con cita verificada contra el corpus; corpus de 9 chunks, sin umbral de relevancia y 5 archivos sin indexar", "indexar el resto de la documentación y agregar un umbral de relevancia"),
    "costo_latencia": (80, "8 corridas reales con latencia por etapa y costo verificado contra PRECIOS; no incluye el embedding y mide el prompt viejo, no el de producción", "medir con el prompt de logging_rag.py y sumar el costo del embedding"),
    "personalizacion": (85, "decisión con matriz sobre mi caso, análisis de sensibilidad y dataset validado; sin tuning real", "revisar las etiquetas del dataset"),
    "observabilidad": (85, "JSON con trace_id, huellas en vez de texto crudo y consumo real por usage_metadata verificado con la API real; el evento del índice sale sin trace_id", "asociar el evento del índice a un trace_id"),
    "seguridad_gobernanza": (80, "tres capas contra inyección y supervisión con interrupt(); el registro de aprobaciones sigue en memoria", "persistir registro_aprobaciones"),
}


def promedio_ponderado(puntajes: dict, pesos: dict) -> float:
    return sum(puntajes[d] * pesos[d] for d in pesos)


def evaluar_gate(puntajes: dict, no_compensables: dict, umbral: float = UMBRAL) -> dict:
    """Aprueba solo si el promedio llega al umbral Y los cuatro criterios se cumplen.
    Un promedio alto no compensa un criterio en False."""
    promedio = promedio_ponderado(puntajes, PESOS)
    fallidos = [nombre for nombre, ok in no_compensables.items() if ok is not True]
    return {
        "promedio": promedio,
        "supera_umbral": promedio >= umbral,
        "no_compensables_ok": not fallidos,
        "fallidos": fallidos,
        "aprobado": promedio >= umbral and not fallidos,
    }


def main() -> int:
    puntajes = {d: v[0] for d, v in MI_PUNTAJE.items()}
    resultados = ensayo_gate2.correr(ensayo_gate2.NO_COMPENSABLES)
    no_compensables = {n: ok for n, (ok, _) in resultados.items()}
    veredicto = evaluar_gate(puntajes, no_compensables)

    print("dimensión (peso): puntaje, para subirlo")
    for dimension, (puntaje, motivo, para_subir) in MI_PUNTAJE.items():
        print(f"  {dimension} ({PESOS[dimension]:.2f}): {puntaje}. {motivo}. Para subir: {para_subir}")
    print()
    for nombre, (ok, detalle) in resultados.items():
        print(f"  [{'OK' if ok else 'FALLA'}] {nombre}: {detalle}")
    print()
    print(f"promedio: {veredicto['promedio']:.1f} (umbral {UMBRAL})")
    print("no compensables OK?", veredicto["no_compensables_ok"])
    print("aprobado según mi estimación:", veredicto["aprobado"])
    return 0 if veredicto["no_compensables_ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
