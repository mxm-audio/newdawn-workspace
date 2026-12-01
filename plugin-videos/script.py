"""A video's script: plain text the owner edits, read into beats.

The owner's form (2026-12-01: "the most compact way to write scripts, and good for text
editors"): **a plain line is spoken; a line in square brackets is what happens on camera.**

    MXM Mono 01 is a monophonic synthesizer
    for basses and leads.

    [show whole] [play]

Lines of text that follow each other are one passage, so a sentence can be wrapped anywhere; a
blank line, a section or an action ends it. Each passage begins a beat, and the actions after it
belong to that beat; actions before a section's first passage make a beat of their own. Front
matter between `---` lines (`key: value`, `#` starts a comment), sections (`## Title`) and
comments (`<!-- … -->`) as in Markdown. A line of actions may hold several, `[a] [b]`.

The actions, inside the brackets:

    move to <control>
    drag <control> to <0-1> over <s> [showing <display>]
    drag <control> by <+-x> over <s> [showing <display>]
    click <control> [cell <n|label>] [option <label>]
    drag at <x,y> to <x,y> over <s>          (editor points, for a drawn surface)
    play [<sequence>] | stop | note <key> [for <beats>]
    preset <name>          (loaded at once)  | choose preset <name>  (through the editor's browser)
    focus card <title> | focus <control> | show whole | show card <title>
    callout "<text>" | title "<text>" | listen <s> | wait <s>

A control is named by its parameter id or its display name, a display (`showing`) by its layout
leaf's key, words and case ignored (`filter response` is `FilterResponse`).
"""
import re
from dataclasses import dataclass, field
from pathlib import Path


class ScriptError(ValueError):
    """A line the script cannot be read from, with its line number."""


@dataclass
class Action:
    verb: str
    line: int
    text: str
    args: dict = field(default_factory=dict)


@dataclass
class Beat:
    section: str
    narration: str
    actions: list
    line: int


@dataclass
class Script:
    path: Path
    meta: dict
    beats: list


NUMBER = r"[-+]?(?:\d+\.?\d*|\.\d+)"
SECONDS = rf"(?P<seconds>{NUMBER})\s*s?"

PATTERNS = [
    ("move", rf"^move to (?P<control>.+)$"),
    ("drag_at", rf"^drag at (?P<x0>{NUMBER})\s*,\s*(?P<y0>{NUMBER}) to (?P<x1>{NUMBER})\s*,\s*(?P<y1>{NUMBER}) over {SECONDS}$"),
    ("drag", rf"^drag (?P<control>.+?) (?P<how>to|by) (?P<amount>{NUMBER}) over {SECONDS}(?: showing (?P<showing>.+))?$"),
    ("click", r"^click (?P<control>.+?)(?: cell (?P<cell>.+?))?(?: option (?P<option>.+))?$"),
    ("play", r"^play(?: (?P<sequence>.+))?$"),
    ("stop", r"^stop$"),
    ("note", rf"^note (?P<key>\S+)(?: for (?P<beats>{NUMBER}))?$"),
    ("choose_preset", r"^choose preset (?P<name>.+)$"),
    ("preset", r"^preset (?P<name>.+)$"),
    ("focus_card", r"^focus card (?P<card>.+)$"),
    ("show_card", r"^show card (?P<card>.+)$"),
    ("show_whole", r"^show whole$"),
    ("focus", r"^focus (?P<control>.+)$"),
    ("callout", r'^callout "(?P<text>.*)"$'),
    ("title", r'^title "(?P<text>.*)"$'),
    ("listen", rf"^listen {SECONDS}$"),
    ("wait", rf"^wait {SECONDS}$"),
]
COMPILED = [(verb, re.compile(pattern, re.IGNORECASE)) for verb, pattern in PATTERNS]
FLOATS = {"amount", "seconds", "beats", "x0", "y0", "x1", "y1"}
BRACKET = re.compile(r"\[([^\[\]]*)\]")
ACTIONS = re.compile(r"(?:\[[^\[\]]*\]\s*)+")


def parse_action(text: str, line: int) -> Action:
    words = " ".join(text.split())
    for verb, pattern in COMPILED:
        found = pattern.match(words)
        if found:
            args = {k: v for k, v in found.groupdict().items() if v is not None}
            for key in FLOATS & args.keys():
                args[key] = float(args[key])
            if verb == "drag" and args["how"].lower() == "to" and not 0.0 <= args["amount"] <= 1.0:
                raise ScriptError(f"line {line}: a drag's target is 0 to 1: {text!r}")
            if "seconds" in args and args["seconds"] <= 0:
                raise ScriptError(f"line {line}: a time must be positive: {text!r}")
            return Action(verb, line, text, args)
    raise ScriptError(f"line {line}: not an action this tool knows: {text!r}")


def parse_meta(lines: list) -> dict:
    meta = {}
    for number, raw in lines:
        text = raw.split("#", 1)[0].strip()
        if not text:
            continue
        if ":" not in text:
            raise ScriptError(f"line {number}: front matter is `key: value`: {raw!r}")
        key, value = text.split(":", 1)
        meta[key.strip()] = value.strip()
    return meta


def parse(text: str, path: Path = Path("script.md")) -> Script:
    lines = text.splitlines()
    meta_lines = []
    start = 0
    if lines and lines[0].strip() == "---":
        for index in range(1, len(lines)):
            if lines[index].strip() == "---":
                start = index + 1
                break
            meta_lines.append((index + 1, lines[index]))
        else:
            raise ScriptError("the front matter's closing `---` is missing")
    meta = parse_meta(meta_lines)
    if "plugin" not in meta:
        raise ScriptError("the front matter names no `plugin`")

    beats = []
    section = ""
    current = None      # the beat actions join
    passage = None      # the beat whose text is still being written
    comment = False
    for index in range(start, len(lines)):
        number = index + 1
        raw = lines[index].rstrip()
        stripped = raw.strip()
        if comment or stripped.startswith("<!--"):
            comment = "-->" not in stripped
            passage = None
            continue
        if not stripped:
            passage = None
            continue
        if stripped.startswith("## "):
            section = stripped[3:].strip()
            current = passage = None
        elif stripped.startswith("#"):
            passage = None
        elif stripped.startswith("["):
            actions = ACTIONS.fullmatch(stripped)
            if not actions:
                raise ScriptError(f"line {number}: an action is a whole line of [bracketed] actions: {raw!r}")
            if current is None:
                current = Beat(section, "", [], number)
                beats.append(current)
            for text in BRACKET.findall(stripped):
                current.actions.append(parse_action(text.strip(), number))
            passage = None
        elif passage is not None:
            passage.narration += " " + stripped
        else:
            passage = current = Beat(section, stripped, [], number)
            beats.append(current)
    if not beats:
        raise ScriptError("the script has no beats")
    return Script(path, meta, beats)


def load(path) -> Script:
    path = Path(path)
    return parse(path.read_text(encoding="utf-8"), path)


def plain(name: str) -> str:
    """A name as a script and a snapshot compare it: letters and digits only, lower case."""
    return re.sub(r"[^0-9a-z]", "", name.lower())
