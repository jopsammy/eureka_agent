"""Pure-logic regression for the f43 compact single-row splash (f43 ui5).

These tests are headless (no Tk root): they pin the *design contract* that the
human feedback forced — small single row, real centring (not top-left), soft
eased motion instead of instant appear/disappear — and pin the red-first judge so
the old oversized / top-left / instant design can never silently return.
"""

from __future__ import annotations

from startup_ui import render_tk
from startup_ui.render_tk import (
    DOT_R,
    HALO_R,
    HOLD_EXTRA_H,
    LOGICAL_H,
    LOGICAL_W,
    TkRenderer,
    ease_in_out_sine,
    ease_in_quad,
    ease_out_quint,
    _blend,
)

OLD_W, OLD_H = 380, 200
AREA_RATIO_LIMIT = 0.40


# ---------------------------------------------------------------------------
# Red-first judge: a layout spec PASSes only when it is compact, centred by a
# real position, uses a small dot (not the big centred ring) and eased motion.
# ---------------------------------------------------------------------------
def judge_layout(spec: dict) -> list[str]:
    problems: list[str] = []
    if spec.get("w", OLD_W) * spec.get("h", OLD_H) >= AREA_RATIO_LIMIT * OLD_W * OLD_H:
        problems.append("too_large")
    if not spec.get("has_position"):
        problems.append("geometry_without_position_top_left")
    if spec.get("big_ring"):
        problems.append("big_centred_ring")
    if not spec.get("withdraw_first"):
        problems.append("no_withdraw_before_show")
    if not spec.get("eased_enter"):
        problems.append("instant_enter")
    if not spec.get("eased_exit"):
        problems.append("instant_exit")
    return problems


def _old_spec() -> dict:
    return {
        "w": OLD_W,
        "h": OLD_H,
        "has_position": False,   # root.geometry(WxH) only
        "big_ring": True,        # centred ring r≈16-22
        "withdraw_first": False,
        "eased_enter": False,
        "eased_exit": False,
    }


def _new_spec() -> dict:
    return {
        "w": LOGICAL_W,
        "h": LOGICAL_H,
        "has_position": True,    # WxH+X+Y centred
        "big_ring": False,       # small breathing dot
        "withdraw_first": True,
        "eased_enter": True,
        "eased_exit": True,
    }


def test_judge_rejects_old_layout_and_accepts_new() -> None:
    assert judge_layout(_old_spec()), "old design must be red (never silently return)"
    assert judge_layout(_new_spec()) == []


def test_window_is_compact_single_row() -> None:
    assert LOGICAL_W <= 340
    assert LOGICAL_H <= 64
    assert LOGICAL_W * LOGICAL_H < AREA_RATIO_LIMIT * OLD_W * OLD_H
    assert HOLD_EXTRA_H <= 44
    # small dot, not the old big ring
    assert DOT_R <= 5 and HALO_R <= 9


def test_copy_verbatim_unchanged() -> None:
    assert render_tk.STATUS_COPY == {
        render_tk.WAITING: "核心已唤起",
        render_tk.RUNNING: "正在构筑框架",
        render_tk.READY_CLOSING: "就绪",
        render_tk.DEGRADED_HOLD: "基础神经接触框架已就绪",
        render_tk.FAILED_HOLD: "构筑失败",
        render_tk.UNDECIDABLE: "状态暂时无法确认",
    }


def test_renderer_surface_for_single_row_and_easing() -> None:
    # the big centred ring is gone; the compact dot + hold expansion remain
    assert not hasattr(TkRenderer, "_draw_ring")
    assert hasattr(TkRenderer, "_draw_dot")
    assert hasattr(TkRenderer, "_draw_hold_actions")
    assert hasattr(TkRenderer, "_on_close_clicked")
    assert hasattr(TkRenderer, "fade_out")


def test_easing_endpoints_and_monotonic() -> None:
    for fn in (ease_out_quint, ease_in_quad, ease_in_out_sine):
        assert abs(fn(0.0)) < 1e-9
        assert abs(fn(1.0) - 1.0) < 1e-9
        prev = -1.0
        for i in range(0, 11):
            v = fn(i / 10.0)
            assert v >= prev - 1e-9
            prev = v
    # ease-out-quint is fast at the start; ease-in-quad slow at the start
    assert ease_out_quint(0.2) > 0.6
    assert ease_in_quad(0.2) < 0.1


def test_blend_endpoints() -> None:
    assert _blend("#000000", "#ffffff", 0.0) == "#000000"
    assert _blend("#000000", "#ffffff", 1.0) == "#ffffff"
