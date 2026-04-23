from pathlib import Path

from app.services.tiktok_downloader import TikTokDownloader, parse_cookies_from_browser


def test_parse_cookies_from_browser_browser_only() -> None:
    assert parse_cookies_from_browser("chrome") == ("chrome",)


def test_parse_cookies_from_browser_with_profile() -> None:
    assert parse_cookies_from_browser("chrome:Profile 1") == ("chrome", "Profile 1")


def test_downloader_options_include_impersonate_when_set() -> None:
    downloader = TikTokDownloader(
        storage_dir=Path("storage/tmp"),
        max_video_size_bytes=45 * 1024 * 1024,
        cookies_from_browser="chrome:Profile 1",
        impersonate="chrome",
    )

    options = downloader._build_ydl_options(Path("storage/tmp/test.%(ext)s"))

    assert options["impersonate"] == "chrome"
    assert options["cookiesfrombrowser"] == ("chrome", "Profile 1")


def test_downloader_options_do_not_include_cookiesfrombrowser_when_empty() -> None:
    downloader = TikTokDownloader(
        storage_dir=Path("storage/tmp"),
        max_video_size_bytes=45 * 1024 * 1024,
        cookies_from_browser="",
        impersonate=None,
    )

    options = downloader._build_ydl_options(Path("storage/tmp/test.%(ext)s"))

    assert "cookiesfrombrowser" not in options
