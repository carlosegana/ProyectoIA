"""Funcionalidad del servicio, sin nada de HTTP. Autor: Carlos Egaña.

Reutiliza el servicio RAG del módulo 2 (servicio_rag.ejecutar_servicio). Los componentes
se construyen la primera vez que se usan, no al importar: el servicio arranca y muestra
/docs sin clave de Gemini.

Modo (variable MODO_SERVICIO):
    real      Gemini; exige una GEMINI_API_KEY válida al primera consulta.
    simulado  modelo y embeddings falsos; sirve para probar el servicio, no la calidad.
    auto      (por defecto) real si hay una clave válida, simulado si no. /salud lo informa.
"""

import itertools
import os
import threading

from errores_api import leer_clave
from servicio.errores import ModeloNoDisponible

_componentes = None
_bloqueo = threading.Lock()
_reembolsos = {}
_contador = itertools.count(1)
_bloqueo_reembolsos = threading.Lock()


def modo():
    pedido = os.getenv("MODO_SERVICIO", "auto").lower()
    if pedido in ("real", "simulado"):
        return pedido
    try:
        leer_clave()
        return "real"
    except ValueError:
        return "simulado"


def _obtener_componentes():
    global _componentes
    with _bloqueo:
        if _componentes is None:
            import servicio_rag

            _componentes = servicio_rag.crear_componentes(simulado=modo() == "simulado")
        return _componentes


def reiniciar():
    """Descarta componentes y solicitudes en memoria (lo usan las pruebas)."""
    global _componentes, _contador
    with _bloqueo:
        _componentes = None
    with _bloqueo_reembolsos:
        _reembolsos.clear()
        _contador = itertools.count(1)


def responder(pregunta):
    """Devuelve (texto, fuentes). Con modo real, un fallo de Gemini sube como ModeloNoDisponible."""
    import servicio_rag

    try:
        directorio, embeddings, chat_model = _obtener_componentes()
        resultado = servicio_rag.ejecutar_servicio(pregunta, directorio, embeddings, chat_model, k=1)
    except Exception as origen:
        if modo() == "real":
            raise ModeloNoDisponible() from origen
        raise
    return resultado["respuesta"], resultado["fuentes"]


def estado_orden(numero_orden):
    """Estado actual de la orden o None si no existe. Datos simulados del módulo 2."""
    from agente_con_herramientas import ORDENES

    orden = ORDENES.get(numero_orden)
    return None if orden is None else orden["actual"]


def solicitar_reembolso(numero_orden, monto):
    """Crea una solicitud pendiente. No genera ningún reembolso hasta que alguien decide."""
    with _bloqueo_reembolsos:
        id_ = f"RB-{next(_contador):04d}"
        _reembolsos[id_] = {"id": id_, "numero_orden": numero_orden, "monto": monto, "estado": "pendiente"}
        return dict(_reembolsos[id_])


def decidir_reembolso(id_, aprobar):
    """Devuelve la solicitud decidida, None si no existe, o lanza ValueError si ya se decidió."""
    with _bloqueo_reembolsos:
        solicitud = _reembolsos.get(id_)
        if solicitud is None:
            return None
        if solicitud["estado"] != "pendiente":
            raise ValueError("ya decidida")
        solicitud["estado"] = "generado" if aprobar else "rechazado"
        return dict(solicitud)
