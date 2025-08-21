
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.db import Base, engine
from app.routers.files import router as files_router
from app.auth import router as auth_router

Base.metadata.create_all(bind=engine)

app = FastAPI(title="File Parser CRUD API", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth_router, prefix="/auth", tags=["auth"])
app.include_router(files_router, tags=["files"])

@app.get("/", tags=["root"])
def root():
    return {"message": "OK"}
