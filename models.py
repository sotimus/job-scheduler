from sqlalchemy import Column, String, JSON, DateTime, ForeignKey
from sqlalchemy.sql import func
from database import Base
import uuid

class JobDB(Base):
    __tablename__ = "jobs"

    id = Column(String, primary_key = True, default = lambda: str(uuid.uuid4()))
    name = Column(String, nullable = False)
    schedule = Column(String, nullable = False)
    payload = Column(JSON, default = {})
    status = Column(String, default = "scheduled")
    created_at = Column(DateTime(timezone = True), server_default = func.now())

class JobRun(Base):
    __tablename__ = "job_runs"
    id = Column(String, primary_key = True, default = lambda: str(uuid.uuid4()))
    job_id = Column(String, ForeignKey("jobs.id"), nullable = False)
    started_at = Column(DateTime(timezone = True), server_default = func.now(),)
    finished_at = Column(DateTime(timezone = True), nullable = True)
    status = Column(String, default="running")
    error = Column(String, nullable = True)
