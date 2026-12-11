ARG BASE_IMAGE=geostars-core:base
FROM ${BASE_IMAGE}

WORKDIR /app
RUN pip install --no-cache-dir "requests>=2.31"
COPY src /app/src
ENV PYTHONPATH=/app/src
WORKDIR /workspace
