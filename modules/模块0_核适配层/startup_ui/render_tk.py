"""Tkinter + Canvas startup splash (GUI only; decides no truth).

f43 A+ compact redesign (2026-12-04): the splash covers only
``process start -> chatbox_ready`` (≈2.1s) and shows *only* real facts in a
**single compact row** (~320×52 logical): a small breathing dot, one status word
(13px/600), the real elapsed seconds (11px Consolas) and a small ``×``.  The old
wordmark, the big centred ring, the standalone sub-line and every ``pid/port/
http/seq/phase_id`` meta are gone.

Layout is a fixed-slot single row: each element owns an x-slot and every text is
clipped to one line, so boxes cannot overlap structurally.  Fonts use **negative
sizes (pixels)** scaled by DPI (``root.winfo_fpixels('1i') / 96``).

Motion: the window is created withdrawn, centred from the real screen size, then
deiconified and eased in place (220ms ease-out-quint alpha + Y + dot scale).  A
pressure-free shake/drift is impossible by design.  Ready fades out (180ms
ease-in + Y) after ``app.py``'s dwell; failure / degradation / undecidable hold.

Close policy lives in ``app.py``: ``chatbox_ready`` -> READY_CLOSING -> dwell ->
:meth:`TkRenderer.fade_out`.  Hold states are never auto-closed here.
"""

from __future__ import annotations

import math
import time
from typing import Callable

from .engine import (
    DEGRADED_HOLD,
    FAILED_HOLD,
    READY_CLOSING,
    RUNNING,
    UNDECIDABLE,
    WAITING,
    Snapshot,
)

# -- Solarized Light ---------------------------------------------------------
BASE3 = "#fdf6e3"   # background
BASE2 = "#eee8d5"
BASE1 = "#93a1a1"   # secondary text
BASE01 = "#586e75"  # primary text
BASE00 = "#657b83"
BLUE = "#268bd2"
GREEN = "#30A46C"
YELLOW = "#b58900"
AMBER = "#E8B04B"
ORANGE = "#E5484D"
RED = "#dc322f"

# Logical (pre-DPI-scale) layout box — compact single row.
LOGICAL_W = 320
LOGICAL_H = 52
HOLD_EXTRA_H = 34          # second row shown only while holding
DOT_X = 15.0               # breathing dot centre x
DOT_R = 3.6                # core dot radius
HALO_R = 6.6               # soft glow radius
STATUS_X = 28.0            # status text left x
PAD = 6.0

# Status text tones (calm states read as secondary text; outcomes carry colour).
STATUS_TEXT = {
    WAITING: BASE01,
    RUNNING: BASE01,
    READY_CLOSING: "#2f8a57",
    DEGRADED_HOLD: "#9a6a00",
    FAILED_HOLD: RED,
    UNDECIDABLE: "#b8420f",
}

# Human copy (逐字 per human-approved deck; technical words never reach the UI).
STATUS_COPY = {
    WAITING: "核心已唤起",
    RUNNING: "正在构筑框架",
    READY_CLOSING: "就绪",
    DEGRADED_HOLD: "基础神经接触框架已就绪",
    FAILED_HOLD: "构筑失败",
    UNDECIDABLE: "状态暂时无法确认",
}

RING_COLOR = {
    WAITING: BLUE,
    RUNNING: BLUE,
    READY_CLOSING: GREEN,
    DEGRADED_HOLD: AMBER,
    FAILED_HOLD: RED,
    UNDECIDABLE: "#cb4b16",
}

HOLD_STATES = (DEGRADED_HOLD, FAILED_HOLD, UNDECIDABLE)


def _close_color(state: str, hover: bool) -> str:
    """Normal close ``×`` is calm grey; red only on hover or real failure."""
    if hover or state in (FAILED_HOLD, UNDECIDABLE):
        return RED
    return BASE01


