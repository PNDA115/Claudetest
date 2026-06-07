import asyncio
import os
import subprocess
import tempfile


async def _run_ffmpeg(args: list[str]) -> str:
    """Run an ffmpeg command, return stderr on failure."""
    proc = await asyncio.create_subprocess_exec(
        "ffmpeg", "-y", *args,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE,
    )
    _, stderr = await proc.communicate()
    if proc.returncode != 0:
        raise RuntimeError(f"FFmpeg failed:\n{stderr.decode(errors='replace')}")
    return stderr.decode(errors="replace")


def _build_concat_file(clip_paths: list[str], tmp_dir: str) -> str:
    concat_path = os.path.join(tmp_dir, "concat.txt")
    with open(concat_path, "w") as f:
        for path in clip_paths:
            abs_path = os.path.abspath(path)
            f.write(f"file '{abs_path}'\n")
    return concat_path


async def _concat_clips(clip_info: list[dict], output_path: str, target_duration: float):
    """Concatenate and loop clips to fill target_duration."""
    clip_paths = [c["path"] for c in clip_info]

    # Build enough repetitions to cover target duration
    total = 0.0
    repeated = []
    while total < target_duration + 5:
        for clip in clip_info:
            repeated.append(clip)
            total += clip.get("duration", 10)
            if total >= target_duration + 5:
                break

    tmp_dir = tempfile.mkdtemp()
    concat_file = _build_concat_file([c["path"] for c in repeated], tmp_dir)

    await _run_ffmpeg([
        "-f", "concat", "-safe", "0",
        "-i", concat_file,
        "-t", str(target_duration + 2),
        "-c", "copy",
        output_path,
    ])


async def assemble_video(
    clip_info: list[dict],
    voiceover_path: str,
    captions_path: str,
    output_path: str,
    music_path: str | None = None,
    target_duration: float = 60.0,
) -> str:
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    job_dir = os.path.dirname(output_path)

    # Step 1: Concatenate clips
    raw_concat = os.path.join(job_dir, "raw_concat.mp4")
    await _concat_clips(clip_info, raw_concat, target_duration)

    # Step 2: Build FFmpeg assembly command
    inputs = ["-i", raw_concat, "-i", voiceover_path]
    has_music = music_path and os.path.exists(music_path)
    if has_music:
        inputs += ["-i", music_path]

    abs_captions = os.path.abspath(captions_path)
    # Escape colons in path for ffmpeg subtitles filter (Windows compat)
    captions_escaped = abs_captions.replace("\\", "/").replace(":", "\\:")

    if has_music:
        filter_complex = (
            "[0:v]scale=1080:1920:force_original_aspect_ratio=increase,"
            "crop=1080:1920[v];"
            "[1:a]volume=1.0[voice];"
            "[2:a]volume=0.15[music];"
            "[voice][music]amix=inputs=2:duration=first[audio]"
        )
        map_args = ["-map", "[v]", "-map", "[audio]"]
    else:
        filter_complex = (
            "[0:v]scale=1080:1920:force_original_aspect_ratio=increase,"
            "crop=1080:1920[v];"
            "[1:a]volume=1.0[audio]"
        )
        map_args = ["-map", "[v]", "-map", "[audio]"]

    subtitle_filter = (
        f"subtitles={captions_escaped}:force_style='"
        "FontSize=52,Bold=1,PrimaryColour=&HFFFFFF&,"
        "OutlineColour=&H000000&,Outline=3,Alignment=2'"
    )

    cmd = (
        inputs
        + ["-filter_complex", filter_complex]
        + map_args
        + ["-vf", subtitle_filter]
        + ["-c:v", "libx264", "-preset", "fast", "-crf", "23"]
        + ["-c:a", "aac", "-b:a", "128k"]
        + ["-shortest"]
        + [output_path]
    )

    await _run_ffmpeg(cmd)

    # Verify output exists and is under 50MB
    size_mb = os.path.getsize(output_path) / (1024 * 1024)
    if size_mb > 50:
        # Re-encode at lower quality
        compressed = output_path.replace(".mp4", "_compressed.mp4")
        await _run_ffmpeg([
            "-i", output_path,
            "-c:v", "libx264", "-crf", "28", "-preset", "fast",
            "-c:a", "aac", "-b:a", "96k",
            compressed,
        ])
        os.replace(compressed, output_path)

    # Clean up raw concat
    try:
        os.remove(raw_concat)
    except OSError:
        pass

    return output_path
