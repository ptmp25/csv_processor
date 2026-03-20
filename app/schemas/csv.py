from pydantic import BaseModel
from typing import Optional

class FileUploadResponse(BaseModel):
    message: str
    file_id: str

class OperationRequest(BaseModel):
    file_id: str
    operation: str
    column: Optional[str] = None
    value: Optional[str] = None

class OperationResponse(BaseModel):
    message: str
    task_id: str

class TaskStatusResponse(BaseModel):
    task_id: str
    status: str
    result: Optional[dict] = None
    error: Optional[str] = None
