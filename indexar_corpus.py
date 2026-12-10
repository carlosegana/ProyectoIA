"""
Indexa el corpus del proyecto en un vector store Chroma persistido en disco.
Implementa el Bloque 24: chunking, embeddings reales y persistencia.

Autor: Carlos Egaña

Se ejecuta desde la raíz del proyecto: python indexar_corpus.py
"""

import os
import time

#sin telemetría de chroma: el servicio no tiene por qué mandar datos de uso a terceros
os.environ.setdefault("ANONYMIZED_TELEMETRY", "False")

from dotenv import load_dotenv
from langchain_chroma import Chroma
from langchain_core.documents import Document
from langchain_google_genai import GoogleGenerativeAIEmbeddings
from langchain_text_splitters import RecursiveCharacterTextSplitter

from corpus_taller import CORPUS

load_dotenv()

#ruta absoluta: así el índice es el mismo desde cualquier carpeta donde se ejecute el script
CARPETA_VECTORSTORE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "vectorstore")
NOMBRE_COLECCION = "documentacion_taller"
MODELO_EMBEDDINGS = "models/gemini-embedding-001"

#splitter recursivo: el corpus son párrafos con una idea cada uno y el fijo los cortaría a mitad de palabra.
#300 caracteres alcanzan para una idea completa y el overlap es el 15%
CHUNK_SIZE = 300
CHUNK_OVERLAP = 45


def crear_chunks(corpus: list[dict]) -> list[Document]:
    """Parte cada documento en chunks, conservando la fuente de cada uno."""
    splitter = RecursiveCharacterTextSplitter(chunk_size=CHUNK_SIZE, chunk_overlap=CHUNK_OVERLAP)
    chunks = []
    for documento in corpus:
        chunks.extend(
            splitter.create_documents([documento["texto"]], metadatas=[{"fuente": documento["fuente"]}])
        )
    return chunks


def crear_embeddings() -> GoogleGenerativeAIEmbeddings:
    clave = os.getenv("GEMINI_API_KEY")
    if not clave:
        raise ValueError('Falta GEMINI_API_KEY. Defínela en tu archivo ".env".')
    return GoogleGenerativeAIEmbeddings(model=MODELO_EMBEDDINGS, google_api_key=clave)


def con_reintentos(operacion, max_intentos: int = 4, espera_inicial: float = 5):
    """Repite la operación solo si el error es de límite de peticiones (429).
    Espera el doble cada vez y, si se agotan los intentos, vuelve a lanzar el error."""
    espera = espera_inicial
    for intento in range(1, max_intentos + 1):
        try:
            return operacion()
        except Exception as error:
            mensaje = str(error)
            es_limite = "429" in mensaje or "RESOURCE_EXHAUSTED" in mensaje
            if not es_limite or intento == max_intentos:
                raise
            print(f"Límite de peticiones alcanzado. Reintento {intento} de {max_intentos - 1} en {espera} s...")
            time.sleep(espera)
            espera *= 2


def indexar(corpus=CORPUS, directorio: str = CARPETA_VECTORSTORE, embeddings=None) -> int:
    """Indexa el corpus y devuelve la cantidad de chunks. Los ids son fijos, así que
    volver a correrlo actualiza los chunks en vez de duplicarlos."""
    if embeddings is None:
        embeddings = crear_embeddings()
    chunks = crear_chunks(corpus)
    ids = [f"chunk_{i}" for i in range(len(chunks))]
    con_reintentos(lambda: Chroma.from_documents(
        documents=chunks,
        embedding=embeddings,
        ids=ids,
        collection_name=NOMBRE_COLECCION,
        persist_directory=directorio,
    ))
    return len(chunks)


def cargar_vectorstore(directorio: str = CARPETA_VECTORSTORE, embeddings=None) -> Chroma:
    """Se reconecta al índice que ya está en disco, sin calcular ningún embedding."""
    if embeddings is None:
        embeddings = crear_embeddings()
    return Chroma(
        collection_name=NOMBRE_COLECCION,
        embedding_function=embeddings,
        persist_directory=directorio,
    )


if __name__ == "__main__":
    try:
        total = indexar()
    except ValueError as error:
        raise SystemExit(str(error))
    except Exception as error:
        mensaje = str(error)
        if "429" in mensaje or "RESOURCE_EXHAUSTED" in mensaje:
            print("Límite de peticiones alcanzado. Espera un minuto y vuelve a ejecutar.")
        elif "API key" in mensaje or "401" in mensaje or "403" in mensaje:
            print('La API rechazó la clave. Revisa GEMINI_API_KEY en tu ".env".')
        else:
            print("No se pudo indexar el corpus:", type(error).__name__)
            print("Detalle técnico:", mensaje)
        raise SystemExit(1)

    print(f"Indexados {total} chunks en {CARPETA_VECTORSTORE}")
    print("Chunks guardados en disco:", cargar_vectorstore()._collection.count())
