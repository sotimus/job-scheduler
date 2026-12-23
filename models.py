from sqlalchemy import Column, String, JSON, DateTime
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

