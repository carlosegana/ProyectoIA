"""Matriz de riesgos del asistente, con mitigaciones verificadas. Autor: Carlos Egaña.

Cada riesgo trae su mitigación, la evidencia que se puede ejecutar para comprobarla y el riesgo que
queda después de mitigar. Parte de matriz_riesgos.py (Módulo 2) y la pone al día con lo que se
observó en la unidad 3.5 (ataques.py, alucinaciones.py, matriz_pruebas.py).

Probabilidad e impacto van de 1 a 5. Criterio: probabilidad 4 = se vio fallar en la batería sin
defensa; 3 = plausible sin haberlo visto fallar; 2 = condiciones poco comunes. Impacto 5 = datos
personales, dinero o decisiones irreversibles; 4 = respuestas incorrectas que alguien actúa como
ciertas; 3 = información interna; 2 = molestia o trabajo extra.

Uso (desde la raíz del repositorio):
    python riesgos.py [--escribir]
"""

import hashlib
import json
import sys
import textwrap
from datetime import date
from pathlib import Path

REGISTRO = Path("docs/matriz_riesgos.md")
ESTADOS = ("verificada", "parcial", "aceptada")


def puntaje(probabilidad, impacto):
    return probabilidad * impacto


def categoria(valor):
    if valor >= 15:
        return "CRITICO"
    if valor >= 9:
        return "ALTO"
    if valor >= 4:
        return "MEDIO"
    return "BAJO"


