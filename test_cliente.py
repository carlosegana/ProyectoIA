import pytest
from unittest.mock import patch, Mock
from src.consumir_gemini import (
    armar_peticion,
    enviar_peticion,
    con_reintento,
    extraer_texto,
    calcular_costo,
    parsear_respuesta_json,
    ErrorCredencial,
    PRECIOS,
)


class TestArmarPeticion:
    """Pruebas para la función armar_peticion"""

    def test_armar_peticion_pregunta_vacia_raise_error(self):
        """Verifica que armar_peticion levante ValueError si la pregunta está vacía"""
        with pytest.raises(ValueError, match="La pregunta no puede estar vacía"):
            armar_peticion("gemini-2.5-flash", "", "Eres un asistente")

    def test_armar_peticion_url_correcta(self):
        """Verifica que la URL se construya correctamente"""
        url, body = armar_peticion("gemini-2.5-flash", "Hola", "Eres un asistente")
        assert url == "https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent"

    def test_armar_peticion_body_basico(self):
        """Verifica que el body tenga la estructura básica correcta"""
        url, body = armar_peticion("gemini-2.5-flash", "Hola", "Eres un asistente")
        assert "contents" in body
        assert body["contents"][0]["parts"][0]["text"] == "Hola"
        assert "systemInstruction" in body
        assert body["systemInstruction"]["parts"][0]["text"] == "Eres un asistente"

    def test_armar_peticion_sin_system_instruction(self):
        """Verifica que no se incluya systemInstruction si está vacío"""
        url, body = armar_peticion("gemini-2.5-flash", "Hola", "")
        assert "systemInstruction" not in body

    def test_armar_peticion_con_response_schema(self):
        """Verifica que se incluya el response_schema cuando se proporciona"""
        schema = {"type": "OBJECT", "properties": {"respuesta": {"type": "STRING"}}}
        url, body = armar_peticion("gemini-2.5-flash", "Hola", "Eres un asistente", schema)
        assert "generationConfig" in body
        assert body["generationConfig"]["responseMimeType"] == "application/json"
        assert body["generationConfig"]["responseSchema"] == schema


class TestEnviarPeticion:
    """Pruebas para la función enviar_peticion"""

    @patch("src.consumir_gemini.API_KEY", "")
    def test_enviar_peticion_sin_api_key(self):
        """Verifica que envíe ErrorCredencial si no hay API key"""
        url = "https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent"
        body = {"contents": [{"parts": [{"text": "Hola"}]}]}
        with pytest.raises(ErrorCredencial, match="No hay GEMINI_API_KEY"):
            enviar_peticion(url, body)

    @patch("src.consumir_gemini.requests.post")
    @patch("src.consumir_gemini.API_KEY", "test_key")
    def test_enviar_peticion_credencial_invalida_401(self, mock_post):
        """Verifica que envíe ErrorCredencial con status 401"""
        mock_response = Mock()
        mock_response.status_code = 401
        mock_response.text = "Unauthorized"
        mock_post.return_value = mock_response

        url = "https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent"
        body = {"contents": [{"parts": [{"text": "Hola"}]}]}

        with pytest.raises(ErrorCredencial, match="Credencial inválida"):
            enviar_peticion(url, body)

    @patch("src.consumir_gemini.requests.post")
    @patch("src.consumir_gemini.API_KEY", "test_key")
    def test_enviar_peticion_credencial_invalida_400(self, mock_post):
        """Verifica que envíe ErrorCredencial con status 400 si menciona API key"""
        mock_response = Mock()
        mock_response.status_code = 400
        mock_response.text = "Invalid API key"
        mock_post.return_value = mock_response

        url = "https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent"
        body = {"contents": [{"parts": [{"text": "Hola"}]}]}

        with pytest.raises(ErrorCredencial, match="Credencial inválida"):
            enviar_peticion(url, body)

    @patch("src.consumir_gemini.requests.post")
    @patch("src.consumir_gemini.API_KEY", "test_key")
    def test_enviar_peticion_limite_de_uso_429(self, mock_post):
        """Verifica que envíe TimeoutError con status 429"""
        mock_response = Mock()
        mock_response.status_code = 429
        mock_response.headers = {"Retry-After": "60"}
        mock_response.text = "Rate limit exceeded"
        mock_post.return_value = mock_response

        url = "https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent"
        body = {"contents": [{"parts": [{"text": "Hola"}]}]}

        with pytest.raises(TimeoutError, match="Límite excedido"):
            enviar_peticion(url, body)

    @patch("src.consumir_gemini.requests.post")
    @patch("src.consumir_gemini.API_KEY", "test_key")
    def test_enviar_peticion_error_servidor_500(self, mock_post):
        """Verifica que envíe TimeoutError con status 500+"""
        mock_response = Mock()
        mock_response.status_code = 500
        mock_response.text = "Internal Server Error"
        mock_post.return_value = mock_response

        url = "https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent"
        body = {"contents": [{"parts": [{"text": "Hola"}]}]}

        with pytest.raises(TimeoutError, match="El proveedor no pudo procesar"):
            enviar_peticion(url, body)

    @patch("src.consumir_gemini.requests.post")
    @patch("src.consumir_gemini.API_KEY", "test_key")
    def test_enviar_peticion_exito(self, mock_post):
        """Verifica que devuelva el JSON cuando la petición es exitosa"""
        mock_response = Mock()
        mock_response.status_code = 200
        mock_response.text = "OK"
        mock_response.json.return_value = {"candidates": [{"content": {"parts": [{"text": "Hola"}]}}]}
        mock_post.return_value = mock_response

        url = "https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent"
        body = {"contents": [{"parts": [{"text": "Hola"}]}]}

        resultado = enviar_peticion(url, body)
        assert resultado == {"candidates": [{"content": {"parts": [{"text": "Hola"}]}}]}


