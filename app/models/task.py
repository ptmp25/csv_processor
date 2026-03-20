from sqlalchemy import Column, String, Integer
from app.core.db import Base


class Task(Base):
    __tablename__ = "tasks"

    id = Column(String, primary_key=True, index=True)
    file_id = Column(String, nullable=False, index=True)
    user_id = Column(Integer, nullable=False, index=True)
