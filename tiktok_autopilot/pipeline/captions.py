import os

WORDS_PER_SECOND = 2.5


def _estimate_duration(text: str) -> float:
    words = len(text.split())
    return max(1.5, words / WORDS_PER_SECOND)


def _format_timestamp(seconds: float) -> str:
    hours = int(seconds // 3600)
    minutes = int((seconds % 3600) // 60)
    secs = int(seconds % 60)
    millis = int((seconds % 1) * 1000)
    return f"{hours:02d}:{minutes:02d}:{secs:02d},{millis:03d}"


def generate_srt(hook: str, script_lines: list[str], output_path: str) -> str:
    os.makedirs(os.path.dirname(output_path), exist_ok=True)

    all_lines = [hook] + script_lines
    srt_blocks = []
    current_time = 0.0

    for index, line in enumerate(all_lines, start=1):
        duration = _estimate_duration(line)
        start = _format_timestamp(current_time)
        end = _format_timestamp(current_time + duration)
        srt_blocks.append(f"{index}\n{start} --> {end}\n{line}\n")
        current_time += duration

    srt_content = "\n".join(srt_blocks)
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(srt_content)

    return output_path
