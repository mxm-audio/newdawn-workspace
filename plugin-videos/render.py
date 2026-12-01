"""A take's overlay and camera, drawn with Remotion (`overlay/`), from its log.

Out, in the video's `render/` folder beside `take/`:
- `picture.mp4`: the take on the backdrop with the camera's eased moves, nothing over it (H.264);
- `overlay.mov`: the spotlight, value cards, direction cues, press ripples, drawn cursor and text,
  on the same camera, transparent (ProRes 4444 with alpha), so in Resolve it sits on its own
  track, to be switched off or nudged;
- `audio.wav`: the plugin's sound, on the picture's clock;
- `preview.mp4`: all of it with the draft voice, the plugin dipping under each line, for watching; `sheet.png`, a frame from each moment the
  overlay shows something (printed as `LOOK:`).

Every time in the props is seconds from the picture's first frame: the take's log keeps the wall
clock, and the recording's video stream starts at `start_time` on the same clock (`-copyts`).
"""
import json
import shutil
import subprocess
from pathlib import Path

HERE = Path(__file__).resolve().parent
OVERLAY = HERE / "overlay"
FPS = 60
WIDTH, HEIGHT = 1920, 1080

# The approved style frame's measures (ops' plan, 2026-12-01): accent, backdrop, how dark the dim.
STYLE = {"accent": "#52c9de", "backdrop": "#0b0d12", "dim": 0.62, "font": "Inter"}
# Where the camera fits what it frames: the whole editor in the whole frame; a card on the left two
# thirds, leaving the right for the value card; never past this scale of the 200 % capture.
WHOLE = (60, 60, WIDTH - 60, HEIGHT - 60)
CARD = (60, 60, 1260, HEIGHT - 60)
MAX_SCALE = 0.85
MOVE = 0.8
# How long a spotlight and a card stay after their action, seconds.
LINGER = 0.9
CARD_LINGER = 1.2


def ffprobe(path: Path, entries: str, stream: str = "v") -> dict:
    done = subprocess.run(
        ["ffprobe", "-v", "error", "-select_streams", stream, "-count_packets",
         "-show_entries", f"stream={entries}", "-of", "json", str(path)],
        capture_output=True, text=True, check=True,
    )
    return json.loads(done.stdout)["streams"][0]


def fit(rect, region, max_scale=MAX_SCALE, whole=True):
    """The camera that fits `rect` (capture px) inside `region` (frame px), centred. A card
    (`whole=False`) is fitted by its width, its top kept in view: the cards run the editor's
    whole height, and fitting that made the controls small (2026-12-01)."""
    rw, rh = rect[2] - rect[0], rect[3] - rect[1]
    gw, gh = region[2] - region[0], region[3] - region[1]
    s = min(gw / rw, gh / rh, max_scale) if whole else min(gw / rw, max_scale)
    cx, cy = (rect[0] + rect[2]) / 2, (rect[1] + rect[3]) / 2
    gx, gy = (region[0] + region[2]) / 2, (region[1] + region[3]) / 2
    ty = gy - cy * s if rh * s <= gh else region[1] - rect[1] * s
    return {"scale": round(s, 5), "tx": round(gx - cx * s, 2), "ty": round(ty, 2)}


def view_of(camera, at):
    """The camera's view once every key before `at` has finished."""
    view = camera[0]
    for k in camera:
        if k["t"] <= at:
            view = k
    return view


def in_frame(view, r, margin=40):
    x0, y0 = r[0] * view["scale"] + view["tx"], r[1] * view["scale"] + view["ty"]
    x1, y1 = r[2] * view["scale"] + view["tx"], r[3] * view["scale"] + view["ty"]
    return x0 >= margin and y0 >= margin and x1 <= WIDTH - margin and y1 <= HEIGHT - margin


def card_rect(snap, card_key):
    for page in snap.get("pages") or []:
        for c in page["cards"]:
            if c["key"] == card_key and "rect" in c:
                return c["rect"]
    for c in snap.get("bar_cards") or []:
        if c["key"] == card_key:
            return c["rect"]
    return None


def px(rect, ppp):
    return [round(v * ppp, 2) for v in rect]


def layout_at(log, wall):
    """The editor's layout as it stood at `wall`: the last whole snapshot logged before it."""
    snap = log["layouts"][0]["snapshot"]
    for entry in log["layouts"]:
        if entry["t"] <= wall:
            snap = entry["snapshot"]
    return snap


