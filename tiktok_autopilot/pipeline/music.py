import json
import os
import random
from config import MUSIC_DIR, MUSIC_LIBRARY_PATH


def select_music(mood: str) -> str | None:
    """Return path to a music file matching mood, or None if none available."""
    if not os.path.exists(MUSIC_LIBRARY_PATH):
        return None

    try:
        with open(MUSIC_LIBRARY_PATH) as f:
            library = json.load(f)
    except Exception:
        return None

    tracks = library.get(mood, [])
    if not tracks:
        # Fallback: try any mood
        all_tracks = [t for mood_tracks in library.values() for t in mood_tracks]
        tracks = all_tracks

    if not tracks:
        return None

    random.shuffle(tracks)
    for track in tracks:
        path = os.path.join(MUSIC_DIR, track["filename"])
        if os.path.exists(path):
            return path

    return None
