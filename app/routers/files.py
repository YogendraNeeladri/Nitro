
import math, os, asyncio
from fastapi import APIRouter, UploadFile, File, BackgroundTasks, Depends, HTTPException
from fastapi.responses import StreamingResponse
from sse_starlette.sse import EventSourceResponse
from sqlalchemy.orm import Session
from app.db import get_db
from app.models import FileRecord, Status
from app.schemas import FileProgress, Message
from app.config import settings
from app.auth import get_current_user
from app.utils.parser import parse_file as do_parse

router = APIRouter(prefix="/files")

async def _stream_saver(db: Session, rec: FileRecord, upload: UploadFile):
    os.makedirs(settings.UPLOAD_DIR, exist_ok=True)
    dest = os.path.join(settings.UPLOAD_DIR, f"{rec.id}_{upload.filename}")
    rec.path = dest
    db.add(rec); db.commit()

    total = None
    if "content-length" in upload.headers:
        try:
            total = int(upload.headers["content-length"])
        except: 
            total = None

    CHUNK = 1024 * 1024
    read_bytes = 0
    with open(dest, "wb") as out:
        while True:
            chunk = await upload.read(CHUNK)
            if not chunk:
                break
            out.write(chunk)
            read_bytes += len(chunk)
            if total:
                rec.progress = min(90, math.floor(read_bytes / total * 90))
            else:
                rec.progress = min(90, rec.progress + 1)
            db.add(rec); db.commit()

    return dest

@router.post("", response_model=dict)
async def upload_file(
    background: BackgroundTasks,
    upload: UploadFile = File(...),
    db: Session = Depends(get_db),
    user: str = Depends(get_current_user),
):
    rec = FileRecord(filename=upload.filename, status=Status.uploading, progress=0, path="", mimetype=upload.content_type)
    db.add(rec); db.commit(); db.refresh(rec)

    await _stream_saver(db, rec, upload)

    rec.status = Status.processing
    rec.progress = max(rec.progress, 90)
    db.add(rec); db.commit()

    # Run parsing in background
    def parse_task(file_id: str):
        # new session context for background thread
        from app.db import SessionLocal
        with SessionLocal() as s:
            do_parse(s, file_id)

    background.add_task(parse_task, rec.id)
    return {"file_id": rec.id, "status": rec.status}

@router.get("/{file_id}/progress", response_model=FileProgress)
def get_progress(file_id: str, db: Session = Depends(get_db), user: str = Depends(get_current_user)):
    rec = db.get(FileRecord, file_id)
    if not rec:
        raise HTTPException(404, "Not found")
    return {"file_id": rec.id, "status": rec.status, "progress": rec.progress}

@router.get("/{file_id}/progress/stream")
def stream_progress(file_id: str, db: Session = Depends(get_db), user: str = Depends(get_current_user)):
    rec = db.get(FileRecord, file_id)
    if not rec:
        raise HTTPException(404, "Not found")

    async def event_gen():
        while True:
            yield {"event": "progress", "data": f'{{"file_id":"{rec.id}","status":"{rec.status.value}","progress":{rec.progress}}}'}
            await asyncio.sleep(0.7)
            # refresh row
            db.refresh(rec)
            if rec.status in (Status.ready, Status.failed):
                break
        # final emit
        yield {"event": "progress", "data": f'{{"file_id":"{rec.id}","status":"{rec.status.value}","progress":{rec.progress}}}'}

    return EventSourceResponse(event_gen())

@router.get("", response_model=list[dict])
def list_files(db: Session = Depends(get_db), user: str = Depends(get_current_user)):
    rows = db.query(FileRecord).order_by(FileRecord.created_at.desc()).all()
    return [
        {"id": r.id, "filename": r.filename, "status": r.status, "progress": r.progress, "created_at": r.created_at}
        for r in rows
    ]

@router.get("/{file_id}")
def get_content(file_id: str, db: Session = Depends(get_db), user: str = Depends(get_current_user)):
    rec = db.get(FileRecord, file_id)
    if not rec:
        raise HTTPException(404, "Not found")
    if rec.status == Status.ready:
        return rec.parsed_json
    return {"message": "File upload or processing in progress. Please try again later."}

@router.delete("/{file_id}", response_model=Message)
def delete_file(file_id: str, db: Session = Depends(get_db), user: str = Depends(get_current_user)):
    rec = db.get(FileRecord, file_id)
    if not rec:
        raise HTTPException(404, "Not found")
    try:
        if rec.path and os.path.exists(rec.path):
            os.remove(rec.path)
    except Exception:
        pass
    db.delete(rec); db.commit()
    return {"message": "Deleted"}
