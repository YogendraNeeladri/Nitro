
from pydantic import BaseModel
from typing import Optional, Any, List
from app.models import Status

class TokenRequest(BaseModel):
    username: str
    password: str

class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"

class FileProgress(BaseModel):
    file_id: str
    status: Status
    progress: int

class FileListItem(BaseModel):
    id: str
    filename: str
    status: Status
    progress: int
    created_at: Optional[str]

class Message(BaseModel):
    message: str
