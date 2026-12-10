"""
Punto de supervisión humana para activar una versión nueva del prompt (Bloque 32).

Autor: Carlos Egaña

El grafo se detiene en supervisar() hasta que alguien reanuda con
Command(resume=True) o Command(resume=False). Nada se activa solo.
El estado pausado vive en memoria (InMemorySaver): si el proceso se reinicia se
pierde la solicitud pendiente. Para producción haría falta un checkpointer durable.

Se ejecuta con: python grafo_supervision.py
"""

import uuid
from typing import TypedDict

from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.types import Command, interrupt


class EstadoDespliegue(TypedDict):
    huella_nueva: str
    huella_activa: str
    aprobado: bool


def proponer(estado: EstadoDespliegue):
    return {}


def supervisar(estado: EstadoDespliegue):
    decision = interrupt({
        "motivo": "aprobar nueva version de prompt en produccion",
        "huella_propuesta": estado["huella_nueva"],
        "huella_activa": estado["huella_activa"],
    })
    #solo un True real aprueba: un texto como "no" es verdadero en Python y activaría la versión
    return {"aprobado": decision is True}


def aplicar(estado: EstadoDespliegue):
    if estado["aprobado"]:
        print("version", estado["huella_nueva"], "activada")
        return {"huella_activa": estado["huella_nueva"]}
    print("version", estado["huella_nueva"], "rechazada, se mantiene la anterior", estado["huella_activa"])
    return {}


def construir_app():
    grafo = StateGraph(EstadoDespliegue)
    grafo.add_node("proponer", proponer)
    grafo.add_node("supervisar", supervisar)
    grafo.add_node("aplicar", aplicar)
    grafo.add_edge(START, "proponer")
    grafo.add_edge("proponer", "supervisar")
    grafo.add_edge("supervisar", "aplicar")
    grafo.add_edge("aplicar", END)
    return grafo.compile(checkpointer=InMemorySaver())


def nuevo_thread_id(prefijo: str = "despliegue") -> str:
    """Un thread_id distinto por solicitud: reutilizarlo pisa la solicitud anterior sin avisar."""
    return f"{prefijo}-{uuid.uuid4().hex[:8]}"


def solicitar(app, huella_nueva: str, huella_activa: str) -> dict:
    """Deja la solicitud pendiente de aprobación. Devuelve su config (con el thread_id)."""
    config = {"configurable": {"thread_id": nuevo_thread_id()}}
    app.invoke({"huella_nueva": huella_nueva, "huella_activa": huella_activa, "aprobado": False}, config=config)
    return config


def pendiente(app, config: dict) -> dict | None:
    """Qué se está pidiendo aprobar, o None si el hilo no tiene nada pendiente."""
    snapshot = app.get_state(config)
    if not snapshot.next:
        return None
    return snapshot.interrupts[0].value


def resolver(app, config: dict, aprobar: bool) -> dict:
    """Aprueba o rechaza una solicitud pendiente. Falla si no hay nada pendiente,
    para no aprobar dos veces ni algo que nadie revisó."""
    if not isinstance(aprobar, bool):
        raise TypeError("aprobar debe ser True o False")
    if pendiente(app, config) is None:
        raise ValueError("este thread_id no tiene ninguna aprobacion pendiente")
    return app.invoke(Command(resume=aprobar), config=config)


if __name__ == "__main__":
    from registro_prompts import NOMBRE_PROMPT, registro

    v1, v2 = registro.versiones
    app = construir_app()

    config = solicitar(app, v2["huella"], v1["huella"])
    print("pendiente:", pendiente(app, config))
    print("tras aprobar:", resolver(app, config, True))

    config2 = solicitar(app, v2["huella"], v1["huella"])
    print("tras rechazar:", resolver(app, config2, False))
