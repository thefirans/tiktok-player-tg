from pathlib import Path

from app.services.tiktok_downloader import TikTokDownloader, parse_cookies_from_browser


def test_parse_cookies_from_browser_browser_only() -> None:
    assert parse_cookies_from_browser("chrome") == ("chrome",)


def test_parse_cookies_from_browser_with_profile() -> None:
    assert parse_cookies_from_browser("chrome:Profile 1") == ("chrome", "Profile 1")


def test_downloader_cli_args_include_impersonate_and_cookies_from_browser_when_set() -> None:
    downloader = TikTokDownloader(
        storage_dir=Path("storage/tmp"),
        max_video_size_bytes=45 * 1024 * 1024,
        cookies_from_browser="chrome:Profile 1",
        impersonate="chrome",
    )

    args = downloader._build_cli_args(
        Path("storage/tmp/test.%(ext)s"),
        "https://vt.tiktok.com/ZS9RmvG37/",
    )

    assert "--impersonate" in args
    assert args[args.index("--impersonate") + 1] == "chrome"
    assert "--cookies-from-browser" in args
    assert args[args.index("--cookies-from-browser") + 1] == "chrome:Profile 1"


def test_downloader_cli_args_do_not_include_cookiesfrombrowser_when_empty() -> None:
    downloader = TikTokDownloader(
        storage_dir=Path("storage/tmp"),
        max_video_size_bytes=45 * 1024 * 1024,
        cookies_from_browser="",
        impersonate=None,
    )

    args = downloader._build_cli_args(
        Path("storage/tmp/test.%(ext)s"),
        "https://vt.tiktok.com/ZS9RmvG37/",
    )

    assert "--cookies-from-browser" not in args


def test_downloader_cli_args_prefer_cookie_file_over_browser_cookies() -> None:
    downloader = TikTokDownloader(
        storage_dir=Path("storage/tmp"),
        max_video_size_bytes=45 * 1024 * 1024,
        cookie_file="storage/cookies/tiktok_cookies.txt",
        cookies_from_browser="chrome:Profile 1",
        impersonate="chrome",
    )

    args = downloader._build_cli_args(
        Path("storage/tmp/test.%(ext)s"),
        "https://vt.tiktok.com/ZS9RmvG37/",
    )

    assert "--cookies" in args
    assert args[args.index("--cookies") + 1] == "storage/cookies/tiktok_cookies.txt"
    assert "--cookies-from-browser" not in args
