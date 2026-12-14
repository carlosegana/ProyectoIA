"""Ejecuta los criterios de aceptación de la ficha (sección 4) contra el servicio. Autor: Carlos Egaña.

Usa el cliente de pruebas de FastAPI (sin servidor) y el modo simulado: no llama a Gemini.
Por eso CA-07 y CA-08 comprueban que el servicio no agrega demoras ni registra preguntas,
pero la latencia real contra Gemini se mide con registro_rag.py. CA-09 (contenedor) se
verifica con docker, no aquí.

Uso (desde la raíz del repositorio): python verificar_servicio.py
"""

import json
import logging
import os
import time

os.environ["MODO_SERVICIO"] = "simulado"

from fastapi.testclient import TestClient
from langchain_core.messages import AIMessage

import servicio_rag
from servicio import logica
from servicio.main import app

cliente = TestClient(app, raise_server_exceptions=False)
PREGUNTA = "Que hace el cliente si hay un TimeoutError?"


def _preguntas():
    with open("pruebas/preguntas_prueba.json", encoding="utf-8") as archivo:
        return json.load(archivo)


def esquema():
    return cliente.get("/openapi.json").json()


def docs_navegables():
    r = cliente.get("/docs")
    if r.status_code != 200:
        return False, f"/docs responde {r.status_code}"
    return True, f"rutas documentadas: {sorted(esquema()['paths'])}"


def campos_documentados():
    esquemas = esquema()["components"]["schemas"]
    sin = [
        f"{nombre}.{campo}"
        for nombre, datos in esquemas.items()
        for campo, d in datos.get("properties", {}).items()
        if "description" not in d
    ]
    return (not sin), ("todos los campos tienen descripcion" if not sin else f"sin descripcion: {sin}")


def ca_01():
    r = cliente.post("/consulta", json={"pregunta": PREGUNTA})
    return r.status_code == 200 and set(r.json()) == {"respuesta", "fuentes"}, f"estado {r.status_code}, campos {sorted(r.json())}"


def ca_02():
    r = cliente.post("/consulta", json={"pregunta": ""})
    return r.status_code == 422, f"estado {r.status_code}"


def ca_03():
    fuentes = cliente.post("/consulta", json={"pregunta": PREGUNTA}).json()["fuentes"]
    return len(fuentes) >= 1, f"fuentes: {fuentes}"


def ca_04():
    class SinCita:
        def invoke(self, mensajes):
            return AIMessage(content="No tengo ese dato.", usage_metadata={"input_tokens": 1, "output_tokens": 1, "total_tokens": 2})

    directorio, embeddings, _ = servicio_rag.crear_componentes(simulado=True)
    logica._componentes = (directorio, embeddings, SinCita())
    try:
        datos = cliente.post("/consulta", json={"pregunta": "Cuanto cuesta el cambio de aceite en Marte?"}).json()
    finally:
        logica.reiniciar()
    ok = datos["fuentes"] == [] and "No pude respaldar la respuesta con una fuente" in datos["respuesta"]
    return ok, f"fuentes: {datos['fuentes']}"


def ca_05():
    r = cliente.get("/ordenes/OT-1042")
    return r.status_code == 200 and r.json()["estado"] == "en reparación, listo en 2 días", f"estado: {r.json().get('estado')}"


def ca_06():
    r = cliente.get("/ordenes/OT-9999")
    return r.status_code == 404 and r.json()["mensaje"] == "orden no encontrada", f"estado {r.status_code}, {r.json()}"


def ca_07():
    rapidas = 0
    for p in _preguntas():
        t0 = time.perf_counter()
        cliente.post("/consulta", json={"pregunta": p})
        rapidas += (time.perf_counter() - t0) < 5
    return rapidas >= 9, f"{rapidas} de 10 en menos de 5 s (modo simulado)"


def ca_08():
    mensajes = []

    class Captura(logging.Handler):
        def emit(self, record):
            mensajes.append(self.format(record))

    captura = Captura()
    captura.setFormatter(servicio_rag.logging_rag.JsonFormatter())
    servicio_rag.logging_rag.logger.addHandler(captura)
    try:
        for p in _preguntas():
            cliente.post("/consulta", json={"pregunta": p})
    finally:
        servicio_rag.logging_rag.logger.removeHandler(captura)
    filtradas = [p for p in _preguntas() if any(p in m for m in mensajes)]
    return bool(mensajes) and not filtradas, f"{len(mensajes)} registros revisados, preguntas filtradas: {len(filtradas)}"


def ca_10():
    creado = cliente.post("/reembolsos", json={"numero_orden": "OT-2210", "monto": 50}).json()
    id_, estado_inicial = creado["id"], creado["estado"]
    d = cliente.post(f"/reembolsos/{id_}/decision", json={"aprobar": True}).json()["estado"]
    de_nuevo = cliente.post(f"/reembolsos/{id_}/decision", json={"aprobar": True}).status_code
    return estado_inicial == "pendiente" and d == "generado" and de_nuevo == 409, f"inicial {estado_inicial}, aprobado {d}, segunda decision {de_nuevo}"


COMPROBACIONES = [
    ("DOC-1", "documentacion en /docs", docs_navegables),
    ("DOC-2", "campos documentados", campos_documentados),
    ("CA-01", "respuesta con respuesta y fuentes", ca_01),
    ("CA-02", "pregunta vacia rechazada con 422", ca_02),
    ("CA-03", "pregunta cubierta trae fuentes", ca_03),
    ("CA-04", "sin cita valida: fuentes vacias y aviso", ca_04),
    ("CA-05", "estado de la orden OT-1042", ca_05),
    ("CA-06", "orden inexistente: 404 sin inventar estado", ca_06),
    ("CA-07", "10 preguntas, 9 en menos de 5 s", ca_07),
    ("CA-08", "registros sin texto de preguntas", ca_08),
    ("CA-10", "reembolso pendiente, generado una sola vez", ca_10),
]


def ejecutar(comprobaciones):
    cumplidas = 0
    for id_, descripcion, prueba in comprobaciones:
        try:
            ok, evidencia = prueba()
        except Exception as error:
            ok, evidencia = False, f"error: {type(error).__name__}({error})"
        print(f"{'PASA ' if ok else 'FALLA'} {id_} {descripcion} -> {evidencia}")
        cumplidas += 1 if ok else 0
    print(f"\n{cumplidas} de {len(comprobaciones)} comprobaciones cumplidas")
    print("CA-09 (contenedor) no se comprueba aqui: se verifica con docker compose, ver README")
    return cumplidas == len(comprobaciones)


if __name__ == "__main__":
    raise SystemExit(0 if ejecutar(COMPROBACIONES) else 1)
