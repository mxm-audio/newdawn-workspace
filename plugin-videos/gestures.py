"""Where the pointer goes to operate a control, in X pixels: pure arithmetic over the snapshot.

The snapshot (`mxm_ui::dev`, `MXM_DEV_SPOTS`) gives every rectangle in points from the editor
window's top left; a point is `origin + point * pixels_per_point` on the X screen.

How each kind turns (mxm-ui's `control.rs`):
- a **knob** by relative vertical drag, `DRAG_TRAVEL` points for the full range, up increasing. It
  counts its travel from the moment egui calls the press a drag, `CLICK_DISTANCE` points away (P1:
  a 100 px drag at 200 % moved Cutoff 0.22, not 0.25). So a knob drag starts with a **pickup**:
  the press, then one jump of `PICKUP` points the way it goes, which egui takes for a drag at once,
  then the smooth stroke. What the pickup itself is worth is measured (`PICKUP_COUNTED`);
- a **slider** by position along its rectangle (vertical: up from the bottom), pressed on its thumb
  so the press moves nothing;
- the rest by a click on a cell.
"""
from dataclasses import dataclass

DRAG_TRAVEL = 200.0     # mxm-ui control::DRAG_TRAVEL, points for a knob's full range
CLICK_DISTANCE = 6.0    # egui InputOptions::max_click_dist, points
PICKUP = 7.0            # the pickup's jump, points: past CLICK_DISTANCE in one move
PICKUP_COUNTED = 7.0    # how much of the pickup the knob counts, points: all of it (measured, NOTES.md)
DOUBLE_CLICK = 0.3      # egui max_double_click_delay, seconds: clicks on one control are spaced past it
MARGIN = 8              # pixels kept from the screen's edge


@dataclass
class Editor:
    """Where the editor window is on the X screen, and its scale."""
    x: int
    y: int
    ppp: float
    screen_w: int
    screen_h: int

    def pixel(self, point):
        return (round(self.x + point[0] * self.ppp), round(self.y + point[1] * self.ppp))


def centre(rect):
    return ((rect[0] + rect[2]) / 2.0, (rect[1] + rect[3]) / 2.0)


@dataclass
class Stroke:
    """One press, a pickup (pixels, the way the stroke goes; 0 for none), a smooth move, a release."""
    press: tuple
    pickup: tuple
    release: tuple


def knob_strokes(control: dict, target: float, editor: Editor) -> list:
    """The strokes that turn a knob from its snapshot value to `target`: one, or several where the
    screen's edge would cut it short, each pressed again at the knob's centre."""
    value = float(control["value"])
    target = min(1.0, max(0.0, target))
    delta = target - value
    if abs(delta) < 1e-9:
        return []
    sign = -1 if delta > 0 else 1          # up (smaller y) increases
    px = editor.ppp
    needed = abs(delta) * DRAG_TRAVEL * px  # pixels the knob must count
    pickup = PICKUP * px
    counted = PICKUP_COUNTED * px
    cx, cy = editor.pixel(centre(control["rect"]))
    room = (cy - MARGIN) if sign < 0 else (editor.screen_h - MARGIN - cy)
    per_stroke = room - pickup + counted    # what one stroke can count
    if per_stroke <= 0:
        raise ValueError(f"no room on screen to drag {control['key']}")
    strokes = []
    while needed > 0.5:
        count = min(needed, per_stroke)
        smooth = count - counted              # counted after the pickup
        start_y = cy + sign * pickup
        strokes.append(Stroke((cx, cy), (cx, round(start_y)), (cx, round(start_y + sign * smooth))))
        needed -= count
    return strokes


def slider_stroke(control: dict, target: float, editor: Editor) -> Stroke:
    target = min(1.0, max(0.0, target))
    x0, y0, x1, y1 = control["rect"]
    value = float(control["value"])
    if control["kind"] == "slider-vertical":
        x = (x0 + x1) / 2.0
        press = editor.pixel((x, y1 - value * (y1 - y0)))
        release = editor.pixel((x, y1 - target * (y1 - y0)))
    else:
        y = (y0 + y1) / 2.0
        press = editor.pixel((x0 + value * (x1 - x0), y))
        release = editor.pixel((x0 + target * (x1 - x0), y))
    return Stroke(press, press, release)


def tolerance(control: dict, editor: Editor) -> float:
    """How far from the target a value may land: two pixels of the control's travel."""
    if control["kind"] == "knob":
        travel = DRAG_TRAVEL * editor.ppp
    else:
        x0, y0, x1, y1 = control["rect"]
        span = (y1 - y0) if control["kind"] == "slider-vertical" else (x1 - x0)
        travel = span * editor.ppp
    return max(2.0 / travel, 0.003)


def cell_point(control: dict, cell=None):
    """The point to click on a control: its cell by index (1-based) or label, else its centre."""
    cells = control.get("cells") or []
    if cell is None:
        return centre(control["rect"])
    cell = str(cell).strip()
    if cell.isdigit():
        index = int(cell) - 1
        if not 0 <= index < len(cells):
            raise ValueError(f"{control['key']} has {len(cells)} cells, not {cell}")
        return centre(cells[index]["rect"])
    wanted = cell.lower()
    for entry in cells:
        if entry.get("label", "").lower() == wanted:
            return centre(entry["rect"])
    options = [entry.get("label") for entry in cells]
    raise ValueError(f"{control['key']} has no cell {cell!r}: {options}")


def rest_point(snap: dict, at, editor: "Editor", clearance: float = 8.0, reach: float = 260.0):
    """The nearest spot (X pixels) to `at` with nothing under it: no control, widget or layout leaf
    within `clearance` points, inside the editor. A pointer resting on a control brings up its
    tooltip, and the videos have none (the owner, 2026-12-01: "move the pointer off, no
    tooltips"). None when nothing within `reach` points is clear."""
    rects = [c["rect"] for c in snap.get("controls") or []]
    rects += [w["rect"] for w in snap.get("widgets") or []]
    rects += [l["rect"] for l in snap.get("leaves") or []]
    width, height = snap["window"]["width"], snap["window"]["height"]
    px, py = (at[0] - editor.x) / editor.ppp, (at[1] - editor.y) / editor.ppp
    best = None
    step = 6.0
    r = step
    while r <= reach and best is None:
        n = max(8, int(6.283 * r / step))
        for i in range(n):
            import math
            x = px + r * math.cos(6.283 * i / n)
            y = py + r * math.sin(6.283 * i / n)
            if not (clearance <= x <= width - clearance and 40 <= y <= height - clearance):
                continue
            if all(x < q[0] - clearance or x > q[2] + clearance or y < q[1] - clearance or y > q[3] + clearance for q in rects):
                best = (x, y)
                break
        r += step
    return editor.pixel(best) if best else None


def smoothstep(t: float) -> float:
    t = min(1.0, max(0.0, t))
    return t * t * (3.0 - 2.0 * t)


def path(start, end, seconds: float, rate: float = 60.0):
    """The pointer's points from `start` to `end`, eased, one per frame at `rate`, with the time
    each falls due after the start."""
    steps = max(1, round(seconds * rate))
    out = []
    for i in range(1, steps + 1):
        f = smoothstep(i / steps)
        out.append((i / rate, (round(start[0] + (end[0] - start[0]) * f), round(start[1] + (end[1] - start[1]) * f))))
    return out
