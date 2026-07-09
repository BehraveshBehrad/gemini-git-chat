# ==========================================
# LAYER 1: Base System (Cached permanently unless base image changes)
# ==========================================
FROM python:3.11-slim

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    curl \
    && rm -rf /var/lib/apt/lists/*

# ==========================================
# LAYER 2: Dependencies (Cached permanently unless requirements.txt changes)
# ==========================================
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# ==========================================
# LAYER 3: Runtime Configs & Environment (Fast metadata layers)
# ==========================================
ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    STREAMLIT_SERVER_PORT=8501 \
    STREAMLIT_SERVER_HEADLESS=true \
    PYTHONPATH=/app

EXPOSE 8501

# ==========================================
# LAYER 4: App Code (The ONLY layer that invalidates when you code)
# ==========================================
COPY src/ ./src/

CMD ["streamlit", "run", "src/app.py"]