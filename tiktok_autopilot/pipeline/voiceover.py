import httpx
import os
from config import ELEVENLABS_API_KEY, ELEVENLABS_VOICE_ID


async def generate_voiceover(script_lines: list[str], output_path: str) -> str:
    if not ELEVENLABS_API_KEY:
        raise ValueError("ELEVENLABS_API_KEY not set")

    text = ". ".join(script_lines)

    os.makedirs(os.path.dirname(output_path), exist_ok=True)

    async with httpx.AsyncClient(timeout=120.0) as client:
        response = await client.post(
            f"https://api.elevenlabs.io/v1/text-to-speech/{ELEVENLABS_VOICE_ID}",
            headers={
                "xi-api-key": ELEVENLABS_API_KEY,
                "Content-Type": "application/json",
            },
            json={
                "text": text,
                "model_id": "eleven_multilingual_v2",
                "voice_settings": {
                    "stability": 0.5,
                    "similarity_boost": 0.75,
                },
            },
            params={"output_format": "mp3_44100_128"},
        )
        response.raise_for_status()

        with open(output_path, "wb") as f:
            f.write(response.content)

    return output_path
