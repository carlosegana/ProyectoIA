"""Muestra la respuesta del servicio a una petición, en memoria y en modo simulado. Autor: Carlos Egaña.

Uso:
    python mirar.py GET /ordenes/OT-1042
    python mirar.py POST /consulta '{"pregunta": "Hola?"}'
El cuerpo es JSON; admite escapes como \\u0301.
"""

import json
import os
import sys


def main(argumentos):
    if len(argumentos) < 2:
        print(__doc__)
        return 2
    os.environ["MODO_SERVICIO"] = "simulado"
    from fastapi.testclient import TestClient

    from servicio.main import app

    metodo, ruta = argumentos[0].upper(), argumentos[1]
    cuerpo = json.loads(argumentos[2]) if len(argumentos) > 2 else None
    r = TestClient(app).request(metodo, ruta, json=cuerpo)
    print(f"estado {r.status_code}")
    print(json.dumps(r.json(), ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
