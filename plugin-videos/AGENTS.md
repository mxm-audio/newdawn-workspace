# AGENTS.md — plugin-videos

## Purpose

The plugin videos' tool: voiceover overview videos of every plugin, partly automated (the owner,
2026-12-01). A script in Markdown names what to say and what to do; the tool plays it on the real
plugin in MXM Player, unseen, and records the editor and its sound; an overlay drawn with Remotion
shows what moved (spotlight, value card, direction cue); an FCPXML timeline takes it all into
DaVinci Resolve, where the owner records the voiceover and finishes the video. The plan is ops'
`plans/plan-plugin-videos.md` (private); its scripts and style live in ops' `videos/`.

Linux only (Hyprland, Xwayland, XTEST, PipeWire, `systemd-run`), so it lives here beside `vm/` and
`collection-tests/`, not in mxm-tools, which runs on all three platforms.

## Ownership

- `video.py`: the command line (`timeline`, `voice`, `stage up|down|status`, `capture`, `render`,
  `resolve`, and `make`, the four in turn). Its dependencies are pinned in its header: run it with
  `uv run plugin-videos/video.py …`.
- `voice.py`: the draft voice, Kokoro-82M through kokoro-onnx, in its own pinned environment (its
  header), so a capture never loads onnxruntime: `samples` for choosing a voice, `script` for a
  script's lines, each cached by a hash of model, voice, speed and text, with `voice.json`
  giving each line's length.
- `script.py`: the script format, read into beats (its docstring is the reference). **A plain line
  is spoken; a line in square brackets is what happens on camera** (the owner's form,
  2026-12-01: "the most compact way to write scripts, and good for text editors"); lines of text
  that follow each other are one passage, a blank line ends it; front matter, `##` sections and
  comments as in Markdown.
- `timeline.py`: when each beat and action happens.
- `stage.py`: the unseen stage: a headless output, a rootful Xwayland in it, a null sink.
- `capture.py`: one take; `gestures.py`, where the pointer goes for each kind of control;
  `snapshot.py`, the editor's developer snapshot read by the names a script uses; `x11.py`, the X
  display and XTEST.
- `render.py`: a take's camera and overlay, as props for `overlay/`, rendered there; `overlay/`, the
  Remotion project (React; its packages pinned in `package.json`, `node_modules/` ignored, headless
  Chrome downloaded into it by `npx remotion browser ensure`): `Picture` (the take, the camera
  moved) and `Overlay` (spotlight, value card, direction cue, ripples, cursor, text; transparent).
- `resolve.py`: the FCPXML timeline DaVinci Resolve imports, in its two ducked forms;
  `resolve_import.py`, the Resolve script that imports one and applies the Ducker's preset.
- `examples/`: trial scripts, public, for checking the tool (`mono-01-trial.md`,
  `fx-delay-trial.md`). The videos' real scripts are ops'.
- `tests/`: what needs no display (`python3 -m unittest discover -s plugin-videos/tests`).
- `NOTES.md`: the measurements behind the rules below.

Nothing here names a private path, the owner's machine or the brand's private material; the
paths a run needs are arguments or come from `MXM_BUILD_ROOT`.

## Local Contracts

- **Nothing on the owner's screen or speakers.** Every take plays in the stage's private X display
  on a headless output, its sound on the null sink, and checks before it records that the
  player's stream (found by its process, as other sessions' players share its node name) is
  linked to that sink alone.
- **The stage goes up once for a working stretch, and the owner is told before it goes up and
  before it comes down** (the owner, 2026-12-01, after "you keep flicking my screen": each output
  made or removed re-lays out their monitor, which flickers). Never per take, never in a loop.
  Each change to the outputs is guarded: if the focus leaves the owner's monitor, or its workspace
  changes during the change, it is given back at once. The output sits at `0x10000`, sharing no
  edge with the owner's monitor; never workspaces 1 or 2.
- **A plugin is driven through what its editor says** (`MXM_DEV_SPOTS`, mxm-kit's
  `docs/plugin-conventions.md`, *What the editor shows*), at `MXM_EDITOR_ZOOM=200`: every action
  finds its control there, and every drag is checked there after, within two pixels of travel; a
  miss fails the take and names the script's line. A plugin locked on a kit older than mxm-kit
  1823bcb has no snapshot and cannot be filmed.
- **No tooltips in a video: the pointer moves off after each action** (the owner, 2026-12-01:
  "move the pointer off, no tooltips"). Unless the next pointing action is about to start, it
  glides to the nearest spot with nothing under it (`gestures.rest_point`); a `listen` or `wait`
  after it ends on the timeline, taking up the glide's time.
- **A knob drag starts with a pickup** (`gestures.py`): the press, one 7-point jump the way it
  goes, then the stroke. egui counts no travel until a press has moved 6 points or been held
  0.8 s, so a smooth drag lost a distance that depended on its speed; the jump makes it start at
  once, and the knob counts all of it (NOTES.md).
