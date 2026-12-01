# /// script
# requires-python = ">=3.12,<3.14"
# dependencies = ["kokoro-onnx==0.6.1"]
# ///
"""Draft voice lines, spoken by Kokoro on this machine, for timing a video before the owner records
the real ones (the owner, 2026-12-01: "AI draft, my voice final").

    uv run plugin-videos/voice.py samples [--line <text>]
    uv run plugin-videos/voice.py script <script.md> [--voice <name>] [--speed <x>]

`samples` speaks one line in a few voices, into one file to play through, for the owner to choose
the draft voice. `script` speaks every narration line of a script, each cached by a hash of the
model, voice, speed and text, and writes `voice.json`: each line's file and length, which the
timeline uses in place of its estimate.

Kokoro-82M (Apache-2.0) through kokoro-onnx (MIT); its model files are downloaded once into
`$MXM_BUILD_ROOT/video/cache/kokoro/` (NOTES.md has their release and checksums). Nothing leaves
the machine.
"""
import argparse
import hashlib
import json
import os
import sys
import wave
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))

import script as scripts  # noqa: E402

MODEL = "kokoro-v1.0.onnx"
VOICES = "voices-v1.0.bin"
DEFAULT_VOICE = "am_michael"   # the owner's choice of the six samples, 2026-12-01 ("voice 3")
# A few of Kokoro's English voices, American and British, women and men: the ones its card rates
# best in each group.
SAMPLE_VOICES = ["af_heart", "af_bella", "am_michael", "am_fenrir", "bf_emma", "bm_george"]
SAMPLE_LINE = "MXM Mono 01 is a monophonic synth for basses and leads. Everything starts with the filter."
THREADS = 4


def build_root() -> Path:
    root = os.environ.get("MXM_BUILD_ROOT")
    if not root:
        raise SystemExit("MXM_BUILD_ROOT is not set")
    return Path(root)


def models() -> Path:
    folder = build_root() / "video" / "cache" / "kokoro"
    for name in (MODEL, VOICES):
        if not (folder / name).exists():
            raise SystemExit(f"no {folder / name}: download it from kokoro-onnx's model-files-v1.0 release")
    return folder


def kokoro():
    import onnxruntime
    from kokoro_onnx import Kokoro
    folder = models()
    options = onnxruntime.SessionOptions()
    options.intra_op_num_threads = THREADS
    options.inter_op_num_threads = 1
    session = onnxruntime.InferenceSession(str(folder / MODEL), options, providers=["CPUExecutionProvider"])
    return Kokoro.from_session(session, str(folder / VOICES))


def trimmed(samples: np.ndarray, rate: int, floor_db: float = -50.0, margin: float = 0.05) -> np.ndarray:
    """The line without its leading and trailing silence, a little margin kept."""
    level = 10 ** (floor_db / 20)
    loud = np.flatnonzero(np.abs(samples) > level)
    if loud.size == 0:
        return samples
    pad = int(margin * rate)
    return samples[max(0, loud[0] - pad): loud[-1] + pad]


def write_wav(path: Path, samples: np.ndarray, rate: int):
    path.parent.mkdir(parents=True, exist_ok=True)
    data = (np.clip(samples, -1.0, 1.0) * 32767).astype("<i2").tobytes()
    temp = path.with_suffix(".part")
    with wave.open(str(temp), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(rate)
        w.writeframes(data)
    temp.rename(path)


def speak(engine, text: str, voice: str, speed: float):
    lang = "en-gb" if voice.startswith("b") else "en-us"
    samples, rate = engine.create(text, voice=voice, speed=speed, lang=lang)
    return trimmed(np.asarray(samples, dtype=np.float32), rate), rate


def cmd_samples(args):
    engine = kokoro()
    known = set(engine.get_voices())
    folder = build_root() / "video" / "voice-samples"
    pieces, rate = [], 24000
    for n, voice in enumerate(SAMPLE_VOICES, 1):
        if voice not in known:
            print(f"no voice {voice} in this model, skipped")
            continue
        name = voice.split("_", 1)[1].capitalize()
        samples, rate = speak(engine, f"Voice {n}, {name}. {args.line}", voice, args.speed)
        path = folder / f"{n}-{voice}.wav"
        write_wav(path, samples, rate)
        print(f"{path}  {len(samples) / rate:.1f} s")
        pieces += [samples, np.zeros(int(0.8 * rate), dtype=np.float32)]
    every = folder / "all-voices.wav"
    write_wav(every, np.concatenate(pieces), rate)
    print(f"all six in one, in order: {every}")


def cmd_script(args):
    s = scripts.load(args.script)
    voice = args.voice or s.meta.get("voice", DEFAULT_VOICE)
    speed = float(args.speed or s.meta.get("speed", 1.0))
    folder = build_root() / "video" / s.meta["plugin"] / Path(args.script).stem / "voice"
    engine = None
    lines, total = [], 0.0
    for beat in s.beats:
        if not beat.narration:
            continue
        key = hashlib.sha256(f"{MODEL}|{voice}|{speed}|{beat.narration}".encode()).hexdigest()[:16]
        path = folder / f"{key}.wav"
        if not path.exists():
            engine = engine or kokoro()
            samples, rate = speak(engine, beat.narration, voice, speed)
            write_wav(path, samples, rate)
        with wave.open(str(path)) as w:
            seconds = w.getnframes() / w.getframerate()
        lines.append({"line": beat.line, "text": beat.narration, "file": path.name, "seconds": round(seconds, 3)})
        total += seconds
    (folder / "voice.json").write_text(json.dumps({"voice": voice, "speed": speed, "model": MODEL, "lines": lines}, indent=1) + "\n")
    print(f"{len(lines)} lines in {voice} at {speed}x, {total:.1f} s spoken: {folder / 'voice.json'}")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="command", required=True)
    p = sub.add_parser("samples", help="one line in a few voices, to choose from")
    p.add_argument("--line", default=SAMPLE_LINE)
    p.add_argument("--speed", type=float, default=1.0)
    p.set_defaults(run=cmd_samples)
    p = sub.add_parser("script", help="every narration line of a script")
    p.add_argument("script")
    p.add_argument("--voice")
    p.add_argument("--speed", type=float)
    p.set_defaults(run=cmd_script)
    args = parser.parse_args()
    try:
        args.run(args)
    except scripts.ScriptError as error:
        raise SystemExit(f"{args.script}: {error}")


if __name__ == "__main__":
    main()
