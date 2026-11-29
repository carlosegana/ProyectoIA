"""
Pruebas unitarias para el sistema de enrutamiento con manejo de errores.
Cubre los Bloques 18-20: chain básica, enrutamiento y manejo de errores.
"""

import pytest
from unittest.mock import MagicMock, patch

from langchain_core.runnables import RunnableLambda

from enrutamiento import (
    clasificar_mensaje,
    construir_cadena_con_enrutamiento,
    construir_cadena_queja_segura,
    procesar_mensaje_seguro,
    RESPUESTA_GENERICA,
)


class TestClasificacion:
    """Pruebas para la función de clasificación de mensajes"""

    def test_clasifica_queja_palabras_clave(self):
        """Verifica que clasifique como 'queja' cuando contiene palabras clave de queja"""
        assert clasificar_mensaje("Tengo una queja sobre el servicio") == "queja"
        assert clasificar_mensaje("Estoy insatisfecho con el trabajo") == "queja"
        assert clasificar_mensaje("El servicio es terrible") == "queja"

    def test_clasifica_pregunta_palabras_clave(self):
        """Verifica que clasifique como 'pregunta' cuando contiene palabras de pregunta"""
        assert clasificar_mensaje("¿Cómo cambio el aceite?") == "pregunta"
        assert clasificar_mensaje("Qué debo hacer con el motor") == "pregunta"
        assert clasificar_mensaje("Por qué se sobrecalienta") == "pregunta"

    def test_clasifica_otro_sin_palabras_clave(self):
        """Verifica que clasifique como 'otro' cuando no hay palabras clave"""
        assert clasificar_mensaje("Hola, quiero agendar una cita") == "otro"
        assert clasificar_mensaje("Gracias por la atención") == "otro"

    def test_clasifica_normaliza_minusculas(self):
        """Verifica que la clasificación funcione independientemente de mayúsculas"""
        assert clasificar_mensaje("Tengo una QUEJA") == "queja"
        assert clasificar_mensaje("¿CÓMO CAMBIO EL ACEITE?") == "pregunta"


class TestEnrutamiento:
    """Pruebas para el enrutamiento de mensajes"""

    def test_construye_cadena_con_enrutamiento(self):
        """Verifica que se pueda construir la cadena de enrutamiento"""
        cadena = construir_cadena_con_enrutamiento()
        assert cadena is not None

    def test_construye_cadena_con_paso_clasificacion_personalizado(self):
        """Verifica que se pueda construir la cadena con un paso de clasificación personalizado"""
        clasificacion_falsa = RunnableLambda(lambda x: {"mensaje": x["mensaje"], "clasificacion": "otro"})
        cadena = construir_cadena_con_enrutamiento(clasificacion_falsa)
        assert cadena is not None


class TestFallbacks:
    """Pruebas para el manejo de errores con fallbacks"""

    def test_cadena_queja_usa_fallback_ante_fallo_del_modelo(self):
        """Verifica que el fallback se active cuando la cadena de quejas falla"""
        def fallar_a_proposito(x):
            raise ConnectionError("simulado")

        cadena_queja_falsa = RunnableLambda(fallar_a_proposito)
        cadena_queja_segura = construir_cadena_queja_segura(cadena_queja_falsa)

        resultado = cadena_queja_segura.invoke({"mensaje": "esto no funciona"})

        assert "equipo" in resultado.lower()

    def test_fallback_devuelve_respuesta_generica(self):
        """Verifica que el fallback devuelva la respuesta genérica configurada"""
        def fallar_a_proposito(x):
            raise RuntimeError("error simulado")

        cadena_falsa = RunnableLambda(fallar_a_proposito)
        cadena_segura = construir_cadena_queja_segura(cadena_falsa)

        resultado = cadena_segura.invoke({"mensaje": "test"})

        assert resultado == RESPUESTA_GENERICA


class TestProcesamientoSeguro:
    """Pruebas para el procesamiento seguro con try/except general"""

    def test_procesar_mensaje_seguro_no_propaga_excepciones(self):
        """Verifica que el try/except general capture excepciones no manejadas"""
        def clasificacion_falla(x):
            raise ConnectionError("simulado")

        clasificacion_falsa = RunnableLambda(clasificacion_falla)
        cadena_falsa = construir_cadena_con_enrutamiento(
            paso_clasificacion=clasificacion_falsa
        )

        resultado = procesar_mensaje_seguro(cadena_falsa, "mensaje de prueba")

        assert "no pudimos procesar" in resultado.lower()

    def test_procesar_mensaje_seguro_registra_error(self, capsys):
        """Verifica que el error se registre (print) cuando ocurre"""
        def clasificacion_falla(x):
            raise ValueError("error de prueba")

        clasificacion_falsa = RunnableLambda(clasificacion_falla)
        cadena_falsa = construir_cadena_con_enrutamiento(
            paso_clasificacion=clasificacion_falsa
        )

        resultado = procesar_mensaje_seguro(cadena_falsa, "mensaje de prueba")

        captured = capsys.readouterr()
        assert "Error procesando mensaje" in captured.out


class TestIntegracion:
    """Pruebas de integración del flujo completo"""

    def test_flujo_completo_sin_fallos(self):
        """Verifica que el flujo completo funcione sin errores (sin llamar a la API real)"""
        # Esta prueba verifica que la estructura del flujo sea correcta
        # sin hacer llamadas reales a la API
        clasificacion = clasificar_mensaje("¿Cómo cambio el aceite?")
        assert clasificacion == "pregunta"

        # Verificar que se pueda construir la cadena
        cadena = construir_cadena_con_enrutamiento()
        assert cadena is not None
