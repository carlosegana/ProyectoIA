"""Presupuesto de alcance: cuánto cabe en las horas reales y qué queda fuera, con su motivo.

Autor: Carlos Egaña
Reglas: factor de novedad 1,5 para tecnología que no usé antes, reserva del 30 % para pruebas,
documentación y defensa, margen del 20 % para imprevistos, y fuera todo lo que exija datos o
sistemas reales. Las horas disponibles son un supuesto mío: se ajusta HORAS_DISPONIBLES.

Se ejecuta con: python presupuesto_alcance.py
"""

FACTOR_NOVEDAD = 1.5
HORAS_DISPONIBLES = 30
RESERVA_PRUEBAS_DOCS = 0.30
MARGEN_IMPREVISTOS = 0.20
CAPAS_OBLIGATORIAS = {"api", "rag", "contenedor"}

funcionalidades = [
    {"id": "RF-01", "horas": 2, "capa": "api", "tipo": "imprescindible", "novedad": True, "sistema_real": False,
     "nombre": "Endpoint de consulta con respuesta y fuentes"},
    {"id": "RF-02", "horas": 2, "capa": "rag", "tipo": "imprescindible", "novedad": False, "sistema_real": False,
     "nombre": "Respuesta con fuente desde el indice persistido"},
    {"id": "RF-03", "horas": 2, "capa": "otra", "tipo": "imprescindible", "novedad": False, "sistema_real": False,
     "nombre": "Estado de una orden de trabajo con datos simulados"},
    {"id": "RNF-03", "horas": 3, "capa": "contenedor", "tipo": "imprescindible", "novedad": True, "sistema_real": False,
     "nombre": "Contenedor que levanta el servicio con un comando"},
    {"id": "RF-04", "horas": 3, "capa": "otra", "tipo": "deseable", "novedad": False, "sistema_real": False,
     "nombre": "Aprobacion humana antes de generar un reembolso"},
    {"id": "RF-05", "horas": 12, "capa": "otra", "tipo": "deseable", "novedad": True, "sistema_real": False,
     "nombre": "Interfaz web con historial de conversaciones"},
    {"id": "RF-06", "horas": 10, "capa": "otra", "tipo": "deseable", "novedad": True, "sistema_real": True,
     "nombre": "Conexion al sistema de ordenes real del taller"},
]


def horas_reales(f):
    return f["horas"] * (FACTOR_NOVEDAD if f["novedad"] else 1)


def presupuesto():
    neto = 1 - RESERVA_PRUEBAS_DOCS - MARGEN_IMPREVISTOS
    return round(HORAS_DISPONIBLES * neto, 2)


def recortar(lista):
    limite = presupuesto()
    usado = 0.0
    dentro, fuera = [], []
    orden = sorted(lista, key=lambda f: (f["tipo"] != "imprescindible", horas_reales(f)))
    for f in orden:
        h = horas_reales(f)
        if f["sistema_real"]:
            fuera.append((f, "requiere datos o sistemas reales"))
        elif round(usado + h, 2) <= limite:
            dentro.append(f)
            usado += h
        else:
            fuera.append((f, "no cabe en el presupuesto"))
    return dentro, fuera, usado


def informe(lista):
    pedido = sum(horas_reales(f) for f in lista)
    dentro, fuera, usado = recortar(lista)
    print(f"Pedido: {pedido:.1f} h | Presupuesto: {presupuesto():.1f} h ({pedido / presupuesto():.1f} veces lo disponible)")
    print(f"\nDENTRO DEL MVP ({usado:.1f} h):")
    for f in dentro:
        print(f"  {f['id']} {f['nombre']} [{f['capa']}, {horas_reales(f):.1f} h]")
    print("\nFUERA DE ALCANCE:")
    for f, motivo in fuera:
        print(f"  {f['id']} {f['nombre']} -> {motivo}")
    faltantes = CAPAS_OBLIGATORIAS - {f["capa"] for f in dentro}
    if faltantes:
        print("\nATENCION: capas obligatorias sin cubrir:", ", ".join(sorted(faltantes)))
    else:
        print("\nLas tres capas obligatorias estan cubiertas.")


if __name__ == "__main__":
    informe(funcionalidades)
