# Multi-stage build for RAG-Anything OCR Service
FROM python:3.10-slim-bookworm

# Set environment variables
ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

# Fix Docker DNS: inject Google DNS before apt-get
RUN cp /etc/resolv.conf /etc/resolv.conf.bak; \
    echo "nameserver 8.8.8.8" > /tmp/resolv.conf; \
    echo "nameserver 8.8.4.4" >> /tmp/resolv.conf; \
    cp /tmp/resolv.conf /etc/resolv.conf 2>/dev/null || true; \
    apt-get -o Acquire::Retries=5 \
            -o Acquire::http::Pipeline-Depth=0 \
            -o Acquire::http::Timeout=60 \
            update && \
    apt-get -o Acquire::Retries=5 \
            -o Acquire::http::Pipeline-Depth=0 \
            -o Acquire::http::Timeout=60 \
            install -y --no-install-recommends --fix-missing \
    libreoffice \
    ffmpeg \
    poppler-utils \
    fonts-dejavu-core \
    tesseract-ocr tesseract-ocr-vie tesseract-ocr-eng \
    libgl1-mesa-glx libglib2.0-0 libsm6 libxext6 libxrender-dev libgomp1 \
    libxcb1 libxkbcommon-x11-0 libxcb-cursor0 \
    curl wget gcc g++ && \
    rm -rf /var/lib/apt/lists/*; \
    cp /etc/resolv.conf.bak /etc/resolv.conf 2>/dev/null || true

# Set working directory
WORKDIR /app

# Install CPU-only Torch first. The default Linux wheel pulls CUDA/NVIDIA and
# Triton packages even though this deployment runs inference on CPU.
ARG TORCH_VERSION=2.13.0
ARG TORCHVISION_VERSION=0.28.0
RUN pip install --no-cache-dir --upgrade pip setuptools wheel && \
    pip install --no-cache-dir \
      --index-url https://download.pytorch.org/whl/cpu \
      "torch==${TORCH_VERSION}+cpu" \
      "torchvision==${TORCHVISION_VERSION}+cpu"

# OmegaConf pins the legacy ANTLR source distribution. Install it against the
# already-provisioned setuptools instead of spawning an isolated build env.
RUN pip install --no-cache-dir --no-build-isolation \
      "antlr4-python3-runtime==4.9.3"

# Copy base requirements after Torch so ordinary dependency changes reuse the
# large, verified CPU wheel layer.
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy extra requirements (LIGHT - add new packages here)
COPY requirements-extra.txt .

# Install extra dependencies (small layer, fast rebuild ~30s)
RUN pip install --no-cache-dir -r requirements-extra.txt

# Fail the build if a transitive dependency replaces the CPU wheel.
RUN python -c "import torch; assert torch.version.cuda is None, torch.version.cuda"

# Replace distro language packs with pinned high-accuracy Tesseract models.
# Keep this after dependency installation so changing OCR data does not rebuild
# the large Python dependency layers.
RUN curl -fsSL --retry 3 \
      -o /usr/share/tesseract-ocr/5/tessdata/vie.traineddata \
      https://raw.githubusercontent.com/tesseract-ocr/tessdata_best/4.1.0/vie.traineddata && \
    curl -fsSL --retry 3 \
      -o /usr/share/tesseract-ocr/5/tessdata/eng.traineddata \
      https://raw.githubusercontent.com/tesseract-ocr/tessdata_best/4.1.0/eng.traineddata && \
    echo "b6b49293d95d0b6dbd8780174627e82c75be957b6f4ed9862155540d6b00bb45  /usr/share/tesseract-ocr/5/tessdata/vie.traineddata" | sha256sum -c - && \
    echo "8280aed0782fe27257a68ea10fe7ef324ca0f8d85bd2fd145d1c2b560bcb66ba  /usr/share/tesseract-ocr/5/tessdata/eng.traineddata" | sha256sum -c -

# Copy application code
COPY . .

# Create necessary directories
RUN mkdir -p storage logs && \
    chmod -R 755 storage logs

# Expose port
EXPOSE 8000

# Direct deployments must not implicitly trust loopback forwarding headers.
# Reverse-proxy deployments can explicitly override the trusted IP allowlist.
ENV FORWARDED_ALLOW_IPS=""

# Health check
HEALTHCHECK --interval=30s --timeout=30s --start-period=40s --retries=3 \
    CMD curl -f http://localhost:8000/api/health || exit 1

# Run the application
CMD ["python", "-m", "uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
