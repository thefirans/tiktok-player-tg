import asyncio
from pathlib import Path
from types import SimpleNamespace

from app.bot import handlers


class DummyMessage:
    def __init__(self, text: str) -> None:
        self.text = text
        self.answer_calls: list[str] = []
        self.answer_video_calls: list[tuple[tuple[object, ...], dict[str, object]]] = []

    async def answer(self, text: str) -> None:
        self.answer_calls.append(text)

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


def test_tiktok_handler_success_sends_video_without_caption_or_status(monkeypatch) -> None:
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

    assert message.answer_calls == []
    assert len(message.answer_video_calls) == 1

    _, kwargs = message.answer_video_calls[0]
    assert kwargs["supports_streaming"] is True
    assert "caption" not in kwargs
