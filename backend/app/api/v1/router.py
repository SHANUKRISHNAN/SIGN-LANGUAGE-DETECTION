from fastapi import APIRouter

from app.api.v1 import health, inference, languages

api_router = APIRouter()

api_router.include_router(
    health.router,
    tags=["Health"],
)

api_router.include_router(
    languages.router,
    tags=["Languages"],
)

api_router.include_router(
    inference.router,
    tags=["Inference"],
)