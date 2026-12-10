"""
Registro de latencia y costo del flujo RAG completo (Bloque 28).

Autor: Carlos Egaña

Mide por separado cada etapa (embed de la pregunta, búsqueda vectorial y
generación) y guarda los tokens reales que devuelve el modelo, una corrida por
línea en registros_latencia_costo.jsonl.

Se ejecuta desde la raíz del proyecto, con el índice creado y la clave real:
    python registro_rag.py "pregunta" [k]
"""

import json
import os
import sys
import time
from contextlib import contextmanager
from datetime import datetime, timezone

from dotenv import load_dotenv

from errores_api import leer_clave, mensaje_error_api
from indexar_corpus import CARPETA_VECTORSTORE, cargar_vectorstore, crear_embeddings
from recuperacion import PROMPT_TEMPLATE, formatear_contexto
from src.consumir_gemini import PRECIOS

load_dotenv()

MODELO_GENERACION = "gemini-3.5-flash-lite"
ARCHIVO_REGISTROS = "registros_latencia_costo.jsonl"


@contextmanager
def medir(tiempos, etapa):
    #perf_counter y no time.time(): no depende de ajustes del reloj del sistema
    inicio = time.perf_counter()
    try:
        yield
    finally:
        tiempos[etapa] = time.perf_counter() - inicio


def costo_estimado(tokens, modelo=MODELO_GENERACION):
    """Costo en USD de la generación, con los tokens reales y la tabla PRECIOS.
    Devuelve None si no hay datos de uso o si el modelo no está en PRECIOS.
    No incluye el costo del embedding de la pregunta."""
    if not tokens or modelo not in PRECIOS:
        return None
    precio_entrada, precio_salida = PRECIOS[modelo]
    return tokens.get("input_tokens", 0) * precio_entrada + tokens.get("output_tokens", 0) * precio_salida


def crear_modelo():
    from langchain_google_genai import ChatGoogleGenerativeAI

    return ChatGoogleGenerativeAI(model=MODELO_GENERACION, google_api_key=leer_clave())


def registrar_consulta(pregunta, directorio=CARPETA_VECTORSTORE, k=3, embeddings=None, chat_model=None):
    """Corre una consulta RAG completa midiendo cada etapa. Devuelve el registro."""
    tiempos = {}
    if embeddings is None:
        embeddings = crear_embeddings()
    if chat_model is None:
        chat_model = crear_modelo()
    vectorstore = cargar_vectorstore(directorio=directorio, embeddings=embeddings)

    with medir(tiempos, "embed_query"):
        vector = embeddings.embed_query(pregunta)

    with medir(tiempos, "busqueda_vectorial"):
        chunks = vectorstore.similarity_search_by_vector(vector, k=k)

    contexto, _ = formatear_contexto(chunks)
    prompt = PROMPT_TEMPLATE.format(contexto=contexto, pregunta=pregunta)

    with medir(tiempos, "generacion"):
        respuesta = chat_model.invoke(prompt)

    tokens = dict(respuesta.usage_metadata) if respuesta.usage_metadata else None
    costo = costo_estimado(tokens)
    return {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "pregunta": pregunta,
        "k": k,
        "modelo": MODELO_GENERACION,
        "tiempos_ms": {etapa: round(s * 1000, 2) for etapa, s in tiempos.items()},
        "tiempo_total_ms": round(sum(tiempos.values()) * 1000, 2),
        "tokens": tokens,
        "costo_usd": None if costo is None else round(costo, 8),
    }


def guardar_registro(registro, ruta=ARCHIVO_REGISTROS):
    """Agrega el registro como una línea JSON al final del archivo."""
    with open(ruta, "a", encoding="utf-8") as archivo:
        archivo.write(json.dumps(registro, ensure_ascii=False) + "\n")


if __name__ == "__main__":
    pregunta = sys.argv[1] if len(sys.argv) > 1 else "que hace el cliente si hay un TimeoutError"
    k = int(sys.argv[2]) if len(sys.argv) > 2 else 3
    try:
        registro = registrar_consulta(pregunta, k=k)
    except ValueError as error:
        raise SystemExit(str(error))
    except Exception as error:
        raise SystemExit(mensaje_error_api(error))
    print(json.dumps(registro, indent=2, ensure_ascii=False))
    guardar_registro(registro)
