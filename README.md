# MLOps Signal Pipeline

A minimal, production-grade MLOps batch job that computes a rolling-mean trading signal over OHLCV price data.  
Built as a technical assessment for the ML/MLOps Engineering Internship at **Anything AI / PrimeTrade AI**.

---

## What It Does

| Step | Description |
|------|-------------|
| 1 | Loads & validates `config.yaml` (seed, window, version) |
| 2 | Loads & validates `data.csv` — checks existence, format, non-empty, `close` column |
| 3 | Computes a rolling mean on `close` with configurable `window` |
| 4 | Generates a binary signal: `1` if `close > rolling_mean`, else `0` |
| 5 | Writes structured `metrics.json` and detailed `run.log` |
| 6 | Prints final metrics JSON to stdout |

**Warm-up rows:** The first `window - 1` rows produce `NaN` rolling mean and are excluded from signal computation and `rows_processed` count. This is the documented, consistent behaviour.

---

## Project Structure

```
mlops-task/
├── run.py           # Main pipeline script
├── config.yaml      # Job configuration (seed, window, version)
├── data.csv         # 10,000-row OHLCV dataset
├── requirements.txt # Python dependencies
├── Dockerfile       # Docker image definition
├── metrics.json     # Sample output from a successful run
├── run.log          # Sample log from a successful run
└── README.md        # This file
```

---

## Configuration (`config.yaml`)

```yaml
seed: 42       # NumPy random seed — ensures reproducibility
window: 5      # Rolling mean window size (positive integer)
version: "v1"  # Pipeline version tag — written to metrics output
```

---

## Local Run

### Prerequisites

- Python 3.9+
- pip

### Install dependencies

```bash
pip install -r requirements.txt
```

### Run the pipeline

```bash
python run.py \
  --input    data.csv      \
  --config   config.yaml   \
  --output   metrics.json  \
  --log-file run.log
```

All paths are CLI arguments — no hard-coded paths anywhere.

### Output

- **`metrics.json`** — machine-readable metrics (see format below)
- **`run.log`** — structured, timestamped log file
- **stdout** — final metrics JSON printed at job end

---

## Docker Build & Run

### Build

```bash
docker build -t mlops-task .
```

### Run

```bash
docker run --rm mlops-task
```

The container bundles `data.csv` and `config.yaml`, runs the pipeline, writes `metrics.json` and `run.log` inside the container, and prints metrics JSON to stdout.

**Exit codes:**  
- `0` — success  
- `1` — validation / IO error  
- `2` — unexpected error  

### Retrieve output files from a running container

```bash
# Run with a named container, copy outputs, then remove
docker run --name mlops-run mlops-task
docker cp mlops-run:/app/metrics.json ./metrics.json
docker cp mlops-run:/app/run.log      ./run.log
docker rm mlops-run
```

---

## Example `metrics.json`

### Success

```json
{
  "version": "v1",
  "rows_processed": 9996,
  "metric": "signal_rate",
  "value": 0.4991,
  "latency_ms": 18,
  "seed": 42,
  "status": "success"
}
```

> **Note:** `rows_processed` is `9996` (not `10000`) because the first `window - 1 = 4` warm-up rows are excluded from signal computation — consistent with the documented NaN-exclusion strategy.

### Error

```json
{
  "version": "v1",
  "status": "error",
  "error_message": "Required column 'close' not found. Columns present: ['open', 'high', 'low', 'volume']"
}
```

Metrics JSON is **always** written — both on success and on error.

---

## Reproducibility

Setting `seed: 42` in `config.yaml` calls `numpy.random.seed(42)` before any computation. Given the same config and input data, every run produces identical output — deterministic by design.

---

## Observability

`run.log` includes:

- Job start timestamp
- Config fields loaded and validated
- Row counts (read vs usable)
- Per-step progress markers
- Rolling mean warm-up count
- Signal distribution (1s / 0s / skipped)
- Metrics summary
- Job end status
- Full exception tracebacks on error

---

## Error Handling

The pipeline handles these failure cases cleanly:

| Scenario | Behaviour |
|----------|-----------|
| Missing input file | `FileNotFoundError` → error metrics written, exit 1 |
| Empty CSV | `ValueError` → error metrics written, exit 1 |
| Invalid CSV format | `ValueError` → error metrics written, exit 1 |
| Missing `close` column | `ValueError` → error metrics written, exit 1 |
| Missing config file | `FileNotFoundError` → error metrics written, exit 1 |
| Missing config keys | `ValueError` → error metrics written, exit 1 |
| Wrong config types | `TypeError` → error metrics written, exit 1 |
| Unexpected exceptions | Logged with full traceback, exit 2 |

---

## Dependencies

| Package | Purpose |
|---------|---------|
| `numpy` | Random seed + numeric ops |
| `pandas` | CSV loading, rolling mean, signal generation |
| `PyYAML` | Config parsing |

All standard library (`argparse`, `json`, `logging`, `pathlib`, `time`) — no hidden dependencies.