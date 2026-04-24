import asyncio
from pathlib import Path
from types import SimpleNamespace

from app.bot import handlers
from app.services.tiktok_downloader import DownloadError


class DummyStatusMessage:
    def __init__(self, text: str, fail_delete: bool = False, fail_edit: bool = False) -> None:
        self.text = text
        self.fail_delete = fail_delete
        self.fail_edit = fail_edit
        self.deleted = False
        self.edited_texts: list[str] = []

    async def delete(self) -> None:
        if self.fail_delete:
            raise RuntimeError("delete failed")
        self.deleted = True

    async def edit_text(self, text: str) -> None:
        if self.fail_edit:
            raise RuntimeError("edit failed")
        self.edited_texts.append(text)


class DummyMessage:
    def __init__(self, text: str, fail_delete: bool = False, fail_edit: bool = False) -> None:
        self.text = text
        self.fail_delete = fail_delete
        self.fail_edit = fail_edit
        self.answer_calls: list[str] = []
        self.answer_video_calls: list[tuple[tuple[object, ...], dict[str, object]]] = []
        self.status_messages: list[DummyStatusMessage] = []

    async def answer(self, text: str) -> DummyStatusMessage:
        self.answer_calls.append(text)
        status = DummyStatusMessage(text, fail_delete=self.fail_delete, fail_edit=self.fail_edit)
        self.status_messages.append(status)
        return status

    async def answer_video(self, *args: object, **kwargs: object) -> None:
        self.answer_video_calls.append((args, kwargs))


class FakeDownloader:
    def __init__(self, **_: object) -> None:
        pass

    def download(self, _: str) -> SimpleNamespace:
        return SimpleNamespace(
            title="ignored",
            uploader="ignored",
            duration=38,
            local_file_path=Path("storage/tmp/test.mp4"),
            file_size=1024,
        )


class FakeDownloadErrorDownloader:
    def __init__(self, **_: object) -> None:
        pass

    def download(self, _: str) -> SimpleNamespace:
        raise DownloadError("boom")


def test_tiktok_handler_success_sends_video_without_caption_and_deletes_processing(
    monkeypatch,
) -> None:
    monkeypatch.setattr(handlers, "TikTokDownloader", FakeDownloader)
    monkeypatch.setattr(
        handlers,
        "get_settings",
        lambda: SimpleNamespace(
            storage_dir=Path("storage/tmp"),
            max_video_size_bytes=45 * 1024 * 1024,
            max_video_size_mb=45,
            ytdlp_cookie_file=None,
            ytdlp_cookies_from_browser=None,
            ytdlp_impersonate=None,
        ),
    )
    monkeypatch.setattr(handlers, "FSInputFile", lambda path: path)

    message = DummyMessage("https://vt.tiktok.com/ZS9RpCWu4/")
    asyncio.run(handlers.tiktok_link_handler(message))

    assert message.answer_calls == ["Processing the link..."]
    assert len(message.answer_video_calls) == 1
    assert message.status_messages[0].deleted is True

    _, kwargs = message.answer_video_calls[0]
    assert kwargs["supports_streaming"] is True
    assert "caption" not in kwargs


def test_tiktok_handler_download_error_edits_processing_message(monkeypatch) -> None:
    monkeypatch.setattr(handlers, "TikTokDownloader", FakeDownloadErrorDownloader)
    monkeypatch.setattr(
        handlers,
        "get_settings",
        lambda: SimpleNamespace(
            storage_dir=Path("storage/tmp"),
            max_video_size_bytes=45 * 1024 * 1024,
            max_video_size_mb=45,
            ytdlp_cookie_file=None,
            ytdlp_cookies_from_browser=None,
            ytdlp_impersonate=None,
        ),
    )

    message = DummyMessage("https://vt.tiktok.com/ZS9RpCWu4/")
    asyncio.run(handlers.tiktok_link_handler(message))

    assert message.answer_calls == ["Processing the link..."]
    assert message.answer_video_calls == []
    assert message.status_messages[0].edited_texts == [
        "I couldn't download that TikTok video. Make sure the link is public and try again later."
    ]


def test_tiktok_handler_error_edit_falls_back_to_answer(monkeypatch) -> None:
    monkeypatch.setattr(handlers, "TikTokDownloader", FakeDownloadErrorDownloader)
    monkeypatch.setattr(
        handlers,
        "get_settings",
        lambda: SimpleNamespace(
            storage_dir=Path("storage/tmp"),
            max_video_size_bytes=45 * 1024 * 1024,
            max_video_size_mb=45,
            ytdlp_cookie_file=None,
            ytdlp_cookies_from_browser=None,
            ytdlp_impersonate=None,
        ),
    )

    message = DummyMessage("https://vt.tiktok.com/ZS9RpCWu4/", fail_edit=True)
    asyncio.run(handlers.tiktok_link_handler(message))

    assert message.answer_video_calls == []
    assert message.answer_calls == [
        "Processing the link...",
        "I couldn't download that TikTok video. Make sure the link is public and try again later.",
    ]
    assert message.status_messages[0].edited_texts == []
