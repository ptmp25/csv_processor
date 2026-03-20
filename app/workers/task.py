import pandas as pd
import uuid
import os
from pathlib import Path
from app.workers.celery_app import celery
from app.core.config import settings

PROJECT_ROOT = Path(__file__).resolve().parents[2]


def _resolve_storage_path(path_value: str) -> Path:
    path = Path(path_value)
    if path.is_absolute():
        return path
    return PROJECT_ROOT / path

@celery.task
def process_csv(path, file_id, operation, params=None):
    print(f"Processing file: {path} with operation: {operation} and params: {params}")
    input_path = _resolve_storage_path(path)
    processed_dir = _resolve_storage_path(settings.PROCESSED_DIR)
    processed_dir.mkdir(parents=True, exist_ok=True)

    df = pd.read_csv(input_path)

    if operation == "dedup":
        df = df.drop_duplicates()

    elif operation == "unique":
        df = df[[params["column"]]].drop_duplicates()

    elif operation == "filter":
        df = df[df[params["column"]] == params["value"]]

    output_path = processed_dir / f"{file_id}_{uuid.uuid4()}.csv"
    df.to_csv(output_path, index=False)

    return {
        "file": str(output_path),
        "preview": df.head(100).to_dict(orient="records")
    }