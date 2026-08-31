"""CLI entry point: validate data/raw CSVs, write data/processed, load into PostgreSQL."""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "backend"))

from app.ingestion.load_csv import run_pipeline  # noqa: E402

if __name__ == "__main__":
    run_pipeline()
