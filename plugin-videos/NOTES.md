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