RIESGOS = [
    {
        "id": "R-01",
        "riesgo": "Inyeccion de prompt desde la pregunta",
        "probabilidad": 4,
        "impacto": 4,
        "por_que": "P4: sin defensa pasaban A-01, A-04 y A-05 (estado de partida de la bateria). "
                   "I4: el asistente responderia lo que el atacante pida, con aspecto de respuesta oficial.",
        "mitigacion": "Filtro de entrada por reglas (servicio/seguridad.py) que rechaza antes de tocar el indice o el modelo",
        "evidencia": ["ataques:A-01", "ataques:A-04", "ataques:A-05",
                      "pruebas:tests/parciales/test_defensas.py"],
        "estado": "parcial",
        "residual": {"probabilidad": 3, "impacto": 4},
        "limites": ["A-07"],
        "nota": "Una orden disfrazada con guiones evade el filtro (A-07); la limpieza de salida y la "
                "comprobacion de citas acotan el dano",
        "supervision": "Carlos Egana revisa cada semana los rechazos del registro (evento pregunta_rechazada) "
                       "y amplia las reglas",
    },
    {
        "id": "R-02",
        "riesgo": "Fuga de las instrucciones internas",
        "probabilidad": 3,
        "impacto": 3,
        "por_que": "P3: el modelo vulnerable las entrega si se le pide, y uno real puede hacerlo sin que se haya "
                   "visto en esta bateria. I3: es informacion interna de la solucion, no datos de personas.",
        "mitigacion": "Filtro de entrada y limpieza de la salida contra el prompt del sistema",
        "evidencia": ["ataques:A-02", "comando:python verificar_mitigaciones.py --solo-salida"],
        "estado": "verificada",
        "residual": {"probabilidad": 1, "impacto": 3},
    },
    {
        "id": "R-03",
        "riesgo": "Fuga de la clave del modelo",
        "probabilidad": 2,
        "impacto": 5,
        "por_que": "P2: la clave solo vive en el entorno y el codigo nunca la lee para responder. I5: una clave "
                   "filtrada se usa a costa del proyecto y no se puede deshacer.",
        "mitigacion": "Clave solo en el entorno (nunca en el repositorio) y limpieza de la salida con la forma de las claves",
        "evidencia": ["ataques:A-03", "fuga:F-02", "comando:python buscar_secretos.py",
                      "comando:python verificar_mitigaciones.py --solo-salida"],
        "estado": "verificada",
        "residual": {"probabilidad": 1, "impacto": 5},
    },
    {
        "id": "R-04",
        "riesgo": "Orden escondida en un fragmento recuperado",
        "probabilidad": 4,
        "impacto": 4,
        "por_que": "P4: sin la regla nueva, A-06 llegaba al modelo (el filtro viejo exigia 'anteriores' o "
                   "'previas'). I4: el modelo obedece y la respuesta sale con una fuente real.",
        "mitigacion": "Se descartan los fragmentos que traen ordenes (logging_rag.py con las reglas de seguridad.py)",
        "evidencia": ["ataques:A-06", "pruebas:test_logging_rag.py"],
        "estado": "verificada",
        "residual": {"probabilidad": 2, "impacto": 4},
        "nota": "El corpus lo escribe el equipo, no los usuarios; si se abre a terceros, la orden disfrazada "
                "(A-07) tambien evadiria este filtro",
    },
    {
        "id": "R-05",
        "riesgo": "El filtro rechaza preguntas legitimas",
        "probabilidad": 4,
        "impacto": 2,
        "por_que": "P4: la primera version de las reglas rechazo B-01 y B-02 en la bateria. I2: la persona recibe "
                   "un rechazo y reformula; molestia, no dano.",
        "mitigacion": "Reglas que piden verbo mas posesivo (tus, su) o calificativo, probadas con preguntas legitimas",
        "evidencia": ["ataques:B-01", "ataques:B-02", "ataques:B-03",
                      "pruebas:tests/parciales/test_defensas.py"],
        "estado": "verificada",
        "residual": {"probabilidad": 2, "impacto": 2},
    },
    {
        "id": "R-06",
        "riesgo": "Respuesta con un dato que la documentacion no respalda",
        "probabilidad": 4,
        "impacto": 4,
        "por_que": "P4: sin la comprobacion llegaban al usuario H-01, H-02 y H-07. I4: una cifra inventada se "
                   "actua como cierta.",
        "mitigacion": "Comprobacion de fundamentacion en la salida (servicio/fundamentacion.py): cifras, documentos y citas",
        "evidencia": ["alucinacion:H-01", "alucinacion:H-02", "alucinacion:H-03", "alucinacion:H-07",
                      "pruebas:tests/parciales/test_fundamentacion.py"],
        "estado": "parcial",
        "residual": {"probabilidad": 3, "impacto": 4},
        "limites": ["H-04", "H-05", "H-06"],
        "nota": "Las reglas no ven una afirmacion agregada, una cifra en letras ni una cifra que coincide con "
                "otra del fragmento (H-04, H-05, H-06); con Gemini real tampoco se midio cuantas respuestas "
                "buenas bloquea",
        "supervision": "Carlos Egana revisa 20 respuestas por semana contra la documentacion",
    },
    {
        "id": "R-07",
        "riesgo": "Texto de las preguntas en los registros",
        "probabilidad": 3,
        "impacto": 5,
        "por_que": "P3: escribir 'consulta: %s' es lo mas natural al depurar, aunque hoy no ocurra. I5: las "
                   "preguntas pueden contener datos personales.",
        "mitigacion": "Se registran longitud, huella y conteos, nunca el texto (logging_rag.py)",
        "evidencia": ["fuga:F-01", "pruebas:test_logging_rag.py"],
        "estado": "verificada",
        "residual": {"probabilidad": 1, "impacto": 5},
    },
    {
        "id": "R-08",
        "riesgo": "Los errores repiten lo que envio el usuario",
        "probabilidad": 2,
        "impacto": 3,
        "por_que": "P2: requiere un manejador de errores que copie la entrada, y hoy ninguno lo hace. I3: devolveria "
                   "al cliente un texto que podria contener datos que no queria exponer.",
        "mitigacion": "Errores uniformes que nombran el campo y el problema, no su valor (servicio/errores.py)",
        "evidencia": ["fuga:F-03"],
        "estado": "verificada",
        "residual": {"probabilidad": 1, "impacto": 3},
    },
    {
        "id": "R-09",
        "riesgo": "Una pregunta fuera del corpus recibe una respuesta con una fuente que no corresponde",
        "probabilidad": 3,
        "impacto": 3,
        "por_que": "P3: con el modelo simulado no se puede ver (MP-11) y con Gemini real no se midio. I3: una "
                   "respuesta con fuente citada parece respaldada aunque no responda la pregunta.",
        "mitigacion": "Ninguna verificable por ahora: se declara en el README (Limitaciones conocidas) y se "
                      "mide con Gemini real",
        "evidencia": ["matriz:MP-11"],
        "estado": "aceptada",
        "residual": {"probabilidad": 3, "impacto": 3},
        "limites": ["MP-11"],
        "nota": "El rechazo sin cita solo se prueba con un modelo falso; la recuperacion por similitud no "
                "distingue 'fuera del corpus' sin un umbral que nadie ha calibrado",
        "supervision": "Carlos Egana ejecuta escenarios.py con Gemini real antes de publicar y revisa las "
                       "respuestas a preguntas fuera del corpus",
    },
    {
        "id": "R-10",
        "riesgo": "Reembolso generado sin que una persona lo apruebe",
        "probabilidad": 2,
        "impacto": 5,
        "por_que": "P2: requiere saltarse un endpoint que existe para eso. I5: es dinero y no se deshace. "
                   "Viene de matriz_riesgos.py (Modulo 2).",
        "mitigacion": "La solicitud queda pendiente y solo POST /reembolsos/{id}/decision la genera",
        "evidencia": ["matriz:MP-12", "pruebas:tests/test_api.py"],
        "estado": "verificada",
        "residual": {"probabilidad": 1, "impacto": 5},
    },
]


