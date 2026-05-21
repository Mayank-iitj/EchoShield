FROM python:3.11-slim

ENV PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /workspace

# System deps for audio processing and basic build tools
RUN apt-get update && apt-get install -y \
    ffmpeg \
    libsndfile1 \
    build-essential \
    git \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Install Python deps
COPY backend/requirements.txt ./requirements.txt
RUN pip install --upgrade pip setuptools wheel && pip install --no-cache-dir -r requirements.txt

# Copy repository into container (expects build context = project root)
COPY . /workspace

# Create non-root user for safety
RUN useradd --create-home trainer && chown -R trainer:trainer /workspace

USER trainer

# Default command runs deepfake training; override with `docker run <image> python -m ...`
CMD ["python", "-m", "backend.training.train_deepfake"]

# Note: For GPU training, build from a CUDA-enabled base image matching your torch/cu versions
# (e.g., nvidia/cuda or pytorch/pytorch images) and pass `--gpus all` to `docker run`.
