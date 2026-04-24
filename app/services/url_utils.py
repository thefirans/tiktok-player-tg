import re
from urllib.parse import urlsplit, urlunsplit

URL_RE = re.compile(r"https?://[^\s<>()]+", re.IGNORECASE)
TRAILING_PUNCTUATION = ".,!?)]}>\"'"
LONG_FORM_HOSTS = {"www.tiktok.com", "tiktok.com"}
GENERIC_PATH_HOSTS = {"m.tiktok.com", "vm.tiktok.com", "vt.tiktok.com"}
LONG_FORM_PATH_RE = re.compile(r"^/@[^/]+/video/\d+/?$", re.IGNORECASE)


def _clean_candidate_url(url: str) -> str:
    return url.strip().rstrip(TRAILING_PUNCTUATION)


def _is_supported_tiktok_url(url: str) -> bool:
    try:
        parsed = urlsplit(url)
    except ValueError:
        return False

    if parsed.scheme not in {"http", "https"}:
        return False

    host = (parsed.hostname or "").lower()
    path = parsed.path.rstrip("/") or parsed.path

    if host in LONG_FORM_HOSTS:
        return LONG_FORM_PATH_RE.fullmatch(path or "") is not None

    if host in GENERIC_PATH_HOSTS:
        return bool(path and path != "/")

    return False


def normalize_tiktok_url(url: str) -> str | None:
    candidate = _clean_candidate_url(url)
    if not _is_supported_tiktok_url(candidate):
        return None

    parsed = urlsplit(candidate)
    host = (parsed.hostname or "").lower()
    path = parsed.path.rstrip("/") or parsed.path

    normalized_host = "www.tiktok.com" if host == "tiktok.com" else host
    normalized_path = path or "/"
    return urlunsplit(("https", normalized_host, normalized_path, "", ""))


def extract_tiktok_urls(text: str) -> list[str]:
    urls: list[str] = []
    for raw_url in URL_RE.findall(text):
        candidate = _clean_candidate_url(raw_url)
        if _is_supported_tiktok_url(candidate):
            urls.append(candidate)
    return urls


def extract_first_tiktok_url(text: str) -> str | None:
    urls = extract_tiktok_urls(text)
    return urls[0] if urls else None


def extract_tiktok_url(text: str) -> str | None:
    return extract_first_tiktok_url(text)
