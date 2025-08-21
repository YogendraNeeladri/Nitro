
# File Parser CRUD API with Progress Tracking

A FastAPI backend that supports uploading, storing, parsing, and retrieving files (CSV / Excel / PDF) with real-time progress tracking and optional SSE streaming. Includes JWT auth, CRUD operations, and unit tests.

## Features
- Upload files (multipart/form-data)
- Status lifecycle: `uploading` → `processing` → `ready` / `failed`
- Progress tracking (poll or SSE stream)
- Async parsing (simulated chunked progress) using background tasks
- Parsed content stored in DB as JSON
- CRUD: list files, delete file
- JWT authentication (`/auth/token`), simple demo user
- Unit tests for core flows
- Works out-of-the-box with SQLite

## Tech
- FastAPI, SQLAlchemy, SQLite
- Pandas (CSV/Excel), pdfplumber (PDF)
- sse-starlette for Server-Sent Events
- python-jose for JWT

---

## Quickstart

### 1) Setup
```bash
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env
```
Edit `.env` if needed.

### 2) Run
```bash
uvicorn app.main:app --reload
```
API docs at: http://127.0.0.1:8000/docs

### 3) Demo credentials
- **username:** admin
- **password:** admin123

Get a token:
```bash
curl -X POST http://127.0.0.1:8000/auth/token -H "Content-Type: application/json" -d '{"username":"admin","password":"admin123"}'
```

Use the token in future requests:
```
Authorization: Bearer <access_token>
```

---

## Endpoints

- `POST /auth/token` — obtain JWT
- `POST /files` — upload a file (multipart, field=`file`)
- `GET /files/{file_id}/progress` — poll progress
- `GET /files/{file_id}/progress/stream` — SSE live progress stream
- `GET /files/{file_id}` — get parsed content (JSON) or "processing" message
- `GET /files` — list files
- `DELETE /files/{file_id}` — delete file + parsed content

### Notes on Progress
- Upload progress is simulated while saving to disk in chunks.
- Processing progress increments asynchronously during parse.
- For very large files, prefer the SSE stream endpoint for real-time updates.

---

## Sample cURL

**Upload a CSV**
```bash
TOKEN=$(curl -s -X POST http://127.0.0.1:8000/auth/token -H "Content-Type: application/json" -d '{"username":"admin","password":"admin123"}' | python -c "import sys, json; print(json.load(sys.stdin)['access_token'])")

curl -X POST http://127.0.0.1:8000/files   -H "Authorization: Bearer $TOKEN"   -F "file=@examples/sample.csv"
```

**Poll progress**
```bash
curl -H "Authorization: Bearer $TOKEN" http://127.0.0.1:8000/files/<file_id>/progress
```

**Stream progress (SSE)**
Open in a browser or with `curl`:
```
curl -H "Authorization: Bearer $TOKEN" http://127.0.0.1:8000/files/<file_id>/progress/stream
```

**Get parsed content**
```bash
curl -H "Authorization: Bearer $TOKEN" http://127.0.0.1:8000/files/<file_id>
```

**List files**
```bash
curl -H "Authorization: Bearer $TOKEN" http://127.0.0.1:8000/files
```

**Delete**
```bash
curl -X DELETE -H "Authorization: Bearer $TOKEN" http://127.0.0.1:8000/files/<file_id>
```

---

## Tests
```bash
pytest -q
```

---

## Postman
Import `postman_collection.json` into Postman. The collection contains requests for all endpoints.

---

## Environment

`.env` controls basic settings:
```
JWT_SECRET=devsecretchangeme
JWT_ALG=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=60
DATABASE_URL=sqlite:///./data.db
UPLOAD_DIR=./data/uploads
```

---

## Design Notes
- Progress is stored in the `files` table (`status`, `progress`), so it persists across restarts.
- Parsing runs in a background task; for production, consider a proper queue (Celery/RQ).
- For massive payloads & true upload progress, use chunked uploads or a reverse proxy supporting progress tracking.
