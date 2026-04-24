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


async def _edit_processing_or_send_error(
    message: Message,
    processing_message: Message | None,
    error_text: str,
) -> None:
    if processing_message is None:
        await message.answer(error_text)
        return

    try:
        await processing_message.edit_text(error_text)
    except Exception as exc:
        logger.warning("Failed to edit processing message: %s", exc)
        await message.answer(error_text)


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

    processing_message = await message.answer("Processing the link...")
    downloaded_video = None
    try:
        downloaded_video = await asyncio.to_thread(downloader.download, tiktok_url)
        await message.answer_video(
            video=FSInputFile(downloaded_video.local_file_path),
            supports_streaming=True,
        )
        try:
            await processing_message.delete()
        except Exception as exc:
            logger.warning("Failed to delete processing message: %s", exc)
    except VideoTooLargeError:
        await _edit_processing_or_send_error(
            message=message,
            processing_message=processing_message,
            error_text=(
            "This video is too large to send. "
            f"The current limit is {settings.max_video_size_mb} MB."
            ),
        )
    except DownloadError as exc:
        logger.warning("TikTok download failed for %s: %s", tiktok_url, exc)
        await _edit_processing_or_send_error(
            message=message,
            processing_message=processing_message,
            error_text=(
                "I couldn't download that TikTok video. "
                "Make sure the link is public and try again later."
            ),
        )
    except TelegramBadRequest as exc:
        logger.warning("Telegram rejected video upload for %s: %s", tiktok_url, exc)
        await _edit_processing_or_send_error(
            message=message,
            processing_message=processing_message,
            error_text="Telegram rejected this file, likely because it is too large.",
        )
    finally:
        if downloaded_video is not None:
            safe_unlink(downloaded_video.local_file_path)
