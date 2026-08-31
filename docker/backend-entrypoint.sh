#!/bin/sh
set -e

echo "Waiting for the database..."
python <<'PY'
import sys
import time

from sqlalchemy import create_engine, text

from app.config import settings

for attempt in range(30):
    try:
        with create_engine(settings.database_url).connect() as conn:
            conn.execute(text("SELECT 1"))
        break
    except Exception as exc:  # noqa: BLE001
        print(f"Database not ready yet ({exc}); retrying...")
        time.sleep(2)
else:
    sys.exit("Database never became available.")
PY

echo "Loading and validating sample data into the database..."
python /app/scripts/ingest_data.py

if [ ! -f "/app/models/player_projection_model.joblib" ]; then
  echo "No trained model found — training the player projection model..."
  python /app/scripts/train_models.py
else
  echo "Trained model already present — skipping training."
fi

echo "Starting Roster Architect API..."
exec uvicorn app.main:app --host 0.0.0.0 --port 8000
