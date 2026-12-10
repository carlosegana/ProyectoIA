"""
Evaluación de la recuperación del RAG: precisión y recall sobre un conjunto de
preguntas etiquetadas a mano (Bloque 27).

Autor: Carlos Egaña

Las etiquetas se escribieron leyendo corpus_taller.py, antes de correr el
retriever. Los ids son los que asigna indexar_corpus.py: chunk_0 es el primer
documento del corpus, chunk_1 el segundo, y así (cada documento cabe en un chunk).

Se ejecuta desde la raíz del proyecto, con el índice ya creado y la clave real:
    python evaluacion_recuperacion.py
Guarda el registro de cada corrida en resultados_evaluacion_k<K>.txt (un archivo por valor de k,
para no pisar la corrida anterior al comparar k=1 con k=3).
"""

import sys
from datetime import date

from errores_api import mensaje_error_api
from indexar_corpus import (
    CARPETA_VECTORSTORE,
    CHUNK_OVERLAP,
    CHUNK_SIZE,
    cargar_vectorstore,
)

K = 3

#chunk_0 reintentos, chunk_1 credenciales, chunk_2 costo, chunk_3 modelo, chunk_4 agente herramientas,
#chunk_5 supervisión humana, chunk_6 enrutamiento, chunk_7 pruebas, chunk_8 métrica F1
CASOS_EVALUACION = [
    {"pregunta": "cuantas veces reintenta el cliente una peticion que falla",
     "ids_relevantes": {"chunk_0"}},
    {"pregunta": "que pasa si la api key es invalida",
     "ids_relevantes": {"chunk_1"}},
    {"pregunta": "como se calcula el costo de una peticion",
     "ids_relevantes": {"chunk_2"}},
    {"pregunta": "que modelo se eligio y por que",
     "ids_relevantes": {"chunk_3"}},
    {"pregunta": "como decide el agente que herramienta usar",
     "ids_relevantes": {"chunk_4"}},
    {"pregunta": "que herramientas tiene el agente del taller",
     "ids_relevantes": {"chunk_4"}},
    {"pregunta": "quien aprueba un reembolso y cuanto tiempo tiene para hacerlo",
     "ids_relevantes": {"chunk_5"}},
    {"pregunta": "como se clasifican los mensajes de los clientes",
     "ids_relevantes": {"chunk_6"}},
    {"pregunta": "las pruebas llaman a la api real o usan mocks",
     "ids_relevantes": {"chunk_7"}},
    {"pregunta": "por que el F1 no se usa como unica medida de calidad",
     "ids_relevantes": {"chunk_8"}},
    #sin respuesta en el corpus: el recall no está definido y se ignora en el promedio
    {"pregunta": "cuanto cuesta un cambio de aceite en el taller",
     "ids_relevantes": set()},
]


def precision_at_k(ids_recuperados, ids_relevantes):
    """Fracción de los ids recuperados que son relevantes (0.0 si no hay ninguno)."""
    if not ids_recuperados:
        return 0.0
    acertados = [i for i in ids_recuperados if i in ids_relevantes]
    return len(acertados) / len(ids_recuperados)


def recall_at_k(ids_recuperados, ids_relevantes):
    """Fracción de los ids relevantes que se recuperaron (None si el caso no tiene ninguno)."""
    if not ids_relevantes:
        return None
    acertados = [i for i in ids_recuperados if i in ids_relevantes]
    return len(acertados) / len(ids_relevantes)


def f1(precision, recall):
    if precision + recall == 0:
        return 0.0
    return 2 * precision * recall / (precision + recall)


def promediar(valores):
    """Promedio que ignora los None y evita dividir por cero."""
    validos = [v for v in valores if v is not None]
    return sum(validos) / len(validos) if validos else 0.0


def evaluar_recuperacion(retriever, casos, k=K):
    """Corre cada caso contra el retriever y promedia precisión y recall."""
    resultados = []
    for caso in casos:
        chunks = retriever.invoke(caso["pregunta"])
        ids_recuperados = [c.id for c in chunks][:k]
        resultados.append({
            "pregunta": caso["pregunta"],
            "ids_recuperados": ids_recuperados,
            "precision": precision_at_k(ids_recuperados, caso["ids_relevantes"]),
            "recall": recall_at_k(ids_recuperados, caso["ids_relevantes"]),
        })
    precision_promedio = promediar(r["precision"] for r in resultados)
    recall_promedio = promediar(r["recall"] for r in resultados)
    return resultados, precision_promedio, recall_promedio


def formatear_resultados(resultados, precision_promedio, recall_promedio, k=K):
    """Texto del registro de la corrida, en el formato que se guarda en disco."""
    lineas = [
        f"Fecha: {date.today()}",
        f"Configuracion: k={k}, chunk_size={CHUNK_SIZE}, chunk_overlap={CHUNK_OVERLAP}",
        "",
    ]
    for r in resultados:
        recall_txt = "n/a" if r["recall"] is None else f"{r['recall']:.2f}"
        lineas.append(f"{r['precision']:.2f} {recall_txt} {r['pregunta']}")
    lineas.append("")
    lineas.append(f"promedio -> precision: {precision_promedio:.3f} recall: {recall_promedio:.3f}")
    return "\n".join(lineas) + "\n"


def guardar_resultados(texto, ruta="resultados_evaluacion.txt"):
    with open(ruta, "w", encoding="utf-8") as archivo:
        archivo.write(texto)


if __name__ == "__main__":
    k = int(sys.argv[1]) if len(sys.argv) > 1 else K
    try:
        vectorstore = cargar_vectorstore(CARPETA_VECTORSTORE)
    except ValueError as error:
        raise SystemExit(str(error))
    if vectorstore._collection.count() == 0:
        raise SystemExit("El índice está vacío. Ejecuta primero: python indexar_corpus.py")

    retriever = vectorstore.as_retriever(search_kwargs={"k": k})
    try:
        resultados, p_prom, r_prom = evaluar_recuperacion(retriever, CASOS_EVALUACION, k=k)
    except Exception as error:
        raise SystemExit(mensaje_error_api(error))
    texto = formatear_resultados(resultados, p_prom, r_prom, k=k)
    print(texto)
    ruta = f"resultados_evaluacion_k{k}.txt"
    guardar_resultados(texto, ruta)
    print(f"Resultados guardados en {ruta}")
