"""A video's timeline for DaVinci Resolve: one FCPXML file, imported in one step (File > Import >
Timeline), where the owner records the voiceover, mixes, titles and exports.

On it, all on the picture's clock (seconds from its first frame):
- V1 the picture (`render/picture.mp4`), V2 the overlay over it (`render/overlay.mov`, with alpha);
- A1 the plugin's sound (`render/audio.wav`);
- A2 the draft voice, each line at its beat (`voice/*.wav`), for pacing, muted once the owner has
  spoken;
- **the plugin's sound ducked under every line** (the owner, 2026-12-01: "You must remember to use
  ducking on resolve for this"): volume keyframes on its clip, `DUCK_DB` down over `DUCK_DOWN`
  before each line and back over `DUCK_UP` after it, so the timeline is ducked the moment it is
  imported. Resolve's own Ducker (a Fairlight track effect keyed from the voice track) follows
  the owner's recordings wherever they fall, but a timeline file cannot carry it;
- a marker at each beat carrying its section and line, which the owner reads from as they record.

FCPXML 1.9, whose times are rational seconds: every time here is a whole number of frames at 60.
"""
import json
import wave
from pathlib import Path
from xml.sax.saxutils import quoteattr

import script as scripts

FPS = 60
DUCK_DB = -10.0     # the plugin's sound under a line
DUCK_DOWN = 0.15    # seconds to duck before a line starts
DUCK_UP = 0.35      # seconds to come back after it ends


def frames(seconds: float) -> int:
    return max(0, round(seconds * FPS))


def rt(n: int) -> str:
    """A frame count as FCPXML's rational time."""
    return f"{n}/{FPS}s" if n else "0s"


def wav_seconds(path: Path) -> float:
    with wave.open(str(path)) as w:
        return w.getnframes() / w.getframerate()


def wav_shape(path: Path):
    with wave.open(str(path)) as w:
        return w.getnchannels(), w.getframerate()


SCRIPTS = Path.home() / ".local" / "share" / "DaVinciResolve" / "Fusion" / "Scripts" / "Edit"


def install_script(videos: Path) -> Path:
    """Puts `resolve_import.py` in the user's Resolve scripts (Workspace > Scripts > Edit), its
    folder of videos filled in. Resolve lists it from its next start."""
    text = (Path(__file__).resolve().parent / "resolve_import.py").read_text(encoding="utf-8")
    SCRIPTS.mkdir(parents=True, exist_ok=True)
    out = SCRIPTS / "MXM plugin video.py"
    out.write_text(text.replace("@VIDEOS@", str(videos)), encoding="utf-8")
    return out


def duck_spans(lines: list) -> list:
    """The spans the plugin ducks over, (start, end) seconds, each line's own widened by the ramps
    and those that touch merged."""
    spans = []
    for at, seconds in sorted(lines):
        a, b = at - DUCK_DOWN, at + seconds + DUCK_UP
        if spans and a <= spans[-1][1]:
            spans[-1] = (spans[-1][0], max(spans[-1][1], b))
        else:
            spans.append((a, b))
    return spans


def duck_keyframes(lines: list) -> list:
    """The plugin clip's volume keyframes, (frame, dB): level, down by the line, level after."""
    keys = [(0, 0.0)]
    for a, b in duck_spans(lines):
        keys += [(frames(max(0.0, a)), 0.0), (frames(max(0.0, a + DUCK_DOWN)), DUCK_DB),
                 (frames(b - DUCK_UP), DUCK_DB), (frames(b), 0.0)]
    out = []
    for f, db in keys:
        if out and f <= out[-1][0]:
            out[-1] = (out[-1][0], db) if f == out[-1][0] else out[-1]
            continue
        out.append((f, db))
    return out


