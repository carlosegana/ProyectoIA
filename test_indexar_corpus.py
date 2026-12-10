"""
Pruebas de la indexación del corpus. Usan embeddings falsos y una carpeta
temporal, así que no llaman a la API ni tocan el vectorstore real.
"""

import pytest
from langchain_core.embeddings import DeterministicFakeEmbedding

import indexar_corpus as ic
from corpus_taller import CORPUS


@pytest.fixture
def embeddings():
    return DeterministicFakeEmbedding(size=32)


class TestCorpus:
    def test_tiene_al_menos_cinco_documentos(self):
        assert len(CORPUS) >= 5

    def test_cada_documento_tiene_fuente_y_texto(self):
        for documento in CORPUS:
            assert documento["fuente"].strip()
            assert documento["texto"].strip()


class TestChunking:
    def test_cada_chunk_respeta_el_tamano(self):
        chunks = ic.crear_chunks(CORPUS)
        assert all(len(chunk.page_content) <= ic.CHUNK_SIZE for chunk in chunks)

    def test_hay_al_menos_un_chunk_por_documento(self):
        assert len(ic.crear_chunks(CORPUS)) >= len(CORPUS)

    def test_los_chunks_conservan_la_fuente(self):
        fuentes = {chunk.metadata["fuente"] for chunk in ic.crear_chunks(CORPUS)}
        assert fuentes == {documento["fuente"] for documento in CORPUS}

    def test_un_documento_largo_se_parte_en_varios_chunks(self):
        largo = [{"fuente": "largo", "texto": "Una idea completa sobre frenos. " * 40}]
        assert len(ic.crear_chunks(largo)) > 1


class TestIndexacion:
    def test_indexa_y_persiste_en_disco(self, tmp_path, embeddings):
        carpeta = str(tmp_path / "vectorstore")
        total = ic.indexar(directorio=carpeta, embeddings=embeddings)
        assert total >= len(CORPUS)
        assert (tmp_path / "vectorstore").exists()
        assert any((tmp_path / "vectorstore").iterdir())

    def test_se_reconecta_sin_reindexar(self, tmp_path, embeddings):
        carpeta = str(tmp_path / "vectorstore")
        total = ic.indexar(directorio=carpeta, embeddings=embeddings)
        recargado = ic.cargar_vectorstore(directorio=carpeta, embeddings=embeddings)
        assert recargado._collection.count() == total

    def test_reindexar_no_duplica_chunks(self, tmp_path, embeddings):
        carpeta = str(tmp_path / "vectorstore")
        total = ic.indexar(directorio=carpeta, embeddings=embeddings)
        ic.indexar(directorio=carpeta, embeddings=embeddings)
        recargado = ic.cargar_vectorstore(directorio=carpeta, embeddings=embeddings)
        assert recargado._collection.count() == total

    def test_carpeta_distinta_queda_vacia(self, tmp_path, embeddings):
        ic.indexar(directorio=str(tmp_path / "uno"), embeddings=embeddings)
        otro = ic.cargar_vectorstore(directorio=str(tmp_path / "otro"), embeddings=embeddings)
        assert otro._collection.count() == 0


class TestEmbeddings:
    def test_sin_api_key_falla_con_mensaje_claro(self, monkeypatch):
        monkeypatch.delenv("GEMINI_API_KEY", raising=False)
        with pytest.raises(ValueError, match="Falta GEMINI_API_KEY"):
            ic.crear_embeddings()


class TestReintentos:
    def test_reintenta_ante_el_limite_y_termina_bien(self, monkeypatch):
        monkeypatch.setattr(ic.time, "sleep", lambda segundos: None)
        llamadas = []

        def operacion():
            llamadas.append(1)
            if len(llamadas) < 3:
                raise RuntimeError("429 RESOURCE_EXHAUSTED")
            return "listo"

        assert ic.con_reintentos(operacion) == "listo"
        assert len(llamadas) == 3

    def test_espera_el_doble_en_cada_intento(self, monkeypatch):
        esperas = []
        monkeypatch.setattr(ic.time, "sleep", esperas.append)
        llamadas = []

        def operacion():
            llamadas.append(1)
            if len(llamadas) < 4:
                raise RuntimeError("429")
            return "listo"

        ic.con_reintentos(operacion, espera_inicial=5)
        assert esperas == [5, 10, 20]

    def test_agotados_los_intentos_vuelve_a_lanzar_el_error(self, monkeypatch):
        monkeypatch.setattr(ic.time, "sleep", lambda segundos: None)

        def operacion():
            raise RuntimeError("429 RESOURCE_EXHAUSTED")

        with pytest.raises(RuntimeError, match="429"):
            ic.con_reintentos(operacion, max_intentos=2)

    def test_otro_error_no_se_reintenta(self, monkeypatch):
        monkeypatch.setattr(ic.time, "sleep", lambda segundos: None)
        llamadas = []

        def operacion():
            llamadas.append(1)
            raise RuntimeError("API key not valid")

        with pytest.raises(RuntimeError):
            ic.con_reintentos(operacion)
        assert len(llamadas) == 1


class TestErroresApi:
    def test_el_valor_de_ejemplo_se_trata_como_clave_faltante(self, monkeypatch):
        from errores_api import leer_clave

        monkeypatch.setenv("GEMINI_API_KEY", "tu_api_key_aqui")
        with pytest.raises(ValueError, match="valor de ejemplo"):
            leer_clave()

    def test_una_clave_real_se_devuelve_tal_cual(self, monkeypatch):
        from errores_api import leer_clave

        monkeypatch.setenv("GEMINI_API_KEY", "clave-de-prueba")
        assert leer_clave() == "clave-de-prueba"

    @pytest.mark.parametrize("texto,fragmento", [
        ("400 API key not valid [reason: API_KEY_INVALID]", "rechazó la clave"),
        ("429 RESOURCE_EXHAUSTED", "Límite de peticiones"),
        ("algo raro", "Detalle técnico"),
    ])
    def test_mensajes_de_error(self, texto, fragmento):
        from errores_api import mensaje_error_api

        assert fragmento in mensaje_error_api(RuntimeError(texto))


class TestVerificarEntorno:
    def test_una_carpeta_vacia_no_cuenta_como_indice(self, tmp_path, monkeypatch):
        import verificar_entorno

        carpeta = tmp_path / "vectorstore"
        ic.cargar_vectorstore(str(carpeta), DeterministicFakeEmbedding(size=8))  # crea la carpeta sin chunks
        monkeypatch.setattr(verificar_entorno, "INDICE_DIR", str(carpeta))
        assert verificar_entorno.contar_chunks() == 0

    def test_cuenta_los_chunks_indexados(self, tmp_path, monkeypatch):
        import verificar_entorno

        carpeta = str(tmp_path / "vectorstore")
        total = ic.indexar(directorio=carpeta, embeddings=DeterministicFakeEmbedding(size=8))
        monkeypatch.setattr(verificar_entorno, "INDICE_DIR", carpeta)
        assert verificar_entorno.contar_chunks() == total > 0
