ARG BASE_IMAGE=geostars-core:base
FROM ${BASE_IMAGE}

WORKDIR /app

# Install skill-specific dependencies here, for example:
# RUN pip install --no-cache-dir earthengine-api

COPY src/ /app/src/

WORKDIR /workspace
