from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

import math
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from app.api.v1.router import api_router
from app.core.config import (
    APP_NAME,
    APP_VERSION,
    CORS_ORIGINS,
)

def make_json_safe(value):
    """Convert non-JSON-safe values into safe representations."""

    if isinstance(value, float) and not math.isfinite(value):
        return str(value)

    if isinstance(value, dict):
        return {
            key: make_json_safe(item)
            for key, item in value.items()
        }

    if isinstance(value, (list, tuple)):
        return [make_json_safe(item) for item in value]

    return value

app = FastAPI(
    title=APP_NAME,
    version=APP_VERSION,
    description=(
        "Backend API for the ASL and ISL sign language recognition project."
    ),
)

@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request, exc):
    return JSONResponse(
        status_code=422,
        content={
            "detail": make_json_safe(exc.errors())
        },
    )

# Permit the local Vite development server to call this API.
# In production, replace these origins with the deployed frontend domain.
app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# All version 1 API routes are grouped under /api/v1.
app.include_router(
    api_router,
    prefix="/api/v1",
)


@app.get("/", tags=["Root"])
def root():
    return {
        "message": "Sign Language Recognition API is running",
        "version": APP_VERSION,
        "docs": "/docs",
    }