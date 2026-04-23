import re
from urllib.parse import urlsplit, urlunsplit

URL_RE = re.compile(r"https?://[^\s<>()]+", re.IGNORECASE)
TRAILING_PUNCTUATION = ".,!?)]}>\"'"
LONG_FORM_HOSTS = {"www.tiktok.com", "tiktok.com"}
GENERIC_PATH_HOSTS = {"m.tiktok.com", "vm.tiktok.com", "vt.tiktok.com"}
LONG_FORM_PATH_RE = re.compile(r"^/@[^/]+/video/\d+/?$", re.IGNORECASE)


def _clean_candidate_url(url: str) -> str:
    return url.strip().rstrip(TRAILING_PUNCTUATION)


def normalize_tiktok_url(url: str) -> str | None:
    candidate = _clean_candidate_url(url)
    try:
        parsed = urlsplit(candidate)
    except ValueError:
        return None

    if parsed.scheme not in {"http", "https"}:
        return None

    host = (parsed.hostname or "").lower()
    path = parsed.path.rstrip("/") or parsed.path

    if host in LONG_FORM_HOSTS:
        if not LONG_FORM_PATH_RE.fullmatch(path or ""):
            return None
        normalized_host = "www.tiktok.com" if host == "tiktok.com" else host
    elif host in GENERIC_PATH_HOSTS:
        if not path or path == "/":
            return None
        normalized_host = host
    else:
        return None

    normalized_path = path or "/"
    return urlunsplit(("https", normalized_host, normalized_path, "", ""))


def extract_tiktok_url(text: str) -> str | None:
    for raw_url in URL_RE.findall(text):
        normalized_url = normalize_tiktok_url(raw_url)
        if normalized_url:
            return normalized_url
    return None
