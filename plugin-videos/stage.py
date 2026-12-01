"""Where takes play, unseen: a headless Hyprland output, a rootful Xwayland inside it, a PipeWire
null sink. **Brought up once for a working stretch and taken down after it** (`video.py stage up`,
`stage down`), never per take: every output made or removed re-lays out the owner's monitor, which
flickers their screen (the owner, 2026-12-01: "you keep flicking my screen"; their ruling: one
stage for a stretch, and they are told before it goes up and before it comes down). A take
attaches to the stage (`Stage.attach`) and starts and stops only its own player.

Found in P0 (NOTES.md): making or reconfiguring an output can take the focus to its workspace, and
once moved the owner's monitor from workspace 1 to 4, so each change is guarded and what it took is
given back; an output beside the owner's `position auto` monitor shares an edge the pointer can
cross, so it goes at `0x10000`.
"""
import json
import os
import signal
import subprocess
import time
from contextlib import contextmanager
from pathlib import Path

OUTPUT = "MXMVIDEO"
WIDTH, HEIGHT = 3840, 3000
SINK = "mxm_video"


def run(*args, check=True) -> str:
    done = subprocess.run(args, capture_output=True, text=True)
    if check and done.returncode != 0:
        raise RuntimeError(f"{' '.join(args)}: {done.stderr.strip() or done.stdout.strip()}")
    return done.stdout


def monitors() -> list:
    return json.loads(run("hyprctl", "monitors", "-j"))


def clients() -> list:
    return json.loads(run("hyprctl", "clients", "-j"))


def dispatch(lua: str):
    run("hyprctl", "dispatch", lua)


def _interrupt(*_):
    raise KeyboardInterrupt


class NoStage(RuntimeError):
    pass


