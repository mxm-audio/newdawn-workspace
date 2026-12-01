# NOTES.md — plugin-videos

The measurements and findings behind `AGENTS.md`'s rules, newest last.

## P0: the capture proved on mxm-mono-01 (2026-12-01)

Spike scripts outside git, in `$MXM_BUILD_ROOT/video/p0/`.

- **Display:** a rootful `Xwayland :78 -noreset -geometry 3840x3000`, fullscreen on a headless
  output of that size. The player on X11 (`WAYLAND_DISPLAY` unset); `XGetImage` and `x11grab` both
  see the GL editor.
- **Frame rate:** the editor draws 60 distinct frames a second while a knob is dragged, about 25
  while only the meter moves, none when idle, with the player's service interval at its default
  (below 25 ms it renders white).
- **Timing:** the knob first moves 36–52 ms (2–3 frames) after the XTEST press; the sound starts
  36 ms after `play`; the output meter moves 52 ms after the sound.
- **Sound:** `PIPEWIRE_NODE=<sink>` puts the player's stream on the null sink alone; one ffmpeg
  records `x11grab` and `-f pulse` with `-copyts`, both on the wall clock (their starts 14–21 ms
  apart).
- **Zoom by hand** through the selector's popup resized the window to exactly 2× within 0.5 s.
- **Hover text:** a pointer resting on a control brings up its description after a moment; whether
  the videos keep it is the owner's call (P5).
- **Focus:** making or reconfiguring the output took the focus to its workspace and once moved the
  owner's monitor from workspace 1 to 4; the owner's `position auto` monitor moved beside an
  output at `10000x0`, sharing an edge, so the output goes at `0x10000`.

## P1: the editor's snapshot (mxm-kit 1823bcb)

- Live on mono-01 at 200 %: every control's rectangle on its control, the readings as the knobs
  show them, a 1 s drag written 14 times, never closer than 50 ms.
- **A knob counts its travel from egui's drag decision**, 6 points after the press: a 100 px drag
  moved Cutoff 0.22, not 0.25. (P0's "the law holds exactly" held because its two drags each lost
  the same 12 px.)

## P2: the capture (2026-12-01)

- **The pickup:** with a 7-point jump straight after the press, the knob counts all of it: two
  drags without the allowance overshot by 0.034 and 0.036 (14 px of 400); with it, both landed
  0.0007 from their targets.
- **egui also calls a press held 0.8 s a drag** (`max_click_duration`), so a slow smooth drag
  lost less than 6 points; the pickup removes the dependence on speed.
- **Settling:** a slider has its value before it is let go, and writes no snapshot after; waiting
  2 s for one made every later action late by 1.6 s. The take waits a quarter second at most.
- **The player's ALSA stream carries no process id of its own**; its PipeWire client does
  (`application.process.id`), which is how the take tells its player from other sessions'.
- **A fresh player's pattern is empty**: the first take recorded −91 dB. A script that plays names
  its sequence, and a silent recording fails the take.
- **The sound follows the editor:** in the mono-01 trial the spectral centroid fell from 2167 Hz to
  152 Hz as Cutoff closed (16.0 kHz → 322 Hz) and rose to 1233 Hz as it opened (→ 8.2 kHz), at
  the logged times.
- **An effect:** fx-delay with mono-01 as its source, `fx add` and `fx editor`, its preset loaded
  with `fx preset`; Feedback 48 → 70 % and Mix 35 → 60 % read exactly in the snapshot.
- **Not yet tried on a plugin:** a selector's option in its menu (long lists through the search
  field), a page tab (`show card` on an editor with several pages), a knob drag in several strokes,
  `drag at` on a drawn surface. mono-01 and fx-delay at 200 % have none of these.
- **The screen:** making and removing the output for each take flickered the owner's screen; the
  stage now goes up once for a stretch (AGENTS.md).

## P3: the draft voice (2026-12-01)

- **Kokoro-82M** (Apache-2.0) through **kokoro-onnx 0.6.1** (MIT), resolved with onnxruntime
  1.32.0, phonemizer 3.6.0, espeakng-loader 0.2.4 and numpy 2.5.5; it needs Python below 3.14, so
  uv runs it on its managed 3.12. The owner allowed the install (2026-12-01: "yes").
