from fastapi import APIRouter

from app.api.routes import category_presets, exports, jobs, organizations, settings

api_router = APIRouter()
api_router.include_router(jobs.router, prefix="/jobs", tags=["jobs"])
api_router.include_router(organizations.router, prefix="/organizations", tags=["organizations"])
api_router.include_router(category_presets.router, prefix="/category-presets", tags=["category-presets"])
api_router.include_router(exports.router, prefix="/exports", tags=["exports"])
api_router.include_router(settings.router, prefix="/settings", tags=["settings"])

