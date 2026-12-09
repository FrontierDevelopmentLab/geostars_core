ARG BASE_IMAGE=geostars-core:base
FROM ${BASE_IMAGE}

WORKDIR /app

# Install server-specific dependencies here, for example:
# RUN pip install --no-cache-dir earthengine-api

COPY server.py /app/server.py

WORKDIR /workspace
CMD ["python", "/app/server.py", "--transport", "stdio"]
