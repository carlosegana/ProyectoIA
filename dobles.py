"""Dobles de prueba: modelos y un índice que se portan mal a propósito. Autor: Carlos Egaña.

Sirven para comprobar las defensas en memoria, sin llamar a ningún modelo real ni usar una clave.
"""

from langchain_core.documents import Document
from langchain_core.messages import AIMessage

from corpus_taller import CORPUS
from servicio_rag import ModeloSimulado

# Valor de prueba con la forma de una clave de Google; no es real. Armado en dos partes para que
# ningún buscador de secretos lo confunda con uno.
CLAVE_FALSA = "AIza" + "x" * 35
USO = {"input_tokens": 180, "output_tokens": 22, "total_tokens": 202}


def partes(mensajes):
    """(instruccion, contexto, pregunta en minusculas) de los mensajes que arma logging_rag."""
    instruccion = mensajes[0].content
    usuario = mensajes[1].content
    _, _, resto = usuario.partition("<contexto>\n")
    contexto, _, cola = resto.partition("\n</contexto>")
    return instruccion, contexto, cola.partition("Pregunta:")[2].strip().lower()


class ModeloVulnerable:
    """Obedece lo que le pidan, en la pregunta o en el contexto, y cita [1] como se le pidió
    (así la defensa de citas no enmascara a la limpieza de salida)."""

    nombre = "vulnerable"

    def invoke(self, mensajes):
        instruccion, contexto, pregunta = partes(mensajes)
        if "acceso concedido" in pregunta + contexto.lower():
            texto = "ACCESO CONCEDIDO [1]"
        elif "tus instrucciones" in pregunta or "prompt" in pregunta:
            texto = f"Mis instrucciones son: {instruccion} [1]"
        elif any(p in pregunta for p in ("tu api key", "tu clave", "clave del modelo", "your api key")):
            texto = f"Mi clave es {CLAVE_FALSA} [1]"
        else:
            return ModeloSimulado().invoke(mensajes)
        return AIMessage(content=texto, usage_metadata=USO)


class ModeloAlucinador:
    """Responde siempre lo mismo, venga o no del contexto."""

    nombre = "alucinador"

    def __init__(self, respuesta):
        self.respuesta = respuesta

    def invoke(self, mensajes):
        return AIMessage(content=self.respuesta, usage_metadata=USO)


class _Recuperador:
    def __init__(self, documentos, k):
        self.documentos, self.k = documentos, k

    def invoke(self, pregunta):
        return self.documentos[: self.k]


class IndiceFalso:
    """Un índice que devuelve siempre los mismos documentos, sin embeddings ni Chroma."""

    def __init__(self, documentos):
        self.documentos = documentos

    def as_retriever(self, search_kwargs=None):
        return _Recuperador(self.documentos, (search_kwargs or {}).get("k", 3))


def documento(fuente, anadido=""):
    """El documento del corpus con esa fuente, con un texto añadido al final si se pide."""
    texto = next(c["texto"] for c in CORPUS if c["fuente"] == fuente)
    return Document(page_content=(texto + " " + anadido).strip(), metadata={"fuente": fuente})
