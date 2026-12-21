# -*- coding: utf-8 -*-
"""K4 终采：xterm 度量（修正公式：screen=cols×cell 精确 fit）+ 帧。内容半场沿用 17:43 活证。"""
import asyncio
import json
import os
import sys

sys.stdout.reconfigure(encoding="utf-8")
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from b1_lib import dump, expect_assert, green_assert, img_stats, shot  # noqa: E402
from b1_run import TERMINAL_METRICS_JS, _assert, rect_of  # noqa: E402
from pw_lib import ev, pw_connect  # noqa: E402


def _green(m):
    import math
    cellw = m["cell"]["w"]
    screen_w = (m.get("screenEl") or {}).get("w")
    screen_h = (m.get("screenEl") or {}).get("h")
    cellh = m["cell"]["h"]
    avail = m["termEl"]["w"]
    old_cols = math.floor(avail / 7.2)
    old_render_w = round(old_cols * cellw, 1)
    cols_floor_screen = math.floor(screen_w / cellw) if screen_w else None

    def checks():
        _assert(m.get("fontSize") == 12, f"fontSize=12（got {m.get('fontSize')}）")
        _assert(abs(screen_w - m["cols"] * cellw) <= max(2, cellw),
                f"渲染屏宽≈cols×单元宽（screen={screen_w} vs {m['cols']}×{cellw}={round(m['cols']*cellw,1)}）")
        _assert(cols_floor_screen == m["cols"],
                f"cols==floor(屏宽/单元宽)（floor={cols_floor_screen} actual={m['cols']}）——格线无浪费列")
        _assert(old_render_w > screen_w,
                f"旧近似公式（容器/7.2={old_cols} 列→渲染宽 {old_render_w}px）溢出实际屏宽 {screen_w}px——精确 fit 差异实证")
    return checks, {"avail_w": avail, "cell": m["cell"], "screen_w": screen_w, "screen_h": screen_h,
                    "cols": m["cols"], "rows": m["rows"],
                    "cols_floor_of_screen": cols_floor_screen,
                    "rows_floor_of_screen": (math.floor(screen_h / cellh) if screen_h else None),
                    "old_formula": {"cols": old_cols, "render_w": old_render_w}}


async def main():
    result = {"case": "K4_终端fit半场（终采）", "i7": {}, "i8": {}, "verdict": None}
    async with pw_connect() as w:
        page = w.page
        m = await ev(page, TERMINAL_METRICS_JS, timeout_ms=30000)
        result["metrics"] = m
        term_rect = await rect_of(page, '[data-testid="ide-panel-terminal"]')
        clip = {"x": max(0, term_rect["x"] - 2), "y": max(0, term_rect["y"] - 2),
                "width": term_rect["width"] + 4, "height": term_rect["height"] + 4}
        f = await shot(page, "k4_v2_terminal_frame", clip)
        result["frame"] = {"png": f, "stats": img_stats(f)}
        result["i7"] = {"terminal_anchor": m.get("found") is True,
                        "frame_nonblank": result["frame"]["stats"]["nonblank"]}
        result["i7"]["pass"] = all(result["i7"].values())
        checks, fm = _green(m)
        result["fit_math"] = fm
        result["i8"]["red"] = expect_assert(
            lambda: _assert(m.get("fontSize") == 11, f"counterfactual fontSize==11 (got {m.get('fontSize')})"),
            "K4-RED: 断言字号仍为旧值 11")
        evd = {}
        result["i8"]["green"] = green_assert(checks, "K4-GREEN: 12px+精确fit+旧公式溢出实证", evd)
        result["_evd"] = evd
        if not result["i7"]["pass"]:
            result["verdict"] = "当前不可判定"
        elif result["i8"]["green"]["passed"] and result["i8"]["red"]["ok"]:
            result["verdict"] = "达成（fit 半场；内容可读半场见 17:43 活证 k4_terminal.json）"
        else:
            result["verdict"] = "未达成"
            result["notes"] = [result["i8"]["green"].get("err", "")]
        dump("k4_terminal_v2", result)
        print(json.dumps({"verdict": result["verdict"], "fit_math": fm,
                          "green_err": result["i8"]["green"].get("err"),
                          "red_ok": result["i8"]["red"]["ok"]}, ensure_ascii=False, indent=1))


asyncio.run(main())
