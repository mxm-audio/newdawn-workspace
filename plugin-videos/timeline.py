"""When each beat and action happens: the take runs to it, the render and the timeline follow it.

A beat lasts as long as its narration or its actions, whichever is longer, plus a gap. Its actions
start with it, one after another. The narration's length is its voice line's, once one is spoken
(`voice`, P3), or an estimate from its words until then, so a new recording moves the timing and
nothing else.
"""
from dataclasses import dataclass

# Seconds an action takes when the script gives no time: long enough to be seen, short enough not
# to drag. A camera move is the render's, but takes its time here so the move is seen before the
# action it frames.
MOVE = 0.7
CLICK = 0.5
SHOW_CARD = 0.8
CAMERA = 0.8
PRESET = 0.8
CHOOSE = 1.6
TYPING = 0.07
SOUND = 0.1
GAP = 0.6
LEAD = 1.0          # before the first beat: the recording settles
TAIL = 1.5          # after the last
WORDS_PER_SECOND = 2.6   # an unhurried narrator, about 155 words a minute


@dataclass
class Timed:
    action: object
    start: float
    duration: float


@dataclass
class TimedBeat:
    beat: object
    start: float
    duration: float
    narration: float
    actions: list


def load_voiced(folder) -> dict:
    """Each spoken line's length, from `voice.py script`'s `voice.json` in `folder`, by its text;
    empty while no line is spoken."""
    import json
    from pathlib import Path
    path = Path(folder) / "voice.json"
    if not path.exists():
        return {}
    return {line["text"]: line["seconds"] for line in json.loads(path.read_text())["lines"]}


def narration_seconds(text: str, voiced: dict | None = None) -> float:
    if not text:
        return 0.0
    if voiced and text in voiced:
        return voiced[text]
    return len(text.split()) / WORDS_PER_SECOND


def action_seconds(action, tempo: float) -> float:
    verb, args = action.verb, action.args
    if verb in ("drag", "drag_at", "listen", "wait"):
        return args["seconds"]
    if verb == "move":
        return MOVE
    if verb == "click":
        # A selector's option is a second click, in its menu.
        return CLICK * (2 if "option" in args else 1)
    if verb == "show_card":
        return SHOW_CARD
    if verb in ("focus", "focus_card", "show_whole"):
        return CAMERA
    if verb == "preset":
        return PRESET
    if verb == "choose_preset":
        # The click, the name typed letter by letter, Enter, the browser closing.
        return CHOOSE + TYPING * len(args["name"])
    if verb == "note":
        return args.get("beats", 1.0) * 60.0 / tempo
    if verb in ("play", "stop"):
        return SOUND
    return 0.0   # callout, title: shown over the beat


def build(script, voiced: dict | None = None) -> list:
    tempo = float(script.meta.get("tempo", 120))
    out = []
    at = LEAD
    for beat in script.beats:
        spoken = narration_seconds(beat.narration, voiced)
        timed = []
        t = at
        for action in beat.actions:
            seconds = action_seconds(action, tempo)
            timed.append(Timed(action, t, seconds))
            t += seconds
        length = max(spoken, t - at) + GAP
        out.append(TimedBeat(beat, at, length, spoken, timed))
        at += length
    return out


def total(beats: list) -> float:
    return (beats[-1].start + beats[-1].duration if beats else LEAD) + TAIL


def as_json(beats: list) -> list:
    return [
        {
            "section": b.beat.section,
            "narration": b.beat.narration,
            "line": b.beat.line,
            "start": round(b.start, 3),
            "duration": round(b.duration, 3),
            "narration_seconds": round(b.narration, 3),
            "actions": [
                {
                    "verb": t.action.verb,
                    "text": t.action.text,
                    "line": t.action.line,
                    "args": t.action.args,
                    "start": round(t.start, 3),
                    "duration": round(t.duration, 3),
                }
                for t in b.actions
            ],
        }
        for b in beats
    ]