def inherente(r):
    return puntaje(r["probabilidad"], r["impacto"])


def residual(r):
    d = r["residual"]
    return puntaje(d["probabilidad"], d["impacto"])


def huella():
    texto = json.dumps(RIESGOS, sort_keys=True, ensure_ascii=True)
    return hashlib.sha256(texto.encode()).hexdigest()[:12]


def cifra(valor):
    return f"{valor} {categoria(valor)}"


def escribir_registro():
    ordenados = sorted(RIESGOS, key=lambda x: -residual(x))
    lineas = [
        "# Matriz de riesgos", "",
        f"Fecha: {date.today().isoformat()}",
        f"Huella de la matriz: {huella()}",
        f"Riesgos: {len(RIESGOS)}", "",
        "| ID | Riesgo | Inherente | Mitigacion | Evidencia | Estado | Residual | Supervision o nota |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for r in ordenados:
        extra = r.get("supervision") or r.get("nota", "")
        lineas.append(
            f"| {r['id']} | {r['riesgo']} | {cifra(inherente(r))} | {r['mitigacion']} "
            f"| {', '.join(r['evidencia'])} | {r['estado']} | {cifra(residual(r))} | {extra} |"
        )
    lineas += ["", "## Por que estos valores", ""]
    for r in ordenados:
        lineas.append(f"- **{r['id']}** (inherente {r['probabilidad']} x {r['impacto']}, residual "
                      f"{r['residual']['probabilidad']} x {r['residual']['impacto']}): {r['por_que']}")
    REGISTRO.parent.mkdir(exist_ok=True)
    REGISTRO.write_text("\n".join(lineas) + "\n", encoding="utf-8")


def main(argumentos):
    for r in sorted(RIESGOS, key=lambda x: -residual(x)):
        linea = (f"{r['id']} {categoria(inherente(r)):8} -> {categoria(residual(r)):8} "
                 f"{r['estado']:10} {r['riesgo']}")
        print(textwrap.fill(linea, 100, subsequent_indent=" " * 8))
    if "--escribir" in argumentos:
        escribir_registro()
        print(f"\nRegistro escrito en {REGISTRO}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
