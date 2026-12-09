ARG BASE_IMAGE=geostars-core:base
FROM ${BASE_IMAGE}

WORKDIR /app
COPY src /app/src
ENV PYTHONPATH=/app/src

WORKDIR /workspace
CMD ["python", "-m", "geostars_validation.cli", "--help"]
