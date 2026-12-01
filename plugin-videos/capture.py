"""One take: the script's actions played on the real plugin in MXM Player, unseen, recorded.

The player runs sandboxed on the stage (`stage.py`): its own config and cache, a plugins folder
holding only this take's bundles, the real data folder (factory presets, shared libraries) read
only, its sound on the null sink. The editor opens at 200 % (`MXM_EDITOR_ZOOM`) and describes
itself in its developer snapshot (`MXM_DEV_SPOTS`), which every action reads to find its control
and checks after. One ffmpeg records the editor's window and the sink on the wall clock the log
uses.

Out, in the take's folder: `take.mkv` (the editor, lossless, and the plugin's sound), `log.json`
(the timeline, every action with its times, rectangles and readings before and after, the pointer's
track, the editor's changes as they were written, the streams' start times), `sheet.png` (one
frame per action; printed as `LOOK:`).
"""
import json
import os
import shutil
import subprocess
import threading
import time
from pathlib import Path

import gestures
import script as scripts
import snapshot
import timeline
from stage import SINK, NoStage, Stage

HEAVY = r"render_nylon|run_takes|guitar-sim|xtask|rustc"   # the workspace's list, to report


class TakeFailed(RuntimeError):
    pass


def plugin_id(name: str) -> str:
    return name if "." in name else f"dk.mxm.{name}"


def heavy_jobs() -> list:
    done = subprocess.run(["pgrep", "-af", HEAVY], capture_output=True, text=True)
    return [line for line in done.stdout.splitlines() if "pgrep" not in line]


def stall() -> float:
    """The memory stall, `some avg10` of /proc/pressure/memory."""
    return float(Path("/proc/pressure/memory").read_text().split()[1].split("=")[1])


def memory_ok(cap_gb: int = 8) -> str | None:
    """Why a take may not start now, or None (the workspace's *Memory on Linux*). A take is a
    screen recording, about 2 GB with its player, none of the heavy kinds that rule names; it runs
    capped in heavy.slice, beside another heavy job, never into a stall."""
    meminfo = dict(line.split(":", 1) for line in Path("/proc/meminfo").read_text().splitlines())
    available = int(meminfo["MemAvailable"].split()[0]) / 1024 / 1024
    if available < cap_gb + 10:
        return f"{available:.0f} GB available, under the take's {cap_gb} GB and 10 to spare"
    if stall() > 5:
        return f"memory stall {stall()} (some avg10)"
    return None


def factory_preset(pid: str, name: str) -> Path:
    data = Path(os.environ.get("XDG_DATA_HOME", Path.home() / ".local/share"))
    folder = data / "mxm" / pid / "factory"
    versions = sorted((p for p in folder.glob("*") if p.is_dir()), key=lambda p: [int(x) if x.isdigit() else x for x in p.name.split(".")])
    if not versions:
        raise TakeFailed(f"no factory presets for {pid} in {folder}")
    wanted = scripts.plain(name)
    for file in sorted(versions[-1].glob("*.json")):
        try:
            if scripts.plain(json.loads(file.read_text(encoding="utf-8")).get("name", "")) == wanted:
                return file
        except json.JSONDecodeError:
            continue
        if scripts.plain(file.stem) == wanted:
            return file
    raise TakeFailed(f"no factory preset {name!r} for {pid} in {versions[-1]}")


def data_listing(pids: list) -> dict:
    """The take's own plugins' data folders, file by file: other sessions write theirs meanwhile
    (bucket-verb's presets during a take, 2026-12-01)."""
    data = Path(os.environ.get("XDG_DATA_HOME", Path.home() / ".local/share")) / "mxm"
    out = {}
    for p in (q for pid in pids for q in (data / pid).rglob("*")):
        if p.is_file():
            st = p.stat()
            out[str(p)] = (st.st_size, int(st.st_mtime))
    return out


def stream_pid(node: dict, objects: dict):
    """A stream's process: its own `application.process.id`, or its client's, where an ALSA stream
    (the player's, `alsa_playback.mxm-player`) keeps it."""
    props = node.get("info", {}).get("props", {})
    pid = props.get("application.process.id")
    if pid is None:
        client = objects.get(props.get("client.id"), {}).get("info", {}).get("props", {})
        pid = client.get("application.process.id", client.get("pipewire.sec.pid"))
    return pid


