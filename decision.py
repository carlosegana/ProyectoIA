"""
Método de decisión para elegir entre RAG, fine-tuning completo y PEFT (Bloque 30).

Autor: Carlos Egaña

Puntúa cinco preguntas sobre el caso y reporta los empates en vez de esconderlos.
Las respuestas de mi caso están justificadas en decision_personalizacion.md.

Se ejecuta con: python decision.py
"""

TECNICAS = ("RAG", "Fine-tuning completo", "PEFT")


def recomendar_estrategia(respuestas: dict) -> tuple[dict, list[str]]:
    """Devuelve los puntos de cada técnica y la lista de las que empatan en el máximo."""
    puntos = {tecnica: 0 for tecnica in TECNICAS}

    if respuestas["informacion_cambia_seguido"]:
        puntos["RAG"] += 3
    if respuestas["problema_de_formato_o_tono"]:
        puntos["PEFT"] += 2
        puntos["Fine-tuning completo"] += 1
    if respuestas["dataset_grande_y_de_calidad"]:
        puntos["Fine-tuning completo"] += 2
        puntos["PEFT"] += 1
    if respuestas["presupuesto_limitado_o_iterar_rapido"]:
        puntos["RAG"] += 2
        puntos["PEFT"] += 1
    if respuestas["necesita_multiples_variantes"]:
        puntos["PEFT"] += 2

    maximo = max(puntos.values())
    ganadoras = [tecnica for tecnica, p in puntos.items() if p == maximo]
    return puntos, ganadoras


def validar_respuestas(respuestas: dict) -> None:
    """Falla si falta una clave o si algún valor no es un booleano real: un string
    como "si" cuenta como verdadero en un if y daría puntajes sin sentido."""
    esperadas = {
        "informacion_cambia_seguido", "problema_de_formato_o_tono", "dataset_grande_y_de_calidad",
        "presupuesto_limitado_o_iterar_rapido", "necesita_multiples_variantes",
    }
    if set(respuestas) != esperadas:
        raise ValueError(f"las claves deben ser exactamente {sorted(esperadas)}")
    for clave, valor in respuestas.items():
        if not isinstance(valor, bool):
            raise ValueError(f"{clave} debe ser True o False, no {valor!r}")


def analisis_de_sensibilidad(respuestas: dict) -> list[tuple[str, bool, list[str], bool]]:
    """Cambia una respuesta a la vez y dice si cambian las técnicas ganadoras.
    Devuelve (clave, nuevo valor, ganadoras, cambia)."""
    _, base = recomendar_estrategia(respuestas)
    filas = []
    for clave in respuestas:
        variante = dict(respuestas)
        variante[clave] = not variante[clave]
        _, ganadoras = recomendar_estrategia(variante)
        filas.append((clave, variante[clave], ganadoras, set(ganadoras) != set(base)))
    return filas


#caso: el asistente del taller responde preguntas sobre cómo funciona el propio sistema
#(reintentos, costos, modelo, supervisión). La evidencia de cada respuesta está en
#decision_personalizacion.md
RESPUESTAS_MI_CASO = {
    "informacion_cambia_seguido": True,  #README, docs y tarifas de PRECIOS cambian entre unidades
    "problema_de_formato_o_tono": False,  #9 de 9 respuestas JSON válidas en registro_resultados.json
    "dataset_grande_y_de_calidad": False,  #solo hay 14 ejemplos etiquetados, no 200
    "presupuesto_limitado_o_iterar_rapido": True,  #free tier, sin presupuesto para entrenar varias veces
    "necesita_multiples_variantes": False,  #un solo asistente para todo el taller
}


if __name__ == "__main__":
    validar_respuestas(RESPUESTAS_MI_CASO)
    puntos, ganadoras = recomendar_estrategia(RESPUESTAS_MI_CASO)
    for tecnica, p in sorted(puntos.items(), key=lambda x: -x[1]):
        print(f"{tecnica}: {p} puntos")
    print("candidatas:", ganadoras)
    if len(ganadoras) > 1:
        print("hay empate: el puntaje no decide solo")

    print("\nsensibilidad (cambiando una respuesta a la vez):")
    for clave, valor, gan, cambia in analisis_de_sensibilidad(RESPUESTAS_MI_CASO):
        print(f"  {clave} -> {valor}: {gan} [{'CAMBIA' if cambia else 'igual'}]")
