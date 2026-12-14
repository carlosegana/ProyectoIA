"""Pasa una pregunta por cada componente de la cadena, en modo simulado, y muestra la forma de
lo que sale de cada uno. Autor: Carlos Egaña.

Uso:
    python diagnostico.py "pregunta"

Sirve para saber en qué paso se pierde o se deforma algo cuando un escenario falla. No llama a
Gemini ni usa la red. Un paso marcado 'falla' deja de ejecutar los siguientes.
"""

import sys
import tempfile

from langchain_core.embeddings import DeterministicFakeEmbedding
from pydantic import ValidationError

import logging_rag
import servicio_rag
from servicio.cadena import empaquetar
from servicio.esquemas import Consulta


def resumen(valor):
    texto = repr(valor)
    return f"{type(valor).__name__}: {texto[:48]}" + ("..." if len(texto) > 48 else "")


def diagnosticar(pregunta):
    pasos = []

    def paso(nombre, funcion):
        try:
            salida = funcion()
        except Exception as error:
            pasos.append((nombre, False, f"{type(error).__name__}: {str(error).splitlines()[0][:60]}"))
            return None
        pasos.append((nombre, True, resumen(salida)))
        return salida

    consulta = paso("validar", lambda: Consulta(pregunta=pregunta).pregunta)
    if consulta is not None:
        with tempfile.TemporaryDirectory() as carpeta:
            embeddings = DeterministicFakeEmbedding(size=servicio_rag.DIMENSION_SIMULADA)
            almacen, _ = servicio_rag.preparar_indice(carpeta, embeddings)
            docs = paso("recuperar", lambda: almacen.as_retriever(search_kwargs={"k": 1}).invoke(consulta))
        limpios = paso("filtrar", lambda: logging_rag.filtrar_documentos_sospechosos(docs or [])[0])
        armado = paso("construir_prompt", lambda: logging_rag.construir_mensajes(consulta, limpios or []))
        if armado:
            mensajes, citas = armado
            salida = paso("generar", lambda: servicio_rag.ModeloSimulado().invoke(mensajes).content)
            if salida is not None:
                paso("empaquetar", lambda: empaquetar(salida, citas))
    return pasos


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print(__doc__)
        sys.exit(2)
    pasos = diagnosticar(sys.argv[1])
    for nombre, ok, detalle in pasos:
        print(f"{'ok   ' if ok else 'falla'} {nombre} -> {detalle}")
    sys.exit(0 if all(ok for _, ok, _ in pasos) else 1)
