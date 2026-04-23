from fastapi import APIRouter, HTTPException, Query

from app import __version__
from app.services.url_utils import extract_tiktok_url, normalize_tiktok_url

router = APIRouter()


@router.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@router.get("/version")
def version() -> dict[str, str]:
    return {"version": __version__}


@router.get("/api/v1/resolve")
def resolve(url: str = Query(..., description="Public TikTok URL")) -> dict[str, object]:
    normalized_url = normalize_tiktok_url(url)
    if not normalized_url:
        raise HTTPException(status_code=400, detail="A supported public TikTok URL is required.")

    return {
        "ok": True,
        "platform": "tiktok",
        "original_url": url,
        "normalized_url": normalized_url,
        "matches_message_extractor": extract_tiktok_url(url) is not None,
    }
