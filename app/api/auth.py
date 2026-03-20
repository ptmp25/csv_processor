from fastapi import APIRouter, Depends, Form, HTTPException, status
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session
from app.core.dependencies import get_db
from app.schemas.user import TokenResponse
from app.services.auth import AuthService

router = APIRouter(tags=["auth"])

@router.post("/register/", response_model=dict, status_code=status.HTTP_201_CREATED)
def register(
    email: str = Form(...),
    password: str = Form(...),
    confirm_password: str | None = Form(None),
    db: Session = Depends(get_db)
):
    try:
        return AuthService.register(email, password, confirm_password, db)
    except HTTPException as exc:
        return JSONResponse(
            status_code=exc.status_code,
            content={"error": exc.detail}
        )

@router.post("/login/", response_model=TokenResponse)
def login(
    email: str = Form(...),
    password: str = Form(...),
    db: Session = Depends(get_db)
):
    try:
        return AuthService.login(email, password, db)
    except HTTPException as exc:
        return JSONResponse(
            status_code=exc.status_code,
            content={"error": exc.detail}
        )