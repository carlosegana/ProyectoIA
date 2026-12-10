"""
Registro de versiones del prompt del flujo RAG (Bloque 32).

Autor: Carlos Egaña

Las dos versiones salen del código real: la primera es la plantilla de
recuperacion.py (Bloque 26) y la segunda el prompt de logging_rag.py (Bloque 31),
con roles separados, contexto delimitado y filtro de inyección. Como el texto se
toma de las constantes y no se copia, la huella siempre coincide con el prompt
que se envía de verdad.

Se ejecuta con: python registro_prompts.py
"""

import difflib
import hashlib
from datetime import date

import logging_rag
from recuperacion import PROMPT_TEMPLATE

NOMBRE_PROMPT = "prompt_rag_taller"
MODELO_OBJETIVO = "gemini-3.5-flash-lite"


def huella_prompt(texto: str) -> str:
    return hashlib.sha256(texto.encode("utf-8")).hexdigest()[:12]


class RegistroDePrompts:
    def __init__(self):
        self.versiones = []

    def registrar(self, nombre, texto, autor, nota, modelo=None, fecha=None):
        version = {
            "nombre": nombre,
            "huella": huella_prompt(texto),
            "texto": texto,
            "autor": autor,
            "fecha": fecha or str(date.today()),
            "nota": nota,
            "modelo": modelo,
        }
        self.versiones.append(version)
        return version

    def ultima(self, nombre):
        candidatas = [v for v in self.versiones if v["nombre"] == nombre]
        return candidatas[-1] if candidatas else None

    def buscar(self, huella):
        """Responde 'qué prompt exacto produjo esta respuesta' a partir de la huella del log."""
        for version in self.versiones:
            if version["huella"] == huella:
                return version
        return None


def diff_prompts(anterior: str, nueva: str) -> list[str]:
    return list(difflib.unified_diff(
        anterior.split(), nueva.split(),
        fromfile="version_anterior", tofile="version_nueva", lineterm="",
    ))


def construir_registro() -> RegistroDePrompts:
    registro = RegistroDePrompts()
    registro.registrar(
        NOMBRE_PROMPT, PROMPT_TEMPLATE, "Carlos Egaña",
        "version inicial: una sola plantilla, con citas numeradas (Bloque 26)",
        modelo=MODELO_OBJETIVO,
    )
    registro.registrar(
        NOMBRE_PROMPT, logging_rag.PROMPT_COMPLETO, "Carlos Egaña",
        "separa sistema y usuario, delimita el contexto con etiquetas y agrega instruccion anti-inyeccion (Bloque 31)",
        modelo=MODELO_OBJETIVO,
    )
    return registro


registro = construir_registro()


if __name__ == "__main__":
    for v in registro.versiones:
        print(v["huella"], "-", v["nota"])
    v1, v2 = registro.versiones
    print("huellas distintas?", v1["huella"] != v2["huella"])
    print("ultima version activa:", registro.ultima(NOMBRE_PROMPT)["huella"])
    print("huella que loguea logging_rag:", logging_rag.VERSION_PROMPT)
    print()
    for linea in diff_prompts(v1["texto"], v2["texto"]):
        print(linea)
