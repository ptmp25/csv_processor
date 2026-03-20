from sqlalchemy import Column, String, Integer
from app.core.db import Base

class File(Base):
    __tablename__ = "files"

    id = Column(String, primary_key=True)
    path = Column(String)
    user_id = Column(Integer)