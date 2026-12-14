"""Un solo formato de error para todo el servicio. Autor: Carlos Egaña.

Los errores previstos explican qué corregir. Los imprevistos devuelven un mensaje
genérico y dejan en el registro solo método, ruta y tipo de excepción.
Ningún manejador repite el valor que envió el cliente.
"""

import logging

from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

logger = logging.getLogger("servicio")
CODIGOS = {
    404: "no_encontrado",
    405: "metodo_no_permitido",
    409: "conflicto",
    503: "modelo_no_disponible",
}


class ModeloNoDisponible(Exception):
    """El modelo o los embeddings de Gemini no respondieron (clave, red o cuota)."""


def error(estado, codigo, mensaje, **extra):
    return JSONResponse(status_code=estado, content={"codigo": codigo, "mensaje": mensaje, **extra})


async def entrada_invalida(request, exc):
    campos = []
    for e in exc.errors():
        partes = [p for p in e["loc"][1:] if isinstance(p, str)]
        campos.append({"campo": ".".join(partes) or "cuerpo", "problema": e["msg"]})
    return error(422, "entrada_invalida", "La peticion no cumple el formato esperado.", campos=campos)


async def error_http(request, exc):
    codigo = CODIGOS.get(exc.status_code, f"http_{exc.status_code}")
    return error(exc.status_code, codigo, str(exc.detail))


async def modelo_no_disponible(request, exc):
    logger.error("modelo no disponible en %s %s", request.method, request.url.path)
    return error(503, "modelo_no_disponible", "El modelo no esta disponible en este momento. Intenta mas tarde.")


async def error_interno(request, exc):
    logger.error("error interno en %s %s: %s", request.method, request.url.path, type(exc).__name__)
    return error(500, "error_interno", "Ocurrio un error inesperado.")


def registrar(app):
    app.add_exception_handler(RequestValidationError, entrada_invalida)
    app.add_exception_handler(StarletteHTTPException, error_http)
    app.add_exception_handler(ModeloNoDisponible, modelo_no_disponible)
    app.add_exception_handler(Exception, error_interno)
