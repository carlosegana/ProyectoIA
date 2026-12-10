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
    "pipeline_funcional": (80, "corre de punta a punta en modo simulado y con tests; falta la corrida con la API real", "python servicio_rag.py con clave real"),
    "recuperacion_citacion": (70, "11 casos etiquetados a mano y métricas implementadas, pero sin resultados reales", "python evaluacion_recuperacion.py"),
    "costo_latencia": (55, "instrumentación lista y probada con fakes; no hay ninguna corrida real documentada", "python registro_rag.py (3 preguntas, k=3 vs k=6)"),
    "personalizacion": (85, "decisión con matriz sobre mi caso, análisis de sensibilidad y dataset validado; sin tuning real", "revisar las etiquetas del dataset"),
    "observabilidad": (85, "JSON con trace_id, huellas en vez de texto crudo, consumo real por usage_metadata y versionado de prompt", "ver trazas con clave real"),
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