def column(snap, key, rect):
    """A control with its name and reading: the layout leaf that draws it (`Knob("cutoff", …)`),
    else its own rectangle."""
    best = None
    for leaf in snap.get("leaves") or []:
        r = leaf["rect"]
        if f'"{key}"' in leaf["key"] and r[0] <= rect[0] + 1 and r[1] <= rect[1] + 1 and r[2] >= rect[2] - 1 and r[3] >= rect[3] - 1:
            if best is None or (r[2] - r[0]) * (r[3] - r[1]) < (best[2] - best[0]) * (best[3] - best[1]):
                best = r
    return best or rect


def control_named(snap, key):
    return next((c for c in snap.get("controls") or [] if c["key"] == key), None)


def props(take: Path, source_name: str) -> dict:
    log = json.loads((take / "log.json").read_text())
    video = next(s for s in log["streams"] if s["codec_type"] == "video")
    zero = float(video["start_time"])
    ppp = log["editor"]["pixels_per_point"]
    W, H = log["editor"]["width"], log["editor"]["height"]
    t = lambda wall: round(wall - zero, 4)  # noqa: E731

    camera = [{"t": 0.0, "seconds": 0.0, **fit((0, 0, W, H), WHOLE)}]
    spots, cards, cues, texts = [], [], [], []
    beats = log["timeline"]
    t0 = log["t0"]
    last_end = None
    for a in log["actions"]:
        start, end = a["start"], a["end"]
        snap = layout_at(log, start)
        verb = a["verb"]
        if verb == "show_whole":
            camera.append({"t": t(start), "seconds": MOVE, **fit((0, 0, W, H), WHOLE)})
        elif verb in ("focus_card", "show_card") and "card" in a and "rect" in a["card"]:
            camera.append({"t": t(start), "seconds": MOVE, **fit(px(a["card"]["rect"], ppp), CARD, whole=False)})
        elif verb == "focus" and "rect" in a:
            r = px(a["rect"], ppp)
            m = 0.6 * max(r[2] - r[0], r[3] - r[1])
            camera.append({"t": t(start), "seconds": MOVE, **fit([r[0] - m, r[1] - m, r[2] + m, r[3] + m], CARD)})
        elif verb in ("callout", "title"):
            beat = next((b for b in beats if any(x["line"] == a["line"] for x in b["actions"])), None)
            stop = t0 + beat["start"] + beat["duration"] if beat else end + 3
            texts.append({"start": t(start), "end": t(stop), "text": a["args"]["text"], "kind": verb})

        if verb == "choose_preset":
            # The browser opens from the app bar: the whole editor in view while it is used.
            camera.append({"t": round(max(t(last_end), t(start) - MOVE) if last_end else t(start) - MOVE, 4),
                           "seconds": MOVE, **fit((0, 0, W, H), WHOLE)})
            ring = px(a["rect"], ppp)
            spots.append({"start": t(start) - 0.1, "end": t(end) + LINGER, "rect": ring})
            cards.append({"start": t(start), "end": t(end) + CARD_LINGER, "name": "Preset",
                          "from": a["before"]["reading"], "way": "",
                          "readings": [[t(end) - 0.3, a["after"]["reading"]]], "ring": ring})
            last_end = end
        if verb in ("move", "drag", "click") and "rect" in a:
            key = a.get("control")
            ring = px(column(snap, key, a["rect"]) if key else a["rect"], ppp)
            # A control out of the frame: the camera goes to its card first, between actions.
            if not in_frame(view_of(camera, t(start)), ring):
                c = control_named(snap, key) if key else None
                target = card_rect(snap, c["card"]) if c else None
                view = fit(px(target, ppp), CARD, whole=False) if target else fit(ring, CARD)
                at = max(t(last_end), t(start) - MOVE) if last_end else t(start) - MOVE
                camera.append({"t": round(at, 4), "seconds": MOVE, **view})
            last_end = end
            spot = {"start": t(start) - 0.1, "end": t(end) + LINGER, "rect": ring}
            if "showing" in a:
                spot["display"] = px(a["showing"]["rect"], ppp)
            spots.append(spot)
            before, after = a.get("before"), a.get("after")
            if before and "on" in before and "reading" not in before:
                before = {**before, "reading": "On" if before["on"] else "Off"}
            if after and "on" in after and "reading" not in after:
                after = {**after, "reading": "On" if after["on"] else "Off"}
            if key and before and after and before != after:
                c = control_named(snap, key) or {}
                readings = [
                    [t(ch["t"]), ch["values"][key]["reading"]]
                    for ch in log["changes"]
                    if key in ch["values"] and "reading" in ch["values"][key] and start - 0.1 <= ch["t"] <= end + 0.5
                ]
                way = ""
                if "value" in before and "value" in after:
                    way = "up" if after["value"] > before["value"] else "down"
                cards.append({
                    "start": t(start), "end": t(end) + CARD_LINGER, "name": c.get("name", key),
                    "from": before.get("reading", ""), "way": way,
                    "readings": readings or [[t(end) - 0.05, after.get("reading", "")]], "ring": ring,
                })
                if verb == "drag":
                    kind = a.get("kind")
                    if kind == "slider":
                        cue_way, axis = ("right" if way == "up" else "left"), "horizontal"
                    else:
                        cue_way, axis = way, "vertical"
                    cues.append({"start": t(start), "end": t(end) + 0.3, "ring": ring, "axis": axis, "way": cue_way})

    pointer = [[t(p[0]), p[1], p[2], 1 if p[3] else 0] for p in log["pointer"]]
    presses = []
    was = False
    for p in log["pointer"]:
        if p[3] and not was:
            presses.append([t(p[0]), p[1], p[2]])
        was = p[3]
    frames = int(ffprobe(take / "take.mkv", "nb_read_packets")["nb_read_packets"])
    return {
        "fps": FPS, "frames": frames, "width": WIDTH, "height": HEIGHT,
        "capture": {"width": W, "height": H}, "source": source_name, "style": STYLE,
        "camera": sorted(camera, key=lambda k: k["t"]), "spots": spots, "cards": cards, "cues": cues,
        "presses": presses, "pointer": pointer, "texts": texts,
    }


