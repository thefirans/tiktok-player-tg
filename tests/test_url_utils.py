from app.services.url_utils import extract_tiktok_url, normalize_tiktok_url


def test_extracts_long_form_tiktok_url_from_message() -> None:
    text = "Watch this https://www.tiktok.com/@example/video/1234567890123456789?lang=en"
    assert (
        extract_tiktok_url(text)
        == "https://www.tiktok.com/@example/video/1234567890123456789"
    )


def test_extracts_vm_short_link() -> None:
    text = "Short link: https://vm.tiktok.com/ZM123abc/?foo=bar"
    assert extract_tiktok_url(text) == "https://vm.tiktok.com/ZM123abc"


def test_extracts_m_tiktok_link() -> None:
    text = "Mobile link: https://m.tiktok.com/v/1234567890.html?foo=bar"
    assert extract_tiktok_url(text) == "https://m.tiktok.com/v/1234567890.html"


def test_normalizes_bare_tiktok_domain() -> None:
    url = "https://tiktok.com/@creator/video/9876543210987654321?is_from_webapp=1"
    assert normalize_tiktok_url(url) == "https://www.tiktok.com/@creator/video/9876543210987654321"


def test_rejects_non_video_tiktok_page() -> None:
    assert normalize_tiktok_url("https://www.tiktok.com/@creator") is None


def test_rejects_non_tiktok_links() -> None:
    text = "Use https://example.com/video/123 instead"
    assert extract_tiktok_url(text) is None
