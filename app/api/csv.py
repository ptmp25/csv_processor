import os
from pathlib import Path
from fastapi import APIRouter, UploadFile, File, Depends, HTTPException, status, Request
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session
from app.core.dependencies import get_db, get_current_user
from app.core.config import settings
from app.models.file import File as FileModel
from app.models.task import Task as TaskModel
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
async def upload(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: int = Depends(get_current_user)
):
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

    return CSVService.upload_file(file.filename, content, current_user, db)

@router.post("/perform-operation", response_model=OperationResponse)
def perform_operation(
    payload: OperationRequest,
    db: Session = Depends(get_db),
    current_user: int = Depends(get_current_user)
):
    return CSVService.perform_operation(
        payload.file_id,
        payload.operation,
        payload.column,
        payload.value,
        current_user,
        db
    )


@router.get("/processed/{filename}", name="download_processed_csv")
def download_processed_csv(
    filename: str,
    db: Session = Depends(get_db),
    current_user: int = Depends(get_current_user)
):
    processed_dir = _resolve_storage_path(settings.PROCESSED_DIR)
    file_path = (processed_dir / filename).resolve()

    stem = Path(filename).stem
    if "_" not in stem:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid file identifier."
        )

    file_id = stem.split("_", 1)[0]
    owned_file = db.query(FileModel).filter_by(id=file_id, user_id=current_user).first()
    if not owned_file:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied for this file."
        )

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
def get_task_status(
    task_id: str,
    request: Request,
    n: int = 100,
    db: Session = Depends(get_db),
    current_user: int = Depends(get_current_user)
):
    try:
        owned_task = db.query(TaskModel).filter_by(id=task_id, user_id=current_user).first()
        if not owned_task:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Access denied for this task."
            )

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