import httpx
import os
import asyncio
from config import PEXELS_API_KEY


async def _search_pexels(client: httpx.AsyncClient, query: str, per_page: int = 5) -> list[dict]:
    response = await client.get(
        "https://api.pexels.com/videos/search",
        headers={"Authorization": PEXELS_API_KEY},
        params={"query": query, "per_page": per_page, "orientation": "portrait"},
    )
    response.raise_for_status()
    data = response.json()
    return data.get("videos", [])


def _pick_best_file(video: dict) -> tuple[str, bool]:
    """Return (url, is_portrait) for the best quality video file."""
    files = video.get("video_files", [])
    # Prefer HD portrait
    portrait_files = [f for f in files if f.get("width", 0) < f.get("height", 1)]
    landscape_files = [f for f in files if f.get("width", 0) >= f.get("height", 1)]

    candidates = portrait_files if portrait_files else landscape_files
    if not candidates:
        return "", False

    # Pick highest quality up to 1080p
    def quality_key(f):
        return min(f.get("height", 0), 1920)

    candidates.sort(key=quality_key, reverse=True)
    chosen = candidates[0]
    is_portrait = chosen in portrait_files
    return chosen.get("link", ""), is_portrait


async def _download_clip(client: httpx.AsyncClient, url: str, dest: str):
    async with client.stream("GET", url, follow_redirects=True, timeout=120.0) as response:
        response.raise_for_status()
        with open(dest, "wb") as f:
            async for chunk in response.aiter_bytes(chunk_size=65536):
                f.write(chunk)


async def download_footage(search_terms: list[str], clips_dir: str, max_clips: int = 5) -> list[dict]:
    """Download clips matching search terms. Returns list of {path, is_portrait}."""
    if not PEXELS_API_KEY:
        raise ValueError("PEXELS_API_KEY not set")

    os.makedirs(clips_dir, exist_ok=True)
    collected = []

    async with httpx.AsyncClient(timeout=60.0) as client:
        for term in search_terms:
            if len(collected) >= max_clips:
                break
            try:
                videos = await _search_pexels(client, term)
            except Exception:
                continue

            # Filter: prefer >= 10 seconds duration
            suitable = [v for v in videos if v.get("duration", 0) >= 10]
            if not suitable:
                suitable = videos  # Fallback — take anything

            for video in suitable:
                if len(collected) >= max_clips:
                    break
                url, is_portrait = _pick_best_file(video)
                if not url:
                    continue

                clip_index = len(collected)
                dest = os.path.join(clips_dir, f"clip_{clip_index:02d}.mp4")
                try:
                    await _download_clip(client, url, dest)
                    collected.append({"path": dest, "is_portrait": is_portrait, "duration": video.get("duration", 0)})
                except Exception:
                    continue

    if not collected:
        raise RuntimeError("Could not download any footage clips from Pexels")

    return collected
