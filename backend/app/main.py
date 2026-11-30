import logging
import os
import threading
import time
import uuid
from pathlib import Path
from fastapi import FastAPI, Request
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from fastapi.middleware.cors import CORSMiddleware
from app.core.config import settings
from app.core.logging import setup_logging
from app.core.exceptions import AppException, app_exception_handler
from app.api.v1.router import api_router
from app.db.database import ensure_schema
from app.services.document_service import reindex_existing_documents

# Initialize structured logging globally
setup_logging()
logger = logging.getLogger(__name__)

def create_app() -> FastAPI:
    """
    Application factory to instantiate and configure the FastAPI app.
    Sets up CORS middleware, exception handlers, and API routing.
    """
    ensure_schema()
    app_instance = FastAPI(
        title=settings.PROJECT_NAME,
        openapi_url=f"{settings.API_V1_STR}/openapi.json",
        description="Backend Foundation for Enterprise Multi-Agent RAG Platform",
        version="1.0.0",
        docs_url="/docs",
        redoc_url="/redoc"
    )

    @app_instance.middleware("http")
    async def log_api_requests(request: Request, call_next):
        request_id = uuid.uuid4().hex[:12]
        started = time.perf_counter()
        try:
            response = await call_next(request)
        except Exception:
            logger.exception("request_failed id=%s method=%s path=%s", request_id, request.method, request.url.path)
            raise
        response.headers["X-Request-ID"] = request_id
        if request.url.path.startswith(settings.API_V1_STR) and "/health" not in request.url.path:
            logger.info("request id=%s method=%s path=%s status=%s duration_ms=%.1f",
                        request_id, request.method, request.url.path, response.status_code,
                        (time.perf_counter() - started) * 1000)
        return response

    # Configure CORS Middleware for frontend access (Allow all origins for easy deployment)
    app_instance.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # Register global exception handlers
    app_instance.add_exception_handler(AppException, app_exception_handler)

    # Include core API routes under the versioned prefix
    app_instance.include_router(api_router, prefix=settings.API_V1_STR)

    # Mount frontend static assets for Single Port Architecture
    frontend_dist = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "frontend", "dist")
    
    if os.path.exists(frontend_dist):
        assets_dir = os.path.join(frontend_dist, "assets")
        if os.path.exists(assets_dir):
            app_instance.mount("/assets", StaticFiles(directory=assets_dir), name="assets")
            
        @app_instance.get("/{full_path:path}", include_in_schema=False)
        async def serve_spa(full_path: str):
            if full_path.startswith("api/"):
                return {"detail": "Not Found"}
            index_file = os.path.join(frontend_dist, "index.html")
            requested = (Path(frontend_dist) / full_path).resolve()
            if requested.is_relative_to(Path(frontend_dist).resolve()) and requested.is_file():
                return FileResponse(requested)
            if os.path.exists(index_file):
                return FileResponse(index_file)
            return {"detail": "Frontend build not found"}

    return app_instance

# Create the global FastAPI application instance
app = create_app()

@app.on_event("startup")
async def startup_event() -> None:
    """
    Startup event hook. 
    Useful for initializing database connections or model loading in the future.
    """
    logger.info(f"Starting up {settings.PROJECT_NAME} backend...")
    logger.info("Initializing database tables...")
    if settings.GEMINI_API_KEY:
        threading.Thread(target=reindex_existing_documents, daemon=True).start()
