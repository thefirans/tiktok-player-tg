# TikTok Player Bot

Python 3.12 Telegram bot that accepts a public TikTok link, downloads the video temporarily with `yt-dlp`, sends it back in Telegram, and then removes the local file. The repo also includes a small FastAPI app for future Mini App and web player expansion.

## MVP Scope

- TikTok public links only
- No private links
- No login bypass
- No DRM bypass
- No watermark removal
- No account scraping
- Temporary downloads only
- No Instagram or Reels support yet

## Project Structure

```text
app/
  core/
  bot/
  api/
  services/
  utils/
tests/
storage/tmp/
```

## Setup

1. Create a Telegram bot with BotFather and copy the bot token.
2. Copy `.env.example` to `.env`.
3. Fill in `TELEGRAM_BOT_TOKEN`.
4. Create and activate a virtual environment.
5. Install the project.

```bash
cp .env.example .env
python3.12 -m venv .venv
source .venv/bin/activate
pip install --upgrade pip
pip install -e ".[dev]"
```

## Local TikTok Setup

For TikTok extraction that needs browser impersonation and local Chrome cookies:

```bash
pip install -U "yt-dlp[default,curl-cffi]" curl_cffi
```

Add these values to `.env`:

```env
YTDLP_COOKIES_FROM_BROWSER=chrome:Profile 1
YTDLP_IMPERSONATE=chrome
```

To find your Chrome profile, open `chrome://version` and check `Profile Path`.

Do not commit cookies or a real `.env` file. Some sensitive TikToks may still fail even with cookies enabled.

## VM TikTok Setup

On the VM, the bot runs `yt-dlp` through the project venv using `sys.executable -m yt_dlp`.
The downloader uses CLI mode because it matches the proven manual server command more reliably
than the `yt-dlp` Python API for TikTok impersonation.

For a cookie file based setup, use:

```env
YTDLP_COOKIE_FILE=storage/cookies/tiktok_cookies.txt
YTDLP_IMPERSONATE=chrome
```

## Run Locally

Start the bot:

```bash
python -m app.bot.main
```

Start the API:

```bash
python -m app.api.main
```

Health check:

```bash
curl "http://127.0.0.1:8000/health"
curl "http://127.0.0.1:8000/api/v1/resolve?url=https://www.tiktok.com/@example/video/1234567890123456789"
```

## Run With Docker

Build and start both services:

```bash
docker compose up --build
```

Only the bot:

```bash
docker compose up --build bot
```

Only the API:

```bash
docker compose up --build api
```

## Bot Usage

1. Send `/start`.
2. Send a public TikTok link such as:
   - `https://www.tiktok.com/@username/video/123...`
   - `https://vm.tiktok.com/...`
   - `https://vt.tiktok.com/...`
   - `https://m.tiktok.com/...`
3. The bot validates the link, downloads the video temporarily, sends it back in Telegram, and deletes the file from `storage/tmp`.

## Configuration

Environment variables:

```env
TELEGRAM_BOT_TOKEN=put_your_bot_token_here
STORAGE_DIR=storage/tmp
MAX_VIDEO_SIZE_MB=45
LOG_LEVEL=INFO
API_HOST=0.0.0.0
API_PORT=8000
YTDLP_COOKIE_FILE=
YTDLP_COOKIES_FROM_BROWSER=
YTDLP_IMPERSONATE=chrome
```

## Testing

```bash
pytest
ruff check .
```

## Known Limitations

- TikTok extraction can break when TikTok changes its delivery flows
- Some sensitive TikToks may still fail even with browser cookies
- Public TikTok links only
- No private videos
- No Instagram support yet
- Temporary downloads only
- Telegram upload limits still apply

## Future Roadmap

- Telegram Mini App
- Web player
- History
- Queue
- Favorites
- Instagram support as best-effort later