class Stage:
    def __init__(self, folder: Path, note=print):
        self.folder = Path(folder)
        self.note = note
        self.workspace = None
        self.display = None
        self.xwayland = None
        self.sink_module = None
        self.output_made = False
        self.units = []

    @property
    def state(self) -> Path:
        return self.folder / "stage.json"

    # -- the owner's focus ----------------------------------------------------------------------

    @staticmethod
    def focus_now():
        m = next(m for m in monitors() if m["focused"])
        return m["name"], m["activeWorkspace"]["id"]

    @contextmanager
    def guard(self, what: str):
        """Does a change to the outputs, then gives back what it took: the focus, if it left the
        owner's monitor, and that monitor's workspace, if it changed during the change. Only what
        changed in those moments is ours; where the owner went before or after is theirs."""
        name, ws = self.focus_now()
        yield
        time.sleep(0.5)
        by_name = {m["name"]: m for m in monitors()}
        if name in by_name and not by_name[name]["focused"]:
            dispatch(f'hl.dsp.focus({{ monitor = "{name}" }})')
            time.sleep(0.3)
            self.note(f"{what}: focus given back to {name}")
        now = {m["name"]: m for m in monitors()}.get(name)
        if now and now["activeWorkspace"]["id"] != ws:
            dispatch(f"hl.dsp.focus({{ workspace = {ws} }})")
            time.sleep(0.3)
            self.note(f"{what}: workspace {ws} given back to {name}")

    # -- up, once for a stretch -------------------------------------------------------------------

    def up(self):
        if self.state.exists() or any(m["name"] == OUTPUT for m in monitors()):
            raise RuntimeError(f"a stage is up already ({self.state}); `stage down` first")
        if SINK in run("pactl", "list", "short", "sinks"):
            raise RuntimeError(f"a sink {SINK} exists, left behind: unload it first")
        self.folder.mkdir(parents=True, exist_ok=True)
        signal.signal(signal.SIGTERM, _interrupt)
        try:
            self._up()
        except BaseException:
            self.down()
            raise
        self.save()

    def _up(self):
        with self.guard("the headless output"):
            run("hyprctl", "output", "create", "headless", OUTPUT)
            self.output_made = True
            time.sleep(0.5)
            run("hyprctl", "eval", f'hl.monitor({{ output = "{OUTPUT}", mode = "{WIDTH}x{HEIGHT}@60", position = "0x10000", scale = 1 }})')
        ours = [m for m in monitors() if m["name"] == OUTPUT][0]
        self.workspace = ours["activeWorkspace"]["id"]
        if self.workspace < 10:
            raise RuntimeError(f"the headless output came up on workspace {self.workspace}; refusing to use it")
        self.note(f"{OUTPUT} {WIDTH}x{HEIGHT} on workspace {self.workspace}")

        self.display = next(n for n in range(78, 99) if not Path(f"/tmp/.X11-unix/X{n}").exists())
        log = self.folder / "xwayland.log"
        with self.guard("Xwayland"):
            dispatch(
                f"hl.dsp.exec_cmd(\"sh -c 'exec Xwayland :{self.display} -noreset -geometry {WIDTH}x{HEIGHT} > {log} 2>&1'\", "
                f'{{ workspace = "{self.workspace} silent" }})'
            )
        title = f"Xwayland on :{self.display}"
        deadline = time.monotonic() + 10
        window = None
        while window is None:
            window = next((c for c in clients() if c["title"] == title), None)
            if window is None:
                if time.monotonic() > deadline:
                    raise RuntimeError(f"{title} did not open")
                time.sleep(0.2)
        self.xwayland = window["pid"]
        with self.guard("Xwayland fullscreen"):
            dispatch(f'hl.dsp.window.fullscreen({{ window = "address:{window["address"]}" }})')
        self.note(f"Xwayland :{self.display} (pid {self.xwayland}) fullscreen")

        self.sink_module = run(
            "pactl", "load-module", "module-null-sink", f"sink_name={SINK}",
            "sink_properties=device.description=mxm-video",
        ).strip()
        self.note(f"null sink {SINK} (module {self.sink_module})")

    def save(self):
        self.state.write_text(json.dumps({
            "output": OUTPUT, "workspace": self.workspace, "display": self.display,
            "xwayland": self.xwayland, "sink_module": self.sink_module, "since": time.time(),
        }, indent=1) + "\n")

    # -- a take attaches ---------------------------------------------------------------------------

    @classmethod
    def attach(cls, folder: Path, note=print) -> "Stage":
        """The stage `stage up` left, checked live: its output, its X server and its sink."""
        stage = cls(folder, note)
        if not stage.state.exists():
            raise NoStage("no stage is up: `video.py stage up` first (it flickers the owner's screen once: tell them)")
        s = json.loads(stage.state.read_text())
        stage.workspace, stage.display = s["workspace"], s["display"]
        stage.xwayland, stage.sink_module = s["xwayland"], s["sink_module"]
        stage.output_made = True
        problems = []
        if not any(m["name"] == OUTPUT for m in monitors()):
            problems.append(f"the output {OUTPUT} is gone")
        if not Path(f"/proc/{stage.xwayland}").exists():
            problems.append(f"Xwayland :{stage.display} is gone")
        if SINK not in run("pactl", "list", "short", "sinks"):
            problems.append(f"the sink {SINK} is gone")
        if problems:
            raise NoStage(f"the stage in {stage.state} is broken ({'; '.join(problems)}): `stage down`, then `stage up`")
        return stage

    def service(self, unit: str, argv: list, env: dict, memory: str = "6G", log: Path | None = None):
        """Starts `argv` as a user service in heavy.slice, on this display, its sound to the sink."""
        log = log or self.folder / f"{unit}.log"
        run("systemctl", "--user", "reset-failed", unit, check=False)
        settings = [f"{k}={v}" for k, v in env.items()]
        run(
            "systemd-run", "--user", f"--unit={unit}", "--slice=heavy.slice",
            "-p", f"MemoryMax={memory}", "-p", "MemorySwapMax=0",
            f"--working-directory={self.folder}",
            "-p", f"StandardOutput=file:{log}", "-p", f"StandardError=file:{log}",
            "--", "/usr/bin/env", "-u", "WAYLAND_DISPLAY",
            f"DISPLAY=:{self.display}", f"PIPEWIRE_NODE={SINK}", *settings, *argv,
        )
        self.units.append(unit)
        return unit

    def main_pid(self, unit: str) -> int:
        return int(run("systemctl", "--user", "show", "-p", "MainPID", "--value", unit).strip() or 0)

    def stop_services(self):
        for unit in reversed(self.units):
            run("systemctl", "--user", "stop", unit, check=False)
            run("systemctl", "--user", "reset-failed", unit, check=False)
        self.units = []

    # -- down, at the stretch's end ----------------------------------------------------------------

    def down(self):
        """Everything the stage made, whatever is left of it: from `up`, or from its state file."""
        if self.state.exists() and self.display is None:
            s = json.loads(self.state.read_text())
            self.display, self.xwayland, self.sink_module = s["display"], s["xwayland"], s["sink_module"]
            self.output_made = True
        self.stop_services()
        for unit in run("systemctl", "--user", "list-units", "mxmvideo-*", "--no-legend", "--plain", check=False).split():
            if unit.startswith("mxmvideo-") and unit.endswith(".service"):
                run("systemctl", "--user", "stop", unit, check=False)
        if self.xwayland:
            try:
                os.kill(self.xwayland, signal.SIGTERM)
            except ProcessLookupError:
                pass
            for _ in range(30):
                if not Path(f"/proc/{self.xwayland}").exists():
                    break
                time.sleep(0.1)
            self.xwayland = None
        if self.output_made or any(m["name"] == OUTPUT for m in monitors()):
            with self.guard("removing the output"):
                run("hyprctl", "output", "remove", OUTPUT, check=False)
            self.output_made = False
        if self.sink_module:
            run("pactl", "unload-module", str(self.sink_module), check=False)
            self.sink_module = None
        self.state.unlink(missing_ok=True)
        self.note("stage down")
