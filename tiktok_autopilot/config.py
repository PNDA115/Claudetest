import os
from dotenv import load_dotenv

load_dotenv()

ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY", "")
ELEVENLABS_API_KEY = os.getenv("ELEVENLABS_API_KEY", "")
PEXELS_API_KEY = os.getenv("PEXELS_API_KEY", "")
ELEVENLABS_VOICE_ID = os.getenv("ELEVENLABS_VOICE_ID", "21m00Tcm4TlvDq8ikWAM")
OUTPUT_DIR = os.getenv("OUTPUT_DIR", "outputs")
ASSETS_DIR = "assets"
MUSIC_DIR = os.path.join(ASSETS_DIR, "music")
MUSIC_LIBRARY_PATH = os.path.join(ASSETS_DIR, "music_library.json")
