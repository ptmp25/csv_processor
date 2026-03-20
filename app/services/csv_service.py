import os
import uuid
from fastapi import HTTPException, status
from sqlalchemy.orm import Session
from app.models.file import File as FileModel
from app.models.task import Task as TaskModel
from app.workers.task import process_csv
from app.workers.celery_app import celery
from celery.result import AsyncResult
from app.core.config import settings
from typing import Optional


class CSVService:
    @staticmethod
    def upload_file(filename: str, content: bytes, user_id: int, db: Session) -> dict:
        if not filename or not filename.endswith(".csv"):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid file format. Only CSV files are allowed."
            )
        
        if not content:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="File is empty."
            )
        
        if len(content) > settings.MAX_FILE_SIZE:
            raise HTTPException(
                status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                detail=f"File size exceeds maximum allowed size of {settings.MAX_FILE_SIZE} bytes."
            )
        
        os.makedirs(settings.UPLOADS_DIR, exist_ok=True)
        
        file_id = str(uuid.uuid4())
        path = os.path.join(settings.UPLOADS_DIR, f"{file_id}.csv")
        
        with open(path, "wb") as f:
            f.write(content)
        
        file_model = FileModel(id=file_id, path=path, user_id=user_id)
        db.add(file_model)
        db.commit()
        db.refresh(file_model)
        
        return {
            "message": "File uploaded successfully",
            "file_id": file_id
        }
    
    @staticmethod
    def perform_operation(
        file_id: str,
        operation: str,
        column: Optional[str],
        value: Optional[str],
        user_id: int,
        db: Session
    ) -> dict:
        valid_operations = {"dedup", "unique", "filter"}
        if not file_id or operation not in valid_operations:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid operation or file not found."
            )
        
        file = db.query(FileModel).filter_by(id=file_id, user_id=user_id).first()
        if not file:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid operation or file not found."
            )
        
        params = None
        if operation == "unique":
            if not column:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Column is required for unique operation."
                )
            params = {"column": column}
        elif operation == "filter":
            if not column or value is None:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Column and value are required for filter operation."
                )
            params = {"column": column, "value": value}
        
        task = process_csv.delay(file.path, file_id, operation, params)

        task_model = TaskModel(id=task.id, file_id=file_id, user_id=user_id)
        db.add(task_model)
        db.commit()
        
        return {
            "message": "Operation started",
            "task_id": task.id
        }
    
    @staticmethod
    def get_task_status(task_id: str, n: int = 100) -> dict:
        try:
            task = AsyncResult(task_id, app=celery)
            state = task.state
            
            if state == "PENDING":
                return {
                    "task_id": task_id,
                    "status": "PENDING",
                    "result": None,
                    "error": None
                }
            elif state == "SUCCESS":
                return {
                    "task_id": task_id,
                    "status": "SUCCESS",
                    "result": task.result,
                    "error": None
                }
            elif state == "FAILURE":
                return {
                    "task_id": task_id,
                    "status": "FAILURE",
                    "result": None,
                    "error": str(task.info)
                }
            else:
                return {
                    "task_id": task_id,
                    "status": state,
                    "result": None,
                    "error": None
                }
        except RuntimeError as exc:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Celery service is unavailable."
            )
