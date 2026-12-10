"""
Dataset para personalizar con PEFT (Bloque 29): mensaje de un cliente del taller
a un JSON de formato fijo con el servicio pedido y la urgencia.

Autor: Carlos Egaña

Es una tarea de comportamiento consistente (formato de salida fijo), no de
información faltante. El dataset se prepara y se valida en local; no se envía
ningún trabajo de tuning (ver decision_personalizacion.md).

Se ejecuta con: python dataset_tuning.py
"""

import json
import sys
from collections import Counter

from google.genai import types

CLAVES = ("servicio", "urgencia")
SERVICIOS = ("mantenimiento", "frenos", "motor", "electrico", "neumaticos")
URGENCIAS = ("alta", "media", "baja")

#etiquetadas por mí a mano. urgencia alta: el auto no es seguro de manejar o no arranca
EJEMPLOS_RAW = [
    ("Quiero agendar el cambio de aceite y filtro, el auto ya tiene 10.000 km desde el último.",
     {"servicio": "mantenimiento", "urgencia": "baja"}),
    ("Me toca la revisión de los 40.000 km, ¿tienen espacio la próxima semana?",
     {"servicio": "mantenimiento", "urgencia": "baja"}),
    ("Cambié el aceite hace meses y se me olvidó rotar los neumáticos y revisar los niveles, necesito hacerlo pronto.",
     {"servicio": "mantenimiento", "urgencia": "media"}),
    ("Los frenos chillan cada vez que freno, pero todavía frenan bien.",
     {"servicio": "frenos", "urgencia": "media"}),
    ("El pedal del freno se hunde hasta el fondo y el auto casi no se detiene.",
     {"servicio": "frenos", "urgencia": "alta"}),
    ("Quiero cambiar las pastillas de freno traseras, no corre prisa.",
     {"servicio": "frenos", "urgencia": "baja"}),
    ("Se me encendió la luz de check engine y el auto vibra al acelerar.",
     {"servicio": "motor", "urgencia": "media"}),
    ("El motor se apagó en plena avenida y ya no arranca, sale humo del capó.",
     {"servicio": "motor", "urgencia": "alta"}),
    ("Noto que el auto consume más gasolina que antes, quisiera que revisen el motor cuando puedan.",
     {"servicio": "motor", "urgencia": "baja"}),
    ("La batería está descargada y el auto no enciende, estoy varado en mi casa.",
     {"servicio": "electrico", "urgencia": "alta"}),
    ("La luz interior y el aire acondicionado fallan a veces, es intermitente.",
     {"servicio": "electrico", "urgencia": "media"}),
    ("Quiero instalar un cargador USB extra en el tablero, sin apuro.",
     {"servicio": "electrico", "urgencia": "baja"}),
    ("Un neumático delantero perdió aire de golpe en la carretera y no puedo seguir.",
     {"servicio": "neumaticos", "urgencia": "alta"}),
    ("Quiero cambiar los cuatro neumáticos por unos nuevos, ya están algo gastados.",
     {"servicio": "neumaticos", "urgencia": "media"}),
]


def construir_ejemplos(ejemplos_raw=EJEMPLOS_RAW) -> list[types.TuningExample]:
    return [
        types.TuningExample(text_input=texto, output=json.dumps(salida, ensure_ascii=False))
        for texto, salida in ejemplos_raw
    ]


def chequear_balance(ejemplos_raw: list[tuple[str, dict]], clave: str) -> Counter:
    return Counter(salida[clave] for _, salida in ejemplos_raw)


def validar_dataset(
    examples: list[types.TuningExample], claves_esperadas: tuple[str, ...] = CLAVES
) -> list[str]:
    """Devuelve todos los problemas que encuentra (lista vacía si el dataset está bien).
    Además del formato, revisa que los valores pertenezcan a las categorías definidas."""
    problemas = []
    vistos = set()
    for i, ej in enumerate(examples):
        if not ej.text_input or not ej.text_input.strip():
            problemas.append(f"ejemplo {i}: text_input vacio")
        if not ej.output or not ej.output.strip():
            problemas.append(f"ejemplo {i}: output vacio")
            continue
        if ej.text_input in vistos:
            problemas.append(f"ejemplo {i}: text_input duplicado")
        vistos.add(ej.text_input)
        try:
            salida = json.loads(ej.output)
        except json.JSONDecodeError:
            problemas.append(f"ejemplo {i}: output no es JSON valido")
            continue
        for clave in claves_esperadas:
            if clave not in salida:
                problemas.append(f'ejemplo {i}: output no tiene la clave "{clave}"')
        if salida.get("servicio") not in SERVICIOS and "servicio" in salida:
            problemas.append(f'ejemplo {i}: servicio "{salida["servicio"]}" fuera de las categorías')
        if salida.get("urgencia") not in URGENCIAS and "urgencia" in salida:
            problemas.append(f'ejemplo {i}: urgencia "{salida["urgencia"]}" fuera de las categorías')
    return problemas


if __name__ == "__main__":
    examples = construir_ejemplos()
    print(len(examples), "ejemplos construidos")

    for clave in CLAVES:
        balance = chequear_balance(EJEMPLOS_RAW, clave)
        print(f"\nbalance por {clave}:")
        for categoria, cuenta in balance.most_common():
            print(f"  {categoria}: {cuenta}")
        print(f"  razon max/min: {max(balance.values()) / min(balance.values()):.1f}x")

    problemas = validar_dataset(examples)
    print(f"\n{len(examples)} ejemplos, {len(problemas)} problemas encontrados")
    for problema in problemas:
        print(" -", problema)
    if problemas:
        sys.exit(1)
