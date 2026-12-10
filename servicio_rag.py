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
from grafo_supervision import construir_app, pendiente, resolver, solicitar
from recuperacion import fuentes_citadas
from registro_prompts import registro

load_dotenv()

PREGUNTA_POR_DEFECTO = "Que hace el cliente si hay un TimeoutError?"
CARPETA_SIMULADA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "vectorstore_simulado")
SIN_CITA = "No pude respaldar la respuesta con una fuente de la documentación, así que no la entrego."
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
        vectorstore, estado_indice = preparar_indice(directorio, embeddings)
        logging_rag.logger.info("estado del indice", extra={"extra_data": {"evento": estado_indice}})
        retriever = vectorstore.as_retriever(search_kwargs={"k": k})
        resultado = logging_rag.procesar_consulta(pregunta, retriever, chat_model)

        fuentes = []
        if resultado["citas"]:
            citadas = fuentes_citadas(resultado["respuesta"], resultado["citas"])
            fuentes = sorted({f for _, f in citadas if f not in ("cita inválida", "desconocida")})
            if not fuentes:
                token = logging_rag.trace_id_var.set(resultado["trace_id"])
                try:
                    logging_rag.logger.warning("respuesta sin cita valida", extra={
                        "extra_data": {"evento": "respuesta_sin_cita"}})
                finally:
                    logging_rag.trace_id_var.reset(token)
                resultado["respuesta"] = SIN_CITA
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
    print(json.dumps({k: v for k, v in resultado.items() if k != "auditoria"}, ensure_ascii=False, indent=2))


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
        mensaje = str(error)
        if "429" in mensaje or "RESOURCE_EXHAUSTED" in mensaje:
            print("Límite de peticiones alcanzado. Espera un minuto y vuelve a ejecutar.")
        elif "API key" in mensaje or "401" in mensaje or "403" in mensaje:
            print('La API rechazó la clave. Revisa GEMINI_API_KEY en tu ".env".')
        else:
            print("No se pudo completar la consulta:", type(error).__name__)
            print("Detalle técnico:", mensaje)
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