def _enable_dpi_awareness() -> None:
    try:
        import ctypes

        try:
            ctypes.windll.shcore.SetProcessDpiAwareness(2)  # per-monitor v2
        except Exception:
            ctypes.windll.user32.SetProcessDPIAware()
    except Exception:
        pass


def _system_reduced_motion() -> bool:
    """Best-effort Windows reduced-motion detection (animations disabled)."""
    try:
        import ctypes

        SPI_GETCLIENTAREAANIMATION = 0x1042
        enabled = ctypes.c_int(1)
        ok = ctypes.windll.user32.SystemParametersInfoW(
            SPI_GETCLIENTAREAANIMATION, 0, ctypes.byref(enabled), 0
        )
        if ok:
            return enabled.value == 0
    except Exception:
        pass
    return False


# -- easing ----------------------------------------------------------------
def ease_out_quint(p: float) -> float:
    p = max(0.0, min(1.0, p))
    return 1.0 - (1.0 - p) ** 5


def ease_in_quad(p: float) -> float:
    p = max(0.0, min(1.0, p))
    return p * p


def ease_in_out_sine(p: float) -> float:
    p = max(0.0, min(1.0, p))
    return 0.5 - 0.5 * math.cos(math.pi * p)


def _blend(c1: str, c2: str, t: float) -> str:
    t = max(0.0, min(1.0, t))

    def _rgb(c: str) -> tuple[int, int, int]:
        c = c.lstrip("#")
        return int(c[0:2], 16), int(c[2:4], 16), int(c[4:6], 16)

    r1, g1, b1 = _rgb(c1)
    r2, g2, b2 = _rgb(c2)
    r = int(round(r1 + (r2 - r1) * t))
    g = int(round(g1 + (g2 - g1) * t))
    b = int(round(b1 + (b2 - b1) * t))
    return f"#{r:02x}{g:02x}{b:02x}"


