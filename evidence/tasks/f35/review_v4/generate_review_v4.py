# -*- coding: utf-8 -*-
"""Generate modules/模块15_音景资产/REVIEW_V4.html (single-file, 86 embedded WAVs).

One-off builder for F35 V4 four-version review page. Does NOT touch V1/V2/V3 assets.
"""
import base64
import csv
import json
import os
import re

ROOT = r"D:\eureka_agent"
AUDIO = os.path.join(ROOT, r"modules\模块15_音景资产\assets\audio")
OUT = os.path.join(ROOT, r"modules\模块15_音景资产\REVIEW_V4.html")
BRIEF = os.path.join(ROOT, r".trae\specs\f35-ux-soundscape\ledger\v4_design_brief.md")
METRICS_CSV = os.path.join(ROOT, r"test_reports\f35\v4_design\metrics_v1_v2_v3_v4.csv")
DELTA_JSON = os.path.join(ROOT, r"test_reports\f35\v4_design\v3_v4_delta.json")
V3_CARDS = os.path.join(ROOT, r"test_reports\f35\review_v4\v3_cards_source.json")

SOUNDS = [
    "madoka_engage", "madoka_disengage", "message_send", "ide_ref_dropped",
    "ide_drag_start", "ide_panel_toggle", "decision_submitted",
    "tool_permission_granted", "tool_permission_denied", "action_success",
    "turn_complete", "decision_required", "question_asked", "tool_rejected",
    "tool_failed", "turn_failed", "connection_lost", "connection_restored",
    "subagent_terminal", "bringup_done", "awaiting_elsewhere", "root_pacing",
]
FROZEN = ["madoka_engage", "madoka_disengage", "ide_ref_dropped", "ide_drag_start",
          "ide_panel_toggle", "decision_submitted", "action_success", "subagent_terminal"]
NEW = ["question_asked", "root_pacing"]


def load():
    m1 = json.load(open(os.path.join(AUDIO, "manifest.json"), encoding="utf-8"))
    m2 = json.load(open(os.path.join(AUDIO, "v2", "manifest_v2.json"), encoding="utf-8"))
    m3 = json.load(open(os.path.join(AUDIO, "v3", "manifest_v3.json"), encoding="utf-8"))
    m4 = json.load(open(os.path.join(AUDIO, "v4", "manifest_v4.json"), encoding="utf-8"))
    ms = {}
    for ver, m in (("v1", m1), ("v2", m2), ("v3", m3), ("v4", m4)):
        ms[ver] = {s["id"]: s for s in m["sounds"]}
    rows = list(csv.DictReader(open(METRICS_CSV, encoding="utf-8")))
    csvm = {(r["sound_id"], r["version"]): r for r in rows}
    delta = {x["id"]: x for x in json.load(open(DELTA_JSON, encoding="utf-8"))["perSound"]}
    v3cards = {x["sound_id"]: x for x in json.load(open(V3_CARDS, encoding="utf-8"))}
    brief = {}
    for line in open(BRIEF, encoding="utf-8").read().splitlines():
        if not line.startswith("|"):
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) >= 11 and cells[0].isdigit() and cells[1] in SOUNDS:
            brief[cells[1]] = {"pos": cells[2].replace("**", ""), "root": cells[3].replace("**", ""), "means": cells[4].replace("**", "")}
    return ms, csvm, delta, v3cards, brief


def fnum(x):
    v = float(x)
    if v == int(v):
        return str(int(v))
    return ("%.2f" % v).rstrip("0").rstrip(".")


def b64(path):
    return base64.b64encode(open(path, "rb").read()).decode("ascii")


def audio_tag(key, sid, ver):
    folder = os.path.join(AUDIO, "" if ver == "v1" else ver)
    path = os.path.join(folder, "f35_%s.wav" % sid)
    data = b64(path)
    return ('<audio id="aud-%s-%s" data-audio-for="%s:%s" data-sound-id="%s" data-version="%s" '
            'preload="none" src="data:audio/wav;base64,%s"></audio>' % (ver, sid, ver, sid, sid, ver.upper(), data))


def notes_text(sound):
    if not sound or not sound.get("notes"):
        return "—"
    parts = []
    for n in sound["notes"]:
        parts.append("%s（at %sms · %sms · ×%s · %s/%s）" % (
            n.get("pitch"), fnum(n.get("atMs", 0)), fnum(n.get("ms", 0)),
            fnum(n.get("gain", 0)), n.get("synth"), n.get("envelope")))
    return " → ".join(parts)


def fx_text(sound, frozen):
    fx = sound.get("fx") or {}
    peak = fx.get("peaking") or []
    if peak:
        pk = "、".join("%sHz %sdB Q%s" % (fnum(p.get("f0Hz")), fnum(p.get("gainDb")), fnum(p.get("q"))) for p in peak)
    else:
        pk = "无"
    order = fx.get("lowpassOrder", 2)
    sat = fx.get("satDrive", 0)
    sat_s = "satDrive 0（无饱和）" if float(sat) == 0 else "satDrive %s" % fnum(sat)
    extra = ""
    if "attackScale" in fx:
        extra = " · attackScale %s / releaseScale %s" % (fnum(fx.get("attackScale")), fnum(fx.get("releaseScale")))
    if fx.get("harmonics"):
        extra += " · harmonics %s" % "/".join(fnum(h) for h in fx["harmonics"])
    return "低通 %sHz（%s 阶） · 峰切 %s · %s · reverb %sms/%s%%%s · fadeIn %sms / fadeOut %sms%s" % (
        fnum(fx.get("lowpassHz")), order, pk, sat_s, fnum(fx.get("reverbMs")),
        fnum(round(float(fx.get("reverbWet", 0)) * 100, 1)), extra,
        fnum(fx.get("fadeInMs")), fnum(fx.get("fadeOutMs")),
        "（冻结：同 V3）" if frozen else "")


def chip(label, text):
    return '<span class="delta-chip">%s <span class="dv">%s</span></span>' % (label, text)


def pct(a, b):
    if float(a) == 0:
        return "—"
    return "%+.1f%%" % ((float(b) - float(a)) / float(a) * 100.0)


def signed(v, unit="", nd=2):
    f = float(v)
    s = ("%+." + str(nd) + "f") % f
    s = s.rstrip("0").rstrip(".") if "." in s else s
    if s in ("+0", "-0"):
        s = "0"
    return s + unit


