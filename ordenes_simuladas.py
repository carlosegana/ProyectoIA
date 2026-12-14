"""Órdenes de trabajo simuladas del taller. Autor: Carlos Egaña.

Datos de ejemplo compartidos por el agente (agente_con_herramientas.py) y por el servicio
HTTP (servicio/logica.py). No hay ningún sistema real detrás.
"""

ORDENES = {
    "OT-1042": {
        "actual": "en reparación, listo en 2 días",
        "historial": [
            "recibido en taller",
            "diagnóstico completado",
            "en reparación",
        ],
    },
    "OT-2210": {
        "actual": "entregado al cliente",
        "historial": [
            "recibido en taller",
            "reparación terminada",
            "entregado al cliente",
        ],
    },
}
