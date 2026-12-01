"""The editor's developer snapshot (`MXM_DEV_SPOTS`), read and searched by the names a script uses."""
import json
import time
from pathlib import Path

from script import plain


class NotFound(LookupError):
    pass


def read(path: Path, timeout: float = 10.0) -> dict:
    """The snapshot, waiting for it to appear; it is renamed into place whole, so a read is too."""
    deadline = time.monotonic() + timeout
    while True:
        try:
            return json.loads(Path(path).read_text(encoding="utf-8"))
        except (FileNotFoundError, json.JSONDecodeError):
            if time.monotonic() > deadline:
                raise
            time.sleep(0.05)


def wait(path: Path, test, timeout: float = 5.0, after: float = 0.0) -> dict:
    """The first snapshot written after `after` (a `written` time) for which `test` holds."""
    deadline = time.monotonic() + timeout
    snap = read(path)
    while not (snap.get("written", 0) > after and test(snap)):
        if time.monotonic() > deadline:
            raise TimeoutError("the editor did not show what was waited for")
        time.sleep(0.03)
        snap = read(path)
    return snap


def control(snap: dict, name: str) -> dict:
    """A control by its parameter id or display name, words and case ignored."""
    wanted = plain(name)
    controls = snap.get("controls") or []
    for c in controls:
        if plain(c["key"]) == wanted:
            return c
    found = [c for c in controls if plain(c.get("name", "")) == wanted or plain(c.get("label", "")) == wanted]
    if len(found) == 1:
        return found[0]
    if len(found) > 1:
        raise NotFound(f"{name!r} names {len(found)} controls: {[c['key'] for c in found]}; use its id")
    raise NotFound(f"no control {name!r} on screen; shown: {sorted(c['key'] for c in controls)}")


def widget(snap: dict, label: str, roles=None) -> dict:
    """A widget egui described, by its name (or its value), words and case ignored."""
    wanted = plain(label)
    found = [
        w for w in snap.get("widgets") or []
        if (roles is None or w["role"] in roles)
        and (plain(w.get("label", "")) == wanted or plain(w.get("value", "")) == wanted)
    ]
    if not found:
        raise NotFound(f"no widget {label!r} on screen")
    return found[0]


def card(snap: dict, title: str) -> tuple:
    """A card by its title: the card and the page it is on."""
    wanted = plain(title)
    for page in snap.get("pages") or []:
        for c in page["cards"]:
            if plain(c.get("title", "")) == wanted:
                return c, page
    titles = [c.get("title") for p in snap.get("pages") or [] for c in p["cards"]]
    raise NotFound(f"no card {title!r}; the cards are {titles}")


def leaf(snap: dict, name: str) -> dict:
    """A layout leaf (a display) by its key, words and case ignored: `filter response`."""
    wanted = plain(name)
    for l in snap.get("leaves") or []:
        if plain(l["key"]) == wanted:
            return l
    raise NotFound(f"no display {name!r}; the leaves are {[l['key'] for l in snap.get('leaves') or []]}")


def preset_button(snap: dict) -> dict:
    """The app bar's preset name, a button between its ‹ and ›; its label is the preset loaded
    (`No preset` at Init)."""
    widgets = snap.get("widgets") or []
    try:
        left = next(w for w in widgets if w["role"] == "Button" and w.get("label") == "‹")
        right = next(w for w in widgets if w["role"] == "Button" and w.get("label") == "›")
    except StopIteration:
        raise NotFound("no preset buttons (‹ ›) on screen")
    for w in widgets:
        r = w["rect"]
        if w["role"] == "Button" and r[0] >= left["rect"][2] - 1 and r[2] <= right["rect"][0] + 1 and abs(r[1] - left["rect"][1]) < 4:
            return w
    raise NotFound("no preset name between ‹ and ›")


def values(snap: dict) -> dict:
    """Every control's value and reading, by key: what the take logs as the editor changes."""
    return {
        c["key"]: {k: c[k] for k in ("value", "reading", "selected", "on") if k in c}
        for c in snap.get("controls") or []
    }
