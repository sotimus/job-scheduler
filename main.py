from fastapi import FastAPI, Depends, HTTPException, BackgroundTasks
from pydantic import BaseModel
from typing import Any, Optional
from sqlalchemy.orm import Session
import time
from database import engine, Base, get_db, SessionLocal
from models import JobDB

app = FastAPI()

Base.metadata.create_all(bind=engine)

class JobCreate(BaseModel):
    name: str
    schedule: str
    payload: dict[str, Any] = {}

def job_to_dict(job: JobDB):
    return {
        "id" : job.id,
        "name" : job.name,
        "schedule" : job.schedule,
        "payload" : job.payload,
        "status" : job.status,
        "created_at" : job.created_at
    }

def update_job_status(job_id: str):
    db = SessionLocal()
    try:
        time.sleep(10)      
        job = db.query(JobDB).filter(JobDB.id == job_id).first()
        if not job or job.status == "cancelled":
            return
        
        job.status = "running"
        db.commit()
        
        time.sleep(5)
        job.status = "completed"
        db.commit()
    finally:
        db.close()

@app.get("/")
def root():
    return {"message": "The project has commenced!"}

@app.get("/jobs")
def list_Jobs(status: Optional[str] = None, db: Session = Depends(get_db)):
    query = db.query(JobDB)
    if status:
        query = query.filter(JobDB.status == status)
    jobs = query.all()
    return [job_to_dict(job) for job in jobs]

@app.get("/jobs/{job_id}")
def get_job(job_id: str, db: Session=Depends(get_db)):
    job = db.query(JobDB).filter(job_id == JobDB.id).first()
    if not job:
        raise HTTPException(status_code = 404, detail="job not found")
    return job_to_dict(job)

@app.post("/jobs", status_code = 201)
def create_Job(job: JobCreate, background_tasks: BackgroundTasks, db: Session = Depends(get_db)):
    db_job = JobDB(name=job.name, schedule=job.schedule, payload=job.payload)
    db.add(db_job)
    db.commit()
    db.refresh(db_job)
    background_tasks.add_task(update_job_status, db_job.id)
    return job_to_dict(db_job)

@app.patch("/jobs/{job_id}/cancel")
def cancel_job(job_id: str, db: Session=Depends(get_db)):
    job = db.query(JobDB).filter(JobDB.id == job_id).first()
    if not job:
        raise HTTPException(status_code = 404, detail="job not found")
    if job.status in ["completed","cancelled"]:
        raise HTTPException(status_code = 400, detail=f"cannot cancel a {job.status} job")
    
    job.status = "cancelled"
    db.commit()
    db.refresh(job)
    return job_to_dict(job)

@app.delete("/jobs/{job_id}")
def delete_job(job_id: str, db: Session=Depends(get_db)):
    job_for_deletion = db.query(JobDB).filter(JobDB.id == job_id).first()
    if not job_for_deletion:
        raise HTTPException(status_code = 404, detail="job not found")
    
    db.delete(job_for_deletion)
    db.commit()
    return "{message: deleted}"