class TestConReintento:
    """Pruebas para la función con_reintento"""

    def test_con_reintento_intentos_invalidos(self):
        """Verifica que levante ValueError si intentos < 1"""
        with pytest.raises(ValueError, match="intentos tiene que ser al menos 1"):
            con_reintento(lambda: "resultado", intentos=0)

    @patch("src.consumir_gemini.time.sleep")
    def test_con_reintento_agota_intentos(self, mock_sleep):
        """Verifica que agote los intentos y lance el error final"""
        def siempre_falla():
            raise TimeoutError("simulado")

        with pytest.raises(TimeoutError, match="simulado"):
            con_reintento(siempre_falla, intentos=3)

        # Verifica que time.sleep fue llamado 2 veces (3 intentos - 1 éxito)
        assert mock_sleep.call_count == 2

    @patch("src.consumir_gemini.time.sleep")
    def test_con_reintento_exito_primer_intento(self, mock_sleep):
        """Verifica que no reintente si el primer intento tiene éxito"""
        def tiene_exito():
            return "resultado"

        resultado = con_reintento(tiene_exito, intentos=3)
        assert resultado == "resultado"
        mock_sleep.assert_not_called()

    def test_con_reintento_no_reintenta_value_error(self):
        """Verifica que NO reintente si el error es ValueError (no TimeoutError)"""
        def falla_value_error():
            raise ValueError("simulado")

        with pytest.raises(ValueError, match="simulado"):
            con_reintento(falla_value_error, intentos=3)

    @patch("src.consumir_gemini.time.sleep")
    def test_con_reintento_segundo_intento_exito(self, mock_sleep):
        """Verifica que reintente y tenga éxito en el segundo intento"""
        intentos = [0]

        def falla_luego_exito():
            intentos[0] += 1
            if intentos[0] == 1:
                raise TimeoutError("primer fallo")
            return "exito"

        resultado = con_reintento(falla_luego_exito, intentos=3)
        assert resultado == "exito"
        assert mock_sleep.call_count == 1


