
import os, io, json, asyncio
import pytest
from httpx import AsyncClient
from fastapi import status
from app.main import app
from app.config import settings

@pytest.mark.anyio
async def test_auth_and_upload_flow(tmp_path, monkeypatch):
    # Override upload dir to temp
    monkeypatch.setenv("UPLOAD_DIR", str(tmp_path))
    settings.UPLOAD_DIR = str(tmp_path)

    # Get token
    async with AsyncClient(app=app, base_url="http://test") as ac:
        r = await ac.post("/auth/token", json={"username":"admin","password":"admin123"})
        assert r.status_code == 200
        token = r.json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}

        # Upload a small CSV
        content = b"col1,col2\n1,2\n3,4\n"
        files = {"upload": ("test.csv", io.BytesIO(content), "text/csv")}
        r = await ac.post("/files", files=files, headers=headers)
        assert r.status_code == 200
        file_id = r.json()["file_id"]

        # Poll progress until ready
        for _ in range(40):
            r = await ac.get(f"/files/{file_id}/progress", headers=headers)
            assert r.status_code == 200
            data = r.json()
            if data["status"] == "ready":
                break
            await asyncio.sleep(0.2)

        # Get content
        r = await ac.get(f"/files/{file_id}", headers=headers)
        assert r.status_code == 200
        parsed = r.json()
        assert isinstance(parsed, list)
        assert parsed[0]["col1"] == "1" or parsed[0]["col1"] == 1  # pandas may infer type

        # List files
        r = await ac.get("/files", headers=headers)
        assert r.status_code == 200
        assert any(f["id"] == file_id for f in r.json())

        # Delete
        r = await ac.delete(f"/files/{file_id}", headers=headers)
        assert r.status_code == 200
