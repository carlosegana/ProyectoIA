"""
Recuperación semántica y prompt dinámico con fuente citada (Bloque 26).

Autor: Carlos Egaña

Se reconecta al índice que dejó indexar_corpus.py (sin recalcular embeddings),
recupera los k chunks más cercanos a la pregunta y arma un prompt que obliga al
modelo a citar cada afirmación con el número del chunk del que sale.

Se ejecuta desde la raíz del proyecto: python recuperacion.py "tu pregunta"
"""

import re
import sys

from indexar_corpus import CARPETA_VECTORSTORE, cargar_vectorstore

K_POR_DEFECTO = 3

PROMPT_TEMPLATE = """Responde la pregunta usando SOLO el contexto de abajo. Cita la \
fuente de cada afirmacion con su numero entre corchetes, como [1]. Si el contexto no \
alcanza para responder, dilo explicitamente en vez de inventar.

Contexto:
{contexto}

Pregunta: {pregunta}

Respuesta:"""


def formatear_contexto(chunks_recuperados):
    """Arma el contexto numerado para el prompt y un mapa numero -> fuente.
    Si un chunk no trae fuente se marca como 'desconocida': es la señal de que
    se indexó sin metadata."""
    lineas = []
    citas = {}
    for i, doc in enumerate(chunks_recuperados, start=1):
        lineas.append(f"[{i}] {doc.page_content}")
        citas[i] = doc.metadata.get("fuente", "desconocida")
    return "\n\n".join(lineas), citas


def construir_prompt(pregunta, directorio=CARPETA_VECTORSTORE, k=K_POR_DEFECTO, embeddings=None):
    """Recupera los k chunks más relevantes y devuelve (prompt, citas).
    Solo se conecta al índice existente: nunca reindexa."""
    vectorstore = cargar_vectorstore(directorio=directorio, embeddings=embeddings)
    retriever = vectorstore.as_retriever(search_kwargs={"k": k})
    contexto, citas = formatear_contexto(retriever.invoke(pregunta))
    return PROMPT_TEMPLATE.format(contexto=contexto, pregunta=pregunta), citas


def fuentes_citadas(respuesta, citas):
    """Resuelve los [n] de la respuesta del modelo contra el mapa de citas.
    Un número que no está en el contexto (alucinado) se marca como inválido en
    vez de lanzar un error."""
    resueltas = []
    for numero in dict.fromkeys(int(n) for n in re.findall(r"\[(\d+)\]", respuesta)):
        resueltas.append((numero, citas.get(numero, "cita inválida")))
    return resueltas


if __name__ == "__main__":
    pregunta = " ".join(sys.argv[1:]) or "Que hace el cliente si hay un TimeoutError?"
    try:
        prompt, citas = construir_prompt(pregunta)
    except ValueError as error:
        raise SystemExit(str(error))
    print(prompt)
    print(citas)
