"""
Hot Wheels Collection Manager
A FastAPI app for managing your Hot Wheels collection with PostgreSQL and Azure Blob Storage.
"""

from pathlib import Path
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from starlette.requests import Request
from starlette.responses import HTMLResponse

from app.config import get_settings
from app.database import engine, get_db
from app.models import Base
from app.routers.hotwheels import router as hotwheels_router

# Create database tables
Base.metadata.create_all(bind=engine)

settings = get_settings()

app = FastAPI(
    title="Hot Wheels Collection Manager",
    description="Manage your Hot Wheels collection with PostgreSQL and Azure Blob Storage",
    version="1.0.0",
)

# Mount static files
BASE_DIR = Path(__file__).parent
app.mount("/static", StaticFiles(directory=str(BASE_DIR / "app" / "static")), name="static")

# Templates
templates = Jinja2Templates(directory=str(BASE_DIR / "templates"))


# === Web UI Routes ===

@app.get("/", response_class=HTMLResponse)
async def index(request: Request):
    """Serve the main Hot Wheels collection page."""
    return templates.TemplateResponse("index.html", {"request": request})


@app.get("/health")
async def health():
    """Health check endpoint."""
    return {
        "status": "healthy",
        "app": "Hot Wheels Collection Manager",
        "version": "1.0.0",
    }


# === API Routes ===

app.include_router(hotwheels_router)
