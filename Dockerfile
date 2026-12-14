FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    ANONYMIZED_TELEMETRY=False

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

RUN useradd --create-home --uid 10001 app \
    && mkdir -p /app/vectorstore /app/vectorstore_simulado \
    && chown -R app:app /app

COPY --chown=app:app servicio/ servicio/
COPY --chown=app:app src/ src/
COPY --chown=app:app servicio_rag.py indexar_corpus.py logging_rag.py recuperacion.py \
    registro_prompts.py grafo_supervision.py errores_api.py corpus_taller.py \
    registro_rag.py ordenes_simuladas.py ./

USER app

EXPOSE 8000

HEALTHCHECK --interval=10s --timeout=5s --start-period=40s --retries=3 \
    CMD python -c "import urllib.request as u; u.urlopen('http://127.0.0.1:8000/salud', timeout=4)"

CMD ["uvicorn", "servicio.main:app", "--host", "0.0.0.0", "--port", "8000"]
