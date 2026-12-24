"""Place each voice clip at its scene, even out the loudness, and join it to the picture."""

import json
import subprocess
from pathlib import Path

B = Path(__file__).parent / "build"
info = json.loads((B / "timeline.json").read_text())
inputs, filters, names = [], [], ""
for i, (name, start, _) in enumerate(info["starts"], 1):
    inputs += ["-i", str(B / f"{name}.mp3")]
    filters.append(f"[{i}:a]aresample=48000,adelay={round((start + 0.35) * 1000)}:all=1[a{i}]")
    names += f"[a{i}]"
mix = (
    ";".join(filters) + f";{names}amix=inputs={len(info['starts'])}:normalize=0,"
    "loudnorm=I=-16:TP=-1.5,aresample=48000,apad[a]"
)
out = B.parent / "maintenance-agent-pitch.mp4"
subprocess.run(
    [
        "ffmpeg",
        "-y",
        "-loglevel",
        "error",
        "-i",
        str(B / "silent.mp4"),
        *inputs,
        "-filter_complex",
        mix,
        "-map",
        "0:v",
        "-map",
        "[a]",
        "-c:v",
        "copy",
        "-c:a",
        "aac",
        "-b:a",
        "192k",
        "-t",
        str(info["total"]),
        "-movflags",
        "+faststart",
        str(out),
    ],
    check=True,
)
print(out, round(out.stat().st_size / 1e6, 1), "MB")
