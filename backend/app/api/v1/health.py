from fastapi import APIRouter

router = APIRouter()


@router.get("/health", summary="Check API health")
def health_check():
    return {
        "status": "ok",
        "service": "sign-recognition-api",
    }