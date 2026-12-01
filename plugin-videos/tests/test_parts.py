"""The parts of the tool that need no display: the script, the timeline, the gestures, the snapshot's
search. `python3 -m unittest discover -s plugin-videos/tests`."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import gestures  # noqa: E402
import script  # noqa: E402
import snapshot  # noqa: E402
import timeline  # noqa: E402

SCRIPT = """---
plugin: mxm-mono-01   # the plugin
title: MXM Mono 01
preset: Init
sequence: bass-120.mid
tempo: 120
---

<!-- A comment
over two lines. -->
## What it is
MXM Mono 01 is a monophonic synth for basses and leads.

[show whole] [play]

## The filter
[focus card Filter]

Everything starts
with the filter.
[move to cutoff]

Turn the cutoff down and the line gets darker.
[drag cutoff to 0.25 over 2s showing filter response]
[click Note priority cell Retrigger]
[click LFO shape cell 2]
[click Shape option Square]
[drag at 10,20 to 30.5,40 over 1.5s]
[note C3 for 2]
[choose preset Acid line]
[listen 3s]
"""


class ScriptTests(unittest.TestCase):
    def test_a_script_reads_into_beats_with_their_actions(self):
        s = script.parse(SCRIPT)
        self.assertEqual(s.meta["plugin"], "mxm-mono-01")
        self.assertEqual(s.meta["tempo"], "120")
        self.assertEqual([b.narration[:10] for b in s.beats], ["MXM Mono 0", "", "Everything", "Turn the c"])
        self.assertEqual(s.beats[2].narration, "Everything starts with the filter.")   # one passage, wrapped
        self.assertEqual(next(a for a in s.beats[3].actions if a.verb == "choose_preset").args, {"name": "Acid line"})
        self.assertEqual([a.verb for a in s.beats[0].actions], ["show_whole", "play"])
        self.assertEqual([a.verb for a in s.beats[1].actions], ["focus_card"])
        drag = s.beats[3].actions[0]
        self.assertEqual(drag.verb, "drag")
        self.assertEqual(drag.args, {"control": "cutoff", "how": "to", "amount": 0.25, "seconds": 2.0, "showing": "filter response"})
        clicks = [a.args for a in s.beats[3].actions if a.verb == "click"]
        self.assertEqual(clicks, [
            {"control": "Note priority", "cell": "Retrigger"},
            {"control": "LFO shape", "cell": "2"},
            {"control": "Shape", "option": "Square"},
        ])
        at = next(a for a in s.beats[3].actions if a.verb == "drag_at")
        self.assertEqual((at.args["x1"], at.args["y1"], at.args["seconds"]), (30.5, 40.0, 1.5))
        note = next(a for a in s.beats[3].actions if a.verb == "note")
        self.assertEqual(note.args, {"key": "C3", "beats": 2.0})

    def test_an_unknown_action_or_a_target_off_the_range_names_its_line(self):
        with self.assertRaisesRegex(script.ScriptError, "line 4"):
            script.parse("---\nplugin: x\n---\n[twist cutoff]\n")
        with self.assertRaisesRegex(script.ScriptError, "0 to 1"):
            script.parse("---\nplugin: x\n---\n[drag cutoff to 1.5 over 2s]\n")
        with self.assertRaisesRegex(script.ScriptError, "plugin"):
            script.parse("---\ntitle: x\n---\n[play]\n")

    def test_names_compare_without_words_or_case(self):
        self.assertEqual(script.plain("Filter response"), script.plain("FilterResponse"))
        self.assertEqual(script.plain("LFO rate"), "lforate")


class TimelineTests(unittest.TestCase):
    def test_a_beat_lasts_its_narration_or_its_actions_whichever_is_longer(self):
        s = script.parse(SCRIPT)
        beats = timeline.build(s)
        self.assertAlmostEqual(beats[0].start, timeline.LEAD)
        for before, after in zip(beats, beats[1:]):
            self.assertAlmostEqual(after.start, before.start + before.duration)
        # The fourth beat: its actions outlast its eight words.
        fourth = beats[3]
        acts = sum(t.duration for t in fourth.actions)
        self.assertGreater(acts, fourth.narration)
        self.assertAlmostEqual(fourth.duration, acts + timeline.GAP)
        # A note for two beats at 120 is a second.
        note = next(t for t in fourth.actions if t.action.verb == "note")
        self.assertAlmostEqual(note.duration, 1.0)

    def test_a_spoken_line_replaces_the_estimate(self):
        s = script.parse(SCRIPT)
        line = s.beats[0].narration
        estimated = timeline.build(s)[0]
        voiced = timeline.build(s, voiced={line: 9.0})[0]
        self.assertAlmostEqual(voiced.narration, 9.0)
        self.assertAlmostEqual(voiced.duration, 9.0 + timeline.GAP)
        self.assertLess(estimated.narration, 9.0)


KNOB = {"key": "cutoff", "kind": "knob", "value": 0.9457, "rect": [902.28, 218.94, 942.28, 258.94]}
EDITOR = gestures.Editor(x=757, y=660, ppp=2.0, screen_w=3840, screen_h=3000)


class GestureTests(unittest.TestCase):
    def test_a_knob_drags_by_its_travel_after_a_pickup_the_way_it_goes(self):
        strokes = gestures.knob_strokes(KNOB, 0.25, EDITOR)
        self.assertEqual(len(strokes), 1)
        s = strokes[0]
        cx, cy = EDITOR.pixel(gestures.centre(KNOB["rect"]))
        self.assertEqual(s.press, (cx, cy))
        # Down, since the value falls; the pickup past egui's click distance.
        self.assertEqual(s.pickup, (cx, cy + round(gestures.PICKUP * 2)))
        counted = gestures.PICKUP_COUNTED * 2
        self.assertAlmostEqual(s.release[1] - s.pickup[1] + counted, (0.9457 - 0.25) * gestures.DRAG_TRAVEL * 2, delta=1)

    def test_a_knob_drag_the_screen_cuts_short_goes_in_strokes(self):
        low = gestures.Editor(x=0, y=2700, ppp=2.0, screen_w=3840, screen_h=3000)
        knob = {**KNOB, "value": 1.0, "rect": [10, 10, 50, 50]}
        strokes = gestures.knob_strokes(knob, 0.0, low)
        self.assertGreater(len(strokes), 1)
        counted = sum(s.release[1] - s.pickup[1] + gestures.PICKUP_COUNTED * 2 for s in strokes)
        self.assertAlmostEqual(counted, gestures.DRAG_TRAVEL * 2, delta=len(strokes))
        for s in strokes:
            self.assertLessEqual(s.release[1], 3000 - gestures.MARGIN)

    def test_a_slider_is_pressed_on_its_thumb_and_released_at_the_target(self):
        slider = {"key": "level", "kind": "slider", "value": 0.5, "rect": [100, 10, 200, 30]}
        s = gestures.slider_stroke(slider, 0.75, EDITOR)
        self.assertEqual(s.press, EDITOR.pixel((150, 20)))
        self.assertEqual(s.release, EDITOR.pixel((175, 20)))
        fader = {"key": "a", "kind": "slider-vertical", "value": 0.0, "rect": [0, 100, 20, 200]}
        s = gestures.slider_stroke(fader, 1.0, EDITOR)
        self.assertEqual(s.press, EDITOR.pixel((10, 200)))
        self.assertEqual(s.release, EDITOR.pixel((10, 100)))

    def test_a_cell_is_found_by_its_number_or_its_label(self):
        seg = {"key": "mode", "cells": [
            {"label": "Legato", "rect": [0, 0, 10, 10]},
            {"label": "Retrigger", "rect": [10, 0, 20, 10]},
        ], "rect": [0, 0, 20, 10]}
        self.assertEqual(gestures.cell_point(seg, "2"), (15, 5))
        self.assertEqual(gestures.cell_point(seg, "retrigger"), (15, 5))
        with self.assertRaises(ValueError):
            gestures.cell_point(seg, "Gate")

    def test_a_path_eases_to_its_end_one_point_a_frame(self):
        points = gestures.path((0, 0), (0, 100), 1.0)
        self.assertEqual(len(points), 60)
        self.assertEqual(points[-1], (1.0, (0, 100)))
        steps = [b[1][1] - a[1][1] for a, b in zip(points, points[1:])]
        self.assertLess(steps[0], steps[29])


SNAP = {
    "controls": [
        {"key": "cutoff", "name": "Cutoff", "kind": "knob", "value": 0.5, "reading": "1 kHz", "rect": [0, 0, 1, 1], "cells": []},
        {"key": "vcasource", "name": "VCA source", "kind": "segmented", "rect": [0, 0, 1, 1], "cells": []},
    ],
    "pages": [{"label": "Tone", "shown": True, "cards": [{"key": 3, "title": "Filter", "rect": [0, 0, 9, 9]}]}],
    "leaves": [{"card": 3, "key": "FilterResponse", "rect": [1, 1, 5, 5]}],
    "widgets": [{"role": "Button", "label": "Save preset", "rect": [0, 0, 4, 4]}],
}


class SnapshotTests(unittest.TestCase):
    def test_a_script_finds_controls_cards_displays_and_widgets_by_their_names(self):
        self.assertEqual(snapshot.control(SNAP, "VCA source")["key"], "vcasource")
        self.assertEqual(snapshot.control(SNAP, "cutoff")["kind"], "knob")
        self.assertEqual(snapshot.card(SNAP, "filter")[0]["key"], 3)
        self.assertEqual(snapshot.leaf(SNAP, "filter response")["key"], "FilterResponse")
        self.assertEqual(snapshot.widget(SNAP, "save preset")["role"], "Button")
        with self.assertRaises(snapshot.NotFound):
            snapshot.control(SNAP, "resonance")


class DuckTests(unittest.TestCase):
    def test_the_plugin_ducks_under_each_line_and_comes_back_after(self):
        import resolve
        keys = resolve.duck_keyframes([(2.0, 1.0), (10.0, 2.0)])
        self.assertEqual(keys[0], (0, 0.0))
        at = dict(keys)
        down = resolve.frames(2.0)
        self.assertEqual(at[down], resolve.DUCK_DB)                       # ducked as the line starts
        self.assertEqual(at[resolve.frames(2.0 - resolve.DUCK_DOWN)], 0.0)  # level just before
        self.assertEqual(at[resolve.frames(3.0 + resolve.DUCK_UP)], 0.0)    # back after it
        self.assertEqual(at[resolve.frames(12.0)], resolve.DUCK_DB)       # the second line's end
        frames_ = [f for f, _ in keys]
        self.assertEqual(frames_, sorted(set(frames_)))

    def test_lines_close_together_duck_once(self):
        import resolve
        self.assertEqual(len(resolve.duck_spans([(2.0, 1.0), (3.3, 1.0)])), 1)
        self.assertEqual(len(resolve.duck_spans([(2.0, 1.0), (5.0, 1.0)])), 2)


class ResolveScriptTests(unittest.TestCase):
    """`resolve_import.run` against a stand-in for Resolve's API: the calls it makes, in order."""

    class Timeline:
        def __init__(self):
            self.tracks = ["", ""]
        def GetTrackCount(self, kind): return len(self.tracks)
        def SetTrackName(self, kind, i, name): self.tracks[i - 1] = name; return True
        def GetTrackName(self, kind, i): return self.tracks[i - 1]
        def AddTrack(self, kind, sub): self.tracks.append(""); return True

    def resolve(self, presets):
        test = self
        timeline = self.Timeline()
        applied = []
        class Pool:
            def ImportTimelineFromFile(self, path, options): test.imported = (path, options); return timeline
        class Project:
            def GetMediaPool(self): return Pool()
            def SetCurrentTimeline(self, t): return True
            def ApplyFairlightPresetToCurrentTimeline(self, name): applied.append(name); return True
        class Manager:
            def GetCurrentProject(self): return Project()
        class Resolve:
            def GetProjectManager(self): return Manager()
            def GetFairlightPresets(self): return presets
        return Resolve(), timeline, applied

    def test_it_imports_the_newest_ducker_timeline_names_the_tracks_and_applies_the_preset(self):
        import tempfile, time, resolve_import
        with tempfile.TemporaryDirectory() as videos:
            for n, name in enumerate(["a", "b"]):
                folder = Path(videos) / "mxm-x" / name
                folder.mkdir(parents=True)
                (folder / f"{name}.ducker.fcpxml").write_text("<fcpxml/>")
                (folder / f"{name}.fcpxml").write_text("<fcpxml/>")
                time.sleep(0.02)
            resolve_import.VIDEOS = videos
            r, timeline, applied = self.resolve([resolve_import.PRESET])
            self.assertTrue(resolve_import.run(r))
            self.assertTrue(self.imported[0].endswith("b.ducker.fcpxml"))
            self.assertEqual(timeline.tracks, ["plugin sound", "draft voice", "voice"])
            self.assertEqual(applied, [resolve_import.PRESET])
            r, timeline, applied = self.resolve([])
            self.assertFalse(resolve_import.run(r))   # no preset yet: the steps are printed
            self.assertEqual(applied, [])


if __name__ == "__main__":
    unittest.main()
