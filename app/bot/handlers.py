import asyncio
import logging

from aiogram import F, Router
from aiogram.exceptions import TelegramBadRequest
from aiogram.filters import CommandStart
from aiogram.types import FSInputFile, Message

from app.core.config import get_settings
from app.services.tiktok_downloader import (
    DownloadError,
    TikTokDownloader,
    VideoTooLargeError,
)
from app.services.url_utils import extract_first_tiktok_url
from app.utils.files import safe_unlink

router = Router()
logger = logging.getLogger(__name__)


def _format_duration(total_seconds: int | None) -> str | None:
    if total_seconds is None:
        return None

    minutes, seconds = divmod(total_seconds, 60)
    hours, minutes = divmod(minutes, 60)

    if hours:
        return f"{hours:d}:{minutes:02d}:{seconds:02d}"

    return f"{minutes:d}:{seconds:02d}"


def _build_caption(title: str | None, uploader: str | None, duration: int | None) -> str | None:
    lines: list[str] = []

    if title:
        lines.append(title[:120])

    meta_parts = [part for part in (uploader, _format_duration(duration)) if part]
    if meta_parts:
        lines.append(" | ".join(meta_parts))

    if not lines:
        return None

    return "\n".join(lines)[:1024]


@router.message(CommandStart())
async def start_handler(message: Message) -> None:
    await message.answer(
        "Send me a public TikTok link and I will return the video here in Telegram.\n"
        "TikTok only for now. Private links and other platforms are not supported yet."
    )


@router.message(F.text)
async def tiktok_link_handler(message: Message) -> None:
    text = message.text or ""
    tiktok_url = extract_first_tiktok_url(text)
    if not tiktok_url:
        await message.answer(
            "Send a public TikTok link like https://www.tiktok.com/@user/video/... "
            "or a vm.tiktok.com short link."
        )
        return

    settings = get_settings()
    downloader = TikTokDownloader(
        storage_dir=settings.storage_dir,
        max_video_size_bytes=settings.max_video_size_bytes,
        cookie_file=settings.ytdlp_cookie_file,
        cookies_from_browser=settings.ytdlp_cookies_from_browser,
        impersonate=settings.ytdlp_impersonate,
    )

    await message.answer("Processing your TikTok link...")

    downloaded_video = None
    try:
        downloaded_video = await asyncio.to_thread(downloader.download, tiktok_url)
        caption = _build_caption(
            title=downloaded_video.title,
            uploader=downloaded_video.uploader,
            duration=downloaded_video.duration,
        )

        await message.answer_video(
            video=FSInputFile(downloaded_video.local_file_path),
            caption=caption,
            supports_streaming=True,
        )
    except VideoTooLargeError:
        await message.answer(
            "This video is too large to send. "
            f"The current limit is {settings.max_video_size_mb} MB."
        )
    except DownloadError as exc:
        logger.warning("TikTok download failed for %s: %s", tiktok_url, exc)
        await message.answer(
            "I couldn't download that TikTok video. "
            "Make sure the link is public and try again later."
        )
    except TelegramBadRequest as exc:
        logger.warning("Telegram rejected video upload for %s: %s", tiktok_url, exc)
        await message.answer("Telegram rejected this file, likely because it is too large.")
    finally:
        if downloaded_video is not None:
            safe_unlink(downloaded_video.local_file_path)
