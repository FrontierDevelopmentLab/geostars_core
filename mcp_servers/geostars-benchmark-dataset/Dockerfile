ARG BASE_IMAGE=geostars-core:base
FROM ${BASE_IMAGE}

WORKDIR /app
COPY data/eoqa_benchmark.json /app/data/eoqa_benchmark.json
COPY mcp_servers/geostars-benchmark-dataset/src /app/src
COPY mcp_servers/geostars-benchmark-dataset/server.py /app/server.py
ENV PYTHONPATH=/app/src \
    GEOSTARS_BENCHMARK_DEFAULT_DATASET=/app/data/eoqa_benchmark.json

WORKDIR /workspace
CMD ["python", "/app/server.py", "--transport", "stdio"]