def main():
    ms, csvm, delta, v3cards, brief = load()

    # ---------------- CSS ----------------
    css = r"""
:root{
  --bg:#f6f7f9; --panel:#ffffff; --ink:#1f2430; --muted:#5b6472; --line:#dfe3ea;
  --op:#2b6cb0; --op-bg:#e8f1fb; --nt:#b7791f; --nt-bg:#fdf4e3; --er:#c53030; --er-bg:#fdeaea;
  --accent:#3a4a6b; --v1:#8a94a3; --v1-bg:#eef2f7; --v2:#2b5c9e; --v2-bg:#e6effb;
  --v3:#2f855a; --v3-bg:#e7f4ec; --v4:#6b46c1; --v4-bg:#f1ecfa;
}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--ink);
  font-family:-apple-system,BlinkMacSystemFont,"Segoe UI","Microsoft YaHei","PingFang SC",sans-serif;
  line-height:1.6;font-size:15px}
.wrap{max-width:1280px;margin:0 auto;padding:28px 20px 80px}
header.top{background:linear-gradient(135deg,#2b3a55,#4a3a6b);color:#fff;border-radius:14px;padding:26px 28px;margin-bottom:22px}
header.top h1{margin:0 0 8px;font-size:24px;letter-spacing:.5px}
header.top p{margin:4px 0;color:#e2dff0;font-size:14px}
.pill{display:inline-block;background:rgba(255,255,255,.16);border:1px solid rgba(255,255,255,.3);
  border-radius:999px;padding:2px 10px;font-size:12px;margin:2px 6px 2px 0}
nav.toc{background:var(--panel);border:1px solid var(--line);border-radius:12px;padding:12px 16px;margin-bottom:22px;
  display:flex;gap:8px;flex-wrap:wrap;position:sticky;top:0;z-index:30}
nav.toc a{color:var(--accent);text-decoration:none;font-size:13px;padding:4px 10px;border-radius:8px;border:1px solid var(--line)}
nav.toc a:hover{background:#eef2f8}
section{background:var(--panel);border:1px solid var(--line);border-radius:14px;padding:22px 24px;margin-bottom:22px}
h2{margin:0 0 14px;font-size:20px;border-left:5px solid var(--accent);padding-left:12px}
h3{margin:20px 0 8px;font-size:16px;color:#2f3a4d}
p{margin:8px 0}
ul,ol{margin:8px 0;padding-left:22px}
li{margin:4px 0}
b{color:#111}
.mono{font-family:ui-monospace,SFMono-Regular,Consolas,"Courier New",monospace}
.small{font-size:13px}
.muted{color:var(--muted)}
.lead{color:var(--muted);font-size:14px}
.grid2{display:grid;grid-template-columns:1fr 1fr;gap:14px}
.panel{border:1px solid var(--line);border-radius:10px;padding:14px 16px;background:#fbfcfe}
.panel h3{margin-top:0}
.note{font-size:13px;color:var(--muted);background:#f7f9fc;border:1px dashed var(--line);border-radius:8px;padding:8px 12px}
.badge{display:inline-block;font-size:12px;padding:1px 8px;border-radius:999px;font-weight:600}
.badge.operation{color:var(--op);background:var(--op-bg);border:1px solid #c6dbf2}
.badge.notification{color:var(--nt);background:var(--nt-bg);border:1px solid #efdcb5}
.badge.error{color:var(--er);background:var(--er-bg);border:1px solid #f2c4c4}
.layerbar{display:flex;gap:12px;flex-wrap:wrap;margin:12px 0}
.layer{flex:1 1 220px;border-radius:10px;padding:12px 14px;border:1px solid var(--line)}
.layer.operation{background:var(--op-bg);border-color:#c6dbf2}
.layer.notification{background:var(--nt-bg);border-color:#efdcb5}
.layer.error{background:var(--er-bg);border-color:#f2c4c4}
.layer .t{font-weight:700;font-size:15px}
.layer .d{font-size:13px;color:var(--muted)}
.cards{display:grid;grid-template-columns:1fr;gap:16px}
.card{border:1px solid var(--line);border-left:6px solid var(--accent);border-radius:12px;padding:16px 18px;background:#fff}
.card.operation{border-left-color:var(--op)}
.card.notification{border-left-color:var(--nt)}
.card.error{border-left-color:var(--er)}
.card.is-new{box-shadow:0 0 0 2px var(--v4-bg) inset}
.card.is-frozen{background:linear-gradient(180deg,#fbfcfe,#fff)}
.card-head{display:flex;justify-content:space-between;align-items:flex-start;gap:12px;flex-wrap:wrap}
.card-title{display:flex;align-items:center;gap:8px;flex-wrap:wrap}
.sid{font-weight:700;font-size:16px}
.idx{color:var(--muted);font-size:13px}
.inv{color:var(--muted);font-size:13px}
.prio{font-size:12px;color:#3d4a5c;background:#eef2f8;border:1px solid var(--line);border-radius:999px;padding:1px 8px}
.tag{font-size:12px;border-radius:999px;padding:1px 9px;font-weight:700}
.tag.new{color:#5a3d86;background:var(--v4-bg);border:1px solid #cdbcec}
.tag.frozen{color:#3d4a5c;background:#eef2f8;border:1px solid #c9d3e0}
.tag.tuned{color:#1e6b34;background:var(--v3-bg);border:1px solid #9fd3ac}
.semantic{color:#3a4353;margin:8px 0 6px;font-size:14px}
.sep{color:#b3bac6}
.ab-row{display:grid;gap:10px;margin:10px 0 4px;grid-template-columns:repeat(4,1fr)}
.ab-row.three{grid-template-columns:repeat(3,1fr)}
.ab-side{border:1px solid var(--line);border-radius:10px;padding:10px 12px;background:#fbfcfe;min-width:0}
.ab-side.v1{border-left:4px solid var(--v1);background:#f7f8fa}
.ab-side.v2{border-left:4px solid var(--v2);background:#f7fbff}
.ab-side.v3{border-left:4px solid var(--v3);background:#f4fbf6}
.ab-side.v4{border-left:4px solid var(--v4);background:#faf7ff;box-shadow:0 0 0 1px #e6dcf7 inset}
.ab-side.disabled{opacity:.62}
.ab-label{font-size:12px;color:var(--muted);font-weight:700;margin-bottom:6px}
.ab-meta{font-size:12px;color:var(--muted);margin-top:6px}
.play-btn{cursor:pointer;border:1px solid #c9d6ea;background:#eef4fd;color:#1e4b86;
  border-radius:9px;padding:7px 14px;font-size:13.5px;font-weight:600;white-space:nowrap}
.play-btn:hover{filter:brightness(.97)}
.play-btn.v1{background:var(--v1-bg);color:#3d4a5c;border-color:#c9d3e0}
.play-btn.v2{background:var(--v2);color:#fff;border-color:var(--v2)}
.play-btn.v3{background:var(--v3);color:#fff;border-color:var(--v3)}
.play-btn.v4{background:var(--v4);color:#fff;border-color:var(--v4)}
.play-btn.playing{box-shadow:0 0 0 3px rgba(107,70,193,.20)}
.play-btn:disabled{cursor:not-allowed;opacity:.55}
.ab-btn{cursor:pointer;border:1px solid #cdbcec;background:var(--v4-bg);color:#5a3d86;border-radius:9px;
  padding:7px 14px;font-size:13px;font-weight:600;white-space:nowrap}
.ab-btn.playing{box-shadow:0 0 0 3px rgba(90,61,134,.16)}
.field{display:grid;grid-template-columns:140px 1fr;gap:10px;padding:6px 0;border-top:1px dashed #eceff4}
.field .k{color:var(--muted);font-size:13px;font-weight:600}
.field .v{font-size:14px;min-width:0}
.upg{font-size:13.5px;margin:3px 0}
.upg .u-prob{color:#a33;font-weight:700}
.upg .u-root{color:#8a6d1a;font-weight:700}
.upg .u-mean{color:#1e6b34;font-weight:700}
.upg .u-freeze{color:#5a3d86;font-weight:700}
.delta-grid{display:flex;gap:8px;flex-wrap:wrap;margin-top:8px}
.delta-chip{display:inline-flex;gap:6px;align-items:baseline;font-size:12.5px;background:#f4f7fb;
  border:1px solid var(--line);border-radius:999px;padding:3px 10px;color:#33415a}
.delta-chip .dv{color:#1e6b34;font-weight:700;font-family:ui-monospace,SFMono-Regular,Consolas,monospace}
table{width:100%;border-collapse:collapse;font-size:13px}
th,td{border:1px solid var(--line);padding:6px 8px;text-align:left;vertical-align:top}
thead th{background:#f1f4f9}
.table-scroll{overflow-x:auto}
.maxtrix th,.maxtrix td{white-space:nowrap;font-family:ui-monospace,SFMono-Regular,Consolas,monospace;font-size:12px}
.maxtrix td.txt,.maxtrix th.txt{font-family:inherit}
.maxtrix thead tr:first-child th{position:sticky;top:56px;z-index:6}
.maxtrix thead tr:nth-child(2) th{position:sticky;top:88px;z-index:6}
.maxtrix tbody tr:nth-child(even){background:#fafbfd}
.maxtrix .grp-v1{background:#eceff4}.maxtrix .grp-v2{background:#e8f0fa}
.maxtrix .grp-v3{background:#e9f5ee}.maxtrix .grp-v4{background:#f4eefc}
.summary{display:flex;gap:12px;flex-wrap:wrap;margin:10px 0}
.sumcard{flex:1 1 160px;border-radius:10px;padding:14px 16px;border:1px solid var(--line)}
.sumcard.operation{background:var(--op-bg);border-color:#c6dbf2}
.sumcard.notification{background:var(--nt-bg);border-color:#efdcb5}
.sumcard.error{background:var(--er-bg);border-color:#f2c4c4}
.sumcard.neutral{background:var(--v4-bg);border-color:#cdbcec}
.sumcard .n{font-size:26px;font-weight:800}
.sumcard .l{font-size:13px;color:var(--muted)}
.abguide{display:grid;grid-template-columns:1fr;gap:10px;margin:10px 0}
.abguide-item{border:1px solid var(--line);border-radius:10px;padding:10px 14px;background:#fbfcfe;
  display:flex;justify-content:space-between;gap:12px;flex-wrap:wrap;align-items:center}
.abguide-head{display:flex;gap:8px;flex-wrap:wrap;align-items:baseline;max-width:760px}
.abguide-btns{display:flex;gap:8px;flex-wrap:wrap}
.warnbox{background:#fff8e6;border:1px solid #f0dca4;border-radius:10px;padding:12px 16px;color:#6b531a;font-size:13.5px}
.warnbox.green{background:var(--v4-bg);border-color:#cdbcec;color:#4a3374}
.w9-opts{white-space:nowrap}
.w9-btn{cursor:pointer;border:1px solid #c9d6ea;background:#fff;color:#2c3e57;border-radius:7px;padding:3px 10px;font-size:12.5px;margin-right:6px}
.w9-btn.pass{background:#e6f4ea;border-color:#9fd3ac;color:#1e6b34;font-weight:700}
.w9-btn.mod{background:#fdeaea;border-color:#f0b5b5;color:#a32b2b;font-weight:700}
.w9-note{width:100%;min-width:200px;border:1px solid var(--line);border-radius:7px;padding:4px 8px;font-size:12.5px}
footer{background:#2b3a55;color:#cfd8e8;border-radius:14px;padding:22px 26px;font-size:13.5px}
footer b{color:#fff}
footer h2{color:#fff;border-left-color:#b9a7e8}
footer a{color:#d9cef5}
code{background:#eef1f6;border-radius:4px;padding:1px 6px;font-size:12.5px}
.legend{display:flex;gap:16px;flex-wrap:wrap;margin:8px 0}
.legend span{font-size:13px}
.dot{display:inline-block;width:11px;height:11px;border-radius:3px;margin-right:5px;vertical-align:middle}
.dot.v1{background:var(--v1)} .dot.v2{background:var(--v2)} .dot.v3{background:var(--v3)} .dot.v4{background:var(--v4)}
.two-col{display:grid;grid-template-columns:1fr 1fr;gap:14px}
@media (max-width:980px){
  .grid2,.two-col{grid-template-columns:1fr}
  .ab-row,.ab-row.three{grid-template-columns:1fr 1fr}
  .field{grid-template-columns:1fr}
  .maxtrix thead tr:first-child th,.maxtrix thead tr:nth-child(2) th{position:static}
}
@media (max-width:620px){
  .ab-row,.ab-row.three{grid-template-columns:1fr}
  .wrap{padding:16px 12px 60px}
  section{padding:16px 14px}
}
"""

    # ---------------- header / nav ----------------
    header = """
<header class="top">
  <h1>F35 · Eureka 音景 V4 审查（V1 / V2 / V3 / V4 四版对比）</h1>
  <p>22 音 / 19 语义 = 20 个既有音的全量四版对比 + 2 个新增语义（<code>question_asked</code> / <code>root_pacing</code>，自 V2 起新增、无 V1）。<b>86 段音频全部内嵌</b>（V1 20 + V2 22 + V3 22 + V4 22），可离线双击试听。</p>
  <p>V4 = <b>candidate（候选）</b>，<b>未接线</b>；运行期仍指 <b>V1</b>。V3 基底为 <b>8 音冻结（V4==V3 逐字节相同）+ 14 音去毛刺/圆润调优</b>。V1/V2/V3 的 REVIEW 与音频资产逐字节保留，本页仅新增。</p>
  <div>
    <span class="pill">本页为审查辅助</span>
    <span class="pill">V4 未接线 · 运行时仍 V1</span>
    <span class="pill">不代表 W9 签收</span>
    <span class="pill">不宣称 F35 闭合</span>
  </div>
  <div class="legend">
    <span><span class="dot v1"></span>V1 = 现行运行时（灰）</span>
    <span><span class="dot v2"></span>V2 = 上一代候选（蓝）</span>
    <span><span class="dot v3"></span>V3 = 上一条候选（绿）</span>
    <span><span class="dot v4"></span>V4 = 本次候选（紫）</span>
  </div>
</header>

<nav class="toc">
  <a href="#philosophy">一、全局设计理念（V4）</a>
  <a href="#details">二、设计细节</a>
  <a href="#sounds">三、逐音卡片（22 · 四/三试听）</a>
  <a href="#matrix">四、四版对比 + 试听指引</a>
  <a href="#chatbox">五、chatbox 两音专区</a>
  <a href="#w9">六、W9 辅助区</a>
  <a href="#footer">七、页脚免责</a>
</nav>
"""

    # ---------------- section 1 ----------------
    phil = """
<section id="philosophy" data-section="philosophy">
  <h2>一、全局设计理念（V4：在 V3 语义与时长之上，只做去毛刺 / 圆润）</h2>
  <p class="lead">Eureka 音景不是「配乐」，而是<strong>低干扰的操作 / 状态反馈层</strong>。判断标准是「听者能否在不看屏幕时辨认发生了什么」，而不是「好听」。V4 不新增音高、音程与语义，只针对 V3 残留的<b>电音毛刺、生硬瞬态、金属尾音</b>做一轮「干净合成链」收敛：去饱和、sine 主导低阶谐波、4 阶陡低通、smoothstep 包络、平滑短 IR、末端长 fade。</p>

  <h3>功能反馈，不是音乐</h3>
  <ul>
    <li>每条音对应一个「人类可能错过」的事态；已有视觉信号者只做冗余增强，<strong>不替代视觉</strong>。</li>
    <li>短（60–560ms）、单声道、44.1kHz / PCM16，尽量不占注意力；<b>V4 全部时长与 V3 相同</b>。</li>
    <li>单一声乐词汇：E/A 音高族 + 基础音色；V4 音色集<b>不含 FM</b>，且调优音<b>不含 tanh 软饱和</b>（manifest <code>saturationFree=true</code> / <code>lowpassOrder=4</code>）。</li>
    <li>静音不丢信息：19 项语义均有视觉信号，chatbox 两音也有视觉。</li>
  </ul>

  <h3>四项目标：自然 / 圆润 / 丰满 / 层次（V4 的落点）</h3>
  <div class="grid2">
    <div class="panel">
      <h3>自然（去合成器锐边）</h3>
      <ul>
        <li>attack <b>≥12ms 目标</b>、smoothstep / 指数包络；前端问题音（#17/#18/#21）实测起音放慢到 <b>12–13ms</b>。</li>
        <li>4 阶 Butterworth 陡低通：operation <b>5.8–6.2kHz</b>、notification <b>4.4–4.8kHz</b>、error <b>3.5–3.7kHz</b>。</li>
        <li>文件末尾 <b>≥30–70ms smoothstep fade</b>，绝不硬截断在非零样本。</li>
      </ul>
    </div>
    <div class="panel">
      <h3>圆润（去金属 / 电音感）</h3>
      <ul>
        <li><b>去掉 tanh 软饱和</b>（调优音 <code>satDrive=0</code>），厚度改由低电平 2 次谐波提供（偶次、body 而非 buzz）。</li>
        <li><b>sine 主导 + 少量低阶谐波</b>（2/3 次，陡滚降；无 4 次以上）：TRIANGLE 0.10/0.035、MARIMBA 0.13/0.05，重毛刺音再降到 0.05–0.08/0.02–0.03。</li>
        <li>V3 的 950Hz 峰切（去鼻音）按音保留；V4 不再新增鼻音带提升。</li>
      </ul>
    </div>
    <div class="panel">
      <h3>丰满（不是单音 ping）</h3>
      <ul>
        <li><b>分层叠加保持不变</b>：sub-octave body（操作）、SINE pad（提示）、八度 / 纯五补充（提示长音）、终止式（bringup）。</li>
        <li>V4 只改音色与包络，不改音型与和声；#20 保留 E4/B4/E5 确定性终止式。</li>
        <li>reverb 更平滑、更短、更干（35–150ms / 湿 3.5–11%），空间感不抢主体。</li>
      </ul>
    </div>
    <div class="panel">
      <h3>层次（三类不同增强方向）</h3>
      <ul>
        <li><b>operation = 质感</b>（body + 中高截止 + 极短空间），仍是「轻触」。</li>
        <li><b>notification = 和声丰满 + 余韵</b>（pad + 协和音程 + 更长 release，reverb 更干更短）。</li>
        <li><b>error = 低频重量 + 柔化</b>（E2 低音区 + 3.5–3.7kHz 低通 + 950Hz 峰切 + 下解尾音，去饱和后不刺）。</li>
      </ul>
    </div>
  </div>

  <h3>长时「驾驶体验」：无压力、无负担</h3>
  <p>压力感主要来自三件事：<b>高频能量密度</b>、<b>瞬态峰值</b>、<b>重复音的同质度</b>。V4 在 V3 已离开刺耳区的基础上继续下降，且不改变三档响度梯度：</p>
  <ul>
    <li><b>高频能量密度</b>（谱质心 / 谱平坦度 / &gt;4kHz）：14 个调优音谱质心<b>全部下降 -57 ~ -291Hz</b>；谱平坦度（毛刺代理）<b>全部下降 3.7–13.8dB</b>；&gt;4kHz 能量<b>全部下降 16–49dB</b>。典型：#12 6571→730→676→<b>479Hz</b>、#21 3317→713→622→<b>443Hz</b>。</li>
    <li><b>瞬态峰值</b>：V4 去饱和后峰值可略抬（如 #3 -15.51→-13.33 dBFS），但 RMS 仍按类校准（op -24 / notification -22 / error -20.7），<b>存在感靠低频厚度与谐波，不靠惊吓</b>。</li>
    <li><b>同质度</b>：同类统一音高族与音色语法，语义靠「方向 / 长短 / 和声」区分；V4 不动语义区分，只让音色更纯。</li>
  </ul>

  <h3>可调可关；默认 100% 全开（人类裁决 D2）</h3>
  <ul>
    <li>设置面板可逐项开关 / 调音量：总开关、三类、22 个事件、chatbox 两音、焦点策略；提供「恢复默认（100%）」。</li>
    <li>层级：<code>master &gt; class &gt; event</code>；音量 = master × class × event，任一层为 0 即静音。</li>
    <li>读取配置失败 → fail-safe 静音（内存态 enabled=false），不写坏持久化；正常读取 = 100%。</li>
  </ul>

  <div class="warnbox">
    <b>V1 / V2 / V3 / V4 边界：</b>V4 为候选重设计，<code>status=candidate</code>、<code>runtimeWired=false</code>；运行时 catalog / settings / 适配器<b>仍指 V1</b>。V1 <code>REVIEW.html</code>、V2 <code>REVIEW_V2.html</code>、V3 <code>REVIEW_V3.html</code> 与 V1/V2/V3/V4 全部音频资产逐字节保留（V4 仅新增）。本页只做四版审查辅助，不改变任何接线。
  </div>
</section>
"""

    # ---------------- section 2 ----------------
    details = """
<section id="details" data-section="details">
  <h2>二、设计细节（V4 干净合成链）</h2>

  <div class="grid2">
    <div class="panel">
      <h3>V4 合成与包络</h3>
      <ul>
        <li><b>sine 主导 + 低阶谐波</b>：基频用 SINE，TRIANGLE / MARIMBA 只贡献 2/3 次谐波（峰值归一，陡滚降），无 4 次以上。</li>
        <li><b>无 / 极低 saturation</b>：14 个调优音 <code>satDrive=0</code>（manifest <code>saturationFree=true</code>）；8 冻结音保持 V3 原参数（含 V3 的 tanh），因为要求逐字节相同。</li>
        <li><b>smoothstep / 指数包络</b>：attack ≥12ms 目标 + 指数衰减 + smoothstep release；<code>attackScale</code> 1.15–1.6、<code>releaseScale</code> 1.3–1.6 按问题位置放大。</li>
        <li>音高 / 音色由 <b>pytheory</b>（构建期，MIT）提供，仅冻结音用；运行时零 pytheory、零新增 npm 音频依赖。</li>
      </ul>
    </div>
    <div class="panel">
      <h3>V4 确定性管线（生成期固化）</h3>
      <ol>
        <li>sine 基频 + 2/3 次低阶谐波（峰值归一）；</li>
        <li>V4 包络（≥12ms smoothstep 起音 + 指数衰减 + smoothstep 释放）；</li>
        <li>绝对偏移叠加（body / pad / 和声 / 终止式保持不变）；</li>
        <li>trim → 高通 → peaking 峰切（可选）→ <b>4 阶陡低通</b>；</li>
        <li><b>平滑短 IR reverb</b>（指数衰减 + 4ms smoothstep 起振，少早期反射）；</li>
        <li>去 DC → 拟合目标时长（与 V3 相同）→ 分类 RMS 校准 → peak 封顶；</li>
        <li>smoothstep 淡入 / 淡出（尾 ≥30–70ms）→ PCM16 / 单声道 / 44.1kHz；</li>
        <li>写 manifest（SHA-256 / 时长 / peak / RMS / metrics，无时间戳）。</li>
      </ol>
      <p class="small muted">8 冻结音<b>不走 V4 管线</b>：<code>sounds_v4/gen_&lt;id&gt;.py</code> 直接复用 V3 core + V3 SPEC，WAV 与 V3 逐字节相同，仅补 manifest 字段（<code>spectralFlatness</code> / <code>frozenFromV3</code>）。</p>
    </div>
  </div>

  <h3>三类差异化增强（V4 继续拉开三者方向）</h3>
  <div class="table-scroll">
  <table>
    <thead><tr><th>维度</th><th><span class="badge operation">operation 操作</span></th><th><span class="badge notification">notification 提示</span></th><th><span class="badge error">error 错误</span></th></tr></thead>
    <tbody>
      <tr><td>目标</td><td>轻触确认、不打扰</td><td>温和引起注意、圆润愉悦</td><td>明确但不刺耳、不惊吓</td></tr>
      <tr><td><b>增强方向</b></td><td><b>质感</b></td><td><b>和声丰满 + 余韵</b></td><td><b>低频重量 + 柔化</b></td></tr>
      <tr><td>音区</td><td>E4–A5（短）</td><td>E3–A5（中）</td><td>E2–E3（低）</td></tr>
      <tr><td>音色 / 分层</td><td>SINE 主体 + 低阶 TRIANGLE 谐波；极短 sub body</td><td>SINE pad + MARIMBA 主音 + TRIANGLE 和声；八度 / 纯五 + pad 尾韵</td><td>SINE 主体 + 低阶谐波 + 低频 body + 下解尾音</td></tr>
      <tr><td>低通（4 阶）</td><td>5.8–6.2kHz</td><td>4.4–4.8kHz</td><td>3.5–3.7kHz</td></tr>
      <tr><td>峰切（去鼻音）</td><td>无</td><td>950Hz -2.0 ~ -2.5dB（按需）</td><td>950Hz -4.0dB</td></tr>
      <tr><td>reverb</td><td>35–75ms / 湿 3.5–7.5%</td><td>60–150ms / 湿 6–11%</td><td>110–140ms / 湿 10–13%</td></tr>
      <tr><td>饱和</td><td><b>0（无 tanh）</b></td><td><b>0（无 tanh）</b></td><td><b>0（无 tanh）</b></td></tr>
      <tr><td>RMS / peak 上限</td><td>-24 / -7 dBFS</td><td>-22 / -5 dBFS</td><td>-20.7 / -4 dBFS</td></tr>
    </tbody>
  </table>
  </div>
  <p class="small muted">为什么必须不同：如果三类都用同一套 reverb / lowpass，只有「音量大小」区分，听感仍会像同一个合成器在响；V4 让三类在音区、谐波、空间、峰切、尾音方向上都不同，才形成「层次」。</p>

  <h3>响度梯度（V4 维持 V3 收窄级差）</h3>
  <ul>
    <li>operation <b>-24.0</b> / notification <b>-22.0</b> / error <b>-20.7</b> dBFS RMS；<code>question_asked</code> -22.8dB、<code>awaiting_elsewhere</code> -23.0dB。</li>
    <li>peak 上限 -7 / -5 / -4 dBFS 封顶；V4 实测均低于上限，未削波。</li>
    <li>14 调优音<b>时长全部与 V3 相同</b>；响度梯度不变，避免「换版本即换音量」的错觉。</li>
  </ul>

  <h3>单 AudioContext / 单播放出口</h3>
  <p>运行时仅 Web Audio 一路：唯一 <code>AudioContext</code>、唯一 <code>play</code> 出口、唯一事件枚举、唯一映射表、唯一配置源（<code>settings.soundscape</code>）。资产用 Web Audio 解码，不额外起播放器，不新增第二套音频通道。</p>

  <h3>门控层级与焦点策略</h3>
  <ul>
    <li><b>gate 层级</b>：总开关 &gt; 分类开关 &gt; 事件开关；音量 = master × class × event；chatbox 单独按 master × chatbox.master × chatbox.event。</li>
    <li><b>focusPolicy</b>：<code>always</code>（默认，始终播） / <code>unfocused-only-for-notification</code>（窗口失焦时只播 notification 类，非提示类改为 suppressed:focus）。</li>
    <li><b>试听（preview）</b>：绕过冷却 / 去重 / 层门控与 chatbox / 焦点层门控，但<b>遵守总 / 分类 / 事件（chatbox 遵守 chatbox）真实电平</b>。</li>
  </ul>

  <h3>chatbox 两音边界（D5）</h3>
  <ul>
    <li>判据：<code>!madokaEnabled &amp;&amp; phase === 'idle'</code> → 进入 chatbox 态。</li>
    <li>只放行 <b>P-01 turn_complete（输出完成）</b> 与 <b>P-04 turn_failed（异常）</b> 两个语义；其余 20 个 eureka 声音 ID（含新增 2 个）一律 <code>suppressed:layer</code>。</li>
    <li>chatbox 工具错误折叠为「异常」（复用 P-04 资产）；两音是「基础反馈」，不是 eureka 能力，也不证明 eureka 开启。</li>
    <li>总开关关闭时，chatbox 两音同样静音。chatbox 两音在 V4 中<b>均属调优音</b>（#11 全程圆润、#16 全段圆润）。</li>
  </ul>

  <h3>OS 通知静音（D4）</h3>
  <p>Electron <code>NotificationService</code> 透传 <code>silent</code>；eureka 相关通知 payload 设 <code>silent:true</code>，因此 eureka 音 = f35 自有 WAV，不与系统提示音双响；非 eureka 通知保留原行为。不新增第二套通知通道。</p>

  <h3>防骚扰（D7 · V4 不变）</h3>
  <div class="grid2">
    <div class="panel">
      <ul>
        <li>同 <code>dedupeKey</code> 去重：<b>2s</b>（LRU 256）</li>
        <li>同声音 ID 冷却：<b>800ms</b></li>
        <li>分类冷却：operation <b>120ms</b> / notification <b>300ms</b> / error <b>1500ms</b></li>
        <li>全局最小间隔：<b>100ms</b></li>
      </ul>
    </div>
    <div class="panel">
      <ul>
        <li>最大并发声部：<b>3</b>（超出按优先级淘汰最低者，20ms 淡出）</li>
        <li>优先级抢占：<b>P0（裁决/拒绝/错误） &gt; P1（完成/启闭/提交） &gt; P2（操作/连接） &gt; P3（环境/后续）</b></li>
        <li>突发聚合：500ms 窗口（P-06 / P-05 / P-08）；错误抑制窗口 1500ms</li>
        <li>缺 dedupeKey：允许播放 + debug 记录（fail-open for feedback）</li>
      </ul>
    </div>
  </div>
</section>
"""

    # ---------------- section 3: cards ----------------
    card_parts = []
    for i, sid in enumerate(SOUNDS, 1):
        v3c = v3cards[sid]
        s4 = ms["v4"][sid]
        s3 = ms["v3"][sid]
        s2 = ms["v2"][sid]
        s1 = ms["v1"].get(sid)
        is_new = sid in NEW
        frozen = sid in FROZEN
        cls = s4["class"]
        inv = s4["inventoryId"]
        prio = v3c["prio"]
        semantic = v3c["semantic"]
        fields = {k: v for k, v in v3c["fields"]}

        versions = ["v2", "v3", "v4"] if is_new else ["v1", "v2", "v3", "v4"]
        labels = {
            "v1": "V1 · 对照（现行运行时）",
            "v2": "V2 · 上一代候选",
            "v3": "V3 · 上一条候选",
            "v4": "V4 · 本次候选（未接线）",
        }
        sides = []
        for ver in versions:
            src = ms[ver][sid]
            key = "%s:%s" % (ver, sid)
            if ver == "v1" and not s1:
                sides.append(
                    '<div class="ab-side v1 disabled"><div class="ab-label">%s</div>'
                    '<button class="play-btn v1" disabled>V1 无此音</button>'
                    '<div class="ab-meta">—（V1 无此音）</div></div>' % labels[ver])
                continue
            sides.append(
                '<div class="ab-side %s"><div class="ab-label">%s</div>'
                '<button class="play-btn %s" data-play="%s" data-label="▶ 试听 %s">▶ 试听 %s</button>'
                '<div class="ab-meta">%s ms · peak %s · RMS %s dBFS</div>%s</div>' % (
                    ver, labels[ver], ver, key, ver.upper(), ver.upper(),
                    fnum(src["durationMs"]), fnum(src["peakDbfs"]), fnum(src["rmsDbfs"]),
                    audio_tag(key, sid, ver)))
        ab_row = '<div class="ab-row%s">%s</div>' % (" three" if is_new else "", "".join(sides))

        # tag
        if is_new:
            tag = '<span class="tag new">新增（无 V1）</span>'
        elif frozen:
            tag = '<span class="tag frozen">V4=冻结(同V3)</span>'
        else:
            tag = '<span class="tag tuned">V4 调优</span>'

        # fields
        f_v1 = fields.get("V1 音高序列", "—")
        f_v2 = fields.get("V2 音高 / 分层", "—")
        f_v3 = fields.get("V3 音高 / 分层", "—")
        f_idea = fields.get("构思（V2 基底）", "—")
        f_scene = fields.get("使用场景", "—")
        v4_notes = "同 V3（V4=冻结（同 V3），逐字节相同）" if frozen else notes_text(s4)
        v4_fx = fx_text(s4, frozen)

        # upgrade chips
        r3 = csvm[(sid, "V3")]
        r4 = csvm[(sid, "V4")]
        d = delta[sid]
        c3, c4 = r3["spectralCentroidHz"], r4["spectralCentroidHz"]
        fl3, fl4 = r3["spectralFlatnessDb"], r4["spectralFlatnessDb"]
        hi3, hi4 = r3["highBandDb"], r4["highBandDb"]
        at3, at4 = r3["attackMs"], r4["attackMs"]
        de3, de4 = r3["decayMs"], r4["decayMs"]
        chips = [
            chip("时长", "%s → %sms · Δ%sms (%s)" % (fnum(s3["durationMs"]), fnum(s4["durationMs"]),
                                                    signed(float(s4["durationMs"]) - float(s3["durationMs"])),
                                                    pct(s3["durationMs"], s4["durationMs"]))),
            chip("peak", "%s → %sdB · Δ%sdB" % (fnum(s3["peakDbfs"]), fnum(s4["peakDbfs"]),
                                                signed(float(s4["peakDbfs"]) - float(s3["peakDbfs"])))),
            chip("RMS", "%s → %sdB · Δ%sdB" % (fnum(s3["rmsDbfs"]), fnum(s4["rmsDbfs"]),
                                               signed(float(s4["rmsDbfs"]) - float(s3["rmsDbfs"])))),
            chip("谱质心", "%s → %sHz · Δ%+.1fHz (%s)" % (c3, c4, float(c4) - float(c3), pct(c3, c4))),
            chip("谱平坦度", "%s → %sdB · Δ%sdB" % (fl3, fl4, signed(float(fl4) - float(fl3)))),
            chip("&gt;4kHz", "%s → %sdB · Δ%sdB" % (hi3, hi4, signed(float(hi4) - float(hi3)))),
            chip("起音", "%s → %sms · Δ%sms" % (at3, at4, signed(float(at4) - float(at3)))),
            chip("衰减", "%s → %sms · Δ%sms" % (de3, de4, signed(float(de4) - float(de3)))),
        ]
        if frozen:
            upg_html = ('<div class="upg"><span class="u-freeze">冻结：V4=冻结（同 V3）</span>'
                        ' — V4 与 V3 逐字节相同（WAV SHA-256 一致）；<code>sounds_v4</code> 直接复用 V3 core + V3 SPEC，'
                        'manifest 仅补 <code>spectralFlatness</code> / <code>frozenFromV3</code> 标记，不重生成音频。'
                        '四版试听中 V3 与 V4 应<b>完全同音</b>（用于核对冻结一致性）。</div>')
        else:
            bf = brief.get(sid, {"pos": "—", "root": "—", "means": "—"})
            upg_html = ('<div class="upg"><span class="u-prob">问题位置：</span>%s　'
                        '<span class="u-root">根因（V3 残留）：</span>%s　'
                        '<span class="u-mean">V4 手段：</span>%s</div>') % (
                bf["pos"], bf["root"], bf["means"])

        card_parts.append("""
<article class="card {cls}{extra}" id="card-{sid}" data-sound-id="{sid}" data-idx="{idx}" data-inventory="{inv}" data-class="{cls}"
  data-frozen="{frozen}" data-v1-dur="{v1d}" data-v1-peak="{v1p}" data-v1-rms="{v1r}"
  data-v2-dur="{v2d}" data-v2-peak="{v2p}" data-v2-rms="{v2r}"
  data-v3-dur="{v3d}" data-v3-peak="{v3p}" data-v3-rms="{v3r}"
  data-v4-dur="{v4d}" data-v4-peak="{v4p}" data-v4-rms="{v4r}">
  <div class="card-head"><div class="card-title">
    <span class="idx">#{idx}</span><span class="sid mono">{sid}</span>
    <span class="badge {cls}">{cls_cn}</span><span class="inv mono">{inv}</span>
    <span class="prio">{prio}</span>{tag}
  </div></div>
  <div class="semantic">{semantic}</div>
  {ab_row}
  <div class="field"><span class="k">V1 音高序列</span><div class="v mono small">{f_v1}</div></div>
  <div class="field"><span class="k">V2 音高 / 分层</span><div class="v mono small">{f_v2}</div></div>
  <div class="field"><span class="k">V3 音高 / 分层</span><div class="v mono small">{f_v3}</div></div>
  <div class="field"><span class="k">V4 音高 / 分层</span><div class="v mono small">{v4_notes}</div></div>
  <div class="field"><span class="k">V4 音色 / 处理</span><div class="v mono small">{v4_fx}</div></div>
  <div class="field"><span class="k">构思（V2 基底）</span><div class="v">{f_idea}</div></div>
  <div class="field"><span class="k">使用场景</span><div class="v">{f_scene}</div></div>
  <div class="field"><span class="k">V3→V4 升级内涵</span><div class="v">{upg_html}<div class="delta-grid">{chips}</div></div></div>
</article>""".format(
            cls=cls,
            extra=(" is-new" if is_new else "") + (" is-frozen" if frozen else ""),
            sid=sid, idx=i, inv=inv, cls_cn={"operation": "操作", "notification": "提示", "error": "错误"}[cls],
            prio=prio, tag=tag, semantic=semantic, ab_row=ab_row,
            frozen=("true" if frozen else "false"),
            v1d=fnum(s1["durationMs"]) if s1 else "—", v1p=fnum(s1["peakDbfs"]) if s1 else "—",
            v1r=fnum(s1["rmsDbfs"]) if s1 else "—",
            v2d=fnum(s2["durationMs"]), v2p=fnum(s2["peakDbfs"]), v2r=fnum(s2["rmsDbfs"]),
            v3d=fnum(s3["durationMs"]), v3p=fnum(s3["peakDbfs"]), v3r=fnum(s3["rmsDbfs"]),
            v4d=fnum(s4["durationMs"]), v4p=fnum(s4["peakDbfs"]), v4r=fnum(s4["rmsDbfs"]),
            f_v1=f_v1, f_v2=f_v2, f_v3=f_v3, v4_notes=v4_notes, v4_fx=v4_fx,
            f_idea=f_idea, f_scene=f_scene, upg_html=upg_html, chips="".join(chips)))

    sounds_section = """
<section id="sounds" data-section="sounds">
  <h2>三、逐音卡片（22 音：20 既有 V1/V2/V3/V4 四试听 + 2 新增 V2/V3/V4 三试听）</h2>
  <p class="lead">覆盖 O-01..O-09、P-01..P-08（其中 O-08 / P-03 / P-05 各 2 变体），新增 <code>question_asked</code>（候选 P-02Q）与 <code>root_pacing</code>（候选 P-12）。每卡含：编号、sound_id、inventoryId、语义 / 标签、class、priority、各版时长 · peak · RMS、构思、使用场景、<b>V3→V4 升级内涵</b>（问题位置 → 根因 → 手段 → 客观指标 delta）或「<b>冻结</b>」，以及清晰标注 V1（灰）/ V2（蓝）/ V3（绿）/ V4（紫）的试听按钮。</p>
  <p class="note">数值口径：卡片时长 / peak / RMS 取对应 manifest（V1 <code>manifest.json</code> / V2 <code>manifest_v2.json</code> / V3 <code>manifest_v3.json</code> / V4 <code>manifest_v4.json</code>）；「升级内涵」的指标 delta（质心 / 平坦度 / &gt;4kHz / 起音 / 衰减）与第四部分矩阵取 <code>metrics_v1_v2_v3_v4.csv</code>（脚本实算）。两源在个别音存在约 0.01dB / 数 Hz 的测量口径差，以各源为准。新增 2 音 V2 起才有，卡片 V1 侧标「无此音」。</p>
  <div class="cards">""" + "".join(card_parts) + """
  </div>
</section>
"""

    # ---------------- section 4: matrix ----------------
    # class summary from manifests
    def class_counts(m):
        d = {"operation": 0, "notification": 0, "error": 0}
        for s in m["sounds"]:
            d[s["class"]] += 1
        return d

    v1_counts = class_counts(json.load(open(os.path.join(AUDIO, "manifest.json"), encoding="utf-8")))
    v2_counts = class_counts(json.load(open(os.path.join(AUDIO, "v2", "manifest_v2.json"), encoding="utf-8")))
    v3_counts = class_counts(json.load(open(os.path.join(AUDIO, "v3", "manifest_v3.json"), encoding="utf-8")))
    v4_counts = class_counts(json.load(open(os.path.join(AUDIO, "v4", "manifest_v4.json"), encoding="utf-8")))

    summary_cards = """
  <div class="summary">
    <div class="sumcard operation"><div class="n">%d</div><div class="l">operation 操作 · RMS -24 dBFS</div></div>
    <div class="sumcard notification"><div class="n">%d</div><div class="l">notification 提示 · RMS -22 dBFS</div></div>
    <div class="sumcard error"><div class="n">%d</div><div class="l">error 错误 · RMS -20.7 dBFS</div></div>
    <div class="sumcard neutral"><div class="n">22</div><div class="l">可播声音 = 19 语义（V2 起新增 2）</div></div>
    <div class="sumcard neutral"><div class="n">8 / 14</div><div class="l">V4 冻结 8 音 / 调优 14 音</div></div>
  </div>""" % (v4_counts["operation"], v4_counts["notification"], v4_counts["error"])

    summary_table = """
  <h3>四版分类汇总（可播声音数）</h3>
  <div class="table-scroll"><table>
    <thead><tr><th>版本</th><th>operation</th><th>notification</th><th>error</th><th>可播声音</th><th>语义数</th><th>定位</th></tr></thead>
    <tbody>
      <tr><td>V1</td><td>%d</td><td>%d</td><td>%d</td><td>%d</td><td>17</td><td>现行运行时（基线，尖锐 / 电子）</td></tr>
      <tr><td>V2</td><td>%d</td><td>%d</td><td>%d</td><td>%d</td><td>19</td><td>上一代候选（耐听化，残留生硬 / 鼻音）</td></tr>
      <tr><td>V3</td><td>%d</td><td>%d</td><td>%d</td><td>%d</td><td>19</td><td>上一条候选（去 FM / 去鼻音 / 协和尾音，残留电音毛刺）</td></tr>
      <tr><td><b>V4</b></td><td>%d</td><td>%d</td><td>%d</td><td>%d</td><td>19</td><td><b>本次候选（8 冻结 + 14 去毛刺 / 圆润，未接线）</b></td></tr>
    </tbody>
  </table></div>""" % (
        v1_counts["operation"], v1_counts["notification"], v1_counts["error"], sum(v1_counts.values()),
        v2_counts["operation"], v2_counts["notification"], v2_counts["error"], sum(v2_counts.values()),
        v3_counts["operation"], v3_counts["notification"], v3_counts["error"], sum(v3_counts.values()),
        v4_counts["operation"], v4_counts["notification"], v4_counts["error"], sum(v4_counts.values()))

    # guide items
    guide_ids = [3, 8, 9, 11, 12, 13, 14, 15, 16, 17, 18, 20, 21, 22]
    guide_labels = {
        3: "尾部去毛刺 · 收尾平滑", 8: "中部去毛刺 · 更干", 9: "中部去毛刺 · 低阶谐波",
        11: "全程圆润 · 和声不刺", 12: "尾部圆润 · 长收尾", 13: "尾部圆润 · 新增轻提问",
        14: "前中段圆润 · 去电音", 15: "前中段圆润 · 去电音", 16: "全段圆润 · 低频重量",
        17: "前端圆润 · 软起音", 18: "前端圆润 · 干爽恢复", 20: "全段圆润 · 稳定终止",
        21: "前端圆润 · 去电音", 22: "尾部圆润 · 新增起搏",
    }
    guide_parts = []
    for i in guide_ids:
        sid = SOUNDS[i - 1]
        s4 = ms["v4"][sid]
        frozen = sid in FROZEN
        is_new = sid in NEW
        vers = ["v2", "v3", "v4"] if is_new else ["v1", "v2", "v3", "v4"]
        btns = []
        for ver in vers:
            btns.append('<button class="play-btn %s" data-play="%s:%s" data-label="▶ %s">▶ %s</button>' % (
                ver, ver, sid, ver.upper(), ver.upper()))
        seq = ",".join("%s:%s" % (v, sid) for v in vers)
        seq_label = "▶ V2→V4 连播" if is_new else "▶ 四版连播"
        btns.append('<button class="ab-btn" data-ab="%s">%s</button>' % (seq, seq_label))
        note = "冻结（同 V3）" if frozen else (" · ".join(
            [brief.get(sid, {}).get("pos", ""), "质心 %s→%sHz" % (csvm[(sid, "V3")]["spectralCentroidHz"], csvm[(sid, "V4")]["spectralCentroidHz"]),
             "平坦度 %s→%s dB" % (csvm[(sid, "V3")]["spectralFlatnessDb"], csvm[(sid, "V4")]["spectralFlatnessDb"])]))
        guide_parts.append(
            '<div class="abguide-item"><div class="abguide-head"><b>#%d %s</b>'
            '<span class="inv mono">%s</span>%s<span class="muted">%s</span></div>'
            '<div class="abguide-btns">%s</div></div>' % (
                i, sid, s4["inventoryId"],
                '<span class="tag new">新增</span>' if is_new else ('<span class="tag frozen">冻结</span>' if frozen else '<span class="tag tuned">调优</span>'),
                note, "".join(btns)))

    guide_frozen = []
    for i in [1, 2, 4, 5, 6, 7, 10, 19]:
        sid = SOUNDS[i - 1]
        guide_frozen.append(
            '<div class="abguide-item"><div class="abguide-head"><b>#%d %s</b>'
            '<span class="inv mono">%s</span><span class="tag frozen">V4=冻结(同V3)</span>'
            '<span class="muted">V3 与 V4 应完全同音</span></div>'
            '<div class="abguide-btns">'
            '<button class="play-btn v3" data-play="v3:%s" data-label="▶ V3">▶ V3</button>'
            '<button class="play-btn v4" data-play="v4:%s" data-label="▶ V4">▶ V4</button>'
            '<button class="ab-btn" data-ab="v3:%s,v4:%s">▶ V3→V4 连播（应无差异）</button>'
            '</div></div>' % (i, sid, ms["v4"][sid]["inventoryId"], sid, sid, sid, sid))

    # matrix
    th1 = ['<th class="txt" rowspan="2">#</th><th class="txt" rowspan="2">sound_id</th>'
           '<th class="txt" rowspan="2">清单</th><th class="txt" rowspan="2">类</th>']
    for ver, label, grp in (("V1", "V1（对照）", "grp-v1"), ("V2", "V2（上一代候选）", "grp-v2"),
                            ("V3", "V3（上一条候选）", "grp-v3"), ("V4", "V4（本次候选）", "grp-v4")):
        th1.append('<th class="%s" colspan="5">%s</th>' % (grp, label))
    th1.append('<th rowspan="2">Δ 质心<br>V3→V4</th><th rowspan="2">平坦度 dB<br>V3 / V4</th>')
    th2 = []
    for _ in range(4):
        th2.append('<th>时长</th><th>peak</th><th>RMS</th><th>centroid</th><th>attack</th>')
    rows_html = []
    for i, sid in enumerate(SOUNDS, 1):
        cells = ['<td>%d</td><td>%s</td><td>%s</td><td class="txt">%s</td>' % (
            i, sid, ms["v4"][sid]["inventoryId"],
            {"operation": "操作", "notification": "提示", "error": "错误"}[ms["v4"][sid]["class"]])]
        for ver in ("V1", "V2", "V3", "V4"):
            r = csvm.get((sid, ver))
            if not r or not r["durationMs"]:
                cells.append('<td colspan="5">—（V1 无此音）</td>')
                continue
            cells.append('<td>%s</td><td>%s</td><td>%s</td><td>%s</td><td>%s</td>' % (
                r["durationMs"], r["peakDbfs"], r["rmsDbfs"], r["spectralCentroidHz"], r["attackMs"]))
        r3, r4 = csvm[(sid, "V3")], csvm[(sid, "V4")]
        dc = float(r4["spectralCentroidHz"]) - float(r3["spectralCentroidHz"])
        cells.append('<td>%+.1f Hz (%s)</td>' % (dc, pct(r3["spectralCentroidHz"], r4["spectralCentroidHz"])))
        cells.append('<td>%s / %s</td>' % (r3["spectralFlatnessDb"], r4["spectralFlatnessDb"]))
        rows_html.append('<tr data-sound-id="%s" data-idx="%d">%s</tr>' % (sid, i, "".join(cells)))

    matrix_section = """
<section id="matrix" data-section="matrix">
  <h2>四、四版对比专区（总览矩阵 + 分类汇总 + 四版试听指引）</h2>
""" + summary_cards + summary_table + """
  <h3>四版试听指引（建议先听差异最大的组合）</h3>
  <p class="lead">「四版连播」= 先 V1、再 V2、再 V3、再 V4（新增语义为 V2→V4 连播）。<b>重点听</b>：#3 尾、#8/#9 中、#11/#12/#13 全/尾、#14–16 错误族、#17/#18 前端、#20 全段、#21 前端、#22 尾。<b>冻结 8 音</b>（#1 #2 #4 #5 #6 #7 #10 #19）请用 V3→V4 连播核对「应完全同音」。判据不是「更好听」，而是「是否仍能一耳辨认语义 + 毛刺/电音是否下降 + 是否不惊吓」。</p>
  <div class="abguide">""" + "".join(guide_parts) + """
  </div>

  <h3>冻结核对（V4 == V3，逐字节）</h3>
  <div class="abguide">""" + "".join(guide_frozen) + """
  </div>

  <h3>总览矩阵（22 行 · V1 / V2 / V3 / V4 关键指标并列）</h3>
  <p class="small muted">值取 <code>metrics_v1_v2_v3_v4.csv</code>（V1 / V2 / V3 / V4 的 duration、peak、RMS、centroid、attack 原样并列）；新增语义的 V1 列显示「—（V1 无此音）」。末两列为谱质心 V3→V4 变化与谱平坦度 dB（毛刺代理，越低越纯）。</p>
  <div class="table-scroll">
  <table class="maxtrix">
    <thead><tr>""" + "".join(th1) + """</tr><tr>""" + "".join(th2) + """</tr></thead>
    <tbody>""" + "".join(rows_html) + """</tbody>
  </table>
  </div>
  <p class="note">读表要点：V4 的 14 个调优音<b>谱质心全部下降 -57 ~ -291Hz</b>、<b>谱平坦度全部下降 3.7–13.8dB</b>、<b>&gt;4kHz 能量全部下降 16–49dB</b>；8 个冻结音四项指标与 V3 完全相同（证明未改音频）。V1 bringup_done 的 37.71ms attack 是长 pad 造成的度量例外。单个音 <code>decayMs</code> 变长（#14/#16/#18/#21）是去高频瞬态后 -20dB 到达更晚的自然结果，文件总时长不变（见设计简报 §二读表注意）。</p>
</section>
"""

    # ---------------- section 5: chatbox ----------------
    def chat_panel(sid, badge, headline, note, trigger, fixed_note):
        s = ms
        sides = []
        for ver, lab in (("v1", "V1 · 对照"), ("v2", "V2 · 上一代候选"),
                         ("v3", "V3 · 上一条候选"), ("v4", "V4 · 本次候选")):
            x = s[ver][sid]
            sides.append(
                '<div class="ab-side %s"><div class="ab-label">%s</div>'
                '<button class="play-btn %s" data-play="%s:%s" data-label="▶ 试听 %s">▶ 试听 %s</button>'
                '<div class="ab-meta">%s ms · peak %s · RMS %s dBFS</div></div>' % (
                    ver, lab, ver, ver, sid, ver.upper(), ver.upper(),
                    fnum(x["durationMs"]), fnum(x["peakDbfs"]), fnum(x["rmsDbfs"])))
        seq = ",".join("%s:%s" % (v, sid) for v in ("v1", "v2", "v3", "v4"))
        return (
            '<div class="panel">'
            '<h3>%s <span class="%s">%s</span></h3>' % (sid, badge, headline) +
            '<p class="small muted">%s</p>' % note +
            '<div class="ab-row">%s</div>' % "".join(sides) +
            '<div class="delta-grid"><button class="ab-btn" data-ab="%s">▶ 四版连播</button></div>' % seq +
            '<p class="small"><b>在 chatbox 中的定位：</b>%s</p>' % fixed_note +
            '<p class="small muted">触发：%s</p></div>' % trigger)

    chatbox = (
        '<section id="chatbox" data-section="chatbox">\n'
        '  <h2>五、chatbox 两音专区（D5 · V1 / V2 / V3 / V4 四试听）</h2>\n'
        '  <p class="lead"><code>gate = !madokaEnabled &amp;&amp; phase === \'idle\'</code>。chatbox 态下只放行以下两个语义，其余 20 个 eureka 声音 ID（含新增 2 个）一律 <code>suppressed:layer</code>；两音复用同一资产，属「基础反馈」而非 eureka 能力。</p>\n'
        '  <div class="two-col">' +
        chat_panel("turn_complete", "badge notification", "提示",
                   "chatbox 语义：输出完成 · 复用 P-01 资产 · 主线程回合完成",
                   "<code>messages.loadingByTopic[t]</code> true→false 且该 topic 有观测到的用户发送；error/abort 后 1.5s 内抑制。",
                   "基础反馈层（任何 chat 应用都有的完成提示），不是 eureka 能力，也不证明 eureka 开启。V4 为「全程圆润」调优音，语义与时长不变。") +
        chat_panel("turn_failed", "badge error", "错误",
                   "chatbox 语义：异常 · 复用 P-04 资产 · 流错误 / 异常 / 超时",
                   "<code>messageBlocks</code> 中 <code>type===\'error\'</code> → error（abort 为 paused，不出声）。",
                   "基础反馈层（任何 chat 应用都有的异常提示），不是 eureka 能力，也不证明 eureka 开启。V4 为「全段圆润」调优音，低频重量保留、去电音。") +
        '  </div>\n'
        '  <p class="note"><b>边界提醒：</b>chatbox 两音不引入任何 eureka UI / 机制，也不提供 eureka 能力；设置入口保留可达，eureka 声音设置在面板中标注「仅在 eureka 模式生效」。总开关关闭时，两音同样静音。</p>\n'
        '</section>\n')

    # ---------------- section 6: w9 ----------------
    w9_rows = []
    for i, sid in enumerate(SOUNDS, 1):
        s4 = ms["v4"][sid]
        tag = ""
        if sid in NEW:
            tag = '<span class="tag new">新增</span>'
        elif sid in FROZEN:
            tag = '<span class="tag frozen">冻结</span>'
        else:
            tag = '<span class="tag tuned">调优</span>'
        w9_rows.append(
            '<tr><td>%d</td><td class="mono">%s %s</td><td class="mono">%s</td><td>%s</td>'
            '<td class="w9-opts"><button class="w9-btn" data-verdict="pass">通过</button>'
            '<button class="w9-btn" data-verdict="mod">修改</button></td>'
            '<td><input class="w9-note" type="text" placeholder="备注（本地，不落盘）"></td></tr>' % (
                i, sid, tag, s4["inventoryId"],
                {"operation": "操作", "notification": "提示", "error": "错误"}[s4["class"]]))

    w9 = """
<section id="w9" data-section="w9">
  <h2>六、W9 辅助审查区（本地记录，不持久化）</h2>
  <p class="lead">以下为审查辅助记录，点击「通过 / 修改」并填写备注<b>仅在本页内存中标记</b>，不写回文件、不代表正式签收。最终 W9 结论以人类正式审批记录为准（执行者不代批）。</p>

  <h3>默认可调项（需人类单独裁决；V4 版本）</h3>
  <div class="grid2">
    <div class="panel"><h3>默认 100% 是否过响</h3><p class="small">V4 继续按类 RMS 校准（op -24 / notification -22（question -22.8 / awaiting -23）/ error -20.7 dBFS），默认全开是否整体偏响或偏吵；V3↔V4 的 100% 电平感受是否一致（V4 去饱和后峰值略抬，但 RMS 不变）。</p></div>
    <div class="panel"><h3>8 音冻结是否接受</h3><p class="small">#1 #2 #4 #5 #6 #7 #10 #19 在 V4 中与 V3 逐字节相同。是接受「冻结」作为 V4 的最终形态，还是要求把这 8 音也纳入去毛刺调优？</p></div>
    <div class="panel"><h3>14 音去毛刺幅度是否合适</h3><p class="small">谱平坦度下降 3.7–13.8dB、&gt;4kHz 下降 16–49dB。是否仍有毛刺，或是否「去过头」变闷（尤其 error 族 #14–16 与 #20）。</p></div>
    <div class="panel"><h3>个别 decay 变长是否可接受</h3><p class="small">#14/#16/#18/#21 的 -20dB 到达更晚（去高频后自然结果），文件总时长不变；若听感拖尾，可在接线前单音调 <code>releaseScale</code>。</p></div>
    <div class="panel"><h3>chatbox 是否品牌泄漏</h3><p class="small">P-01 / P-04 复用是否像「基础反馈」而非 eureka 残留；V4 更圆润后是否让 chatbox 两音更像「配乐」；如认为泄漏，可评估中性变体（不改变语义 / 契约）。</p></div>
    <div class="panel"><h3>focusPolicy 默认</h3><p class="small">当前默认 <code>always</code>；是否改为 <code>unfocused-only-for-notification</code>（失焦时只播提示音）。</p></div>
    <div class="panel"><h3>V4 是否接线 / 替换 V3</h3><p class="small">V4 仍未接线（<code>runtimeWired=false</code>），运行时仍指 V1。是否采用 V4、是否保留冻结音、何时接线，均待人类裁决；本页不代批、不宣称 F35 闭合。</p></div>
  </div>

  <h3>逐音记录（22 行）</h3>
  <div class="table-scroll"><table>
    <thead><tr><th>#</th><th>sound_id</th><th>清单</th><th>类</th><th>结论（本地）</th><th>备注（本地）</th></tr></thead>
    <tbody>""" + "".join(w9_rows) + """</tbody>
  </table></div>
  <p class="note">说明：本地按钮状态仅用于审查时对照，不写入任何文件；刷新页面即重置。</p>
</section>
"""

    # ---------------- footer ----------------
    footer = """
<footer id="footer" data-section="footer">
  <h2>七、页脚免责声明</h2>
  <ol>
    <li>本 HTML 为<b>审查辅助</b>，用于理解 F35 音景 V1→V2→V3→V4 的设计演进并直接试听 22 音（20 个既有音的 V1/V2/V3/V4 + 2 个新增语义的 V2/V3/V4）；<b>不代表 W9 已签收</b>，<b>不宣称 F35 闭合</b>。</li>
    <li>V4 为候选、未接线：运行时 catalog / settings / 适配器仍指 V1；本页不改变任何接线，也不证明 V4 已可运行。<code>manifest_v4.json</code> 标注 <code>status=candidate</code> / <code>runtimeWired=false</code> / <code>frozenCount=8</code> / <code>tunedCount=14</code> / <code>saturationFree=true</code> / <code>lowpassOrder=4</code>。</li>
    <li>V1 <code>REVIEW.html</code>、V2 <code>REVIEW_V2.html</code>、V3 <code>REVIEW_V3.html</code>、V1/V2/V3/V4 音频资产、manifest 与脚本均逐字节保留；本页仅新增，未删除 / 修改 / 覆盖任何既有资产。V4 的 8 个冻结音与 V3 逐字节相同。</li>
    <li>数据来自 V1/V2/V3/V4 manifest、<code>test_reports/f35/v4_design/metrics_v1_v2_v3_v4.csv</code> / <code>.json</code> / <code>v3_v4_delta.json</code>、<code>v4_design_brief.md</code>、<code>audition_v4.html</code> 与 cherry <code>services/soundscape/catalog.ts</code>；音频为项目自有合成原创 WAV，无第三方采样。</li>
    <li>人类逐音听感审批（W9）仍需由人类逐条给出「通过 / 修改 / 备注」，执行者不代批。本页 <b>86 段音频</b>全部内嵌为 data URI，可 file:// 离线双击使用，零外部 http/script/link/CDN/框架依赖。</li>
    <li>本页不覆盖 V4 未闭合项：未接线、未做 live、未获人类听感裁决、<code>P-02Q</code> / <code>P-12</code> 清单号仍为候选；详见 <code>v4_design_brief.md</code> §七。</li>
  </ol>
</footer>
"""

    # ---------------- JS ----------------
    js = r"""
<script>
(function(){
  "use strict";
  var audioEls = Array.prototype.slice.call(document.querySelectorAll('audio[data-audio-for]'));
  var byKey = {};
  audioEls.forEach(function(a){ byKey[a.getAttribute('data-audio-for')] = a; });

  var queueKeys = [];
  var queueBtn = null;

  function labelOf(btn){ return btn.getAttribute('data-label') || '▶ 试听'; }

  function setState(key, playing){
    var btns = document.querySelectorAll('[data-play="' + key + '"]');
    Array.prototype.forEach.call(btns, function(b){
      b.textContent = playing ? '■ 停止' : labelOf(b);
      if(playing){ b.classList.add('playing'); } else { b.classList.remove('playing'); }
    });
  }

  function stopAll(exceptKey){
    audioEls.forEach(function(a){
      var k = a.getAttribute('data-audio-for');
      if(exceptKey && k === exceptKey) return;
      if(!a.paused){
        a.pause();
        try { a.currentTime = 0; } catch(e){}
        setState(k, false);
      }
    });
  }

  function clearQueue(){
    if(queueBtn){ queueBtn.textContent = labelOf(queueBtn); queueBtn.classList.remove('playing'); queueBtn = null; }
    queueKeys = [];
  }

  function onQueueEnded(){
    if(queueKeys.length){
      var next = queueKeys.shift();
      var el = byKey[next];
      if(!el){ clearQueue(); return; }
      el.addEventListener('ended', onQueueEnded, {once:true});
      try { el.currentTime = 0; } catch(e){}
      var p = el.play();
      if(p && typeof p.catch === 'function'){ p.catch(function(){ clearQueue(); }); }
    } else { clearQueue(); }
  }

  function playKey(key, keepQueue){
    var a = byKey[key];
    if(!a){ return; }
    if(!keepQueue){ clearQueue(); stopAll(key); }
    try { a.currentTime = 0; } catch(e){}
    var p = a.play();
    if(p && typeof p.catch === 'function'){
      p.catch(function(){ setState(key, false); if(!keepQueue){ clearQueue(); } });
    }
  }

  function playSeq(btn){
    var keys = (btn.getAttribute('data-ab') || '').split(',').filter(Boolean);
    if(!keys.length){ return; }
    clearQueue(); stopAll(null);
    queueBtn = btn;
    queueBtn.classList.add('playing');
    queueBtn.textContent = '■ 连播中';
    queueKeys = keys.slice(1);
    var first = keys[0];
    var firstEl = byKey[first] || null;
    if(!firstEl){ clearQueue(); return; }
    firstEl.addEventListener('ended', onQueueEnded, {once:true});
    playKey(first, true);
  }

  document.addEventListener('click', function(ev){
    var t = ev.target;
    if(!t || !t.closest){ return; }
    var playBtn = t.closest('.play-btn');
    if(playBtn && !playBtn.disabled){
      var key = playBtn.getAttribute('data-play');
      var a = byKey[key];
      if(a && !a.paused && !queueBtn){
        a.pause();
        try { a.currentTime = 0; } catch(e){}
        setState(key, false);
      } else {
        playKey(key, false);
      }
      return;
    }
    var abBtn = t.closest('.ab-btn');
    if(abBtn){ playSeq(abBtn); return; }
    var w9 = t.closest('.w9-btn');
    if(w9){
      var row = w9.closest('tr');
      if(row){
        Array.prototype.forEach.call(row.querySelectorAll('.w9-btn'), function(b){ b.classList.remove('pass','mod'); });
        w9.classList.add(w9.getAttribute('data-verdict') === 'pass' ? 'pass' : 'mod');
      }
      return;
    }
  });

  audioEls.forEach(function(a){
    var key = a.getAttribute('data-audio-for');
    a.addEventListener('play', function(){ setState(key, true); });
    a.addEventListener('pause', function(){ if(a.currentTime === 0 || a.ended) setState(key, false); });
    a.addEventListener('ended', function(){ setState(key, false); });
    a.addEventListener('error', function(){ setState(key, false); });
  });
})();
</script>
"""

    html = ('<!DOCTYPE html>\n<html lang="zh-CN">\n<head>\n<meta charset="utf-8">\n'
            '<meta name="viewport" content="width=device-width, initial-scale=1">\n'
            '<title>F35 音景资产 · V4 审查（22 音 · V1 / V2 / V3 / V4 四版对比试听）</title>\n'
            '<style>' + css + '</style>\n</head>\n<body>\n<div class="wrap">\n' + header + phil + details +
            sounds_section + matrix_section + chatbox + w9 + footer + '\n</div>\n' + js + '\n</body>\n</html>\n')

    with open(OUT, "w", encoding="utf-8", newline="\n") as f:
        f.write(html)
    print("WROTE", OUT)
    print("bytes", os.path.getsize(OUT))
    print("audio tags", html.count("data:audio/wav;base64,"))


if __name__ == "__main__":
    main()