def timeline(script_path: Path, video: Path, keyframes: bool = True) -> Path:
    """Writes `<video>/<script>.fcpxml` from the video's take, render and voice, the plugin ducked
    by volume keyframes; or with `keyframes=False`, `<script>.ducker.fcpxml`, for the Resolve
    script (`resolve_import.py`) whose Fairlight preset ducks it with Resolve's Ducker instead,
    never both. Returns its path."""
    s = scripts.load(script_path)
    take, render, voice = video / "take", video / "render", video / "voice"
    log = json.loads((take / "log.json").read_text())
    props = json.loads((render / "props.json").read_text())
    zero = float(next(x for x in log["streams"] if x["codec_type"] == "video")["start_time"])
    n = props["frames"]
    picture, overlay, audio = render / "picture.mp4", render / "overlay.mov", render / "audio.wav"
    for f in (picture, overlay, audio):
        if not f.exists():
            raise SystemExit(f"no {f}: render first")

    resources = [
        f'<format id="r1" name="FFVideoFormat1080p60" frameDuration="1/{FPS}s" width="{props["width"]}" height="{props["height"]}"/>',
        f'<asset id="picture" name="picture" src={quoteattr(picture.resolve().as_uri())} start="0s" duration="{rt(n)}" '
        f'hasVideo="1" videoSources="1" format="r1"/>',
        f'<asset id="overlay" name="overlay" src={quoteattr(overlay.resolve().as_uri())} start="0s" duration="{rt(n)}" '
        f'hasVideo="1" videoSources="1" format="r1"/>',
    ]
    channels, rate = wav_shape(audio)
    na = frames(wav_seconds(audio))
    resources.append(
        f'<asset id="audio" name="plugin sound" src={quoteattr(audio.resolve().as_uri())} start="0s" duration="{rt(na)}" '
        f'hasAudio="1" audioSources="1" audioChannels="{channels}" audioRate="{rate}"/>'
    )

    # Each beat's start on the picture's clock: the take ran its timeline from `t0`.
    beat_at = {b["line"]: log["t0"] + b["start"] - zero for b in log["timeline"]}
    spoken = {}
    if (voice / "voice.json").exists():
        spoken = {line["text"]: line for line in json.loads((voice / "voice.json").read_text())["lines"]}

    clips, markers, said = [], [], []
    clips.append(f'<asset-clip ref="overlay" lane="1" name="overlay" offset="0s" start="0s" duration="{rt(n)}"/>')
    for i, beat in enumerate(s.beats):
        at = beat_at.get(beat.line)
        if at is None or not beat.narration:
            continue
        markers.append(
            f'<marker start="{rt(frames(at))}" duration="1/{FPS}s" value={quoteattr(beat.narration)} '
            f'note={quoteattr(beat.section)}/>'
        )
        line = spoken.get(beat.narration)
        if line:
            path = voice / line["file"]
            ch, r = wav_shape(path)
            d = frames(line["seconds"])
            resources.append(
                f'<asset id="v{i}" name={quoteattr(f"draft {beat.line}")} src={quoteattr(path.resolve().as_uri())} start="0s" '
                f'duration="{rt(d)}" hasAudio="1" audioSources="1" audioChannels="{ch}" audioRate="{r}"/>'
            )
            clips.append(
                f'<asset-clip ref="v{i}" lane="-2" name={quoteattr("draft: " + beat.narration[:60])} '
                f'offset="{rt(frames(at))}" start="0s" duration="{rt(d)}"/>'
            )
            said.append((at, line["seconds"]))

    # The plugin's sound, ducked under every line by its own volume keyframes (clip time = the
    # picture's, the clip starting at 0).
    keys = "".join(f'<keyframe time="{rt(f)}" value="{db:g}dB"/>' for f, db in duck_keyframes(said))
    duck = f'<adjust-volume><param name="amount"><keyframeAnimation>{keys}</keyframeAnimation></param></adjust-volume>'
    clips.insert(1,
        f'<asset-clip ref="audio" lane="-1" name="plugin sound" offset="0s" start="0s" duration="{rt(min(na, n))}">'
        f'{duck if keyframes else ""}</asset-clip>'
    )

    title = s.meta.get("title", s.meta["plugin"])
    xml = "\n".join([
        '<?xml version="1.0" encoding="UTF-8"?>',
        "<!DOCTYPE fcpxml>",
        '<fcpxml version="1.9">',
        "  <resources>",
        *(f"    {r}" for r in resources),
        "  </resources>",
        "  <library>",
        f"    <event name={quoteattr(s.meta['plugin'])}>",
        f"      <project name={quoteattr(title)}>",
        f'        <sequence format="r1" duration="{rt(n)}" tcStart="0s" tcFormat="NDF" audioLayout="stereo" audioRate="48k">',
        "          <spine>",
        f'            <asset-clip ref="picture" name="picture" offset="0s" start="0s" duration="{rt(n)}" format="r1" tcFormat="NDF">',
        *(f"              {c}" for c in clips),
        *(f"              {m}" for m in markers),
        "            </asset-clip>",
        "          </spine>",
        "        </sequence>",
        "      </project>",
        "    </event>",
        "  </library>",
        "</fcpxml>",
        "",
    ])
    out = video / f"{Path(script_path).stem}{'' if keyframes else '.ducker'}.fcpxml"
    out.write_text(xml, encoding="utf-8")
    return out
