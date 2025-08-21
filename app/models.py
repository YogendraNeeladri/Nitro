
import enum, uuid
from sqlalchemy import Column, String, Integer, DateTime, JSON, Enum, func, Text
from sqlalchemy.orm import declarative_base
from app.db import Base

class Status(str, enum.Enum):
    uploading = "uploading"
    processing = "processing"
    ready = "ready"
    failed = "failed"

class FileRecord(Base):
    __tablename__ = "files"
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    filename = Column(String, nullable=False)
    path = Column(String, nullable=False)
    mimetype = Column(String, nullable=True)
    status = Column(Enum(Status), nullable=False, default=Status.uploading)
    progress = Column(Integer, nullable=False, default=0)
    parsed_json = Column(JSON, nullable=True)
    error = Column(Text, nullable=True)
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())
