"""
Matriz de riesgos del asistente del taller (Bloque 32).

Autor: Carlos Egaña

Cada fila sale de algo que está en este repositorio: una mitigación ya construida
(con su bloque o archivo) o, cuando todavía no existe, marcada como pendiente.
Los puntos de supervisión son acciones de una persona; se documentan acá y no
siempre son código.

Se ejecuta con: python matriz_riesgos.py
"""


def puntaje_riesgo(probabilidad: int, impacto: int) -> int:
    return probabilidad * impacto


#los cortes son una convención del curso, fijos para todas las filas
def categoria_riesgo(puntaje: int) -> str:
    if puntaje >= 15:
        return "CRITICO"
    if puntaje >= 9:
        return "ALTO"
    if puntaje >= 4:
        return "MEDIO"
    return "BAJO"


def esta_en_el_limite(probabilidad: int, impacto: int) -> bool:
    """True si mover un solo punto probabilidad o impacto cambia la categoría."""
    categoria_actual = categoria_riesgo(puntaje_riesgo(probabilidad, impacto))
    vecinos = [
        (probabilidad + 1, impacto), (probabilidad - 1, impacto),
        (probabilidad, impacto + 1), (probabilidad, impacto - 1),
    ]
    for p2, i2 in vecinos:
        if not (1 <= p2 <= 5 and 1 <= i2 <= 5):
            continue
        if categoria_riesgo(puntaje_riesgo(p2, i2)) != categoria_actual:
            return True
    return False


MIS_RIESGOS = [
    {"riesgo": "Reembolso ejecutado por el agente sin que una persona lo revise",
     "probabilidad": 2, "impacto": 5,
     "mitigacion": "generar_reembolso exige aprobacion humana con limite de 300 s y por defecto no se ejecuta (Bloques 21-23, agente_con_herramientas.py)",
     "supervision": "la propia aprobacion humana de generar_reembolso, mas la revision de trazas con marcar_repeticiones_sospechosas"},
    {"riesgo": "Datos de clientes guardados en texto plano en trazas_agente.jsonl",
     "probabilidad": 3, "impacto": 4,
     "mitigacion": "trazas_agente.jsonl esta en .gitignore y logging_rag.py guarda longitud y huella en vez del texto (Bloque 31)",
     "supervision": "una persona decide quien puede leer las trazas y las revisa antes de compartirlas o respaldarlas"},
    {"riesgo": "Registro de aprobaciones se pierde al reiniciar el proceso",
     "probabilidad": 4, "impacto": 3,
     "mitigacion": "pendiente: registro_aprobaciones es una lista en memoria; falta persistirla como las trazas",
     "supervision": "hasta persistirlo, revisar la consola despues de cada sesion donde se haya aprobado un reembolso"},
    {"riesgo": "API key de Gemini subida al repositorio",
     "probabilidad": 2, "impacto": 5,
     "mitigacion": ".env en .gitignore y tests/test_seguridad.py verifica que .env.example no tenga una clave real",
     "supervision": "revisar git diff --staged antes de cada push"},
    {"riesgo": "Inyeccion de prompt via documento indexado en el corpus",
     "probabilidad": 2, "impacto": 4,
     "mitigacion": "filtro de patrones, contexto delimitado y roles separados (Bloque 31, logging_rag.py)",
     "supervision": None},
    {"riesgo": "Respuesta con informacion vieja por indice sin actualizar",
     "probabilidad": 3, "impacto": 2,
     "mitigacion": "indexar_corpus.py usa ids explicitos y es idempotente: volver a correrlo actualiza los chunks (Bloques 24-25)",
     "supervision": None},
    {"riesgo": "Costo mal calculado por tarifas desactualizadas en PRECIOS",
     "probabilidad": 4, "impacto": 2,
     "mitigacion": "PRECIOS en src/consumir_gemini.py anota la fecha del aumento de gemini-3.6 y 3.8 (1 de enero de 2027); la revision es manual",
     "supervision": None},
]


def evaluar(riesgos=MIS_RIESGOS) -> list[dict]:
    """Devuelve copias de las filas con puntaje, categoría y marca de límite, de mayor a menor puntaje."""
    filas = []
    for r in riesgos:
        fila = dict(r)
        fila["puntaje"] = puntaje_riesgo(r["probabilidad"], r["impacto"])
        fila["categoria"] = categoria_riesgo(fila["puntaje"])
        fila["al_limite"] = esta_en_el_limite(r["probabilidad"], r["impacto"])
        filas.append(fila)
    return sorted(filas, key=lambda x: -x["puntaje"])


def riesgos_sin_supervision(filas: list[dict]) -> list[str]:
    """Riesgos ALTO o CRITICO que no tienen un punto de supervisión humana asociado."""
    return [f["riesgo"] for f in filas if f["categoria"] in ("ALTO", "CRITICO") and not f.get("supervision")]


if __name__ == "__main__":
    filas = evaluar()
    for f in filas:
        marca = " [AL LIMITE]" if f["al_limite"] else ""
        print(f"{f['categoria']:8} ({f['puntaje']:2}) - {f['riesgo']}{marca}")
    sin = riesgos_sin_supervision(filas)
    if sin:
        print("\nfaltan puntos de supervision en:", sin)
        raise SystemExit(1)
    print("\ntodos los riesgos ALTO o CRITICO tienen punto de supervision")