def run(cmd, **kw):
    subprocess.run(cmd, check=True, **kw)


def render(take: Path, note=print, overlay_only: bool = False) -> int:
    take = Path(take)
    out = take.parent / "render"
    public = out / "public"
    public.mkdir(parents=True, exist_ok=True)
    fonts = HERE.parent / "kit" / "mxm-kit" / "crates" / "ui" / "assets" / "inter"
    for font in ("Inter-Regular.ttf", "Inter-SemiBold.ttf"):
        if not (fonts / font).exists():
            raise SystemExit(f"no {fonts / font}: the Inter fonts come from mxm-kit's crates/ui/assets/inter")
        shutil.copy2(fonts / font, public / font)

    note("the picture's source, from frame 0, 60 per second")
    run(["ffmpeg", "-v", "error", "-y", "-i", str(take / "take.mkv"), "-map", "0:v",
         "-vf", "setpts=PTS-STARTPTS,fps=60", "-c:v", "h264_nvenc", "-preset", "p5", "-cq", "14",
         "-pix_fmt", "yuv420p", str(public / "source.mp4")])
    run(["ffmpeg", "-v", "error", "-y", "-i", str(take / "take.mkv"), "-map", "0:a",
         "-af", "aresample=async=1:first_pts=0", "-c:a", "pcm_s24le", str(out / "audio.wav")])

    p = props(take, "source.mp4")
    (out / "props.json").write_text(json.dumps(p))
    note(f"{p['frames']} frames: {len(p['camera'])} camera keys, {len(p['spots'])} spotlights, "
         f"{len(p['cards'])} value cards, {len(p['cues'])} cues, {len(p['presses'])} presses")

    # The video's decoded frames are 16 MB each at 2326 x 1680; Remotion's cache of them, left to
    # size itself on a share of the machine's memory, outgrew the scope's 6 GB (2026-12-01).
    common = ["--props", str(out / "props.json"), "--public-dir", str(public), "--concurrency", "2",
              "--offthreadvideo-cache-size-in-bytes", str(500_000_000), "--log", "warn"]
    if overlay_only and (out / "picture.mp4").exists():
        note("the picture kept as it is")
    else:
        note("rendering the picture")
        chunked(out, "Picture", out / "picture.mp4", p["frames"],
                ["--codec", "h264", "--crf", "16", *common], note)
    note("rendering the overlay")
    chunked(out, "Overlay", out / "overlay.mov", p["frames"],
            ["--codec", "prores", "--prores-profile", "4444", "--pixel-format", "yuva444p10le",
             "--image-format", "png", *common], note)

    preview(take.parent, note)
    sheet = contact_sheet(out, p)
    print(f"LOOK: {sheet}")
    return 0