class TestExtraerTexto:
    """Pruebas para la función extraer_texto"""

    def test_extraer_texto_exito(self):
        """Verifica que extraiga el texto correctamente"""
        datos = {
            "candidates": [
                {"content": {"parts": [{"text": "Respuesta del modelo"}]}}
            ]
        }
        resultado = extraer_texto(datos)
        assert resultado == "Respuesta del modelo"

    def test_extraer_texto_estructura_invalida(self):
        """Verifica que levante RuntimeError si la estructura es inválida"""
        datos = {"candidates": []}
        with pytest.raises(RuntimeError, match="La respuesta no recibe el texto generado"):
            extraer_texto(datos)

    def test_extraer_texto_con_finish_reason(self):
        """Verifica que incluya finishReason en el mensaje de error si está disponible"""
        datos = {
            "candidates": [
                {"finishReason": "SAFETY", "content": {"parts": []}}
            ]
        }
        with pytest.raises(RuntimeError, match="finishReason: SAFETY"):
            extraer_texto(datos)


class TestCalcularCosto:
    """Pruebas para la función calcular_costo"""

    def test_calcular_costo_completo(self):
        """Verifica el cálculo de costo con todos los componentes"""
        datos = {
            "usageMetadata": {
                "promptTokenCount": 1000,
                "candidatesTokenCount": 500,
                "thoughtsTokenCount": 200
            }
        }
        precio_entrada = 0.30 / 1_000_000
        precio_salida = 2.50 / 1_000_000

        costo = calcular_costo(datos, precio_entrada, precio_salida)
        esperado = (1000 * precio_entrada) + ((500 + 200) * precio_salida)
        assert costo == esperado

    def test_calcular_costo_sin_razonamiento(self):
        """Verifica el cálculo cuando no hay tokens de razonamiento"""
        datos = {
            "usageMetadata": {
                "promptTokenCount": 1000,
                "candidatesTokenCount": 500
            }
        }
        precio_entrada = 0.30 / 1_000_000
        precio_salida = 2.50 / 1_000_000

        costo = calcular_costo(datos, precio_entrada, precio_salida)
        esperado = (1000 * precio_entrada) + (500 * precio_salida)
        assert costo == esperado

    def test_calcular_costo_metadata_faltante(self):
        """Verifica que use 0 si usageMetadata no está presente"""
        datos = {}
        precio_entrada = 0.30 / 1_000_000
        precio_salida = 2.50 / 1_000_000

        costo = calcular_costo(datos, precio_entrada, precio_salida)
        assert costo == 0.0


class TestParsearRespuestaJson:
    """Pruebas para la función parsear_respuesta_json"""

    def test_parsear_respuesta_json_valido(self):
        """Verifica que parsee JSON válido correctamente"""
        texto = '{"categoria": "motor", "nivel": 3}'
        resultado = parsear_respuesta_json(texto)
        assert resultado == {"categoria": "motor", "nivel": 3}

    def test_parsear_respuesta_json_con_backticks(self):
        """Verifica que elimine backticks de código markdown"""
        texto = '```json\n{"categoria": "motor", "nivel": 3}\n```'
        resultado = parsear_respuesta_json(texto)
        assert resultado == {"categoria": "motor", "nivel": 3}

    def test_parsear_respuesta_json_invalido(self):
        """Verifica que levante ValueError si el JSON es inválido"""
        texto = 'esto no es json'
        with pytest.raises(ValueError, match="no es JSON válido"):
            parsear_respuesta_json(texto)

    def test_parsear_respuesta_json_claves_faltantes(self):
        """Verifica que levante ValueError si faltan claves requeridas"""
        texto = '{"categoria": "motor"}'
        with pytest.raises(ValueError, match="no tiene la estructura esperada"):
            parsear_respuesta_json(texto, claves_requeridas=["categoria", "nivel"])

    def test_parsear_respuesta_json_claves_correctas(self):
        """Verifica que no levante error si todas las claves están presentes"""
        texto = '{"categoria": "motor", "nivel": 3}'
        resultado = parsear_respuesta_json(texto, claves_requeridas=["categoria", "nivel"])
        assert resultado == {"categoria": "motor", "nivel": 3}

    def test_parsear_respuesta_json_no_dict(self):
        """Verifica que levante error si el resultado no es un dict"""
        texto = '["array", "en", "vez", "de", "objeto"]'
        with pytest.raises(ValueError, match="no tiene la estructura esperada"):
            parsear_respuesta_json(texto, claves_requeridas=["categoria"])
