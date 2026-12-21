# -*- coding: utf-8 -*-
"""Build a self-contained audition page (V1 vs V2) for human W9 V2 review.

Uses relative ``file://`` paths to the real assets so the page never goes stale
when the WAVs are regenerated. Output: ``audition_v2.html`` in this directory.

The page is evidence / review aid only; it is not a product asset.
"""

from __future__ import annotations

import html
import json
import os

REPO_ROOT = os.path.dirname(
    os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
)
AUDIO_DIR = os.path.join(REPO_ROOT, "modules", "模块15_音景资产", "assets", "audio")
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "audition_v2.html")

V1_REL = "../../../modules/模块15_音景资产/assets/audio"
V2_REL = "../../../modules/模块15_音景资产/assets/audio/v2"

AB_FAMILIES = [
    (
        "裁决 vs 提问（新语义同源可分）",
        [
            ("decision_required（裁决到达）", "f35_decision_required.wav"),
            ("question_asked（新·提问）", "f35_question_asked.wav"),
        ],
    ),
    (
        "#12 decision_required：V1 尖锐 → V2 圆润（重点）",
        [
            ("V1 decision_required", "f35_decision_required.wav"),
        ],
        "v1",
    ),
    (
        "#20 awaiting_elsewhere：V1 场景不明 → V2『别处需要你』",
        [
            ("V1 awaiting_elsewhere", "f35_awaiting_elsewhere.wav"),
        ],
        "v1",
    ),
    (
        "错误三音：V1 高频 FM → V2 低频柔化",
        [
            ("tool_rejected", "f35_tool_rejected.wav"),
            ("tool_failed", "f35_tool_failed.wav"),
            ("turn_failed", "f35_turn_failed.wav"),
        ],
        "v1",
    ),
    (
        "起搏 vs 连接恢复（新语义须可区分）",
        [
            ("root_pacing（新·主线程起搏）", "f35_root_pacing.wav"),
            ("connection_restored（网络恢复）", "f35_connection_restored.wav"),
        ],
    ),
]


def load(path):
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def player(src, label):
    return (
        '<div class="pl"><div class="lb">%s</div>'
        '<audio controls preload="none" src="%s"></audio></div>'
        % (html.escape(label), html.escape(src))
    )


