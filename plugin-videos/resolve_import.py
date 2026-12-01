"""MXM plugin video: a DaVinci Resolve script (Workspace > Scripts > Edit), installed by
`video.py resolve --install-script` into the user's Resolve scripts folder.

It imports the newest plugin video's timeline into the open project (`<video>.ducker.fcpxml`, the
one without volume keyframes), names its audio tracks, adds a track for the owner's recordings,
and applies the Fairlight preset `PRESET`, which carries **Resolve's Ducker on the plugin's track,
keyed from the voice tracks** (the owner, 2026-12-01: "add the Ducker in Resolve too"): the plugin
dips under the draft lines and under the owner's own recordings, wherever they fall. A preset is
made only in Resolve's interface, so the first run without one prints how to make it, once.

Run inside Resolve, where `resolve` is a global (Resolve 21.1+, its own Python). Messages go to
Workspace > Console.
"""
import glob
import os

VIDEOS = "@VIDEOS@"          # filled in at install: $MXM_BUILD_ROOT/video
PRESET = "MXM plugin video"
TRACKS = {1: "plugin sound", 2: "draft voice"}
VOICE = "voice"

STEPS = f"""
One time, so every later import is ducked by Resolve's Ducker:
  1. On the Fairlight page, on track A1 "plugin sound", add the Ducker (Effects Library >
     Audio FX > Fairlight FX > Ducker; drag it onto the track's mixer strip).
  2. In the Ducker, choose A2 "draft voice" and A3 "{VOICE}" as its sources (the voice it
     listens to), and set how far it ducks (about 10 dB, as the timeline file's keyframes).
  3. Fairlight menu > Presets Library > save the current Fairlight configuration as
     "{PRESET}".
Then run this script again on a new video: it applies the preset by itself.
"""


def newest_timeline():
    found = glob.glob(os.path.join(VIDEOS, "*", "*", "*.ducker.fcpxml"))
    return max(found, key=os.path.getmtime) if found else None


def run(resolve):
    project = resolve.GetProjectManager().GetCurrentProject()
    if project is None:
        print("MXM plugin video: open a project first")
        return False
    path = newest_timeline()
    if path is None:
        print(f"MXM plugin video: no timeline in {VIDEOS}: run `video.py resolve <script>` first")
        return False
    name = os.path.basename(path).replace(".ducker.fcpxml", "")
    timeline = project.GetMediaPool().ImportTimelineFromFile(path, {"timelineName": name, "importSourceClips": True})
    if not timeline:
        print(f"MXM plugin video: Resolve did not import {path}")
        return False
    project.SetCurrentTimeline(timeline)
    for index, track in TRACKS.items():
        if index <= timeline.GetTrackCount("audio"):
            timeline.SetTrackName("audio", index, track)
    names = [timeline.GetTrackName("audio", i) for i in range(1, timeline.GetTrackCount("audio") + 1)]
    if VOICE not in names:
        timeline.AddTrack("audio", "mono")
        timeline.SetTrackName("audio", timeline.GetTrackCount("audio"), VOICE)
    print(f"MXM plugin video: imported {name} from {path}")
    if PRESET in (resolve.GetFairlightPresets() or []):
        ok = project.ApplyFairlightPresetToCurrentTimeline(PRESET)
        print(f"MXM plugin video: the Fairlight preset {PRESET!r} {'applied: the plugin ducks under the voice' if ok else 'did NOT apply'}")
        return bool(ok)
    print(f"MXM plugin video: no Fairlight preset {PRESET!r} yet, so nothing ducks the plugin.{STEPS}")
    return False


if "resolve" in globals():
    run(resolve)  # noqa: F821  (Resolve's global)