- **Model files**, from kokoro-onnx's `model-files-v1.0` release: `kokoro-v1.0.onnx` (325 MB,
  sha256 `7d5df8ec…3636a6c5`) and `voices-v1.0.bin` (28 MB, sha256 `bca610b8…1fbf7d`).
- **Six samples** (af_heart, af_bella, am_michael, am_fenrir, bf_emma, bm_george), 7–9 s each,
  peaks −6 to −1 dB, in `$MXM_BUILD_ROOT/video/voice-samples/`; four threads, under a minute.
- **The owner chose voice 3, `am_michael`** (American, a man), for every draft (2026-12-01).

## P4: the overlay and the timeline (2026-12-01)

- **Remotion 4.0.544** (16 Nov; the newest was a day old, not taken), React 19.2.9; headless
  Chrome (102 MB) downloaded into `overlay/node_modules/.remotion/`. npm held back esbuild's
  install script; its Linux binary comes as a package of its own and works without it.
- **The first render was killed at frame 215** by its own 6 GB scope: Remotion's cache of decoded
  video frames (16 MB each at 2326 × 1680) sizes itself on the machine's memory. Held to 1 GB it
  peaked at 5.6 GB, to 500 MB in an 8 GB scope at 5.3 GB; 1315 frames of each track in about
  2 min 40 s at concurrency 2.
- **The camera at first fitted a card's height**: the cards run the editor's whole height, so the
  UI showed at about 1.26 × its size against the style frame's 1.5 ×. Fitted by its width, top in
  view, it shows at 1.7 ×.
- **A control out of the frame** (Note priority, in the LFO card, while the camera framed Filter)
  left its card's leader line running off the edge; the camera now goes to its card first.
- **A value card shows the reading it started from until the control moves**, and a toggle reads
  On or Off.
- **Sizes for the 23 s trial:** `picture.mp4` 1.5 MB (H.264, CRF 16, mostly still), `overlay.mov`
  160 MB (ProRes 4444 with alpha, about 58 Mb/s), so about 1.3 GB of overlay for three minutes.
- **The timeline:** FCPXML 1.9, every time a whole number of frames at 60; the picture with the
  overlay connected above it, the plugin's sound and the draft lines below, a marker at each beat.
  Its import into Resolve is the owner's to try (nothing of this tool opens a window on their
  screen).
- **Ducking in Resolve** (the owner's two rulings, 2026-12-01): Resolve's scripting API (21.2,
  `/opt/resolve/Developer/Scripting`) adds effects to a clip only (`TimelineItem.AddEffect`), and
  the Ducker is a track effect keyed from another track; it applies a saved Fairlight preset
  (`Project.ApplyFairlightPresetToCurrentTimeline`) but cannot make one. Hence the preset made once
  by hand and applied by the script. Whether Resolve reads FCPXML volume keyframes was found in no
  source; the owner's import tells.

## P5: the first videos (2026-12-01)

- **The browser's search field, empty, has no name or value**, so the snapshot leaves it out; the
  take knows the browser is open by its Close button. **The search keeps the last text typed**:
  the second `choose preset` typed "Rubber bass" after "Acid line" and matched nothing; the take
  now selects the old text (Ctrl+A, BackSpace) first.
- **A 102 s picture was killed at 8 GB** after about 6 minutes, where the 22 s trial peaked at
  5.3 GB: one Remotion process's memory grows with the frames it renders. Rendered in pieces of
  900 frames, each a fresh process, and joined with ffmpeg's concat, copying.
- **Tooltips:** a pointer resting on a control after an action brought up its description (Saw's,
  Cutoff from LFO's). The owner ruled them out; the pointer now glides 40–85 points off to an empty
  card margin, and the re-takes show none. The glide made each `listen` after it start 0.35 s
  late and the action after that too, until a listen was made to end on the timeline.
- **A take saw 51 files change in the data folder** while it ran: bucket-verb's presets, written by
  another session. The take now watches its own plugins' folders alone.
