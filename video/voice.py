"""Create the narration, one file per scene, with the time of every word for the captions."""

import asyncio
import json
from pathlib import Path

import edge_tts

OUT = Path(__file__).parent / "build"
VOICE = "en-US-AndrewNeural"
SCENES = [
    (
        "alarm",
        "It's two A.M. A chiller raises an alarm. The usual fix has been tried twice already, and it failed both times.",
    ),
    ("scattered", "The evidence exists. It's just scattered, across manuals and repair records."),
    (
        "agent",
        "Meet the maintenance agent. Ask a question, and an A.I. agent decides where to look: the manuals, the repair database, or a knowledge graph.",
    ),
    (
        "answer",
        "It answers, and shows its source. If the evidence isn't there, it's designed to say so, instead of guessing.",
    ),
    (
        "approve",
        "And it can't approve work. An engineer can draft a work order, but only an approver can sign it off. That rule lives in code, not in a prompt.",
    ),
    (
        "results",
        "Six versions took the same thirty questions. The best got eleven right, with a small model on a laptop. Search was best on manuals. SQL was best at counting.",
    ),
    (
        "next",
        "The agent still overlooks the manuals. That's the next fix, measured on the same questions. The code is on GitHub.",
    ),
]


async def main():
    info = []
    for name, text in SCENES:
        words, audio = [], b""
        async for part in edge_tts.Communicate(
            text, VOICE, rate="+4%", boundary="WordBoundary"
        ).stream():
            if part["type"] == "audio":
                audio += part["data"]
            elif part["type"] == "WordBoundary":
                words.append(
                    [part["offset"] / 1e7, (part["offset"] + part["duration"]) / 1e7, part["text"]]
                )
        (OUT / f"{name}.mp3").write_bytes(audio)
        info.append({"name": name, "text": text, "words": words})
        print(name, len(audio), "bytes, speech ends", round(words[-1][1], 2))
    (OUT / "voice.json").write_text(json.dumps(info), encoding="utf-8")
    print("total speech", round(sum(s["words"][-1][1] for s in info), 1), "s")


asyncio.run(main())
