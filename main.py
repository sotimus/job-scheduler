from fastapi import FastAPI, Depends, HTTPException
from pydantic import BaseModel
from typing import Any
from sqlalchemy.orm import Session

from database import engine, Base, get_db
from models import JobDB

app = FastAPI()

Base.metadata.create_all(bind=engine)

class JobCreate(BaseModel):
    name: str
    schedule: str
    payload: dict[str, Any] = {}

"""
@app.get("/")
def root():
    return {"The project has commenced!"}
"""

@app.post("/jobs", status_code = 201)
def create_Job(job: JobCreate, db: Session = Depends(get_db)):
    db_job = JobDB(name=job.name, schedule=job.schedule, payload=job.payload)
    db.add(db_job)
    db.commit()
    db.refresh(db_job)
    return {
        "id" : db_job.id,
        "name" : db_job.name,
        "schedule" : db_job.schedule,
        "payload" : db_job.payload,
        "status" : db_job.status,
        "created_at" : db_job.created_at
    }

@app.get("/jobs")
def list_Jobs(db: Session = Depends(get_db)):
    jobs = db.query(JobDB).all()
    return [{
        "id" : job.id,
        "name" : job.name,
        "schedule" : job.schedule,
        "payload" : job.payload,
        "status" : job.status,
        "created_at" : job.created_at
    } for job in jobs]

@app.get("/jobs/{job_id}")
def get_job(job_id: str, db: Session=Depends(get_db)):
    job = db.query(JobDB).filter(job_id == JobDB.id).first()
    if not job:
        return HTTPException(status_code = 404, detail="job not found")
    else:
        return {
            "id" : job.id,
            "name" : job.name,
            "schedule" : job.schedule,
            "payload" : job.payload,
            "status" : job.status,
            "created_at" : job.created_at            
        }