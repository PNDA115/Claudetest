import httpx
import json
from config import ANTHROPIC_API_KEY

SYSTEM_PROMPT = """You are a viral TikTok scriptwriter. Given a topic, generate a complete TikTok video package.

Return ONLY valid JSON, no markdown, no preamble:
{
  "hook": "First 3 seconds spoken line — must be shocking/curiosity-driving",
  "script": ["line 1", "line 2", "line 3"],
  "total_duration_estimate": 45,
  "pexels_search_terms": ["term1", "term2", "term3"],
  "music_mood": "epic",
  "title": "TikTok title here",
  "description": "Caption text with relevant hashtags",
  "hashtags": ["#tag1", "#tag2"]
}

music_mood must be one of: epic, mysterious, upbeat, dark, emotional, tense, dreamy, sci-fi
script must be 8-12 short punchy lines, spoken naturally.
"""


async def generate_script(topic: str) -> dict:
    if not ANTHROPIC_API_KEY:
        raise ValueError("ANTHROPIC_API_KEY not set")

    async with httpx.AsyncClient(timeout=60.0) as client:
        response = await client.post(
            "https://api.anthropic.com/v1/messages",
            headers={
                "x-api-key": ANTHROPIC_API_KEY,
                "anthropic-version": "2023-06-01",
                "content-type": "application/json",
            },
            json={
                "model": "claude-sonnet-4-20250514",
                "max_tokens": 1024,
                "system": SYSTEM_PROMPT,
                "messages": [{"role": "user", "content": f"Topic: {topic}"}],
            },
        )
        response.raise_for_status()
        data = response.json()

    raw_text = data["content"][0]["text"].strip()
    # Strip any accidental markdown fences
    if raw_text.startswith("```"):
        raw_text = raw_text.split("```")[1]
        if raw_text.startswith("json"):
            raw_text = raw_text[4:]

    script_data = json.loads(raw_text)

    required_fields = ["hook", "script", "total_duration_estimate", "pexels_search_terms",
                       "music_mood", "title", "description", "hashtags"]
    for field in required_fields:
        if field not in script_data:
            raise ValueError(f"Missing field in script response: {field}")

    valid_moods = {"epic", "mysterious", "upbeat", "dark", "emotional", "tense", "dreamy", "sci-fi"}
    if script_data["music_mood"] not in valid_moods:
        script_data["music_mood"] = "epic"

    return script_data
