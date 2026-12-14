"""Configuración común de pytest. Autor: Carlos Egaña.

Algunos módulos antiguos (enrutamiento.py) crean un cliente de Gemini al importarse. Sin clave,
la recolección de pruebas se interrumpía con DefaultCredentialsError antes de ejecutar nada.
Aquí se define el valor de ejemplo de .env.example solo si la variable no existe, para que
`python -m pytest -q` funcione en un clon recién hecho sin tocar nada. Ninguna prueba llama a
Gemini con este valor: el servicio lo trata como clave ausente.
"""

import os

os.environ.setdefault("GEMINI_API_KEY", "tu_api_key_aqui")
