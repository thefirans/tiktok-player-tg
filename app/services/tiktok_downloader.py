from __future__ import annotations

import logging
from dataclasses import dataclass
from pathlib import Path
from uuid import uuid4

from yt_dlp import YoutubeDL
from yt_dlp.utils import DownloadError as YtDlpDownloadError

from app.utils.files import ensure_directory, safe_unlink

logger = logging.getLogger(__name__)


class DownloadError(Exception):
    """Raised when TikTok video download fails."""


class VideoTooLargeError(DownloadError):
    """Raised when the downloaded file exceeds configured size limits."""


@dataclass(slots=True)
class DownloadedVideo:
    original_url: str
    title: str | None
    uploader: str | None
    duration: int | None
    local_file_path: Path
    file_size: int


def parse_cookies_from_browser(value: str | None) -> tuple[str, ...] | None:
    if value is None:
        return None

    raw_value = value.strip()
    if not raw_value:
        return None

    browser, separator, profile = raw_value.partition(":")
    browser = browser.strip()
    profile = profile.strip()

    if not browser:
        return None

    if separator and profile:
        return (browser, profile)

    return (browser,)


class TikTokDownloader:
    def __init__(
        self,
        storage_dir: Path,
        max_video_size_bytes: int,
        timeout_seconds: int = 60,
        cookies_from_browser: str | None = None,
        impersonate: str | None = None,
    ) -> None:
        self.storage_dir = storage_dir
        self.max_video_size_bytes = max_video_size_bytes
        self.timeout_seconds = timeout_seconds
        self.cookies_from_browser = parse_cookies_from_browser(cookies_from_browser)
        self.impersonate = impersonate.strip() if impersonate and impersonate.strip() else None

    def _build_ydl_options(self, output_template: Path) -> dict[str, object]:
        options: dict[str, object] = {
            "outtmpl": str(output_template),
            "format": "best[ext=mp4]/best",
            "noplaylist": True,
            "quiet": True,
            "no_warnings": True,
            "restrictfilenames": True,
            "socket_timeout": self.timeout_seconds,
            "max_filesize": self.max_video_size_bytes,
            "nopart": True,
        }

        if self.impersonate:
            options["impersonate"] = self.impersonate

        if self.cookies_from_browser:
            options["cookiesfrombrowser"] = self.cookies_from_browser

        return options

    def download(self, url: str) -> DownloadedVideo:
        ensure_directory(self.storage_dir)

        request_id = uuid4().hex
        output_template = self.storage_dir / f"{request_id}.%(ext)s"
        options = self._build_ydl_options(output_template)

        if self.cookies_from_browser:
            browser = self.cookies_from_browser[0]
            profile = self.cookies_from_browser[1] if len(self.cookies_from_browser) > 1 else None
            logger.info(
                "yt-dlp cookies mode enabled: browser %s%s",
                browser,
                f" profile {profile}" if profile else "",
            )

        try:
            with YoutubeDL(options) as downloader:
                info = downloader.extract_info(url, download=True)
        except YtDlpDownloadError as exc:
            logger.warning("yt-dlp failed for %s: %s", url, exc)
            message = str(exc).lower()
            if "max-filesize" in message or "file is larger than" in message:
                raise VideoTooLargeError("Downloaded file exceeds configured limit.") from exc
            raise DownloadError("yt-dlp could not download this video.") from exc
        except Exception as exc:
            logger.exception("Unexpected downloader error for %s", url)
            raise DownloadError("Unexpected download failure.") from exc

        if isinstance(info, dict) and info.get("entries"):
            entries = info["entries"]
            info = next(iter(entries), None)

        if not isinstance(info, dict):
            raise DownloadError("No video metadata returned by yt-dlp.")

        local_file_path = self._find_downloaded_file(request_id)
        if local_file_path is None:
            raise DownloadError("Downloaded file could not be located.")

        file_size = local_file_path.stat().st_size
        if file_size > self.max_video_size_bytes:
            safe_unlink(local_file_path)
            raise VideoTooLargeError("Downloaded file exceeds configured limit.")

        return DownloadedVideo(
            original_url=url,
            title=info.get("title"),
            uploader=info.get("uploader") or info.get("channel"),
            duration=info.get("duration"),
            local_file_path=local_file_path,
            file_size=file_size,
        )

    def _find_downloaded_file(self, request_id: str) -> Path | None:
        matches = sorted(self.storage_dir.glob(f"{request_id}.*"))
        for match in matches:
            if match.is_file():
                return match
        return None
