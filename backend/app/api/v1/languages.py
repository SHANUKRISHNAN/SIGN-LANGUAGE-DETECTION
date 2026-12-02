from fastapi import APIRouter

from app.core.config import SUPPORTED_LANGUAGES

router = APIRouter()


@router.get("/languages", summary="List supported sign languages")
def get_languages():
    return {
        "languages": [
            {
                "code": code,
                "name": name,
            }
            for code, name in SUPPORTED_LANGUAGES.items()
        ]
    }