def main() -> int:
    v1 = load(os.path.join(AUDIO_DIR, "manifest.json"))
    v2 = load(os.path.join(AUDIO_DIR, "v2", "manifest_v2.json"))
    v1_by_id = {r["id"]: r for r in v1["sounds"]}

    parts = []
    parts.append(
        """<!DOCTYPE html><html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>F35 V2 候选音景 · 人工听感 A/B（不代批）</title>
<style>
:root{--bg:#f6f7f9;--panel:#fff;--ink:#1f2430;--muted:#5b6472;--line:#dfe3ea;--accent:#3a4a6b;
--op:#2b6cb0;--nt:#b7791f;--er:#c53030}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);
font-family:-apple-system,BlinkMacSystemFont,"Segoe UI","Microsoft YaHei",sans-serif;line-height:1.55}
.wrap{max-width:1120px;margin:0 auto;padding:26px 18px 80px}
header{background:linear-gradient(135deg,#2b3a55,#3a4a6b);color:#fff;border-radius:14px;padding:24px 26px;margin-bottom:20px}
header h1{margin:0 0 8px;font-size:22px}header p{margin:4px 0;color:#dfe6f2;font-size:14px}
section{background:var(--panel);border:1px solid var(--line);border-radius:14px;padding:18px 20px;margin-bottom:18px}
h2{margin:0 0 12px;font-size:18px;border-left:5px solid var(--accent);padding-left:10px}
h3{margin:16px 0 6px;font-size:15px;color:#2f3a4d}
.grid{display:grid;grid-template-columns:1fr 1fr;gap:12px}
.grid3{display:grid;grid-template-columns:1fr 1fr 1fr;gap:12px}
.card{border:1px solid var(--line);border-radius:10px;padding:12px 14px;background:#fbfcfe}
.row{display:flex;align-items:center;gap:12px;flex-wrap:wrap;border-bottom:1px dashed #e5e9f0;padding:8px 0}
.row:last-child{border-bottom:0}.sid{font-weight:700;min-width:190px}.inv{color:var(--muted);font-size:12px}
.badge{font-size:12px;border-radius:999px;padding:1px 8px;font-weight:600}
.operation{color:var(--op);background:#e8f1fb}.notification{color:var(--nt);background:#fdf4e3}.error{color:var(--er);background:#fdeaea}
audio{height:34px;max-width:260px}.pl{display:flex;flex-direction:column;gap:4px}.lb{font-size:12px;color:var(--muted)}
.tag{font-size:12px;color:#6b4b9a;background:#f1ecfa;border:1px solid #d9cdf1;border-radius:999px;padding:1px 8px}
.small{font-size:13px;color:var(--muted)}.wide{grid-column:1/-1}
</style></head><body><div class="wrap">
<header><h1>F35 音景 V2 候选 · 人工听感 A/B</h1>
<p>V2 = <b>candidate</b>；运行期仍指 V1（本页不改变任何接线）。V1 资产逐字节未动。</p>
<p>请按下面的「重点 A/B」先听差异，再逐音裁决。<b>执行者不代批。</b></p></header>
"""
    )

    parts.append('<section><h2>重点 A/B（预期差异）</h2>')
    for item in AB_FAMILIES:
        title, sounds = item[0], item[1]
        parts.append("<h3>%s</h3><div class=\"grid3\">" % html.escape(title))
        for label, fname in sounds:
            parts.append('<div class="card">%s</div>' % player("%s/%s" % (V2_REL, fname), "V2 · " + label))
            if os.path.exists(os.path.join(AUDIO_DIR, fname)):
                parts.append('<div class="card">%s</div>' % player("%s/%s" % (V1_REL, fname), "V1 · " + label))
        parts.append("</div>")
    parts.append("</section>")

    parts.append('<section><h2>全量 22 音（V1 ↔ V2）</h2>')
    parts.append('<div class="small">V1 列在共享 20 音上存在；新语义（question_asked / root_pacing）只有 V2。</div>')
    for row in v2["sounds"]:
        sid = row["id"]
        cls = row["class"]
        v1row = v1_by_id.get(sid)
        parts.append('<div class="row"><div class="sid">%s</div><div class="inv">%s</div>'
                     '<span class="badge %s">%s</span>' % (
                         html.escape(sid), html.escape(row["inventoryId"]), cls, cls))
        if sid in ("question_asked", "root_pacing"):
            parts.append('<span class="tag">新语义</span>')
        if v1row:
            parts.append('<div>%s</div>' % player("%s/%s" % (V1_REL, v1row["asset"]), "V1"))
        else:
            parts.append('<div class="small">（V1 无）</div>')
        parts.append('<div>%s</div>' % player("%s/%s" % (V2_REL, row["asset"]), "V2"))
        parts.append("</div>")
    parts.append("</section>")

    parts.append(
        '<section><h2>裁决提示</h2><ul class="small">'
        "<li>自然/圆润/丰满/层次是否达标；长时连听是否有压力。</li>"
        "<li>#12 decision_required 是否仍有尖锐感；与 question_asked 是否同源可分。</li>"
        "<li>#20 awaiting_elsewhere 新场景『别处需要你』是否成立。</li>"
        "<li>error &gt; notification &gt; operation 的响度梯度是否成立；是否仍偏响。</li>"
        "<li>root_pacing 是否像『已恢复、继续』而非告警；与 connection_restored 是否易混。</li>"
        "</ul></section></div></body></html>\n"
    )

    with open(OUT, "w", encoding="utf-8", newline="\n") as f:
        f.write("".join(parts))
    print(OUT)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
