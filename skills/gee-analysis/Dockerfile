ARG BASE_IMAGE=geostars-core:base
FROM ${BASE_IMAGE}

ENV PYTHONPATH=/app/src \
    MPLBACKEND=Agg

WORKDIR /app

RUN pip install --no-cache-dir \
    "earthengine-api>=1.0" \
    "geemap>=0.34" \
    "requests>=2.31" \
    "beautifulsoup4>=4.12" \
    "markitdown>=0.1" \
    "pandas>=2.2" \
    "numpy>=1.26" \
    "matplotlib>=3.9"

COPY src/ /app/src/

WORKDIR /workspace
