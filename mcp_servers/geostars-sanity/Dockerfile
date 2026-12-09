ARG BASE_IMAGE=geostars-core:base
FROM ${BASE_IMAGE}

RUN pip install --no-cache-dir \
    "earthengine-api>=1.0" \
    "requests>=2.31"

WORKDIR /app
COPY src /app/src
COPY server.py /app/server.py
ENV PYTHONPATH=/app/src

WORKDIR /workspace
CMD ["python", "/app/server.py", "--transport", "stdio"]
