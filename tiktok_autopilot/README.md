# TikTok Autopilot

A fully autonomous TikTok video generation pipeline with a browser-based approval UI. Enter a topic, the pipeline generates a complete ready-to-upload TikTok video — you approve or reject.

## Prerequisites

- Python 3.11+
- FFmpeg installed and on your PATH
  - **Windows:** `winget install ffmpeg`
  - **macOS:** `brew install ffmpeg`
  - **Linux:** `sudo apt install ffmpeg`

## Setup

### 1. Install dependencies

```bash
pip install -r requirements.txt
```

### 2. Configure API keys

```bash
cp .env.example .env
```

Edit `.env` and fill in your keys:

| Variable | Where to get it |
|---|---|
| `ANTHROPIC_API_KEY` | [console.anthropic.com](https://console.anthropic.com) → API Keys |
| `ELEVENLABS_API_KEY` | [elevenlabs.io](https://elevenlabs.io) → Profile → API Key |
| `PEXELS_API_KEY` | [pexels.com/api](https://www.pexels.com/api/) → Your API Key |
| `ELEVENLABS_VOICE_ID` | Default is Rachel (`21m00Tcm4TlvDq8ikWAM`) — change if desired |

### 3. (Optional) Set up background music

```bash
python scripts/download_music.py
```

Follow the printed instructions to download royalty-free tracks from YouTube Audio Library and place them in `assets/music/`. The app works without music — it simply skips the music layer.

### 4. Run the app

```bash
uvicorn main:app --reload
```

Open [http://localhost:8000](http://localhost:8000) in your browser.

## Usage

1. Enter a topic in the left panel (or click an example chip)
2. Click **GENERATE**
3. Watch the pipeline progress through each stage
4. When the video is ready, preview it in the phone frame on the right
5. Edit the title/description/hashtags if desired
6. Click **APPROVE** to save to `outputs/approved/` or **REJECT** to discard

## Pipeline Stages

| Stage | What happens |
|---|---|
| Script | Claude generates hook, script lines, search terms, and metadata |
| Voiceover | ElevenLabs converts the script to MP3 audio |
| Footage | Pexels stock clips are downloaded matching the script's topics |
| Music | A background track is selected from your local music library |
| Captions | SRT subtitle file is generated from the script |
| Assembly | FFmpeg combines everything into a 1080×1920 vertical video |

## Project Structure

```
tiktok_autopilot/
├── main.py              # FastAPI app + routes
├── pipeline/
│   ├── script_gen.py    # Claude API — script + metadata
│   ├── voiceover.py     # ElevenLabs TTS
│   ├── footage.py       # Pexels video download
│   ├── music.py         # Music selection
│   ├── captions.py      # SRT generation
│   └── assembler.py     # FFmpeg video assembly
├── static/              # Browser UI
├── outputs/             # Generated videos
│   └── approved/        # Approved videos ready to upload
├── assets/
│   ├── music/           # Place downloaded MP3 tracks here
│   └── music_library.json
├── database.py          # SQLite job tracking
├── config.py            # Environment config
└── scripts/
    └── download_music.py
```

## Notes

- Videos are output as H.264/AAC MP4, max 50 MB
- If a video exceeds 50 MB it is automatically re-encoded at lower quality
- Failed jobs show the error message in the UI — check the pipeline logs for details
- The SQLite database (`tiktok_autopilot.db`) stores all job history
