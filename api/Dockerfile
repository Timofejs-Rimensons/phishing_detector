# Build from the repository root so the shared cleaning module can be copied:
#   docker build -f api/Dockerfile --build-arg MODEL_VERSION=1 -t phishing-api:1.0.0-m1 .
# api/model/ must contain model.joblib and metadata.json (downloaded from the Azure ML registry).
FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONPATH=/app \
    MODEL_DIR=/app/model

WORKDIR /app

COPY api/requirements.txt ./requirements.txt
RUN pip install --no-cache-dir -r requirements.txt

COPY components/dataprep/code/cleaning.py ./cleaning.py
COPY api/VERSION ./VERSION
COPY api/app ./app
COPY api/model ./model

ARG GIT_SHA=unknown
ARG MODEL_VERSION=dev
ARG DATA_VERSION=unknown
ENV GIT_SHA=${GIT_SHA} \
    MODEL_VERSION=${MODEL_VERSION} \
    DATA_VERSION=${DATA_VERSION}

RUN useradd --uid 10001 --no-create-home --shell /usr/sbin/nologin app
USER 10001

EXPOSE 8000

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
