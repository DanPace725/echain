from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from config import settings
from routers import incidents, evidence, actions, export, sources
from database import engine, Base

# Create tables if not exist (for dev - Source and Citation are new)
Base.metadata.create_all(bind=engine)

app = FastAPI(title="echain API", version="0.1.0")

# CORS for frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],  # Vite default
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=["*"],
)

# Mount evidence vault
app.mount("/files", StaticFiles(directory=settings.UPLOAD_DIR), name="files")

app.include_router(incidents.router)
app.include_router(evidence.router)
app.include_router(actions.router)
app.include_router(export.router)
app.include_router(sources.router)

@app.get("/")
def read_root():
    return {"message": "Welcome to the Civic Incident OS API"}

@app.get("/health")
def health_check():
    return {"status": "ok"}
