from app.services.url_utils import (
    extract_first_tiktok_url,
    extract_tiktok_urls,
    normalize_tiktok_url,
)


def test_extracts_tiktok_url_from_plain_url() -> None:
    text = "https://www.tiktok.com/@example/video/1234567890123456789"
    assert extract_tiktok_urls(text) == [text]


def test_extracts_tiktok_url_from_text_before_and_after_link() -> None:
    text = (
        "Watch this https://www.tiktok.com/@example/video/1234567890123456789?lang=en "
        "right now"
    )
    assert extract_tiktok_urls(text) == [
        "https://www.tiktok.com/@example/video/1234567890123456789?lang=en"
    ]


def test_extracts_tiktok_url_from_multiline_text() -> None:
    text = "Нашел тебя в зале\n\nhttps://vt.tiktok.com/ZS9RpCWu4/\n\nПосмотри"
    assert extract_tiktok_urls(text) == ["https://vt.tiktok.com/ZS9RpCWu4/"]


def test_extracts_vt_short_url() -> None:
    text = "Short link: https://vt.tiktok.com/ZS9RpCWu4/"
    assert extract_tiktok_urls(text) == ["https://vt.tiktok.com/ZS9RpCWu4/"]


def test_extracts_multiple_tiktok_urls_in_order() -> None:
    text = (
        "First https://vt.tiktok.com/ZS9RpCWu4/ and second "
        "https://www.tiktok.com/@example/video/1234567890123456789"
    )
    assert extract_tiktok_urls(text) == [
        "https://vt.tiktok.com/ZS9RpCWu4/",
        "https://www.tiktok.com/@example/video/1234567890123456789",
    ]


def test_extract_first_tiktok_url_returns_only_first_url() -> None:
    text = (
        "First https://vt.tiktok.com/ZS9RpCWu4/ and second "
        "https://vm.tiktok.com/ZM123abc/"
    )
    assert extract_first_tiktok_url(text) == "https://vt.tiktok.com/ZS9RpCWu4/"


def test_extract_removes_trailing_punctuation() -> None:
    text = "Look: https://vt.tiktok.com/ZS9RpCWu4/."
    assert extract_tiktok_urls(text) == ["https://vt.tiktok.com/ZS9RpCWu4/"]


def test_normalizes_bare_tiktok_domain() -> None:
    url = "https://tiktok.com/@creator/video/9876543210987654321?is_from_webapp=1"
    assert normalize_tiktok_url(url) == "https://www.tiktok.com/@creator/video/9876543210987654321"


def test_rejects_non_video_tiktok_page() -> None:
    assert normalize_tiktok_url("https://www.tiktok.com/@creator") is None


def test_rejects_non_tiktok_links() -> None:
    text = "Use https://example.com/video/123 instead"
    assert extract_tiktok_urls(text) == []
    assert extract_first_tiktok_url(text) is None
