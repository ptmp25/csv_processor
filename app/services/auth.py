from fastapi import HTTPException, status
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError
from app.models.user import User
from app.core.security import hash_password, verify_password, create_token


class AuthService:
    @staticmethod
    def register(email: str, password: str, confirm_password: str, db: Session) -> dict:
        if confirm_password and password != confirm_password:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Password and confirm password do not match"
            )

        try:
            hashed_password = hash_password(password)
        except ValueError as exc:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=str(exc)
            )

        user = User(email=email, password=hashed_password)
        db.add(user)

        try:
            db.commit()
        except IntegrityError:
            db.rollback()
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Email already registered"
            )

        db.refresh(user)
        return {
            "message": "Registration successful",
            "user_id": str(user.id)
        }

    @staticmethod
    def login(email: str, password: str, db: Session) -> dict:
        user = db.query(User).filter(User.email == email).first()

        is_valid_password = False
        if user:
            try:
                is_valid_password = verify_password(password, user.password)
            except ValueError:
                is_valid_password = False

        if not user or not is_valid_password:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid email or password"
            )

        token = create_token({"user_id": user.id})
        return {
            "message": "Login successful",
            "access_token": token,
            "token_type": "bearer"
        }
