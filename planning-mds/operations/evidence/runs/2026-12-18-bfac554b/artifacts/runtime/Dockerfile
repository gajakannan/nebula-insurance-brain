# F0014 run-local Docling runtime (precedent: F0004/F0005/F0006 artifacts/runtime/Dockerfile).
# The committed neuron-validation image carries no Docling system libraries; this layer
# adds them for in-container conversion proofs only. Not a deployed image.
ARG BASE=brain-f0014-neuron:2026-12-18-bfac554b
FROM ${BASE}
USER root
RUN apt-get update && apt-get install -y --no-install-recommends libgl1 libglib2.0-0 libgomp1 libxcb1 \
    && rm -rf /var/lib/apt/lists/*
USER app
