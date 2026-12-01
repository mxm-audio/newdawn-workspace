"""The private X display: its windows, a window's picture, and the pointer and keys through XTEST.

Every pointer event is handed to `on_pointer(time, x, y, pressed)` when it is set: the take's log
of where the cursor was, which the render draws its cursor from.
"""
import time

from PIL import Image
from Xlib import X, XK, display
from Xlib.ext import xtest


class Display:
    def __init__(self, name: str):
        self.d = display.Display(name)
        self.root = self.d.screen().root
        self.on_pointer = None
        self.pressed = False
        self.at = (0, 0)

    @property
    def size(self):
        s = self.d.screen()
        return s.width_in_pixels, s.height_in_pixels

    def windows(self):
        out = []
        for w in self.root.query_tree().children:
            try:
                if w.get_attributes().map_state != X.IsViewable:
                    continue
                g = w.get_geometry()
                out.append((w, w.get_wm_name(), g.x, g.y, g.width, g.height))
            except Exception:
                pass
        return out

    def find(self, name: str):
        for w, n, *_ in self.windows():
            if n == name:
                return w
        return None

    def wait_window(self, name: str, timeout: float = 30.0):
        deadline = time.monotonic() + timeout
        while (w := self.find(name)) is None:
            if time.monotonic() > deadline:
                raise TimeoutError(f"no window {name!r} on {self.d.get_display_name()}")
            time.sleep(0.2)
        return w

    def geometry(self, w):
        g = w.get_geometry()
        t = w.translate_coords(self.root, 0, 0)
        return -t.x, -t.y, g.width, g.height

    def place(self, w, x: int, y: int):
        w.configure(x=x, y=y, stack_mode=X.Above)
        self.d.sync()

    def grab(self, w, path):
        g = w.get_geometry()
        raw = w.get_image(0, 0, g.width, g.height, X.ZPixmap, 0xFFFFFFFF)
        Image.frombytes("RGB", (g.width, g.height), raw.data, "raw", "BGRX").save(path)
        return path

    def _event(self):
        if self.on_pointer:
            self.on_pointer(time.time(), self.at[0], self.at[1], self.pressed)

    def move(self, x: int, y: int):
        self.at = (int(x), int(y))
        xtest.fake_input(self.d, X.MotionNotify, x=self.at[0], y=self.at[1])
        self.d.sync()
        self._event()

    def button(self, down: bool):
        xtest.fake_input(self.d, X.ButtonPress if down else X.ButtonRelease, 1)
        self.d.sync()
        self.pressed = down
        self._event()

    def glide(self, points, start: float):
        """Moves along `points` [(due, (x, y))], each at `start + due`, wall clock."""
        for due, (x, y) in points:
            wait = start + due - time.time()
            if wait > 0:
                time.sleep(wait)
            self.move(x, y)

    def key(self, name: str):
        code = self.d.keysym_to_keycode(XK.string_to_keysym(name))
        xtest.fake_input(self.d, X.KeyPress, code)
        xtest.fake_input(self.d, X.KeyRelease, code)
        self.d.sync()

    def chord(self, modifier: str, name: str):
        """A key with a modifier held: `chord("Control_L", "a")`."""
        mod = self.d.keysym_to_keycode(XK.string_to_keysym(modifier))
        xtest.fake_input(self.d, X.KeyPress, mod)
        self.key(name)
        xtest.fake_input(self.d, X.KeyRelease, mod)
        self.d.sync()

    def type(self, text: str):
        for ch in text:
            name = {" ": "space", "-": "minus", ".": "period", "'": "apostrophe", ",": "comma"}.get(ch, ch)
            shifted = ch.isupper()
            if shifted:
                shift = self.d.keysym_to_keycode(XK.string_to_keysym("Shift_L"))
                xtest.fake_input(self.d, X.KeyPress, shift)
            self.key(name.lower() if shifted else name)
            if shifted:
                xtest.fake_input(self.d, X.KeyRelease, shift)
                self.d.sync()
            time.sleep(0.03)