def our_links(player_pid: int) -> tuple:
    """The player's output streams and where their links go: (node ids, sink names). Other
    sessions' players have the same node name, so the stream is told by its process."""
    dump = json.loads(subprocess.run(["pw-dump"], capture_output=True, text=True).stdout)
    objects = {o["id"]: o for o in dump}
    nodes = {o["id"]: o for o in dump if o.get("type") == "PipeWire:Interface:Node"}
    mine = {
        i for i, o in nodes.items()
        if str(stream_pid(o, objects)) == str(player_pid)
        and o["info"]["props"].get("media.class", "").startswith("Stream/Output")
    }
    targets = set()
    for o in dump:
        if o.get("type") == "PipeWire:Interface:Link":
            info = o.get("info", {})
            if info.get("output-node-id") in mine:
                target = nodes.get(info.get("input-node-id"), {})
                targets.add(target.get("info", {}).get("props", {}).get("node.name", "?"))
    return mine, targets


def output_streams() -> list:
    dump = json.loads(subprocess.run(["pw-dump"], capture_output=True, text=True).stdout)
    objects = {o["id"]: o for o in dump}
    return [
        (o["id"], o["info"]["props"].get("node.name"), stream_pid(o, objects))
        for o in dump
        if o.get("type") == "PipeWire:Interface:Node"
        and o.get("info", {}).get("props", {}).get("media.class", "").startswith("Stream/Output")
    ]


