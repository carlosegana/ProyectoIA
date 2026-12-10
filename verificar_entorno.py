"""
Comprueba que el entorno puede correr servicio_rag.py antes de la corrida final.

Autor: Carlos Egaña

Muestra la versión de cada paquete y si GEMINI_API_KEY está definida (nunca
imprime la clave). Termina con código 1 si falta algo.
Con --simulado no exige la clave ni el índice real, porque ese modo los crea solo.

Uso: python verificar_entorno.py [--simulado]
"""

import os
import sys
from importlib.metadata import PackageNotFoundError, version

from dotenv import load_dotenv

from errores_api import VALOR_DE_EJEMPLO

PAQUETES = [
    "langchain-core", "langchain-chroma", "langchain-google-genai", "langchain-text-splitters",
    "chromadb", "langgraph", "python-dotenv", "pytest",
]
VARIABLES = ["GEMINI_API_KEY"]
INDICE_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "vectorstore")


def contar_chunks() -> int:
    """Chunks guardados en la colección. La carpeta puede existir vacía (cargar el índice la crea),
    así que se cuenta el contenido real, sin llamar a la API."""
    if not os.path.isdir(INDICE_DIR):
        return 0
    try:
        import chromadb
        from indexar_corpus import NOMBRE_COLECCION

        cliente = chromadb.PersistentClient(path=INDICE_DIR)
        return cliente.get_collection(NOMBRE_COLECCION).count()
    except Exception:
        return 0


def verificar(simulado: bool) -> list[str]:
    problemas = []
    print("Python:", sys.version.split()[0])
    if sys.version_info < (3, 10):
        problemas.append("usar Python 3.10 o superior")

    for paquete in PAQUETES:
        try:
            print(f"{paquete}: {version(paquete)}")
        except PackageNotFoundError:
            print(f"{paquete}: NO instalado")
            problemas.append(f"instalar {paquete} (pip install -r requirements.txt)")

    for nombre in VARIABLES:
        valor = os.getenv(nombre)
        if not valor:
            estado = "FALTA"
        elif valor == VALOR_DE_EJEMPLO:
            estado = "FALTA (sigue el valor de ejemplo de .env.example)"
        else:
            estado = "definida"
        print(f"{nombre}: {estado}")
        if estado != "definida" and not simulado:
            problemas.append(f"poner tu clave real en {nombre} dentro del archivo .env")

    chunks = contar_chunks()
    hay_indice = chunks > 0
    print(f"indice en vectorstore/: {f'ok ({chunks} chunks)' if hay_indice else 'NO existe o esta vacio'}")
    if not hay_indice and not simulado:
        problemas.append("indexar el corpus (python indexar_corpus.py)")
    return problemas


if __name__ == "__main__":
    load_dotenv()
    problemas = verificar("--simulado" in sys.argv)
    print()
    if problemas:
        print("Pendiente: " + "; ".join(problemas))
        sys.exit(1)
    print("Entorno listo para la corrida final")
