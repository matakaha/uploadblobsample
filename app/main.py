"""Azure Blob Upload Sample — FastAPI application entry point."""

import logging
import os

from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from config import APP_NAME, APPLICATIONINSIGHTS_CONNECTION_STRING
from routers import auth, blob

# Configure Azure Monitor (Application Insights) if connection string is set
if APPLICATIONINSIGHTS_CONNECTION_STRING:
    from azure.monitor.opentelemetry import configure_azure_monitor
    configure_azure_monitor(
        connection_string=APPLICATIONINSIGHTS_CONNECTION_STRING,
    )

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)

app = FastAPI(title=APP_NAME)

# Mount static files and templates
app_dir = os.path.dirname(__file__)
app.mount("/static", StaticFiles(directory=os.path.join(app_dir, "static")), name="static")
templates = Jinja2Templates(directory=os.path.join(app_dir, "templates"))

# Register routers
app.include_router(auth.router)
app.include_router(blob.router)


@app.get("/", response_class=HTMLResponse)
async def index(request: Request):
    """Render the main page."""
    return templates.TemplateResponse("index.html", {"request": request})


@app.get("/health")
async def health():
    """Health check endpoint."""
    return {"status": "ok"}
