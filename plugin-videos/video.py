# /// script
# requires-python = ">=3.12"
# dependencies = ["python-xlib==0.33", "pillow==13.0.0"]
# ///
"""The plugin videos' tool (`plugin-videos/AGENTS.md`). Linux only.

    uv run plugin-videos/video.py timeline <script.md>
    uv run plugin-videos/video.py stage up|down|status
    uv run plugin-videos/video.py capture <script.md> --player <dir> [--plugin <bundle>]… [--out <dir>]

`timeline` prints when each beat and action happens, with no display. `stage up` makes the unseen
stage for a working stretch and `stage down` removes it: **each flickers the owner's screen once,
so tell them before either** (their ruling, 2026-12-01). `capture` plays the script on the real
plugin on that stage and records it (`capture.py`). `voice`, `render` and `resolve` follow in the
plan's P3 and P4.
"""
import argparse
import os
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import script as scripts  # noqa: E402
import timeline  # noqa: E402


def default_out(script_path: Path, plugin: str) -> Path:
    root = os.environ.get("MXM_BUILD_ROOT")
    if not root:
        raise SystemExit("MXM_BUILD_ROOT is not set: pass --out")
    return Path(root) / "video" / plugin / script_path.stem / "take"


def stage_folder() -> Path:
    root = os.environ.get("MXM_BUILD_ROOT")
    if not root:
        raise SystemExit("MXM_BUILD_ROOT is not set")
    return Path(root) / "video" / "stage"


def cmd_stage(args):
    from stage import NoStage, Stage
    folder = stage_folder()
    if args.what == "up":
        Stage(folder).up()
        print(f"stage up: {folder / 'stage.json'}")
    elif args.what == "down":
        Stage(folder).down()
    else:
        try:
            s = Stage.attach(folder)
            print(f"stage up: Xwayland :{s.display} on workspace {s.workspace}, sink module {s.sink_module}")
        except NoStage as why:
            print(why)


def cmd_timeline(args):
    s = scripts.load(args.script)
    beats = timeline.build(s)
    for b in beats:
        head = f"{b.start:7.2f}  {b.duration:5.2f}s  "
        print(head + (f"> {b.beat.narration}" if b.beat.narration else "(no narration)") + f"   [{b.beat.section}]")
        for t in b.actions:
            print(f"{t.start:7.2f}  {t.duration:5.2f}s      - {t.action.text}")
    print(f"total {timeline.total(beats):.2f} s")


def cmd_capture(args):
    import capture
    s = scripts.load(args.script)
    plugin = s.meta["plugin"]
    names = [plugin] + ([s.meta["source"]] if "source" in s.meta else [])
    plugins = [Path(p) for p in args.plugin] or [Path.home() / ".clap" / f"{n}.clap" for n in names]
    for p in plugins:
        if not p.exists():
            raise SystemExit(f"no bundle {p}")
    out = Path(args.out) if args.out else default_out(Path(args.script), plugin)
    from stage import NoStage, Stage
    try:
        Stage.attach(stage_folder())
    except NoStage as why:
        raise SystemExit(str(why))
    if not args.in_scope and (jobs := capture.heavy_jobs()):
        print(f"beside {len(jobs)} heavy process(es) of other sessions: {jobs[0][:90]}", flush=True)
    while (why := capture.memory_ok()) is not None:
        if not args.wait:
            raise SystemExit(f"not now: {why} (the workspace's *Memory on Linux*; --wait waits)")
        print(f"waiting: {why}", flush=True)
        time.sleep(60)
    if not args.in_scope:
        # The take runs in its own memory-capped scope in heavy.slice; the player is a service
        # there of its own.
        argv = [
            "systemd-run", "--user", "--scope", "--quiet", "--slice=heavy.slice",
            "-p", "MemoryMax=8G", "-p", "MemorySwapMax=0", "--",
            sys.executable, str(Path(__file__).resolve()), "capture", str(Path(args.script).resolve()),
            "--player", str(Path(args.player).resolve()), "--out", str(out.resolve()), "--in-scope",
        ] + [a for p in plugins for a in ("--plugin", str(p.resolve()))]
        raise SystemExit(subprocess.call(argv))
    take = capture.Take(args.script, Path(args.player), plugins, out, stage_folder(), note=lambda m: print(m, flush=True))
    raise SystemExit(take.run())


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="command", required=True)
    p = sub.add_parser("timeline", help="when each beat and action happens")
    p.add_argument("script")
    p.set_defaults(run=cmd_timeline)
    p = sub.add_parser("stage", help="the unseen stage takes play on: up for a stretch, then down")
    p.add_argument("what", choices=["up", "down", "status"])
    p.set_defaults(run=cmd_stage)
    p = sub.add_parser("capture", help="one take of a script, unseen")
    p.add_argument("script")
    p.add_argument("--player", required=True, help="a folder holding mxm-player and mxm-cli")
    p.add_argument("--plugin", action="append", default=[], help="a bundle (.clap); default ~/.clap/<plugin>.clap")
    p.add_argument("--out", help="the take's folder; default $MXM_BUILD_ROOT/video/<plugin>/<script>/take")
    p.add_argument("--wait", action="store_true", help="wait for memory to allow the take rather than refuse")
    p.add_argument("--in-scope", action="store_true", help=argparse.SUPPRESS)
    p.set_defaults(run=cmd_capture)
    args = parser.parse_args()
    try:
        args.run(args)
    except scripts.ScriptError as error:
        raise SystemExit(f"{args.script}: {error}")


if __name__ == "__main__":
    main()
