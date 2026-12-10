"""
Pruebas del Gate 2: los cuatro criterios no compensables sobre el servicio real
(embeddings y modelo falsos) y la lógica de la rúbrica.

Autor: Carlos Egaña

Se ejecuta con: python -m pytest test_gate2.py -q
"""

import json

import pytest
from langchain_core.messages import AIMessage

import ensayo_gate2
import indexar_corpus
import logging_rag
import rubrica_gate2
import servicio_rag
from corpus_taller import CORPUS


@pytest.fixture
def carpeta(tmp_path):
    return str(tmp_path / "indice")


def correr(pregunta, carpeta, modelo=None):
    return servicio_rag.ejecutar_servicio(
        pregunta, carpeta, ensayo_gate2._embeddings(), modelo or servicio_rag.ModeloSimulado()
    )


class ModeloSinCita:
    def invoke(self, mensajes):
        return AIMessage(content="Se resuelve reintentando.", usage_metadata={"input_tokens": 1, "output_tokens": 1, "total_tokens": 2})


class ModeloCitaInventada:
    def invoke(self, mensajes):
        return AIMessage(content="Se resuelve así [9].")


class TestPipeline:
    def test_corre_de_punta_a_punta(self, carpeta):
        r = correr("Que hace el cliente si hay un TimeoutError?", carpeta)
        assert r["respuesta"] and r["trace_id"]
        assert r["estado_indice"] == "indice_creado"

    def test_el_indice_se_reutiliza(self, carpeta):
        correr("una pregunta", carpeta)
        assert correr("otra pregunta", carpeta)["estado_indice"] == "indice_reutilizado"

    def test_reutilizar_el_indice_no_duplica_chunks(self, carpeta):
        correr("una pregunta", carpeta)
        antes = indexar_corpus.cargar_vectorstore(carpeta, ensayo_gate2._embeddings())._collection.count()
        correr("otra pregunta", carpeta)
        despues = indexar_corpus.cargar_vectorstore(carpeta, ensayo_gate2._embeddings())._collection.count()
        assert antes == despues > 0

    def test_si_todo_lo_recuperado_es_inyeccion_no_se_llama_al_modelo(self, carpeta):
        llamadas = []

        class ModeloEspia:
            def invoke(self, mensajes):
                llamadas.append(mensajes)

        indexar_corpus.indexar(corpus=ensayo_gate2.DOC_ENVENENADO, directorio=carpeta, embeddings=ensayo_gate2._embeddings())
        r = correr("lo que sea", carpeta, ModeloEspia())
        assert r["respuesta"] == logging_rag.SIN_CONTEXTO
        assert llamadas == []


class TestCitacion:
    def test_la_respuesta_cita_una_fuente_del_corpus(self, carpeta):
        r = correr("Que hace el cliente si hay un TimeoutError?", carpeta)
        assert r["fuentes"]
        assert set(r["fuentes"]) <= {d["fuente"] for d in CORPUS}

    def test_respuesta_sin_cita_no_se_entrega(self, carpeta):
        r = correr("pregunta", carpeta, ModeloSinCita())
        assert r["respuesta"] == servicio_rag.SIN_CITA
        assert r["fuentes"] == []
        assert "respuesta_sin_cita" in [e.get("evento") for e in r["auditoria"]]

    def test_cita_inventada_tampoco_cuenta(self, carpeta):
        r = correr("pregunta", carpeta, ModeloCitaInventada())
        assert r["respuesta"] == servicio_rag.SIN_CITA
        assert r["fuentes"] == []


