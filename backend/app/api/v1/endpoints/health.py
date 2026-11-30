from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import text
from app.db.database import engine
from app.core.config import settings as app_settings
import os
from typing import Dict, Any
from app.api.deps import get_settings
from app.core.config import Settings

router = APIRouter()


@router.get("/ready")
def readiness_check() -> Dict[str, str]:
    """Check dependencies needed to serve stored documents and jobs."""
    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))
        if not os.path.isdir(app_settings.UPLOAD_DIR) or not os.access(app_settings.UPLOAD_DIR, os.W_OK):
            raise OSError("Upload storage is unavailable")
    except Exception as exc:
        raise HTTPException(status_code=503, detail="Storage is unavailable") from exc
    return {"status": "ready"}

@router.get("/", include_in_schema=False)
@router.get("", response_model=Dict[str, Any], status_code=200)
async def health_check(settings: Settings = Depends(get_settings)) -> Dict[str, Any]:
    """
    Health check endpoint.
    Used by load balancers and deployment orchestrators (like Docker/Render) 
    to verify that the application is running and responsive.
    """
    return {
        "status": "healthy",
        "project": settings.PROJECT_NAME,
        "version": "1.0.0",
        "message": "System is operational"
    }
