from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.responses import HTMLResponse
from routes import base, data
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
from pathlib import Path
import json
import os
from services.vector_db_service import VectorDBService

vector_db_service = None

@asynccontextmanager
async def lifespan(app: FastAPI):
    global vector_db_service
    try:
        vector_db_service = VectorDBService.get_instance()
        await vector_db_service.connect()
    except Exception as e:
        print(f"Warning: Could not connect to PostgreSQL: {e}")
    yield
    if vector_db_service:
        await vector_db_service.disconnect()

app = FastAPI(lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

static_path = Path(__file__).parent / "static"
templates_path = Path(__file__).parent / "templates"

app.mount("/static", StaticFiles(directory=str(static_path)), name="static")

app.include_router(base.base_router)
app.include_router(data.data_router)

PROJECTS_FILE = Path(__file__).parent / "projects.json"

def load_projects():
    if PROJECTS_FILE.exists():
        with open(PROJECTS_FILE, "r") as f:
            return json.load(f).get("projects", ["default"])
    return ["default"]

def save_projects(projects):
    with open(PROJECTS_FILE, "w") as f:
        json.dump({"projects": projects}, f)

@app.get("/", response_class=HTMLResponse)
async def root():
    with open(templates_path / "index.html", "r", encoding="utf-8") as f:
        return f.read()

@app.get("/api/v1/projects")
async def get_projects():
    return {"projects": load_projects()}

@app.post("/api/v1/projects")
async def create_project(name: str):
    projects = load_projects()
    if name not in projects:
        projects.append(name)
        save_projects(projects)
    return {"projects": projects}   