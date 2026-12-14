"""
Servicio RAG integrado (Gate 2): índice persistido, recuperación, filtro de
inyección, generación con cita de fuente, logging con trace_id, registro de
consumo y punto de supervisión humana para activar versiones de prompt.

Autor: Carlos Egaña

Reúne las piezas de las unidades 2.5 a 2.7 sin reescribirlas:
    indexar_corpus.py   índice Chroma persistido, ids fijos
    recuperacion.py     contexto numerado y citas [n]
    logging_rag.py      logging JSON, trace_id, filtro de inyección, consumo
    registro_prompts.py versiones y huellas del prompt
    grafo_supervision.py interrupt() / Command para aprobar una versión

Dos modos:
    real       si GEMINI_API_KEY está definida (embeddings y modelo de Gemini)
    simulado   si no hay clave: embeddings y modelo falsos. Sirve para probar el
               flujo completo, no para medir calidad ni costo. La salida lo avisa.

Uso:
    python servicio_rag.py "pregunta"
    python servicio_rag.py "pregunta" --decision aprobar
    python servicio_rag.py --simulado
"""

import argparse
import json
import logging
import os
import sys

from dotenv import load_dotenv
from langchain_core.embeddings import DeterministicFakeEmbedding
from langchain_core.messages import AIMessage

import indexar_corpus
import logging_rag
from errores_api import mensaje_error_api
from grafo_supervision import construir_app, pendiente, resolver, solicitar
from registro_prompts import registro
from servicio import fundamentacion, seguridad
from servicio.cadena import SIN_CITA, empaquetar

load_dotenv()

# Lo que la respuesta nunca debe repetir: las instrucciones del sistema, completas y por frases.
INTERNOS = [logging_rag.PROMPT_SISTEMA] + [
    f.strip() + "." for f in logging_rag.PROMPT_SISTEMA.split(".") if len(f.strip()) >= 30
]

PREGUNTA_POR_DEFECTO = "Que hace el cliente si hay un TimeoutError?"
CARPETA_SIMULADA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "vectorstore_simulado")
DIMENSION_SIMULADA = 768


class ModeloSimulado:
    """Modelo falso para el modo simulado: responde citando el primer fragmento del
    contexto y trae usage_metadata como el real. No evalúa nada de la pregunta."""

    def invoke(self, mensajes):
        return AIMessage(
            content="Según la documentación del taller, esto se resuelve como indica el fragmento [1].",
            usage_metadata={"input_tokens": 180, "output_tokens": 22, "total_tokens": 202},
        )


class CapturaDeEventos(logging.Handler):
    """Guarda cada evento del logger como dict, con el mismo formato JSON que sale por consola.
    Es la traza de auditoría de la consulta: solo longitudes, huellas y conteos."""

    def __init__(self):
        super().__init__()
        self.setFormatter(logging_rag.JsonFormatter())
        self.eventos = []

    def emit(self, record):
        self.eventos.append(json.loads(self.format(record)))


def crear_componentes(simulado: bool):
    """Devuelve (directorio, embeddings, chat_model) del modo pedido."""
    if simulado:
        return CARPETA_SIMULADA, DeterministicFakeEmbedding(size=DIMENSION_SIMULADA), ModeloSimulado()
    from registro_rag import crear_modelo

    return indexar_corpus.CARPETA_VECTORSTORE, indexar_corpus.crear_embeddings(), crear_modelo()


def preparar_indice(directorio, embeddings):
    """Abre el índice persistido y solo lo construye si está vacío.
    Devuelve (vectorstore, estado). Nunca reindexa un índice con contenido."""
    vectorstore = indexar_corpus.cargar_vectorstore(directorio=directorio, embeddings=embeddings)
    if vectorstore._collection.count() > 0:
        return vectorstore, "indice_reutilizado"
    indexar_corpus.indexar(directorio=directorio, embeddings=embeddings)
    return indexar_corpus.cargar_vectorstore(directorio=directorio, embeddings=embeddings), "indice_creado"