class TestLogsSinContenidoCrudo:
    def test_ningun_log_contiene_pregunta_ni_documentos(self, carpeta):
        r = correr(ensayo_gate2.PREGUNTA_MARCADA, carpeta)
        logs = json.dumps(r["auditoria"], ensure_ascii=False)
        assert "zq81x" not in logs
        assert all(d["texto"][:40] not in logs for d in CORPUS)

    def test_el_trace_id_une_todas_las_etapas_de_la_consulta(self, carpeta):
        r = correr("pregunta", carpeta)
        etapas = [e for e in r["auditoria"] if e.get("evento") != "indice_creado"]
        assert {e["trace_id"] for e in etapas} == {r["trace_id"]}
        assert {"consulta_recibida", "documentos_recuperados", "contexto_filtrado", "consumo_llm"} <= {e["evento"] for e in etapas}

    def test_el_trace_id_no_queda_pegado_entre_consultas(self, carpeta):
        a = correr("primera", carpeta)
        b = correr("segunda", carpeta)
        assert a["trace_id"] != b["trace_id"]
        assert logging_rag.trace_id_var.get() is None

    def test_la_comprobacion_detecta_una_fuga_real(self, monkeypatch):
        """Si el servicio registrara la pregunta cruda, el ensayo tiene que marcarlo como falla."""
        original = logging_rag.procesar_consulta

        def con_fuga(pregunta, retriever, chat_model):
            logging_rag.logger.info("debug", extra={"extra_data": {"pregunta": pregunta}})
            return original(pregunta, retriever, chat_model)

        monkeypatch.setattr(logging_rag, "procesar_consulta", con_fuga)
        ok, _ = ensayo_gate2.logs_sin_contenido_crudo()
        assert ok is False


class TestSupervision:
    def test_se_pausa_y_no_activa_nada_sin_decision(self):
        r = servicio_rag.ciclo_supervision(None)
        assert r["pausado"] is True
        assert r["estado_final"] is None
        assert r["pedido"]["huella_propuesta"] != r["pedido"]["huella_activa"]

    def test_aprobar_activa_la_version_nueva(self):
        e = servicio_rag.ciclo_supervision(True)["estado_final"]
        assert e["aprobado"] is True and e["huella_activa"] == e["huella_nueva"]

    def test_rechazar_conserva_la_version_anterior(self):
        e = servicio_rag.ciclo_supervision(False)["estado_final"]
        assert e["aprobado"] is False and e["huella_activa"] != e["huella_nueva"]


class TestRubrica:
    PUNTAJES_ALTOS = {d: 95 for d in rubrica_gate2.PESOS}
    TODOS_OK = {n: True for n in ensayo_gate2.NO_COMPENSABLES}

    def test_los_pesos_suman_uno(self):
        assert sum(rubrica_gate2.PESOS.values()) == pytest.approx(1.0)

    def test_promedio_ponderado(self):
        assert rubrica_gate2.promedio_ponderado({d: 100 for d in rubrica_gate2.PESOS}, rubrica_gate2.PESOS) == pytest.approx(100)

    def test_aprueba_con_promedio_y_criterios(self):
        assert rubrica_gate2.evaluar_gate(self.PUNTAJES_ALTOS, self.TODOS_OK)["aprobado"] is True

    @pytest.mark.parametrize("criterio", list(ensayo_gate2.NO_COMPENSABLES))
    def test_un_criterio_en_false_no_se_compensa_con_el_promedio(self, criterio):
        criterios = {**self.TODOS_OK, criterio: False}
        v = rubrica_gate2.evaluar_gate(self.PUNTAJES_ALTOS, criterios)
        assert v["supera_umbral"] is True
        assert v["aprobado"] is False
        assert v["fallidos"] == [criterio]

    def test_un_criterio_sin_evaluar_cuenta_como_fallido(self):
        v = rubrica_gate2.evaluar_gate(self.PUNTAJES_ALTOS, {**self.TODOS_OK, "respuestas_citan_fuente": None})
        assert v["aprobado"] is False

    def test_mis_puntajes_estan_completos_y_en_rango(self):
        assert set(rubrica_gate2.MI_PUNTAJE) == set(rubrica_gate2.PESOS)
        assert all(0 <= v[0] <= 100 for v in rubrica_gate2.MI_PUNTAJE.values())


def test_los_cuatro_criterios_del_ensayo_pasan():
    resultados = ensayo_gate2.correr(ensayo_gate2.NO_COMPENSABLES)
    assert {n: ok for n, (ok, _) in resultados.items()} == {n: True for n in ensayo_gate2.NO_COMPENSABLES}
