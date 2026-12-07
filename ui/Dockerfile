# Image de l'interface Streamlit (TP6). Construite depuis la racine du dépôt :
#   docker build -f ui/Dockerfile -t sentiment-ui:tp6 .
# Elle n'embarque ni le modèle ni l'API : elle appelle l'API par HTTP (API_URL).
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    STREAMLIT_BROWSER_GATHER_USAGE_STATS=false

RUN useradd --create-home --uid 10001 appuser
WORKDIR /app

COPY ui/requirements-ui.txt .
RUN pip install -r requirements-ui.txt

COPY ui ./ui

USER appuser
EXPOSE 8501

HEALTHCHECK --interval=10s --timeout=3s --start-period=15s --retries=5 \
  CMD ["python", "-c", "import urllib.request as u; u.urlopen('http://127.0.0.1:8501/_stcore/health', timeout=2)"]

CMD ["streamlit", "run", "ui/app.py", "--server.address=0.0.0.0", "--server.port=8501", "--server.headless=true"]
