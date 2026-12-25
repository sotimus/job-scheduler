from fastapi import FastAPI, Depends, HTTPException, BackgroundTasks
from pydantic import BaseModel
from typing import Any, Optional
from sqlalchemy import desc
from sqlalchemy.orm import Session
import time
from database import engine, Base, get_db, SessionLocal
from models import JobDB, JobRun
from datetime import datetime, timezone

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

def job_run_to_dict(run: JobRun):
    return {
        "id" : run.id,
        "job_id" : run.job_id,
        "started_at" : run.started_at,
        "finished_at" : run.finished_at,
        "status" : run.status,
        "error" : run.error
    }


def run_job(job_id: str):
    db = SessionLocal()
    try:
        time.sleep(5)      
        job = db.query(JobDB).filter(JobDB.id == job_id).first()
        if not job or job.status == "cancelled":
            return
        
        for attempt in range(1,4):
            running_job = JobRun(job_id = job.id, status="running")
            db.add(running_job)
            job.status = "running"
            db.commit()
            db.refresh(running_job)

            time.sleep(2)

            if job.payload and job.payload.get('fail'):
                running_job.status = "failed"
                running_job.error = "simulated failure"
                running_job.finished_at = datetime.now(timezone.utc)
                db.commit()
            else:
                running_job.status = "success"
                running_job.finished_at = datetime.now(timezone.utc)
                job.status = "completed"
                db.commit()
                break
            if attempt < 3:
                time.sleep(2)
        else:
            job.status = "failed"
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
        raise HTTPException(status_code = 404, detail = "job not found")
    return job_to_dict(job)

@app.get("/jobs/{job_id}/runs")
def ran_jobs(job_id: str, db: Session = Depends(get_db)):
    job = db.query(JobDB).filter(JobDB.id == job_id).first()
    if not job:
        raise HTTPException(status_code = 404, detail = "job not found")
    runs = db.query(JobRun).filter(JobRun.job_id == job_id).order_by(desc(JobRun.started_at)).all()
    return [job_run_to_dict(run) for run in runs]

@app.post("/jobs", status_code = 201)
def create_Job(job: JobCreate, background_tasks: BackgroundTasks, db: Session = Depends(get_db)):
    db_job = JobDB(name=job.name, schedule=job.schedule, payload=job.payload)
    db.add(db_job)
    db.commit()
    db.refresh(db_job)
    background_tasks.add_task(run_job, db_job.id)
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