- **Memory:** a take is a screen recording, about 2 GB with its player, and runs in its own
  8 GB scope in `heavy.slice`, the player a capped service there. It refuses to start with less
  than 18 GB available or a memory stall, reports other sessions' heavy jobs, and stops if the
  stall passes 20 on two checks running (the workspace's *Memory on Linux*).
- **The data folder is read, never written:** the take lists its own plugins' folders in
  `~/.local/share/mxm/` before and after and fails if anything changed there (other sessions
  write their plugins' folders meanwhile).
- **The draft voice is for timing only; the owner's own voice is the video's** (the owner,
  2026-12-01). The draft speaks as Kokoro's `am_michael`, the owner's pick of six ("voice 3"). Spoken lines time their beats (`timeline.load_voiced`), so a new line or the
  owner's recording moves the timing and nothing else. Kokoro runs here, nothing leaves the
  machine; its model files are downloaded once into `$MXM_BUILD_ROOT/video/cache/kokoro/`.
- **The plugin's sound ducks under the voice, in the Resolve timeline as in the preview** (the
  owner, 2026-12-01: "You must remember to use ducking on resolve for this", and "add the Ducker
  in Resolve too"), two ways, never both on one timeline:
  - `<script>.fcpxml`, for File > Import > Timeline: volume keyframes on the plugin's clip, 10 dB
    down under every draft line;
  - `<script>.ducker.fcpxml`, no keyframes, for the Resolve script **MXM plugin video**
    (`resolve_import.py`, put in Workspace > Scripts > Edit by `video.py resolve
    --install-script`): it imports the newest such timeline, names the tracks (A1 plugin sound,
    A2 draft voice, A3 voice for the owner's recordings) and applies the Fairlight preset "MXM
    plugin video", which carries Resolve's Ducker on A1 keyed from A2 and A3, so the plugin dips
    under the owner's own lines wherever they fall. The preset is made once, in Resolve's
    interface (no API makes one); without it the script prints how.
  A timeline handed over undecked is not ready.
- **The picture and the overlay are two tracks**, never one burned in: the overlay sits over the
  picture in Resolve, to be switched off or nudged. Both run on one camera, from the props.
- **The camera fits a card by its width, its top in view, never past 0.85 of the 200 % capture**
  (the approved style frame's scale), and goes to a control's card by itself when an action's
  control is out of the frame. The value card goes on the backdrop beside the spotlight where
  there is room, else over the dimmed editor away from it.
- **A render runs in an 8 GB scope, in pieces of 900 frames**, each a fresh Remotion process,
  joined without encoding again, its frame cache held to 500 MB: one process's memory grew with
  the length it rendered (NOTES.md).
- **Remotion's licence** is free for individuals and companies of up to three people; a larger
  company needs its company licence.
- **Look before reporting:** a take ends with `sheet.png`, one frame per action, printed as
  `LOOK:`; it also fails a take whose script plays but whose recording is silent.

## Work Guidance

- A video's folder is `$MXM_BUILD_ROOT/video/<plugin>/<script>/`: `voice/` (the draft lines and
  `voice.json`), `take/` (`take.mkv`, `log.json`, `timeline.json`, `sheet.png`, the sandbox),
  `render/` (`picture.mp4`, `overlay.mov`, `audio.wav`, the props, `sheet.png`, and
  `preview.mp4`: everything with the draft voice, the plugin dipping under each line;
  `video.py preview` remakes it without rendering again)
  and `<script>.fcpxml`. Speak the lines before the take, so the take runs to their timing. The owner's recordings and the finished videos go in
  `plugin-videos/media/`, which git ignores.
- An effect's script names its `source:` instrument and, if it likes, its `source_preset:`; pass
  both bundles with `--plugin` (default: the installed `~/.clap/<name>.clap`).
- `[choose preset <name>]` picks a preset as a person would, through the editor's browser: the
  name in the app bar clicked, the old search text selected and typed over, Enter (which loads the
  first match and closes), checked by the name the bar shows after. `[preset <name>]` loads one at
  once, unseen. The render pulls the camera back to the whole editor for the browser.
- A fresh player has an empty pattern: a script that plays names a `sequence:` (a `.mid`, relative
  to the script).

## Verification

```bash
python3 -m unittest discover -s plugin-videos/tests
uv run plugin-videos/video.py timeline plugin-videos/examples/mono-01-trial.md
# With the owner told, the stage up:
uv run plugin-videos/video.py capture plugin-videos/examples/mono-01-trial.md --player <dir> --plugin <mono-01.clap>
```

Read the take's `sheet.png`; `log.json`'s `failures` must be empty.

## Child DOX Index

None.