class TkRenderer:
    def __init__(
        self,
        *,
        on_close: Callable[[], None] | None = None,
        title: str = "Eureka 启动",
        width: int = LOGICAL_W,
        height: int = LOGICAL_H,
        always_on_top: bool = False,
        borderless: bool = True,
        animate: bool = True,
        reduced_motion: bool | None = None,
        on_force_stop: Callable[[], None] | None = None,
        on_view_log: Callable[[], None] | None = None,
        on_continue: Callable[[], None] | None = None,
        on_retry: Callable[[], None] | None = None,
    ) -> None:
        _enable_dpi_awareness()
        import tkinter as tk

        self._tk = tk
        self.on_close = on_close
        self.on_force_stop = on_force_stop
        self.on_view_log = on_view_log
        self.on_continue = on_continue
        self.on_retry = on_retry
        self.anim_enabled = bool(animate)
        self.reduced = _system_reduced_motion() if reduced_motion is None else bool(reduced_motion)
        self.logical_w = int(width)
        self.logical_h = int(height)

        self.root = tk.Tk(className="EurekaStartup")
        # Hide first: a Tk window would otherwise map at the default (top-left)
        # position for at least one frame -> the "左上角闪出" the human reported.
        self.root.withdraw()
        self.root.title(title)
        self.root.configure(bg=BASE3)
        try:
            self.root.update_idletasks()
        except Exception:
            pass

        # DPI scale: window geometry, canvas and every font/coord share the same
        # logical grid (logical px * scale = physical px).
        try:
            self._scale = max(1.0, float(self.root.winfo_fpixels("1i")) / 96.0)
        except Exception:
            self._scale = 1.0
        self._win_w = int(round(self.logical_w * self._scale))
        self._base_h = int(round(self.logical_h * self._scale))

        # Real centring from the actual screen size (physical px).
        try:
            sw = int(self.root.winfo_screenwidth())
            sh = int(self.root.winfo_screenheight())
        except Exception:
            sw, sh = self._win_w, self._base_h
        self.screen_w, self.screen_h = sw, sh
        self._center_x = (sw - self._win_w) // 2
        self._center_y = (sh - self._base_h) // 2
        self._win_x = self._center_x
        self._win_y = self._center_y
        self._cur_h_logical = float(self.logical_h)
        self._target_h_logical = float(self.logical_h)
        self._h_anim_start = 0.0
        self._h_from = float(self.logical_h)

        geom = f"{self._win_w}x{self._base_h}+{self._center_x}+{self._center_y}"
        self.first_geometry = geom
        self.root.geometry(geom)
        try:
            self.root.minsize(
                int(round(self.logical_w * 0.82 * self._scale)),
                int(round(self.logical_h * 0.82 * self._scale)),
            )
        except Exception:
            pass
        if always_on_top:
            try:
                self.root.attributes("-topmost", True)
            except Exception:
                pass

        self.width = self.logical_w
        self.height = self.logical_h
        self.canvas = tk.Canvas(
            self.root, width=self._win_w, height=self._base_h, bg=BASE3, highlightthickness=0
        )
        self.canvas.pack(fill="both", expand=True)

        # real elapsed timer: driven by local mono clock, never by event elapsed_ms
        self._start_ts = time.monotonic()
        self._frozen_seconds: float | None = None

        # motion state
        self._anim = 0
        self._loop_id = None
        self._enter_start: float | None = None
        self._enter_done = False
        self._alpha = 0.0
        self._dot_scale = 0.9
        self._fade_start: float | None = None
        self._fade_ms = 0
        self._fade_from_alpha = 1.0
        self._fade_from_y = self._center_y
        self._dragged = False

        # state crossfade
        self._snapshot: Snapshot | None = None
        self._prev_state: str | None = None
        self._state_switch_start: float | None = None

        self._mock = False
        self._overlay: str | None = None
        self._first_frame_ts: float | None = None
        self._render_epoch = 1
        self._fonts: dict[tuple, object] = {}
        self._drag_origin: tuple[int, int, int, int] | None = None
        self._drag_moved = False
        self._button_rects: list[tuple[float, float, float, float]] = []
        self._close_hover = False
        self._closed = False
        # opt-in motion trace for evidence; inert during normal runtime
        self.trace_enabled = False
        self.trace: list[dict] = []

        self.root.protocol("WM_DELETE_WINDOW", self._handle_close)
        if borderless:
            try:
                self.root.overrideredirect(True)
            except Exception:
                pass
        self.root.bind("<Escape>", lambda _e: self._handle_close())
        self.canvas.bind("<Escape>", lambda _e: self._handle_close())
        # Frameless: the whole background is draggable (buttons are excluded).
        self.canvas.bind("<ButtonPress-1>", self._on_press)
        self.canvas.bind("<B1-Motion>", self._drag_move)
        self.canvas.bind("<ButtonRelease-1>", self._drag_end)
        self._bind_buttons()
        try:
            self.root.attributes("-alpha", 0.0)
        except Exception:
            pass
        try:
            self.root.after(1, self._start_enter)
        except Exception:
            self._start_enter()
        self._schedule()

    # -- geometry helpers (negative font size = pixels, DPI-scaled) --------
    def _px(self, value: float) -> float:
        return value * self._scale

    def _fs(self, px: float) -> int:
        return -int(round(px * self._scale))

    def _font_spec(self, px: float, weight: str = "normal", family: str = "Microsoft YaHei UI"):
        return (family, self._fs(px), weight)

    # -- button bindings (tags are stable across redraws) -----------------
    def _bind_buttons(self) -> None:
        spec = {
            "btn_close": self._on_close_clicked,
            "btn_stop": lambda: self._fire(self.on_force_stop),
            "btn_continue": lambda: self._fire(self.on_continue),
            "btn_retry": lambda: self._fire(self.on_retry),
            "btn_log": lambda: self._fire(self.on_view_log),
        }
        for tag, fn in spec.items():
            self.canvas.tag_bind(tag, "<Button-1>", lambda _e, f=fn: f())
        self.canvas.tag_bind("btn_close", "<Enter>", lambda _e: self._set_close_hover(True))
        self.canvas.tag_bind("btn_close", "<Leave>", lambda _e: self._set_close_hover(False))

    def _set_close_hover(self, hover: bool) -> None:
        self._close_hover = bool(hover)

    def _on_close_clicked(self) -> None:
        state = self._snapshot.state if self._snapshot else WAITING
        if state in HOLD_STATES:
            self._handle_close()
        else:
            self._fire(self.on_force_stop)

    def _fire(self, fn: Callable[[], None] | None) -> None:
        if fn is not None:
            try:
                fn()
            except Exception:
                pass

    def set_overlay(self, text: str | None) -> None:
        self._overlay = text

    # -- drag ------------------------------------------------------------
    def _on_press(self, event) -> None:
        for x0, y0, x1, y1 in self._button_rects:
            if x0 <= event.x <= x1 and y0 <= event.y <= y1:
                return
        self._drag_moved = False
        self._drag_origin = (
            event.x_root,
            event.y_root,
            self.root.winfo_x(),
            self.root.winfo_y(),
        )

    def _drag_move(self, event) -> None:
        if self._drag_origin is None:
            return
        ox, oy, wx, wy = self._drag_origin
        dx = event.x_root - ox
        dy = event.y_root - oy
        if abs(dx) + abs(dy) > 2:
            self._drag_moved = True
        self._win_x = wx + dx
        self._win_y = wy + dy
        self._dragged = True
        self._apply_geometry()

    def _drag_end(self, _event) -> None:
        self._drag_origin = None

    # -- motion ----------------------------------------------------------
    def _start_enter(self) -> None:
        if self._closed:
            return
        if not self.anim_enabled:
            self._enter_done = True
            self._alpha = 1.0
            self._dot_scale = 1.0
            self._apply_alpha()
        else:
            self._enter_start = time.monotonic()
            self._alpha = 0.0
        try:
            self.root.deiconify()
        except Exception:
            pass
        try:
            self.root.lift()
        except Exception:
            pass

    def _apply_alpha(self) -> None:
        try:
            self.root.attributes("-alpha", max(0.0, min(1.0, self._alpha)))
        except Exception:
            pass

    def _apply_geometry(self) -> None:
        if self._drag_origin is not None:
            return
        h = int(round(self._cur_h_logical * self._scale))
        try:
            self.root.geometry(
                f"{self._win_w}x{h}+{int(round(self._win_x))}+{int(round(self._win_y))}"
            )
        except Exception:
            pass

    def _advance(self, now: float) -> None:
        if self._fade_start is not None:
            dur = max(0.001, self._fade_ms / 1000.0)
            p = min(1.0, (now - self._fade_start) / dur)
            e = p if self.reduced else ease_in_quad(p)
            self._alpha = self._fade_from_alpha * (1.0 - e)
            if not self._dragged:
                shift = 0.0 if self.reduced else self._px(4.0)
                self._win_y = self._fade_from_y - shift * e
            self._apply_alpha()
            if p >= 1.0:
                self.close()
            self._record_trace(now)
            return

        # entrance
        if self._enter_start is not None and not self._enter_done:
            dur = 0.12 if self.reduced else 0.22
            p = min(1.0, (now - self._enter_start) / dur)
            e = p if self.reduced else ease_out_quint(p)
            self._alpha = e
            if not self._dragged:
                dy = 0.0 if self.reduced else self._px(6.0)
                self._win_y = self._center_y + dy * (1.0 - e)
            self._dot_scale = 1.0 if self.reduced else 0.9 + 0.1 * e
            self._apply_alpha()
            if p >= 1.0:
                self._enter_done = True
                self._alpha = 1.0
                self._dot_scale = 1.0
                if not self._dragged:
                    self._win_y = self._center_y
                self._apply_alpha()

        # hold expansion / collapse (second row) — eased 200ms
        state = self._snapshot.state if self._snapshot else WAITING
        target = float(self.logical_h + HOLD_EXTRA_H) if state in HOLD_STATES else float(self.logical_h)
        if abs(target - self._target_h_logical) > 0.01:
            self._h_from = self._cur_h_logical
            self._target_h_logical = target
            self._h_anim_start = now
        if abs(self._cur_h_logical - self._target_h_logical) > 0.01:
            p = min(1.0, (now - self._h_anim_start) / 0.2)
            e = p if self.reduced else ease_out_quint(p)
            self._cur_h_logical = self._h_from + (self._target_h_logical - self._h_from) * e
        self._record_trace(now)

    def _record_trace(self, now: float) -> None:
        if not self.trace_enabled:
            return
        if len(self.trace) > 4000:
            self.trace = self.trace[-2000:]
        self.trace.append(
            {"t": now, "alpha": self._alpha, "y": self._win_y, "h": self._cur_h_logical}
        )

    def _schedule(self) -> None:
        if not self.anim_enabled:
            interval = 120
        elif self.reduced:
            interval = 40
        else:
            interval = 16
        try:
            self._loop_id = self.root.after(interval, self._tick)
        except Exception:
            self._loop_id = None

    def _tick(self) -> None:
        if self._closed:
            return
        self._anim += 1
        now = time.monotonic()
        self._advance(now)
        if self._closed:
            return
        self._draw()
        self._apply_geometry()
        self._schedule()

    # -- lifecycle -------------------------------------------------------
    def _handle_close(self) -> None:
        if self.on_close is not None:
            try:
                self.on_close()
            except Exception:
                pass
        self.close()

    def is_alive(self) -> bool:
        try:
            return bool(self.root.winfo_exists())
        except Exception:
            return False

    def fade_out(self, ms: int = 360) -> None:
        """Begin the eased alpha/Y fade-out; destroys the window on completion.

        Default 360ms sits in the human-approved 320–400ms crossfade window so the
        splash → chatbox hand-off never leaves a visible gap.
        """
        if self._fade_start is not None or self._closed:
            return
        self._fade_ms = max(0, int(ms))
        self._fade_start = time.monotonic()
        self._fade_from_alpha = max(0.0, min(1.0, self._alpha))
        self._fade_from_y = float(self._win_y)
        self._enter_done = True
        if self._fade_ms <= 0:
            self.close()

    def schedule(self, delay_ms: int, callback: Callable[[], None]) -> None:
        try:
            self.root.after(max(1, int(delay_ms)), callback)
        except Exception:
            pass

    def close(self) -> None:
        if self._closed:
            return
        self._closed = True
        if self._loop_id is not None:
            try:
                self.root.after_cancel(self._loop_id)
            except Exception:
                pass
            self._loop_id = None
        try:
            self.root.destroy()
        except Exception:
            pass

    # -- data in ---------------------------------------------------------
    def set_mock(self, mock: bool) -> None:
        # The mock badge is removed from the product surface (real facts only).
        self._mock = bool(mock)

    def update_snapshot(self, snapshot: Snapshot) -> None:
        prev = self._snapshot
        self._snapshot = snapshot
        if self._first_frame_ts is None:
            self._first_frame_ts = time.monotonic()
        if prev is None or prev.state != snapshot.state:
            self._prev_state = prev.state if prev is not None else snapshot.state
            self._state_switch_start = time.monotonic()

    @property
    def first_frame_ts(self) -> float | None:
        return self._first_frame_ts

    @property
    def render_epoch(self) -> int:
        return self._render_epoch

    # -- drawing ---------------------------------------------------------
    def _geom(self) -> tuple[int, int]:
        w = int(round(self.logical_w * self._scale))
        h = int(round(self._cur_h_logical * self._scale))
        return w, h

    def _draw(self) -> None:
        c = self.canvas
        w, h = self._geom()
        c.delete("all")
        self._button_rects = []
        snap = self._snapshot
        state = snap.state if snap else WAITING
        now = time.monotonic()

        c.create_rectangle(0, 0, w, h, fill=BASE3, outline="")

        cy = self._px(self.logical_h / 2.0)
        dot_x = self._px(DOT_X)
        self._draw_dot(c, dot_x, cy, state, now)

        # --- fixed right slots: seconds then × ---
        close_x1 = w - self._px(6)
        close_x0 = close_x1 - self._px(18)
        close_y0, close_y1 = cy - self._px(9), cy + self._px(9)

        sec_text = self._seconds_text(snap)
        sec_font = self._font_spec(11, "normal", "Consolas")
        sec_w = self._font(sec_font).measure(sec_text)
        sec_right = close_x0 - self._px(8)
        sec_x = sec_right

        # --- status text (clipped to its own slot) ---
        status = self._overlay if self._overlay else STATUS_COPY.get(state, STATUS_COPY[RUNNING])
        if self._overlay:
            dots = "." * ((self._anim // 6) % 4)
            status = f"{self._overlay}{dots}"
        status_x = self._px(STATUS_X)
        status_max = max(8, int(sec_right - sec_w - self._px(PAD) - status_x))
        status = self._clip(status, status_max, self._font_spec(13, "bold"))
        color, slide = self._state_color(state, now)
        if self._overlay:
            color = BASE01
        status_y = cy + slide
        c.create_text(
            status_x, status_y, text=status, anchor="w",
            fill=color, font=self._font_spec(13, "bold"),
        )

        if not self._overlay:
            c.create_text(
                sec_x, cy, text=sec_text, anchor="e",
                fill=BASE1, font=sec_font,
            )

        # --- close / stop ---
        self._draw_close(c, close_x0, close_y0, close_x1, close_y1, state)

        # --- hold second row ---
        if state in HOLD_STATES and self._cur_h_logical > self.logical_h + 4:
            self._draw_hold_actions(c, w, state)

    def freeze_seconds(self) -> None:
        """Freeze the displayed elapsed seconds at the real total for this run."""
        if self._frozen_seconds is None:
            self._frozen_seconds = max(0.0, time.monotonic() - self._start_ts)

    def _seconds_text(self, snap: Snapshot | None) -> str:
        if self._frozen_seconds is not None:
            sec = self._frozen_seconds
        else:
            sec = time.monotonic() - self._start_ts
        return f"{max(0.0, sec):.1f}s"

    def _state_color(self, state: str, now: float) -> tuple[str, float]:
        target = STATUS_TEXT.get(state, BASE01)
        if self._prev_state is not None and self._state_switch_start is not None:
            p = (now - self._state_switch_start) / 0.12
            if p < 1.0:
                start = STATUS_TEXT.get(self._prev_state, target)
                e = p if self.reduced else ease_in_out_sine(p)
                slide = 0.0 if self.reduced else self._px(2.0) * (1.0 - e)
                return _blend(start, target, e), slide
        return target, 0.0

    def _draw_dot(self, c, x: float, cy: float, state: str, now: float) -> None:
        color = RING_COLOR.get(state, BLUE)
        if state == READY_CLOSING:
            halo = self._px(HALO_R)
            c.create_oval(
                x - halo, cy - halo, x + halo, cy + halo,
                fill=_blend(BASE3, color, 0.22), outline="",
            )
            core = self._px(DOT_R)
            c.create_oval(x - core, cy - core, x + core, cy + core, fill=color, outline="")
            c.create_text(
                x, cy, text="✓", fill=BASE3,
                font=self._font_spec(8, "bold", "Segoe UI Symbol"),
            )
            return

        pulse = 0.0
        if (
            self.anim_enabled
            and not self.reduced
            and self._enter_done
            and state in (WAITING, RUNNING)
        ):
            period = 2.4
            phase = (now % period) / period
            pulse = 0.5 - 0.5 * math.cos(2.0 * math.pi * phase)  # 0..1 ease-in-out-sine
        scale = self._dot_scale
        core_r = self._px(DOT_R) * scale * (1.0 + 0.12 * pulse)
        halo_r = self._px(HALO_R) * scale * (1.0 + 0.22 * pulse)
        halo_color = _blend(BASE3, color, 0.14 + 0.20 * pulse)
        c.create_oval(
            x - halo_r, cy - halo_r, x + halo_r, cy + halo_r,
            fill=halo_color, outline="",
        )
        c.create_oval(
            x - core_r, cy - core_r, x + core_r, cy + core_r,
            fill=color, outline="",
        )

    def _draw_close(self, c, x0, y0, x1, y1, state: str) -> None:
        if self._close_hover:
            c.create_rectangle(x0, y0, x1, y1, fill=BASE2, outline="")
        fg = _close_color(state, self._close_hover)
        c.create_text(
            (x0 + x1) / 2.0, (y0 + y1) / 2.0, text="×", fill=fg,
            font=self._font_spec(13, "bold", "Segoe UI Symbol"), tags=("btn_close",),
        )
        self._button_rects.append((x0, y0, x1, y1))

    def _draw_hold_actions(self, c, w: int, state: str) -> None:
        row_cy = self._px(self.logical_h + HOLD_EXTRA_H / 2.0)
        y0, y1 = row_cy - self._px(10), row_cy + self._px(10)
        specs: list[tuple[str, str, str, str, str, bool]] = []
        if state == DEGRADED_HOLD:
            specs = [
                ("继续", BASE3, GREEN, GREEN, "btn_continue", True),
                ("查看日志", BASE01, BASE2, BASE1, "btn_log", False),
            ]
        elif state == FAILED_HOLD:
            specs = [
                ("查看日志", BASE01, BASE2, BASE1, "btn_log", False),
                ("关闭", BASE3, RED, RED, "btn_close", True),
            ]
        elif state == UNDECIDABLE:
            specs = [
                ("查看日志", BASE01, BASE2, BASE1, "btn_log", False),
                ("关闭", BASE3, RED, RED, "btn_close", True),
            ]
        font_spec = self._font_spec(11)
        widths = [self._font(font_spec).measure(text) + self._px(22) for text, *_ in specs]
        gap = self._px(8)
        total = sum(widths) + gap * max(0, len(specs) - 1)
        x = (w - total) / 2.0
        for (text, fg, bg, outline, tag, bold), bw in zip(specs, widths):
            self._button(c, x, y0, x + bw, y1, text, fg, bg, outline, tag, size=11, bold=bold)
            x += bw + gap

    # -- button helper ---------------------------------------------------
    def _button(
        self, c, x0, y0, x1, y1, text, fg, bg, outline, tag, size: float = 10, bold=False
    ) -> None:
        c.create_rectangle(x0, y0, x1, y1, fill=bg, outline=outline, width=1, tags=(tag,))
        c.create_text(
            (x0 + x1) / 2, (y0 + y1) / 2, text=text, fill=fg,
            font=self._font_spec(size, "bold" if bold else "normal"),
            tags=(tag,),
        )
        self._button_rects.append((x0, y0, x1, y1))

    # -- text helpers ----------------------------------------------------
    def _font(self, spec: tuple):
        key = tuple(spec)
        font = self._fonts.get(key)
        if font is None:
            import tkinter.font as tkfont

            font = tkfont.Font(root=self.root, font=spec)
            self._fonts[key] = font
        return font

    def _clip(self, text: str, max_px: int, font_spec: tuple) -> str:
        font = self._font(font_spec)
        text = str(text)
        if font.measure(text) <= max_px:
            return text
        ell = "…"
        cur = ""
        for ch in text:
            if font.measure(cur + ch + ell) > max_px:
                break
            cur += ch
        return (cur + ell) if cur else ell
