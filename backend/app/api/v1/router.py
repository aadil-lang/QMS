from fastapi import APIRouter

from app.api.v1.auth import router as auth_router
from app.api.v1.complaints import router as complaints_router
from app.api.v1.copilot import router as copilot_router
from app.api.v1.reports import router as reports_router
from app.api.v1.upload import router as upload_router

api_router = APIRouter()
api_router.include_router(auth_router)
api_router.include_router(complaints_router)
api_router.include_router(upload_router)
api_router.include_router(copilot_router)
api_router.include_router(reports_router)