class Take:
    def __init__(self, script_path, player: Path, plugins: list, out: Path, stage: Path, note=print):
        self.script = scripts.load(script_path)
        self.player = Path(player)
        self.plugins = [Path(p) for p in plugins]
        self.out = Path(out)
        self.stage_folder = Path(stage)
        self.note = note
        self.meta = self.script.meta
        self.name = self.meta["plugin"]
        self.source = self.meta.get("source")
        # The video's folder holds `voice/` beside `take/`: spoken lines time their beats.
        self.voiced = timeline.load_voiced(Path(out).parent / "voice")
        self.beats = timeline.build(self.script, self.voiced)
        self.spots = self.out / "spots" / f"{self.name}.json"
        self.settings = self.out / "sandbox" / "config" / "mxm-player" / "settings.json"
        self.log = {
            "script": str(Path(script_path).resolve()),
            "meta": self.meta,
            "timeline": timeline.as_json(self.beats),
            "voiced": len(self.voiced),
            "actions": [],
            "pointer": [],
            "changes": [],
            "layouts": [],
            "failures": [],
            "notes": [],
        }
        self.last_click = {}
        self.stalled = False

    # -- the log ----------------------------------------------------------------------------------

    def pids(self) -> list:
        return [plugin_id(n) for n in (self.name, self.source) if n]

    def say(self, text: str):
        self.log["notes"].append({"t": time.time(), "text": text})
        self.note(text)

    def fail(self, text: str):
        self.log["failures"].append(text)
        self.note(f"FAILED: {text}")

    # -- the player -------------------------------------------------------------------------------

    def cli(self, *args) -> str:
        done = subprocess.run(
            [str(self.player / "mxm-cli"), *map(str, args)],
            env={**os.environ, "MXM_SETTINGS": str(self.settings)},
            capture_output=True, text=True, timeout=20,
        )
        out = (done.stdout + done.stderr).strip()
        if done.returncode != 0:
            raise TakeFailed(f"mxm-cli {' '.join(map(str, args))}: {out}")
        return out

    def sandbox(self):
        for folder in ("sandbox/config/mxm-player", "sandbox/cache", "plugins", "spots"):
            (self.out / folder).mkdir(parents=True, exist_ok=True)
        if self.spots.exists():
            self.spots.unlink()
        self.settings.write_text(json.dumps({"audio_device": "PipeWire Sound Server"}, indent=2) + "\n")
        plugins = self.out / "plugins"
        for old in plugins.iterdir():
            old.unlink()
        for bundle in self.plugins:
            shutil.copy2(bundle, plugins / bundle.name)
            control_map = bundle.with_name(bundle.stem + ".control-map.json")
            if control_map.exists():
                shutil.copy2(control_map, plugins / control_map.name)
        if "config" in self.meta:
            real = Path(os.environ.get("XDG_CONFIG_HOME", Path.home() / ".config"))
            for rel in self.meta["config"].split(","):
                rel = rel.strip()
                target = self.out / "sandbox" / "config" / rel
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(real / rel, target)

    def start_player(self, stage: Stage):
        instrument = self.source or self.name
        env = {
            "XDG_CONFIG_HOME": self.out / "sandbox" / "config",
            "XDG_CACHE_HOME": self.out / "sandbox" / "cache",
            "MXM_PLAYER_SEARCH": self.out / "plugins",
            "MXM_AUTO_EDITOR": plugin_id(instrument),
            "MXM_PLAYER_THEME": "dark",
            "MXM_EDITOR_THEME": "dark",
            "MXM_DEV_CC": "1",
            "MXM_DEV_SPOTS": self.out / "spots",
            "MXM_EDITOR_ZOOM": "200",
        }
        unit = f"mxmvideo-{self.name}-player"
        stage.service(unit, [str(self.player / "mxm-player")], env, log=self.out / "player.log")
        self.unit = unit
        deadline = time.monotonic() + 30
        while True:
            try:
                self.cli("dump")
                break
            except (TakeFailed, subprocess.TimeoutExpired):
                if time.monotonic() > deadline:
                    raise TakeFailed("the player's command line never answered")
                time.sleep(0.5)
        self.player_pid = stage.main_pid(unit)
        if self.source:
            self.cli("fx", "add", plugin_id(self.name))
            self.cli("fx", "editor", "1")

    # -- the editor -------------------------------------------------------------------------------

    def open_editor(self, x):
        window = x.wait_window(self.name)
        # The window opens at 100 % and resizes to its zoom after the first frame: wait for the
        # snapshot's zoom and a size that holds still.
        snapshot.wait(self.spots, lambda s: abs(s["window"]["zoom"] - 2.0) < 1e-3, timeout=20)
        last, still = None, 0
        while still < 5:
            g = x.geometry(window)
            still = still + 1 if g == last else 0
            last = g
            time.sleep(0.1)
        _, _, w, h = last
        sw, sh = x.size
        x.place(window, (sw - w) // 2, (sh - h) // 2)
        time.sleep(0.3)
        ex, ey, w, h = x.geometry(window)
        snap = snapshot.read(self.spots)
        ppp = snap["window"]["pixels_per_point"]
        self.window = window
        self.region = (ex, ey, w, h)
        self.editor = gestures.Editor(ex, ey, ppp, sw, sh)
        self.log["editor"] = {"x": ex, "y": ey, "width": w, "height": h, "pixels_per_point": ppp}
        self.log["layouts"].append({"t": time.time(), "snapshot": snap})
        self.say(f"{self.name}'s editor at {ex},{ey}, {w}x{h} px, {ppp} px per point")

    # -- watching the editor ----------------------------------------------------------------------

    def watch(self):
        """Logs each snapshot the editor writes: the values that changed, and the whole snapshot
        when its layout did (a page, a disclosure, a popup). And watches the memory stall: past 20
        on two checks running, the take stops (the workspace's *Memory on Linux*)."""
        last_values, last_layout, last_written = {}, None, 0
        stalls, checked = 0, 0.0
        while not self.watching.is_set():
            if time.monotonic() - checked > 1.0:
                checked = time.monotonic()
                stalls = stalls + 1 if stall() > 20 else 0
                if stalls >= 2:
                    self.stalled = True
            try:
                snap = snapshot.read(self.spots, timeout=1)
            except Exception:
                continue
            written = snap.get("written", 0)
            if written != last_written:
                last_written = written
                values = snapshot.values(snap)
                changed = {k: v for k, v in values.items() if last_values.get(k) != v}
                if changed:
                    self.log["changes"].append({"t": written, "values": changed})
                last_values = values
                layout = json.dumps([
                    [(c["key"], c["rect"]) for c in snap.get("controls") or []],
                    [p["shown"] for p in snap.get("pages") or []],
                    [(w["role"], w.get("label")) for w in snap.get("widgets") or []],
                ])
                if layout != last_layout:
                    last_layout = layout
                    self.log["layouts"].append({"t": written, "snapshot": snap})
            self.watching.wait(0.02)

    # -- the actions ------------------------------------------------------------------------------

    def glide_to(self, x, point, seconds: float):
        if abs(point[0] - x.at[0]) + abs(point[1] - x.at[1]) <= 2:
            return
        x.glide(gestures.path(x.at, point, seconds), time.time())

    def press_release(self, x, point):
        key = point
        since = time.time() - self.last_click.get(key, 0)
        if since < gestures.DOUBLE_CLICK + 0.1:
            time.sleep(gestures.DOUBLE_CLICK + 0.1 - since)
        x.button(True)
        time.sleep(0.07)
        x.button(False)
        self.last_click[key] = time.time()

    def target_point(self, snap, name):
        """A control's, a widget's or a display's centre, in X pixels, and what it was."""
        try:
            c = snapshot.control(snap, name)
            return self.editor.pixel(gestures.centre(c["rect"])), {"control": c["key"], "rect": c["rect"]}
        except snapshot.NotFound as first:
            for find in (snapshot.widget, snapshot.leaf):
                try:
                    found = find(snap, name)
                    return self.editor.pixel(gestures.centre(found["rect"])), {"widget": name, "rect": found["rect"]}
                except snapshot.NotFound:
                    pass
            raise first

    def settled(self, after: float) -> dict:
        """The editor as it stands after an action ended at `after`. A change made just before is
        written within the snapshot's interval (50 ms); an action that changed nothing at its end
        (a slider, already where it was let go) writes nothing new, so the wait is short."""
        time.sleep(0.12)
        snap = snapshot.read(self.spots)
        deadline = time.monotonic() + 0.25
        while snap.get("written", 0) <= after and time.monotonic() < deadline:
            time.sleep(0.03)
            snap = snapshot.read(self.spots)
        return snap

    def do(self, x, timed, deadline: float) -> dict:
        a = timed.action
        verb, args = a.verb, a.args
        entry = {"verb": verb, "text": a.text, "line": a.line, "args": args}
        snap = snapshot.read(self.spots)

        if verb == "move":
            point, what = self.target_point(snap, args["control"])
            entry.update(what)
            self.glide_to(x, point, timed.duration)

        elif verb == "drag":
            c = snapshot.control(snap, args["control"])
            entry.update(control=c["key"], kind=c["kind"], rect=c["rect"], before=snapshot.values(snap)[c["key"]])
            if "showing" in args:
                entry["showing"] = snapshot.leaf(snap, args["showing"])
            target = args["amount"] if args["how"].lower() == "to" else float(c["value"]) + args["amount"]
            target = min(1.0, max(0.0, target))
            entry["target"] = target
            if c["kind"] == "knob":
                strokes = gestures.knob_strokes(c, target, self.editor)
            elif c["kind"] in ("slider", "slider-vertical"):
                strokes = [gestures.slider_stroke(c, target, self.editor)]
            else:
                raise TakeFailed(f"line {a.line}: {c['key']} is a {c['kind']}, which is clicked, not dragged")
            seconds = max(0.2, timed.duration - 0.3)
            self.glide_to(x, strokes[0].press if strokes else x.at, 0.3)
            for s in strokes:
                self.glide_to(x, s.press, 0.15)
                x.button(True)
                time.sleep(0.04)
                if s.pickup != s.press:
                    x.move(*s.pickup)
                    time.sleep(0.04)
                x.glide(gestures.path(s.pickup, s.release, seconds / len(strokes)), time.time())
                time.sleep(0.03)
                x.button(False)
            released = time.time()
            after = self.settled(released)
            got = snapshot.control(after, c["key"])
            entry["after"] = snapshot.values(after)[c["key"]]
            miss = abs(float(got["value"]) - target)
            entry["miss"] = round(miss, 5)
            if miss > gestures.tolerance(c, self.editor):
                self.fail(f"line {a.line}: {c['key']} reads {got['value']:.4f}, asked {target:.4f} ({a.text})")

        elif verb == "drag_at":
            p0 = self.editor.pixel((args["x0"], args["y0"]))
            p1 = self.editor.pixel((args["x1"], args["y1"]))
            self.glide_to(x, p0, 0.3)
            x.button(True)
            time.sleep(0.04)
            x.glide(gestures.path(p0, p1, max(0.2, timed.duration - 0.3)), time.time())
            x.button(False)

        elif verb == "click":
            try:
                c = snapshot.control(snap, args["control"])
                point = self.editor.pixel(gestures.cell_point(c, args.get("cell")))
                entry.update(control=c["key"], kind=c["kind"], rect=c["rect"], before=snapshot.values(snap)[c["key"]])
            except snapshot.NotFound:
                c = None
                point, what = self.target_point(snap, args["control"])
                entry.update(what)
            self.glide_to(x, point, 0.3)
            self.press_release(x, point)
            clicked = time.time()
            if "option" in args:
                menu = snapshot.wait(self.spots, lambda s: self.option(s, args["option"]) is not None, timeout=3, after=clicked)
                option = self.option(menu, args["option"])
                if option.get("search"):
                    self.press_release(x, self.editor.pixel(gestures.centre(option["rect"])))
                    x.type(args["option"])
                    time.sleep(0.2)
                    x.key("Return")
                else:
                    p = self.editor.pixel(gestures.centre(option["rect"]))
                    self.glide_to(x, p, 0.3)
                    self.press_release(x, p)
                clicked = time.time()
            after = self.settled(clicked)
            if c is not None:
                entry["after"] = snapshot.values(after).get(c["key"])
                if "option" in args and scripts.plain(entry["after"].get("reading", "")) != scripts.plain(args["option"]):
                    self.fail(f"line {a.line}: {c['key']} reads {entry['after'].get('reading')!r}, asked {args['option']!r}")

        elif verb == "play":
            if "sequence" in args:
                self.cli("loadseq", self.sequence(args["sequence"]))
            self.cli("play")
        elif verb == "stop":
            self.cli("stop")
        elif verb == "note":
            self.cli("note", args["key"])
            time.sleep(max(0.0, timed.duration - 0.05))
            self.cli("off", args["key"])
        elif verb == "preset":
            self.load_preset(args["name"])
        elif verb == "choose_preset":
            entry.update(self.choose_preset(x, snap, args["name"], a))

        elif verb == "show_card":
            card, page = snapshot.card(snap, args["card"])
            entry["card"] = card
            if not page["shown"]:
                tab = snapshot.widget(snap, page["label"], roles={"RadioButton", "Button", "Tab"})
                p = self.editor.pixel(gestures.centre(tab["rect"]))
                self.glide_to(x, p, 0.3)
                self.press_release(x, p)
                snapshot.wait(self.spots, lambda s: snapshot.card(s, args["card"])[1]["shown"], timeout=3)
        elif verb == "focus_card":
            entry["card"] = snapshot.card(snap, args["card"])[0]
        elif verb == "focus":
            point, what = self.target_point(snap, args["control"])
            entry.update(what)
        # show_whole, callout, title, listen, wait: their time passes; the render draws them.

        rest = deadline - time.time()
        if rest > 0:
            time.sleep(rest)
        return entry

    def choose_preset(self, x, snap, name: str, a) -> dict:
        """The preset chosen as a person would: the name in the app bar clicked, the browser
        opening with the keyboard in its search, the name typed, Enter (which loads the first
        match and closes); checked by the name the button shows after."""
        button = snapshot.preset_button(snap)
        before = button.get("label", "")
        p = self.editor.pixel(gestures.centre(button["rect"]))
        self.glide_to(x, p, 0.3)
        self.press_release(x, p)
        clicked = time.time()
        # Open once its Close button is on screen: its search field, empty, has no name to find.
        snapshot.wait(self.spots, lambda s: any(w["role"] == "Button" and w.get("label") == "Close" for w in s.get("widgets") or []),
                      timeout=3, after=clicked)
        time.sleep(0.25)
        # The search keeps what was typed the last time: select it, so the name replaces it.
        x.chord("Control_L", "a")
        x.key("BackSpace")
        time.sleep(0.1)
        for ch in name:
            x.type(ch)
            time.sleep(timeline.TYPING - 0.03)
        time.sleep(0.35)
        x.key("Return")
        done = time.time()
        try:
            after = snapshot.wait(self.spots, lambda s: scripts.plain(snapshot.preset_button(s).get("label", "")) == scripts.plain(name),
                                  timeout=3, after=done)
        except TimeoutError:
            shown = snapshot.preset_button(snapshot.read(self.spots)).get("label")
            self.fail(f"line {a.line}: the preset reads {shown!r}, asked {name!r}")
            after = snapshot.read(self.spots)
        button_after = snapshot.preset_button(after)
        return {"widget": "preset", "rect": button["rect"], "before": {"reading": before},
                "after": {"reading": button_after.get("label", "")}}

    POINTING = ("move", "drag", "click", "drag_at", "choose_preset", "show_card")

    def rest(self, x, t0: float, timed):
        """After a pointing action, unless the next one is about to start, the pointer glides off to
        the nearest spot with nothing under it, so no tooltip comes up (the owner, 2026-12-01:
        "move the pointer off, no tooltips")."""
        if timed.action.verb not in self.POINTING:
            return
        later = [t for b in self.beats for t in b.actions if t.start > timed.start and t.action.verb in self.POINTING]
        gap = (t0 + later[0].start - time.time()) if later else 99.0
        if gap < 0.6:
            return
        spot = gestures.rest_point(snapshot.read(self.spots), x.at, self.editor)
        if spot:
            self.glide_to(x, spot, 0.35)

    @staticmethod
    def option(snap, label):
        """A selector's menu item named `label`, or its search field in a long list."""
        try:
            return snapshot.widget(snap, label, roles={"Button", "RadioButton", "MenuItem", "ListBoxOption", "CheckBox"})
        except snapshot.NotFound:
            for w in snap.get("widgets") or []:
                if w["role"] in ("SearchInput", "TextInput"):
                    return {**w, "search": True}
        return None

    def sequence(self, name: str) -> str:
        path = Path(name)
        if not path.is_absolute():
            path = self.script.path.parent / path
        if not path.exists():
            raise TakeFailed(f"no sequence {path}")
        return str(path.resolve())

    def load_preset(self, name: str):
        if scripts.plain(name) == "init":
            return
        file = factory_preset(plugin_id(self.name), name)
        if self.source:
            self.cli("fx", "preset", "1", file)
        else:
            self.cli("preset", file)
        self.say(f"preset {file.name}")

    # -- the recording ----------------------------------------------------------------------------

    def record(self, stage: Stage):
        x0, y0, w, h = self.region
        return subprocess.Popen([
            "ffmpeg", "-hide_banner", "-loglevel", "warning", "-y",
            "-thread_queue_size", "1024", "-f", "x11grab", "-framerate", "60", "-draw_mouse", "0",
            "-video_size", f"{w}x{h}", "-i", f":{stage.display}+{x0},{y0}",
            "-thread_queue_size", "1024", "-f", "pulse", "-i", f"{SINK}.monitor",
            "-copyts", "-c:v", "h264_nvenc", "-tune", "lossless", "-preset", "p1", "-pix_fmt", "yuv444p",
            "-c:a", "flac", str(self.out / "take.mkv"),
        ], stdin=subprocess.PIPE, stderr=open(self.out / "ffmpeg.log", "w"))

    def streams(self) -> list:
        done = subprocess.run(
            ["ffprobe", "-v", "error", "-show_entries", "stream=index,codec_type,start_time,duration",
             "-of", "json", str(self.out / "take.mkv")],
            capture_output=True, text=True,
        )
        return json.loads(done.stdout or "{}").get("streams", [])

    def loudest(self) -> float:
        """The recording's loudest sample, dB full scale."""
        done = subprocess.run(
            ["ffmpeg", "-hide_banner", "-nostats", "-i", str(self.out / "take.mkv"), "-map", "0:a",
             "-af", "volumedetect", "-f", "null", "-"],
            capture_output=True, text=True,
        )
        for line in done.stderr.splitlines():
            if "max_volume:" in line:
                return float(line.split("max_volume:")[1].split()[0])
        return float("-inf")

    def sheet(self) -> Path:
        """One frame per pointer action, at its end, with its line: the take's contact sheet."""
        from PIL import Image, ImageDraw
        video = next((s for s in self.log["streams"] if s["codec_type"] == "video"), None)
        if video is None:
            return None
        start = float(video["start_time"])
        picks = [a for a in self.log["actions"] if a["verb"] in ("move", "drag", "click", "drag_at", "show_card", "preset", "choose_preset", "play")]
        frames = []
        folder = self.out / "sheet"
        folder.mkdir(exist_ok=True)
        for i, a in enumerate(picks[:24]):
            at = max(0.0, a["end"] - start - 0.05)
            png = folder / f"{i:02d}.png"
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{at:.3f}", "-i", str(self.out / "take.mkv"),
                            "-frames:v", "1", "-vf", "scale=640:-2", str(png)], check=False)
            if png.exists():
                frames.append((png, f"{a['line']}: {a['text']}"[:70]))
        if not frames:
            return None
        cols = 4
        w, h = Image.open(frames[0][0]).size
        sheet = Image.new("RGB", (cols * w, ((len(frames) + cols - 1) // cols) * (h + 22)), (16, 18, 24))
        d = ImageDraw.Draw(sheet)
        for i, (png, label) in enumerate(frames):
            cx, cy = (i % cols) * w, (i // cols) * (h + 22)
            sheet.paste(Image.open(png), (cx, cy + 22))
            d.text((cx + 6, cy + 4), label, fill=(230, 230, 230))
        path = self.out / "sheet.png"
        sheet.save(path)
        return path

    # -- the take ---------------------------------------------------------------------------------

    def run(self) -> int:
        """The take, its log written whatever happens."""
        self.out.mkdir(parents=True, exist_ok=True)
        try:
            return self.play()
        except (TakeFailed, NoStage, TimeoutError, snapshot.NotFound) as failed:
            self.fail(str(failed))
            return 1
        finally:
            (self.out / "log.json").write_text(json.dumps(self.log, indent=1))

    def play(self) -> int:
        from x11 import Display
        (self.out / "timeline.json").write_text(json.dumps(self.log["timeline"], indent=1))
        self.sandbox()
        before = data_listing(self.pids())
        stage = Stage.attach(self.stage_folder, note=self.say)
        try:
            self.start_player(stage)
            x = Display(f":{stage.display}")
            self.open_editor(x)
            ex, ey, _, _ = self.region
            x.on_pointer = lambda t, px, py, down: self.log["pointer"].append([round(t, 4), px - ex, py - ey, down])
            x.move(x.size[0] - 20, x.size[1] - 20)   # off the editor until the first action
            preset = self.meta.get("preset", "Init")
            self.load_preset(preset)
            if self.source and "source_preset" in self.meta:
                file = factory_preset(plugin_id(self.source), self.meta["source_preset"])
                self.cli("preset", file)
                self.say(f"the source's preset {file.name}")
            if "sequence" in self.meta:
                self.cli("loadseq", self.sequence(self.meta["sequence"]))
            if "tempo" in self.meta:
                self.cli("tempo", self.meta["tempo"])
            time.sleep(0.5)
            mine, targets = our_links(self.player_pid)
            self.log["audio"] = {"player_nodes": sorted(mine), "linked_to": sorted(targets)}
            if targets != {SINK}:
                raise TakeFailed(
                    f"the player's sound (pid {self.player_pid}) goes to {sorted(targets) or 'nothing'}, "
                    f"not only {SINK}; output streams: {output_streams()}"
                )
            self.watching = threading.Event()
            watcher = threading.Thread(target=self.watch, daemon=True)
            watcher.start()
            ffmpeg = self.record(stage)
            time.sleep(0.5)
            t0 = time.time()
            self.log["t0"] = t0
            try:
                for beat in self.beats:
                    for timed in beat.actions:
                        if self.stalled:
                            raise TakeFailed("the memory stall passed 20 twice running: the take stopped")
                        due = t0 + timed.start
                        wait = due - time.time()
                        if wait > 0:
                            time.sleep(wait)
                        started = time.time()
                        # An action that only lets time pass ends on the timeline, not its own
                        # start: it takes up any lateness (a glide off to rest before it).
                        ends = due if timed.action.verb in ("listen", "wait") else started
                        entry = self.do(x, timed, ends + timed.duration)
                        entry.update(start=round(started, 4), end=round(time.time(), 4), due=round(due, 4))
                        self.log["actions"].append(entry)
                        self.rest(x, t0, timed)
                end = t0 + timeline.total(self.beats)
                if end > time.time():
                    time.sleep(end - time.time())
            finally:
                try:
                    self.cli("stop")
                except Exception:
                    pass
                ffmpeg.communicate(b"q", timeout=30)
                self.watching.set()
                watcher.join(timeout=2)
        finally:
            stage.stop_services()
        self.log["streams"] = self.streams()
        loudest = self.loudest()
        self.log.setdefault("audio", {})["max_db"] = loudest
        if any(a["verb"] in ("play", "note") for a in self.log["actions"]) and loudest < -60:
            self.fail(f"the recording is silent ({loudest} dB at its loudest) though the script plays")
        after = data_listing(self.pids())
        changed = sorted(set(before.items()) ^ set(after.items()))
        if changed:
            self.fail(f"the take changed {len({c[0] for c in changed})} file(s) in the data folder: {changed[:3]}")
        path = self.sheet()
        late = max((a["start"] - a["due"] for a in self.log["actions"]), default=0)
        self.note(f"take {self.out / 'take.mkv'}: {len(self.log['actions'])} actions, the latest {late * 1000:.0f} ms late")
        if path:
            print(f"LOOK: {path}")
        return 1 if self.log["failures"] else 0
