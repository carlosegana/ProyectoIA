"""Capa HTTP del servicio de consulta del taller. Autor: Carlos Egaña.

Sin lógica de negocio: cada endpoint valida, llama a servicio/logica.py y da forma a la respuesta.
Arranque: uvicorn servicio.main:app --reload
"""

from typing import Annotated

from fastapi import FastAPI, HTTPException, Path

from servicio import logica
from servicio.errores import registrar
from servicio.esquemas import (
    Consulta,
    DecisionReembolso,
    ErrorRespuesta,
    EstadoOrden,
    Reembolso,
    Respuesta,
    Salud,
    SolicitudReembolso,
)

app = FastAPI(
    title="Asistente del taller",
    version="0.1.0",
    description="Responde sobre la documentación del taller con sus fuentes y consulta el estado de las órdenes.",
)
registrar(app)

ERRORES = {
    404: {"model": ErrorRespuesta, "description": "El recurso no existe."},
    422: {"model": ErrorRespuesta, "description": "Entrada inválida."},
}
ERRORES_MODELO = {
    **{422: ERRORES[422]},
    503: {"model": ErrorRespuesta, "description": "El modelo no está disponible."},
}
ERRORES_REEMBOLSO = {
    **ERRORES,
    409: {"model": ErrorRespuesta, "description": "La solicitud ya fue decidida."},
}


@app.get("/salud", response_model=Salud, tags=["sistema"], summary="Comprobar el servicio")
def salud():
    return Salud(estado="ok", modo=logica.modo())


@app.post(
    "/consulta",
    response_model=Respuesta,
    tags=["consultas"],
    summary="Consultar la documentación del taller",
    responses=ERRORES_MODELO,
)
def consultar(consulta: Consulta):
    """Devuelve la respuesta y los documentos que la respaldan. Sin respaldo, `fuentes` va vacía."""
    texto, fuentes = logica.responder(consulta.pregunta)
    return Respuesta(respuesta=texto, fuentes=fuentes)


@app.get(
    "/ordenes/{numero_orden}",
    response_model=EstadoOrden,
    tags=["ordenes"],
    summary="Consultar el estado de una orden",
    responses=ERRORES,
)
def consultar_orden(
    numero_orden: Annotated[
        str,
        Path(pattern=r"^OT-\d{4}$", description="Identificador con formato OT-0000.", examples=["OT-1042"]),
    ],
):
    """Devuelve el estado de la orden según los datos simulados."""
    estado = logica.estado_orden(numero_orden)
    if estado is None:
        raise HTTPException(404, "orden no encontrada")
    return EstadoOrden(numero_orden=numero_orden, estado=estado)


@app.post(
    "/reembolsos",
    response_model=Reembolso,
    status_code=202,
    tags=["reembolsos"],
    summary="Solicitar un reembolso (queda pendiente de aprobación)",
    responses=ERRORES,
)
def solicitar_reembolso(solicitud: SolicitudReembolso):
    """No genera el reembolso: lo deja pendiente hasta que una persona lo apruebe."""
    if logica.estado_orden(solicitud.numero_orden) is None:
        raise HTTPException(404, "orden no encontrada")
    return Reembolso(**logica.solicitar_reembolso(solicitud.numero_orden, solicitud.monto))


@app.post(
    "/reembolsos/{id_reembolso}/decision",
    response_model=Reembolso,
    tags=["reembolsos"],
    summary="Aprobar o rechazar una solicitud de reembolso",
    responses=ERRORES_REEMBOLSO,
)
def decidir_reembolso(
    id_reembolso: Annotated[str, Path(pattern=r"^RB-\d{4}$", description="Identificador RB-0000.")],
    decision: DecisionReembolso,
):
    try:
        solicitud = logica.decidir_reembolso(id_reembolso, decision.aprobar)
    except ValueError:
        raise HTTPException(409, "la solicitud ya fue decidida")
    if solicitud is None:
        raise HTTPException(404, "solicitud no encontrada")
    return Reembolso(**solicitud)
