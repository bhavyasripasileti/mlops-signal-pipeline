#  MLOps Signal Pipeline — Docker image
#  Base: python:3.9-slim  (as required)

FROM python:3.9-slim

# Metadata
LABEL maintainer="MLOps Pipeline"
LABEL description="Rolling-mean OHLCV signal pipeline — Anything AI / PrimeTrade AI assessment"

# Prevent .pyc files and enable unbuffered stdout (important for log streaming)
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

# Install dependencies first (layer cached separately from source code)
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy source + data
COPY run.py      .
COPY config.yaml .
COPY data.csv    .

# Default command — no hard-coded paths; all args are explicit
CMD ["python", "run.py", \
     "--input",    "data.csv", \
     "--config",   "config.yaml", \
     "--output",   "metrics.json", \
     "--log-file", "run.log"]