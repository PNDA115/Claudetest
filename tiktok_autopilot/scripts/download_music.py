"""
Music setup helper — prints instructions for downloading tracks from YouTube Audio Library.
"""

import json
import os

MUSIC_LIBRARY_PATH = os.path.join(os.path.dirname(__file__), '..', 'assets', 'music_library.json')
MUSIC_DIR = os.path.join(os.path.dirname(__file__), '..', 'assets', 'music')

def main():
    print("=" * 70)
    print("TikTok Autopilot — Music Setup Instructions")
    print("=" * 70)
    print()
    print("1. Go to YouTube Audio Library:")
    print("   https://studio.youtube.com → Create → Audio Library")
    print()
    print("2. Download the following tracks and rename them exactly as shown:")
    print()

    with open(MUSIC_LIBRARY_PATH) as f:
        library = json.load(f)

    for mood, tracks in library.items():
        print(f"  [{mood.upper()}]")
        for track in tracks:
            print(f"    Filename : {track['filename']}")
            print(f"    Search   : {track['title']} by {track['artist']}")
            print()

    print(f"3. Place all downloaded MP3 files in:")
    print(f"   {os.path.abspath(MUSIC_DIR)}")
    print()
    print("4. The app will automatically detect and use available tracks.")
    print("   Missing tracks are silently skipped (video generates without music).")
    print()
    print("Note: Kevin MacLeod tracks are available on incompetech.com (free/CC)")
    print("      Search YouTube Audio Library for royalty-free alternatives.")

if __name__ == '__main__':
    main()
