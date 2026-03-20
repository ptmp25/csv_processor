from fastapi import FastAPI
from app.core.db import Base, engine
from app.api import auth, csv

app = FastAPI(title="CSV Processor API", version="1.0.0")

Base.metadata.create_all(bind=engine)

app.include_router(auth.router, prefix="/api")
app.include_router(csv.router, prefix="/api")


@app.get("/health")
def health_check():
    return {"status": "ok"}