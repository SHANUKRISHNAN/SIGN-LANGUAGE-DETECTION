from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.v1.router import api_router
from app.core.config import (
    APP_NAME,
    APP_VERSION,
    CORS_ORIGINS,
)

app = FastAPI(
    title=APP_NAME,
    version=APP_VERSION,
    description=(
        "Backend API for the ASL and ISL sign language recognition project."
    ),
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