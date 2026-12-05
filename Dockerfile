FROM ollama/ollama:0.40.21

# Install Python + RunPod SDK
RUN apt-get update && apt-get install -y --no-install-recommends \
    python3 python3-pip python3-venv curl ca-certificates \
    && rm -rf /var/lib/apt/lists/*

RUN pip3 install --no-cache-dir --break-system-packages runpod requests

# Copy handler
COPY handler.py /handler.py

# Ollama config
ENV OLLAMA_HOST=0.0.0.0 \
    OLLAMA_MODELS=/runpod-volume \
    OLLAMA_MODEL=qwen4 \
    PYTHONUNBUFFERED=1

# Clear base image ENTRYPOINT so our CMD runs directly
ENTRYPOINT []
CMD ["python3", "-u", "/handler.py"]
