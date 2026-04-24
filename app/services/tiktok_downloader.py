from __future__ import annotations

import json
import logging
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path
from uuid import uuid4

from app.utils.files import ensure_directory, safe_unlink

logger = logging.getLogger(__name__)
VIDEO_EXTENSIONS = {".mp4", ".mov", ".mkv", ".webm", ".m4v", ".avi"}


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
        cookie_file: str | None = None,
        cookies_from_browser: str | None = None,
        impersonate: str | None = None,
    ) -> None:
        self.storage_dir = storage_dir
        self.max_video_size_bytes = max_video_size_bytes
        self.timeout_seconds = timeout_seconds
        self.cookie_file = cookie_file.strip() if cookie_file and cookie_file.strip() else None
        self.cookies_from_browser = parse_cookies_from_browser(cookies_from_browser)
        self.impersonate = impersonate.strip() if impersonate and impersonate.strip() else None

    def _build_cli_args(self, output_template: Path, url: str) -> list[str]:
        args = [
            sys.executable,
            "-m",
            "yt_dlp",
            "--no-playlist",
            "--restrict-filenames",
            "--no-progress",
            "--quiet",
            "--no-warnings",
            "--format",
            "best[ext=mp4]/best",
            "--socket-timeout",
            str(self.timeout_seconds),
            "--max-filesize",
            str(self.max_video_size_bytes),
            "--print-json",
            "-o",
            str(output_template),
        ]

        if self.impersonate:
            args.extend(["--impersonate", self.impersonate])

        if self.cookie_file:
            args.extend(["--cookies", self.cookie_file])
        elif self.cookies_from_browser:
            args.extend(["--cookies-from-browser", self._format_cookies_from_browser()])

        args.append(url)
        return args

    def download(self, url: str) -> DownloadedVideo:
        ensure_directory(self.storage_dir)

        request_id = uuid4().hex
        output_template = self.storage_dir / f"{request_id}.%(ext)s"
        cli_args = self._build_cli_args(output_template, url)

        if self.cookie_file:
            logger.info("yt-dlp cookies mode enabled: cookie file configured")
        elif self.cookies_from_browser:
            browser = self.cookies_from_browser[0]
            profile = self.cookies_from_browser[1] if len(self.cookies_from_browser) > 1 else None
            logger.info(
                "yt-dlp cookies mode enabled: browser %s%s",
                browser,
                f" profile {profile}" if profile else "",
            )

        try:
            completed = subprocess.run(
                cli_args,
                capture_output=True,
                text=True,
                timeout=self.timeout_seconds,
                check=False,
            )
        except subprocess.TimeoutExpired as exc:
            self._cleanup_request_files(request_id)
            logger.warning("yt-dlp timed out for %s", url)
            raise DownloadError("yt-dlp command timed out.") from exc
        except Exception as exc:
            self._cleanup_request_files(request_id)
            logger.exception("Unexpected downloader error for %s", url)
            raise DownloadError("Unexpected download failure.") from exc

        if completed.returncode != 0:
            self._cleanup_request_files(request_id)
            stderr = (completed.stderr or completed.stdout or "").strip()
            logger.warning("yt-dlp failed for %s: %s", url, self._truncate_log_output(stderr))
            message = stderr.lower()
            if "max-filesize" in message or "file is larger than" in message:
                raise VideoTooLargeError("Downloaded file exceeds configured limit.")
            raise DownloadError(stderr or "yt-dlp CLI download failed.")

        local_file_path = self._find_downloaded_file(request_id)
        if local_file_path is None:
            raise DownloadError("Downloaded file could not be located.")

        info = self._extract_metadata(completed.stdout)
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

    def _format_cookies_from_browser(self) -> str:
        assert self.cookies_from_browser is not None
        return ":".join(self.cookies_from_browser)

    def _extract_metadata(self, stdout: str) -> dict[str, object]:
        for line in reversed(stdout.splitlines()):
            candidate = line.strip()
            if not candidate:
                continue
            try:
                parsed = json.loads(candidate)
            except json.JSONDecodeError:
                continue
            if isinstance(parsed, dict):
                return parsed
        return {}

    def _find_downloaded_file(self, request_id: str) -> Path | None:
        matches = sorted(self.storage_dir.glob(f"{request_id}.*"))
        for match in matches:
            if match.is_file() and match.suffix.lower() in VIDEO_EXTENSIONS:
                return match
        for match in matches:
            if match.is_file():
                return match
        return None

    def _cleanup_request_files(self, request_id: str) -> None:
        for match in self.storage_dir.glob(f"{request_id}.*"):
            if match.is_file():
                safe_unlink(match)

    def _truncate_log_output(self, output: str, limit: int = 300) -> str:
        if len(output) <= limit:
            return output
        return f"{output[:limit]}..."
