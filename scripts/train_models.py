"""CLI entry point: train and persist Roster Architect's player projection model."""
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "backend"))

from app.ml.train_models import train  # noqa: E402

if __name__ == "__main__":
    metrics = train()
    print(json.dumps(metrics, indent=2))
