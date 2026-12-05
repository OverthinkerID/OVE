FROM python:3.11-slim

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
    libsndfile1 \
    git \
    && rm -rf /var/lib/apt/lists/*

COPY pyproject.toml ./
COPY services/ ./services/
COPY engines/ ./engines/
COPY database/ ./database/

RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir -e "services/api" && \
    pip install --no-cache-dir torch torchaudio voxcpm

ENV OVE_API_HOST=0.0.0.0
ENV OVE_API_PORT=8765
ENV OVE_LOCAL_ONLY=false

EXPOSE 8765

CMD ["uvicorn", "app.main:app", "--app-dir", "services/api", "--host", "0.0.0.0", "--port", "8765"]
