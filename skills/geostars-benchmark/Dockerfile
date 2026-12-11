ARG BASE_IMAGE=geostars-core:base
FROM ${BASE_IMAGE}

RUN pip install --no-cache-dir \
    "httpx>=0.27"

COPY src /opt/geostars_benchmark/src

ENV PYTHONPATH=/opt/geostars_benchmark/src

WORKDIR /workspace