def voice_lines(video: Path) -> list:
    """Each spoken draft line and when it starts on the picture's clock: at its beat, as the take
    ran its timeline from `t0`."""
    voice = video / "voice" / "voice.json"
    if not voice.exists():
        return []
    log = json.loads((video / "take" / "log.json").read_text())
    zero = float(next(s for s in log["streams"] if s["codec_type"] == "video")["start_time"])
    at = {b["narration"]: log["t0"] + b["start"] - zero for b in log["timeline"] if b["narration"]}
    lines = json.loads(voice.read_text())["lines"]
    return [(round(at[l["text"]], 3), video / "voice" / l["file"]) for l in lines if l["text"] in at]


def preview(video: Path, note=print) -> Path:
    """Picture, overlay, the plugin's sound and the draft voice together, the plugin dipping under
    each line: for watching, never the video (that is finished in Resolve)."""
    out = video / "render"
    lines = voice_lines(video)
    inputs = ["-i", str(out / "picture.mp4"), "-i", str(out / "overlay.mov"), "-i", str(out / "audio.wav")]
    graph = ["[0:v][1:v]overlay=format=auto[v]"]
    if lines:
        for _, wav in lines:
            inputs += ["-i", str(wav)]
        delayed = []
        for i, (at, _) in enumerate(lines):
            ms = max(0, round(at * 1000))
            graph.append(f"[{3 + i}:a]aresample=48000,aformat=channel_layouts=stereo,adelay={ms}:all=1[l{i}]")
            delayed.append(f"[l{i}]")
        graph.append(f"{''.join(delayed)}amix=inputs={len(lines)}:normalize=0,apad,asplit=2[voice][key]")
        graph.append("[2:a]aresample=48000,aformat=channel_layouts=stereo[plugin]")
        graph.append("[plugin][key]sidechaincompress=threshold=0.015:ratio=8:attack=15:release=350:makeup=1[ducked]")
        graph.append("[ducked][voice]amix=inputs=2:normalize=0:duration=first[a]")
        audio = "[a]"
    else:
        audio = "2:a"
    note(f"the preview: picture, overlay, the plugin's sound and {len(lines)} draft line(s)")
    run(["ffmpeg", "-v", "error", "-y", *inputs, "-filter_complex", ";".join(graph),
         "-map", "[v]", "-map", audio, "-c:v", "h264_nvenc", "-preset", "p5", "-cq", "20",
         "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-shortest", str(out / "preview.mp4")])
    return out / "preview.mp4"


CHUNK = 900   # frames a Remotion process renders before a fresh one takes over


def chunked(out: Path, composition: str, target: Path, frames: int, options: list, note=print):
    """`composition` rendered in pieces of `CHUNK` frames, each by a fresh Remotion process, joined
    without encoding again. Its memory grew with the length rendered: a 102 s picture was killed
    at 8 GB, where a 22 s one peaked at 5.3 (2026-12-01); a piece stays at a short render's."""
    folder = out / "chunks"
    folder.mkdir(exist_ok=True)
    pieces = []
    for first in range(0, frames, CHUNK):
        last = min(first + CHUNK, frames) - 1
        piece = folder / f"{composition}-{first:06d}{target.suffix}"
        run(["npx", "remotion", "render", "src/index.tsx", composition, str(piece),
             f"--frames={first}-{last}", *options], cwd=OVERLAY)
        pieces.append(piece)
        note(f"  {composition} frames {first}-{last} of {frames}")
    listing = folder / f"{composition}.txt"
    listing.write_text("".join(f"file '{p}'\n" for p in pieces))
    run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(listing), "-c", "copy", str(target)])
    for p in pieces:
        p.unlink()


def contact_sheet(out: Path, p: dict) -> Path:
    """A frame from the middle of each spotlight, and the first frame, from the preview."""
    from PIL import Image
    moments = [0.5] + [round((s["start"] + min(s["end"], s["start"] + 2.5)) / 2 + 0.4, 3) for s in p["spots"]]
    folder = out / "sheet"
    folder.mkdir(exist_ok=True)
    frames = []
    for i, at in enumerate(moments[:16]):
        png = folder / f"{i:02d}.png"
        run(["ffmpeg", "-v", "error", "-y", "-ss", f"{at:.3f}", "-i", str(out / "preview.mp4"),
             "-frames:v", "1", "-vf", "scale=960:-2", str(png)])
        frames.append(png)
    w, h = Image.open(frames[0]).size
    cols = 2
    sheet = Image.new("RGB", (cols * w, ((len(frames) + cols - 1) // cols) * h), (0, 0, 0))
    for i, png in enumerate(frames):
        sheet.paste(Image.open(png), ((i % cols) * w, (i // cols) * h))
    path = out / "sheet.png"
    sheet.save(path)
    return path
