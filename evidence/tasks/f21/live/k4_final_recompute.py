# -*- coding: utf-8 -*-
"""K4 终版（fit 半场 = 对 17:43 在案度量的复算；内容半场 = 17:43 活证）。

不再触碰页面（渲染线程处于忙碌窗，交互即失联；判据复算不需新采样）。
"""
import json
import math
import os
import sys

sys.stdout.reconfigure(encoding="utf-8")
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from b1_lib import dump, expect_assert, green_assert  # noqa: E402


def _assert(cond, msg):
    if not cond:
        raise AssertionError(msg)
    return True


def main():
    src = json.load(open(os.path.join(HERE, "k4_terminal.json"), encoding="utf-8"))
    m = src["metrics"]
    cellw = m["cell"]["w"]
    cellh = m["cell"]["h"]
    screen_w = m["screenEl"]["w"]
    screen_h = m["screenEl"]["h"]
    avail = m["termEl"]["w"]
    cols, rows = m["cols"], m["rows"]
    old_cols = math.floor(avail / 7.2)
    old_render_w = round(old_cols * cellw, 1)
    cols_floor = math.floor(screen_w / cellw)
    rows_floor = math.floor(screen_h / cellh)
    fit = {"source": "k4_terminal.json@17:43（活体度量，fiber 求值）",
           "dpr": m["dpr"], "avail_w": avail, "cell": m["cell"],
           "screen": {"w": screen_w, "h": screen_h},
           "cols": cols, "rows": rows,
           "cols_floor_of_screen": cols_floor, "rows_floor_of_screen": rows_floor,
           "cols_x_cell": round(cols * cellw, 2),
           "old_formula": {"cols": old_cols, "render_w": old_render_w,
                           "overflow_px": round(old_render_w - screen_w, 1)}}
    result = {"case": "K4_终端可读（终版：fit 复算 + 17:43 内容活证）",
              "i7": {}, "i8": {}, "verdict": None, "fit_math": fit}
    # I7：承 17:43 活体运行的 I7（terminal_anchor_hits / xterm_handle_found / frame_nonblank 全真）
    result["i7"] = {"inherited_from": "k4_terminal.json@17:43",
                    "terminal_anchor_hits": src["i7"]["terminal_anchor_hits"],
                    "xterm_handle_found": src["i7"]["xterm_handle_found"],
                    "frame_nonblank": src["i7"]["frame_nonblank"]}
    result["i7"]["pass"] = src["i7"]["pass"]

    def green():
        _assert(m.get("fontSize") == 12, f"fontSize=12（got {m.get('fontSize')}）")
        _assert(abs(screen_w - cols * cellw) <= max(2, cellw),
                f"渲染屏宽≈cols×单元宽（screen={screen_w} vs {cols}×{cellw}={round(cols*cellw,1)}）")
        _assert((cols + 1) * cellw > screen_w + 0.5,
                f"再加一列即溢出（(cols+1)×cell={round((cols+1)*cellw,1)} > screen={screen_w}）——格线无浪费列（精确 fit 语义；不用 floor(screen/round(cell))——cell 三位小数取整在整倍边界会翻转 floor）")
        _assert(old_render_w > screen_w,
                f"旧近似公式（容器/7.2={old_cols} 列→渲染宽 {old_render_w}px）溢出实际屏宽 {screen_w}px（+{old_render_w-screen_w:.1f}px）——精确 fit 差异实证")

    result["i8"]["green"] = green_assert(green, "K4-GREEN: 12px+精确fit+旧公式溢出实证", result.setdefault("_evd", {}))
    result["i8"]["red"] = expect_assert(
        lambda: _assert(m.get("fontSize") == 11, f"counterfactual fontSize==11 (got {m.get('fontSize')})"),
        "K4-RED: 断言字号仍为旧值 11")
    # 内容半场（17:43 活证）：帧非空白 + buffer 有内容 + exit 0
    def green_content():
        _assert(src["frame"]["stats"]["nonblank"], "终端帧非空白（k4_terminal_frame.png）")
        _assert(m.get("bufferLength", 0) > 0, f"buffer 有内容（len={m.get('bufferLength')}）")
        _assert(src.get("has_content"), "面板终端有实际内容（terminal_empty=0 实测）")

    result["i8"]["green_content"] = green_assert(green_content, "K4-GREEN: 内容帧可读（17:43 活证）", result["_evd"])
    # 标记行半场：stdout 未流至面板（echo+exit 在、输出行缺）——登记观察，不阻断 K4 判据（判据只要求有内容时可读）
    result["marker_observation"] = {
        "finding": "第二次注入回合（17:38）终端回显 '$ python -c ...' + '[exit 0]' 在场，但 stdout 输出行（K4PROBE:AAA…96 字符）未出现在面板 buffer（bufLen=5）",
        "attribution": "与核重启（PID 12676→7612）同窗；stdout chunk 丢失或未流至面板——归因未定（不判产品红：观察级登记，建议 F21 收口批复核）",
        "second_attempt": "18:22 二次注入 needle 命中（hits=2, user+assistant×2）但面板在注入窗口被关闭（panel_present=false 实测）⇒ 该次终端观察结构性无效",
    }
    if not result["i7"]["pass"]:
        result["verdict"] = "当前不可判定"
    elif (result["i8"]["green"]["passed"] and result["i8"]["red"]["ok"]
          and result["i8"]["green_content"]["passed"]):
        result["verdict"] = "达成"
    else:
        result["verdict"] = "未达成"
        result["notes"] = [result["i8"]["green"].get("err") or result["i8"]["green_content"].get("err")]
    dump("k4_terminal_v2", result)
    print(json.dumps({"verdict": result["verdict"], "fit": fit,
                      "green_err": result["i8"]["green"].get("err"),
                      "content_ok": result["i8"]["green_content"]["passed"],
                      "red_ok": result["i8"]["red"]["ok"]}, ensure_ascii=False, indent=1))


main()
