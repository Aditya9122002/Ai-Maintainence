"""render.py stills  -> a few test images      render.py  -> video/build/silent.mp4"""

import json
import subprocess
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

HERE, FPS = Path(__file__).parent, 25
voice = json.loads((HERE / "build/voice.json").read_text(encoding="utf-8"))
with sync_playwright() as p:
    page = p.chromium.launch(channel="msedge").new_page(viewport={"width": 1920, "height": 1080})
    page.on("pageerror", lambda e: print("PAGE ERROR", e))
    page.goto((HERE / "scenes.html").as_uri())
    page.wait_for_load_state("networkidle")
    info = page.evaluate("v => setup(v)", voice)
    print(info)
    (HERE / "build/timeline.json").write_text(json.dumps(info))
    if sys.argv[1:] == ["stills"]:
        ends = [s[1] for s in info["starts"][1:]] + [info["total"]]
        for (name, _, _), end in zip(info["starts"], ends, strict=True):
            page.evaluate("t => render(t)", end - 0.9)
            page.screenshot(path=HERE / f"build/still_{name}.jpg", type="jpeg", quality=80)
    else:
        command = [
            "ffmpeg",
            "-y",
            "-loglevel",
            "error",
            "-f",
            "image2pipe",
            "-framerate",
            str(FPS),
            "-c:v",
            "mjpeg",
            "-i",
            "-",
            "-c:v",
            "libx264",
            "-preset",
            "veryfast",
            "-crf",
            "18",
            "-pix_fmt",
            "yuv420p",
            str(HERE / "build/silent.mp4"),
        ]
        ff = subprocess.Popen(command, stdin=subprocess.PIPE)
        frames = round(info["total"] * FPS)
        for i in range(frames):
            page.evaluate("t => render(t)", i / FPS)
            ff.stdin.write(page.screenshot(type="jpeg", quality=93))
        ff.stdin.close()
        print("frames", frames, "ffmpeg exit", ff.wait())
