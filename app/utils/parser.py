
import os, time
from sqlalchemy.orm import Session
from app.models import FileRecord, Status
import pandas as pd
import pdfplumber

def _parse_csv(path: str):
    df = pd.read_csv(path)
    return df.to_dict(orient="records")

def _parse_excel(path: str):
    df = pd.read_excel(path)
    return df.to_dict(orient="records")

def _parse_pdf(path: str):
    data = []
    with pdfplumber.open(path) as pdf:
        for i, page in enumerate(pdf.pages, start=1):
            text = page.extract_text() or ""
            data.append({"page": i, "text": text})
    return data

def parse_file(db: Session, file_id: str):
    rec: FileRecord = db.get(FileRecord, file_id)
    if not rec:
        return
    try:
        # Simulate multi-step processing (progress 90 -> 99)
        steps = 5
        ext = os.path.splitext(rec.path)[1].lower()

        for i in range(steps):
            time.sleep(0.2)
            rec.progress = min(99, rec.progress + 1)
            db.add(rec); db.commit()

        if ext in [".csv"]:
            parsed = _parse_csv(rec.path)
        elif ext in [".xlsx", ".xls"]:
            parsed = _parse_excel(rec.path)
        elif ext in [".pdf"]:
            parsed = _parse_pdf(rec.path)
        else:
            # Fallback: return raw bytes length
            size = os.path.getsize(rec.path)
            parsed = {"info": f"Unsupported type '{ext}'. Stored only. Size={size} bytes"}

        rec.parsed_json = parsed
        rec.status = Status.ready
        rec.progress = 100
        db.add(rec); db.commit()
    except Exception as e:
        rec.status = Status.failed
        rec.error = str(e)[:1000]
        db.add(rec); db.commit()