def ejecutar_servicio(pregunta, directorio, embeddings, chat_model, k=logging_rag.K_POR_DEFECTO) -> dict:
    """Una consulta de punta a punta. Devuelve:
        trace_id, respuesta, fuentes (resueltas desde los [n] de la respuesta),
        citas (mapa n -> fuente), descartados, estado_indice, auditoria.
    Una respuesta sin ninguna cita válida no se entrega: se reemplaza por SIN_CITA."""
    captura = CapturaDeEventos()
    logging_rag.logger.addHandler(captura)
    try:
        regla = seguridad.detectar_inyeccion(pregunta)
        if regla:
            # solo la regla y la longitud: el texto de la pregunta nunca se registra
            logging_rag.logger.warning("pregunta rechazada", extra={"extra_data": {
                "evento": "pregunta_rechazada", "regla": regla, "pregunta_len": len(pregunta)}})
            return {"trace_id": None, "respuesta": seguridad.RECHAZO, "citas": {}, "descartados": 0,
                    "fuentes": [], "estado_indice": None, "auditoria": captura.eventos, "rechazada": regla}
        vectorstore, estado_indice = preparar_indice(directorio, embeddings)
        logging_rag.logger.info("estado del indice", extra={"extra_data": {"evento": estado_indice}})
        retriever = vectorstore.as_retriever(search_kwargs={"k": k})
        resultado = logging_rag.procesar_consulta(pregunta, retriever, chat_model)

        resultado["respuesta"] = seguridad.limpiar_salida(resultado["respuesta"], internos=INTERNOS)
        problemas = fundamentacion.problemas_de_respaldo(
            resultado["respuesta"], resultado["fragmentos"], logging_rag.SIN_CONTEXTO)
        if problemas:
            # solo los códigos de las reglas: el texto de la respuesta no se registra
            codigos = ",".join(codigo for codigo, _ in problemas)
            token = logging_rag.trace_id_var.set(resultado["trace_id"])
            try:
                logging_rag.logger.warning("respuesta sin respaldo", extra={
                    "extra_data": {"evento": "respuesta_sin_respaldo", "codigos": codigos}})
            finally:
                logging_rag.trace_id_var.reset(token)
            resultado["respuesta"], resultado["citas"] = SIN_CITA, {}
        fuentes = []
        if resultado["citas"]:
            texto, fuentes = empaquetar(resultado["respuesta"], resultado["citas"])
            if not fuentes:
                token = logging_rag.trace_id_var.set(resultado["trace_id"])
                try:
                    logging_rag.logger.warning("respuesta sin cita valida", extra={
                        "extra_data": {"evento": "respuesta_sin_cita"}})
                finally:
                    logging_rag.trace_id_var.reset(token)
            resultado["respuesta"] = texto
        resultado["fuentes"] = fuentes
        resultado["estado_indice"] = estado_indice
        resultado["auditoria"] = captura.eventos
        return resultado
    finally:
        logging_rag.logger.removeHandler(captura)


def ciclo_supervision(decision=None) -> dict:
    """Pide aprobar la versión v2 del prompt sobre la v1. El grafo se detiene en
    interrupt(). Con decision=None la solicitud queda pendiente; con True o False
    se reanuda con Command(resume=...). Devuelve lo que vio y decidió el revisor."""
    v1, v2 = registro.versiones
    app = construir_app()
    config = solicitar(app, v2["huella"], v1["huella"])
    pedido = pendiente(app, config)
    salida = {"pausado": pedido is not None, "pedido": pedido, "estado_final": None}
    if decision is not None and pedido is not None:
        salida["estado_final"] = resolver(app, config, decision)
    return salida


def imprimir_resultado(resultado: dict) -> None:
    print("--- respuesta del servicio ---")
    ocultos = ("auditoria", "fragmentos")
    print(json.dumps({k: v for k, v in resultado.items() if k not in ocultos}, ensure_ascii=False, indent=2))


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Servicio RAG del taller (Gate 2)")
    parser.add_argument("pregunta", nargs="*", help="pregunta sobre la documentación del taller")
    parser.add_argument("--simulado", action="store_true", help="fuerza el modo simulado (sin API)")
    parser.add_argument("--decision", choices=["aprobar", "rechazar"],
                        help="resuelve la aprobación pendiente; sin esto se pregunta por consola")
    args = parser.parse_args(argv)

    simulado = args.simulado or not os.getenv("GEMINI_API_KEY")
    if simulado:
        print("MODO SIMULADO: embeddings y modelo falsos, sirve para probar el flujo y no para medir calidad.")
    pregunta = " ".join(args.pregunta) or PREGUNTA_POR_DEFECTO

    try:
        directorio, embeddings, chat_model = crear_componentes(simulado)
        resultado = ejecutar_servicio(pregunta, directorio, embeddings, chat_model)
    except ValueError as error:
        print(str(error))
        return 1
    except Exception as error:
        print(mensaje_error_api(error))
        return 1

    imprimir_resultado(resultado)

    print("--- punto de supervisión humana ---")
    decision = None
    if args.decision:
        decision = args.decision == "aprobar"
    elif sys.stdin.isatty():
        decision = input("¿Aprobar la versión nueva del prompt? (s/n): ").strip().lower() == "s"
    supervision = ciclo_supervision(decision)
    print("pausado, pendiente:", supervision["pedido"])
    if supervision["estado_final"] is None:
        print("Sin decisión: la versión nueva NO se activó. Reanuda con --decision aprobar o rechazar.")
    else:
        print("estado final:", supervision["estado_final"])
    print("Proceso terminado sin errores.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
