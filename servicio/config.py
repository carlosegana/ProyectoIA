"""Configuración del servicio leída del entorno. Autor: Carlos Egaña.

Es el único lugar de servicio/ que decide el modo de ejecución y si hay clave. Los mensajes
de error nombran la variable y nunca incluyen su valor.
"""

import os

from errores_api import VALOR_DE_EJEMPLO

VARIABLE_CLAVE = "GEMINI_API_KEY"
MODOS = ("real", "simulado")


class ConfiguracionIncompleta(ValueError):
    """Falta un dato de configuración que el modo real necesita."""


def entorno():
    """Nombre del entorno ('desarrollo' si ENTORNO no está definida o está vacía)."""
    return os.getenv("ENTORNO") or "desarrollo"


def clave_modelo():
    """Clave de Gemini. Una clave ausente, vacía o igual al valor de ejemplo no sirve."""
    clave = (os.getenv(VARIABLE_CLAVE) or "").strip()
    if not clave or clave == VALOR_DE_EJEMPLO:
        raise ConfiguracionIncompleta(f"Falta {VARIABLE_CLAVE}. Defínela en tu archivo .env.")
    return clave


def modelo_configurado():
    try:
        clave_modelo()
    except ConfiguracionIncompleta:
        return False
    return True


def modo():
    """'real' o 'simulado'. MODO_SERVICIO manda; con 'auto' (por defecto) decide la clave."""
    pedido = os.getenv("MODO_SERVICIO", "auto").lower()
    if pedido in MODOS:
        return pedido
    return "real" if modelo_configurado() else "simulado"
