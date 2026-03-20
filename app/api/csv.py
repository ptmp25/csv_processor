import os
from pathlib import Path
from fastapi import APIRouter, UploadFile, File, Depends, HTTPException, status, Request
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session
from app.core.dependencies import get_db, get_current_user
from app.core.config import settings
from app.schemas.csv import FileUploadResponse, OperationRequest, OperationResponse, TaskStatusResponse
from app.services.csv_service import CSVService
from celery.result import AsyncResult
from app.workers.celery_app import celery
from app.core.constants import STATUS_PENDING, STATUS_SUCCESS, STATUS_FAILURE

router = APIRouter(tags=["csv"], dependencies=[Depends(get_current_user)])

os.makedirs(settings.UPLOADS_DIR, exist_ok=True)

PROJECT_ROOT = Path(__file__).resolve().parents[2]


def _resolve_storage_path(path_value: str) -> Path:
    path = Path(path_value)
    if path.is_absolute():
        return path
    return PROJECT_ROOT / path

@router.post("/upload-csv", response_model=FileUploadResponse, status_code=status.HTTP_201_CREATED)
async def upload(file: UploadFile = File(...), db: Session = Depends(get_db)):
    if not file or not file.filename:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No file uploaded. Please upload a CSV file."
        )

    if not file.filename.endswith(".csv"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid file format. Only CSV files are allowed."
        )

    content = await file.read()
    if not content:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid file format. Only CSV files are allowed."
        )

    return CSVService.upload_file(file.filename, content, db)

@router.post("/perform-operation", response_model=OperationResponse)
def perform_operation(payload: OperationRequest, db: Session = Depends(get_db)):
    return CSVService.perform_operation(
        payload.file_id,
        payload.operation,
        payload.column,
        payload.value,
        db
    )


@router.get("/processed/{filename}", name="download_processed_csv")
def download_processed_csv(filename: str):
    processed_dir = _resolve_storage_path(settings.PROCESSED_DIR)
    file_path = (processed_dir / filename).resolve()

    if processed_dir.resolve() not in file_path.parents:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid file path."
        )

    if not file_path.exists() or not file_path.is_file():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="File not found."
        )

    return FileResponse(path=file_path, filename=file_path.name, media_type="text/csv")

@router.get("/task-status/", response_model=TaskStatusResponse)
def get_task_status(task_id: str, request: Request, n: int = 100):
    try:
        task = AsyncResult(task_id, app=celery)
        state = task.state
        response = {
            "task_id": task_id,
            "status": state,
            "result": None,
            "error": None
        }

        if state == STATUS_SUCCESS:
            result = task.result or {}
            file_path = result.get("file")
            file_link = None

            if file_path:
                filename = Path(file_path).name
                file_link = str(request.url_for("download_processed_csv", filename=filename))

            response["result"] = {
                "data": result.get("preview", [])[:n],
                "file_link": file_link
            }
        elif state == STATUS_FAILURE:
            response["error"] = str(task.info)

        return response
    except RuntimeError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Celery service is unavailable."
        )