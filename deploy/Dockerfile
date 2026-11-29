# Forecasting Exception Investigation (IDS 560 Team 2): the Streamlit dashboard on the ML model's v4 cases.
# Built by setup_vm.sh on the Oracle VM from the bundle that make_bundle.sh creates (works on ARM64 and x86-64).
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 AGENT_CASE_SET=v4 \
    PIP_NO_CACHE_DIR=1 PIP_DISABLE_PIP_VERSION_CHECK=1
WORKDIR /app

COPY requirements.txt .
RUN pip install -r requirements.txt

# Download the MiniLM embedding model that report search uses (Chroma's ONNX all-MiniLM-L6-v2) into the image,
# so the first search after a restart does not wait for it.
RUN python -c "from chromadb.utils.embedding_functions import DefaultEmbeddingFunction as E; E()(['warm up'])"

COPY app/ .

EXPOSE 8501
HEALTHCHECK --interval=60s --timeout=10s --start-period=60s \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8501/_stcore/health', timeout=5)"
CMD ["python", "-m", "streamlit", "run", "dashboard.py", "--server.address=0.0.0.0", "--server.port=8501", \
     "--server.headless=true", "--browser.gatherUsageStats=false"]
