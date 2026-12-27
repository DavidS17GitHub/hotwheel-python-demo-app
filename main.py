"""
Hot Wheels Collection Manager
A FastAPI app for managing your Hot Wheels collection with PostgreSQL and Azure Blob Storage.
"""

import logging
import socket
from pathlib import Path
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from starlette.requests import Request
from starlette.responses import HTMLResponse, JSONResponse
from sqlalchemy import text

from app.config import get_settings
from app.database import engine, create_tables
from app.routers.hotwheels import router as hotwheels_router

create_tables()

settings = get_settings()
INSTANCE_NAME = settings.instance_name or socket.gethostname()
logger = logging.getLogger(__name__)

app = FastAPI(
    title="Hot Wheels Collection Manager",
    description="Manage your Hot Wheels collection with PostgreSQL and Azure Blob Storage",
    version="1.0.0",
)

@app.middleware("http")
async def add_instance_header(request: Request, call_next):
    """Tell the client which instance served the request."""
    response = await call_next(request)
    response.headers["X-Instance-Name"] = INSTANCE_NAME
    return response


# Mount static files
BASE_DIR = Path(__file__).parent
app.mount("/static", StaticFiles(directory=str(BASE_DIR / "app" / "static")), name="static")

# Templates
templates = Jinja2Templates(directory=str(BASE_DIR / "app" / "templates"))


# === Web UI Routes ===

@app.get("/", response_class=HTMLResponse)
async def index(request: Request):
    """Serve the main Hot Wheels collection page."""
    return templates.TemplateResponse(request, "index.html", {"instance_name": INSTANCE_NAME})


@app.get("/health")
def health():
    """Health probe: returns 503 if this instance cannot reach the database."""
    body = {
        "status": "healthy",
        "app": "Hot Wheels Collection Manager",
        "version": "1.0.0",
        "instance": INSTANCE_NAME,
    }
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
    except Exception:
        logger.exception("Health check could not reach the database")
        return JSONResponse({**body, "status": "unhealthy"}, status_code=503)
    return body


# === API Routes ===

app.include_router(hotwheels_router)
