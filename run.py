"""
run.py — MLOps Batch Signal Pipeline
=====================================
Loads OHLCV data, computes rolling-mean signal, writes structured metrics + logs.
"""

import argparse
import json
import logging
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd
import yaml


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="MLOps batch signal pipeline (rolling-mean strategy)."
    )
    parser.add_argument("--input", required=True, help="Path to input OHLCV CSV")
    parser.add_argument("--config", required=True, help="Path to YAML config file")
    parser.add_argument("--output", required=True, help="Path for output metrics JSON")
    parser.add_argument("--log-file", required=True, help="Path for output log file")
    return parser.parse_args()


# ---------------------------------------------------------------------------
# Logging setup
# ---------------------------------------------------------------------------

def configure_logging(log_path: str) -> logging.Logger:
    logger = logging.getLogger("mlops_pipeline")

    # Fix duplicate logs issue
    if logger.hasHandlers():
        logger.handlers.clear()

    logger.setLevel(logging.DEBUG)

    fmt = logging.Formatter(
        fmt="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
        datefmt="%Y-%m-%dT%H:%M:%S%z",
    )

    fh = logging.FileHandler(log_path, mode="w")
    fh.setLevel(logging.DEBUG)
    fh.setFormatter(fmt)

    ch = logging.StreamHandler(sys.stdout)
    ch.setLevel(logging.INFO)
    ch.setFormatter(fmt)

    logger.addHandler(fh)
    logger.addHandler(ch)

    return logger


# ---------------------------------------------------------------------------
# Config loading & validation
# ---------------------------------------------------------------------------

REQUIRED_CONFIG_KEYS = {"seed", "window", "version"}


def load_config(config_path: str, logger: logging.Logger) -> dict:
    path = Path(config_path)

    if not path.exists():
        raise FileNotFoundError(f"Config file not found: {config_path}")

    with open(path, "r") as fh:
        config = yaml.safe_load(fh)

    if not isinstance(config, dict):
        raise ValueError("Config YAML must be a mapping.")

    missing = REQUIRED_CONFIG_KEYS - config.keys()
    if missing:
        raise ValueError(f"Missing config keys: {missing}")

    logger.info(
        "Config loaded — seed=%s | window=%s | version=%s",
        config["seed"], config["window"], config["version"],
    )

    return config


# ---------------------------------------------------------------------------
# Dataset loading
# ---------------------------------------------------------------------------

def load_dataset(input_path: str, logger: logging.Logger) -> pd.DataFrame:
    path = Path(input_path)

    if not path.exists():
        raise FileNotFoundError(f"Input file not found: {input_path}")

    df = pd.read_csv(path)

    if df.empty:
        raise ValueError("CSV is empty")

    if "close" not in df.columns:
        raise ValueError("Missing 'close' column")

    logger.info("Dataset loaded — %d rows", len(df))

    return df


# ---------------------------------------------------------------------------
# Core logic
# ---------------------------------------------------------------------------

def compute_rolling_mean(series, window):
    return series.rolling(window=window).mean()


def generate_signal(close, rolling_mean):
    return (close > rolling_mean).astype(int)


# ---------------------------------------------------------------------------
# Main pipeline
# ---------------------------------------------------------------------------

def run_pipeline(args, logger):
    start = time.perf_counter()

    logger.info("JOB START")

    config = load_config(args.config, logger)
    np.random.seed(config["seed"])

    df = load_dataset(args.input, logger)

    df["rolling_mean"] = compute_rolling_mean(df["close"], config["window"])
    df["signal"] = generate_signal(df["close"], df["rolling_mean"])

    valid = df["rolling_mean"].notna()

    rows_processed = int(valid.sum())
    signal_rate = float(df.loc[valid, "signal"].mean())

    latency = round((time.perf_counter() - start) * 1000)

    metrics = {
        "version": config["version"],
        "rows_processed": rows_processed,
        "metric": "signal_rate",
        "value": round(signal_rate, 4),
        "latency_ms": latency,
        "seed": config["seed"],
        "status": "success",
    }

    with open(args.output, "w") as f:
        json.dump(metrics, f, indent=2)

    logger.info("JOB COMPLETE")

    print(json.dumps(metrics, indent=2))


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

def main():
    args = parse_args()
    logger = configure_logging(args.log_file)

    try:
        run_pipeline(args, logger)
        sys.exit(0)

    except Exception as e:
        error = {
            "version": "v1",
            "status": "error",
            "error_message": str(e),
        }

        with open(args.output, "w") as f:
            json.dump(error, f, indent=2)

        print(json.dumps(error, indent=2))
        sys.exit(1)


if __name__ == "__main__":
    main()