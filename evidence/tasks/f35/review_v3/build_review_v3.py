# -*- coding: utf-8 -*-
"""Build modules/模块15_音景资产/REVIEW_V3.html — V1/V2/V3 three-version comparison review.

Read-only over truth sources; writes only the single REVIEW_V3.html (self-contained, 64 embedded WAVs).
"""
import base64
import csv
import json
import os
import re

ROOT = r"D:\eureka_agent"
MOD = os.path.join(ROOT, "modules", "模块15_音景资产")
AUD = os.path.join(MOD, "assets", "audio")
V2HTML = os.path.join(MOD, "REVIEW_V2.html")
BRIEF = os.path.join(ROOT, ".trae", "specs", "f35-ux-soundscape", "ledger", "v3_design_brief.md")
METRICS_CSV = os.path.join(ROOT, "test_reports", "f35", "v3_design", "metrics_v1_v2_v3.csv")
OUT = os.path.join(MOD, "REVIEW_V3.html")

# Fixed order requested by human feedback.
ORDER = [
    ("madoka_engage", "O-01", "operation", False),
    ("madoka_disengage", "O-02", "operation", False),
    ("message_send", "O-03", "operation", False),
    ("ide_ref_dropped", "O-04", "operation", False),
    ("ide_drag_start", "O-05", "operation", False),
    ("ide_panel_toggle", "O-06", "operation", False),
    ("decision_submitted", "O-07", "operation", False),
    ("tool_permission_granted", "O-08", "operation", False),
    ("tool_permission_denied", "O-08", "operation", False),
    ("action_success", "O-09", "operation", False),
    ("turn_complete", "P-01", "notification", False),
    ("decision_required", "P-02", "notification", False),
    ("question_asked", "P-02Q", "notification", True),
    ("tool_rejected", "P-03", "error", False),
    ("tool_failed", "P-03", "error", False),
    ("turn_failed", "P-04", "error", False),
    ("connection_lost", "P-05", "notification", False),
    ("connection_restored", "P-05", "notification", False),
    ("subagent_terminal", "P-06", "notification", False),
    ("bringup_done", "P-07", "notification", False),
    ("awaiting_elsewhere", "P-08", "notification", False),
    ("root_pacing", "P-12", "notification", True),
]
ID2 = {x[0]: i for i, x in enumerate(ORDER, 1)}
NEW = {x[0] for x in ORDER if x[3]}
CLS_ZH = {"operation": "操作", "notification": "提示", "error": "错误"}


def load_manifest(path):
    with open(path, "r", encoding="utf-8") as f:
        d = json.load(f)
    return {s["id"]: s for s in d["sounds"]}


V1 = load_manifest(os.path.join(AUD, "manifest.json"))
V2 = load_manifest(os.path.join(AUD, "v2", "manifest_v2.json"))
V3 = load_manifest(os.path.join(AUD, "v3", "manifest_v3.json"))

# metrics csv -> {vid: {version: row}}
MX = {}
with open(METRICS_CSV, "r", encoding="utf-8") as f:
    for row in csv.DictReader(f):
        MX.setdefault(row["sound_id"], {})[row["version"]] = row


def mmap(v):
    return {"v1": V1, "v2": V2, "v3": V3}[v]


def notes_to_str(events, short=True):
    if not events:
        return "—（V1 无对照）"
    parts = []
    for e in events:
        if "atMs" in e:
            parts.append("%s（at %gms · %gms · ×%g · %s/%s）" % (
                e["pitch"], e["atMs"], e["ms"], e["gain"], e["synth"], e["envelope"]))
        else:
            parts.append("%s（%gms · ×%g · %s/%s）" % (
                e["pitch"], e["ms"], e["gain"], e["synth"], e["envelope"]))
    return (" + ".join(parts)) if not short else (" → ".join(parts))


def fx_summary(s):
    fx = s.get("fx", {})
    pk = fx.get("peaking") or []
    if pk:
        pks = " ; ".join("%gHz %+gdB Q%g" % (p["f0Hz"], p["gainDb"], p["q"]) for p in pk)
    else:
        pks = "无"
    wet = round(float(fx.get("reverbWet", 0)) * 100, 2)
    return "低通 %gHz · 峰切 %s · tanh %g · reverb %gms/%g%% · fadeIn %gms/fadeOut %gms" % (
        fx.get("lowpassHz", 0), pks, fx.get("satDrive", 0), fx.get("reverbMs", 0), wet,
        fx.get("fadeInMs", 0), fx.get("fadeOutMs", 0))


# ---- parse REVIEW_V2 cards for 构思 / 使用场景 / 语义 / 优先级 ----
with open(V2HTML, "r", encoding="utf-8", errors="replace") as f:
    v2text = f.read()

CARD = {}
for sid, inv, cls, isnew in ORDER:
    m = re.search(r'<article class="card[^"]*" id="card-%s".*?</article>' % re.escape(sid), v2text, re.S)
    block = m.group(0) if m else ""
    sem = re.search(r'<div class="semantic">(.*?)</div>', block, re.S)
    idea = re.search(r'<span class="k">构思（V2）</span><div class="v">(.*?)</div>', block, re.S)
    use = re.search(r'<span class="k">使用场景</span><div class="v">(.*?)</div>', block, re.S)
    prio = re.search(r'<span class="prio">(.*?)</span>', block, re.S)
    CARD[sid] = {
        "semantic": sem.group(1).strip() if sem else "—",
        "idea": idea.group(1).strip() if idea else "—",
        "use": use.group(1).strip() if use else "—",
        "prio": prio.group(1).strip() if prio else "—",
    }

# ---- parse v3 brief diagnostic table (§二) ----
DIAG = {}
with open(BRIEF, "r", encoding="utf-8") as f:
    for line in f:
        if not line.strip().startswith("|"):
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) < 13:
            continue
        if not re.fullmatch(r"\d+", cells[0]):
            continue
        sid = cells[1]
        if sid not in ID2:
            continue
        DIAG[sid] = {"problem": cells[2], "root": cells[3], "means": cells[4]}


def fnum(x):
    try:
        return float(x)
    except Exception:
        return None


def dchip(label, a, b, unit="", pct=False):
    fa, fb = fnum(a), fnum(b)
    if fa is None or fb is None:
        return ""
    d = fb - fa
    sign = "+" if d >= 0 else ""
    extra = ""
    if pct and fa != 0:
        extra = " (%s%.1f%%)" % ("+" if d / abs(fa) * 100 >= 0 else "", d / abs(fa) * 100)
    return ('<span class="delta-chip"><b>%s</b> %s → %s%s <span class="dv">Δ %s%s%s%s</span></span>'
            % (label, a, b, unit, sign, ("%.2f" % d).rstrip("0").rstrip("."), unit, extra))


def b64(path):
    with open(path, "rb") as f:
        return base64.b64encode(f.read()).decode("ascii")


def audio_tag(ver, sid):
    base = AUD
    if ver == "v2":
        base = os.path.join(AUD, "v2")
    elif ver == "v3":
        base = os.path.join(AUD, "v3")
    path = os.path.join(base, "f35_%s.wav" % sid)
    return ('<audio id="aud-%s-%s" data-audio-for="%s:%s" data-sound-id="%s" data-version="%s" '
            'preload="none" src="data:audio/wav;base64,%s"></audio>'
            % (ver, sid, ver, sid, sid, ver.upper(), b64(path)))


def meta(ver, sid):
    s = mmap(ver).get(sid)
    if not s:
        return "无 V1 对照（新增语义）"
    return "%g ms · peak %g · RMS %g dBFS" % (s["durationMs"], s["peakDbfs"], s["rmsDbfs"])


def side(ver, sid, isnew, title):
    if ver == "v1" and isnew:
        return ('<div class="ab-side v1 disabled"><div class="ab-label">V1 · 对照</div>'
                '<div class="ab-meta">无 V1 对照（新增语义）</div></div>')
    playing_cls = "play-btn %s" % ver
    return ('<div class="ab-side %s"><div class="ab-label">%s</div>'
            '<button class="%s" data-play="%s:%s" data-label="▶ 试听 %s">▶ 试听 %s</button>'
            '<div class="ab-meta">%s</div>%s</div>'
            % (ver, title, playing_cls, ver, sid, ver.upper(), ver.upper(), meta(ver, sid),
               audio_tag(ver, sid)))


def build_card(sid, inv, cls, isnew, idx):
    card = CARD[sid]
    dg = DIAG.get(sid, {})
    has_v1 = not isnew
    sides = [side("v1", sid, isnew, "V1 · 对照（现行运行时）"),
             side("v2", sid, isnew, "V2 · 上一候选"),
             side("v3", sid, isnew, "V3 · 本次候选（未接线）")]
    if not has_v1:
        sides = sides[1:]
    v1_notes = notes_to_str(V1[sid]["notes"]) if sid in V1 else "—（V1 无对照）"
    v2_notes = notes_to_str(V2[sid]["events"])
    v3_notes = notes_to_str(V3[sid]["events"])

    # V2 -> V3 deltas from metrics csv
    r2 = MX.get(sid, {}).get("V2")
    r3 = MX.get(sid, {}).get("V3")
    chips = ""
    if r2 and r3:
        chips = "".join([
            dchip("时长", r2["durationMs"], r3["durationMs"], "ms", True),
            dchip("peak", r2["peakDbfs"], r3["peakDbfs"], "dB"),
            dchip("RMS", r2["rmsDbfs"], r3["rmsDbfs"], "dB"),
            dchip("谱质心", r2["spectralCentroidHz"], r3["spectralCentroidHz"], "Hz", True),
            dchip("起音", r2["attackMs"], r3["attackMs"], "ms"),
            dchip("衰减", r2["decayMs"], r3["decayMs"], "ms"),
            dchip("中频(鼻音带)", r2["midBandDb"], r3["midBandDb"], "dB"),
            dchip(">4kHz(电音)", r2["highBandDb"], r3["highBandDb"], "dB"),
        ])
    newtag = ' <span class="tag new">新增语义</span>' if isnew else ''
    invnote = ' <span class="inv-note">候选号，待接线登记</span>' if isnew else ''
    prio = card["prio"]
    if isnew and "候选" not in prio:
        prio = "候选 · " + prio

    parts = []
    parts.append('<article class="card %s%s" id="card-%s" data-sound-id="%s" data-idx="%d" data-inventory="%s" data-class="%s"'
                 % (cls, " is-new" if isnew else "", sid, sid, idx, inv, cls))
    for ver, store in (("v1", V1), ("v2", V2), ("v3", V3)):
        if ver == "v1" and isnew:
            continue
        s = store[sid]
        parts.append(' data-%s-dur="%g" data-%s-peak="%g" data-%s-rms="%g"'
                     % (ver, s["durationMs"], ver, s["peakDbfs"], ver, s["rmsDbfs"]))
    parts.append('>')
    parts.append('<div class="card-head"><div class="card-title"><span class="idx">#%d</span>'
                 '<span class="sid mono">%s</span><span class="badge %s">%s</span>'
                 '<span class="inv mono">%s</span>%s<span class="prio">%s</span>%s</div></div>'
                 % (idx, sid, cls, CLS_ZH[cls], inv, invnote, prio, newtag))
    parts.append('<div class="semantic">%s</div>' % card["semantic"])
    parts.append('<div class="ab-row%s">%s</div>' % (" three" if has_v1 else " two", "".join(sides)))
    parts.append('<div class="field"><span class="k">V1 音高序列</span><div class="v mono small">%s</div></div>' % v1_notes)
    parts.append('<div class="field"><span class="k">V2 音高 / 分层</span><div class="v mono small">%s</div></div>' % v2_notes)
    parts.append('<div class="field"><span class="k">V3 音高 / 分层</span><div class="v mono small">%s</div></div>' % v3_notes)
    parts.append('<div class="field"><span class="k">V3 音色 / 处理</span><div class="v mono small">%s</div></div>' % fx_summary(V3[sid]))
    parts.append('<div class="field"><span class="k">构思（V2 基底）</span><div class="v">%s</div></div>' % card["idea"])
    parts.append('<div class="field"><span class="k">使用场景</span><div class="v">%s</div></div>' % card["use"])
    upg = []
    if dg:
        upg.append('<div class="upg"><b class="u-prob">问题</b>：%s</div>' % dg.get("problem", "—"))
        upg.append('<div class="upg"><b class="u-root">根因</b>：%s</div>' % dg.get("root", "—"))
        upg.append('<div class="upg"><b class="u-mean">手段</b>：%s</div>' % dg.get("means", "—"))
    if chips:
        upg.append('<div class="delta-grid">%s</div>' % chips)
    parts.append('<div class="field"><span class="k">V2→V3 升级内涵</span><div class="v">%s</div></div>' % "".join(upg))
    parts.append('</article>')
    return "".join(parts)


# ---------- build page ----------
CSS = r"""
:root{
  --bg:#f6f7f9; --panel:#ffffff; --ink:#1f2430; --muted:#5b6472; --line:#dfe3ea;
  --op:#2b6cb0; --op-bg:#e8f1fb; --nt:#b7791f; --nt-bg:#fdf4e3; --er:#c53030; --er-bg:#fdeaea;
  --accent:#3a4a6b; --v1:#8a94a3; --v2:#2b5c9e; --v2-bg:#e6effb; --v3:#2f855a; --v3-bg:#e7f4ec;
}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--ink);
  font-family:-apple-system,BlinkMacSystemFont,"Segoe UI","Microsoft YaHei","PingFang SC",sans-serif;
  line-height:1.6;font-size:15px}
.wrap{max-width:1240px;margin:0 auto;padding:28px 20px 80px}
header.top{background:linear-gradient(135deg,#2b3a55,#3a4a6b);color:#fff;border-radius:14px;padding:26px 28px;margin-bottom:22px}
header.top h1{margin:0 0 8px;font-size:24px;letter-spacing:.5px}
header.top p{margin:4px 0;color:#dfe6f2;font-size:14px}
.pill{display:inline-block;background:rgba(255,255,255,.16);border:1px solid rgba(255,255,255,.3);
  border-radius:999px;padding:2px 10px;font-size:12px;margin:2px 6px 2px 0}
nav.toc{background:var(--panel);border:1px solid var(--line);border-radius:12px;padding:12px 16px;margin-bottom:22px;
  display:flex;gap:8px;flex-wrap:wrap;position:sticky;top:0;z-index:20}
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
.card.is-new{box-shadow:0 0 0 2px var(--v3-bg) inset}
.card-head{display:flex;justify-content:space-between;align-items:flex-start;gap:12px;flex-wrap:wrap}
.card-title{display:flex;align-items:center;gap:8px;flex-wrap:wrap}
.sid{font-weight:700;font-size:16px}
.idx{color:var(--muted);font-size:13px}
.inv{color:var(--muted);font-size:13px}
.inv-note{font-size:11px;color:#8a5a1a;background:#fff6e0;border:1px solid #efd9a8;border-radius:999px;padding:0 7px}
.prio{font-size:12px;color:#3d4a5c;background:#eef2f8;border:1px solid var(--line);border-radius:999px;padding:1px 8px}
.tag.new{font-size:12px;color:#1e6b34;background:var(--v3-bg);border:1px solid #9fd3ac;border-radius:999px;padding:1px 8px;font-weight:700}
.semantic{color:#3a4353;margin:8px 0 6px;font-size:14px}
.sep{color:#b3bac6}
.ab-row{display:grid;grid-template-columns:1fr 1fr 1fr;gap:12px;margin:10px 0 4px}
.ab-row.two{grid-template-columns:1fr 1fr}
.ab-side{border:1px solid var(--line);border-radius:10px;padding:10px 12px;background:#fbfcfe}
.ab-side.v1{border-left:4px solid var(--v1)}
.ab-side.v2{border-left:4px solid var(--v2);background:#f7fbff}
.ab-side.v3{border-left:4px solid var(--v3);background:#f4fbf6}
.ab-side.disabled{opacity:.6}
.ab-label{font-size:12px;color:var(--muted);font-weight:700;margin-bottom:6px}
.ab-meta{font-size:12px;color:var(--muted);margin-top:6px}
.play-btn{cursor:pointer;border:1px solid #c9d6ea;background:#eef4fd;color:#1e4b86;
  border-radius:9px;padding:7px 16px;font-size:14px;font-weight:600;white-space:nowrap}
.play-btn:hover{filter:brightness(.97)}
.play-btn.v1{background:#eef2f7;color:#3d4a5c;border-color:#c9d3e0}
.play-btn.v2{background:var(--v2);color:#fff;border-color:var(--v2)}
.play-btn.v3{background:var(--v3);color:#fff;border-color:var(--v3)}
.play-btn.playing{box-shadow:0 0 0 3px rgba(43,92,158,.18)}
.ab-btn{cursor:pointer;border:1px solid #d9cdf1;background:#f1ecfa;color:#5a3d86;border-radius:9px;
  padding:7px 14px;font-size:13px;font-weight:600;white-space:nowrap}
.ab-btn.playing{box-shadow:0 0 0 3px rgba(90,61,134,.16)}
.field{display:grid;grid-template-columns:130px 1fr;gap:10px;padding:6px 0;border-top:1px dashed #eceff4}
.field .k{color:var(--muted);font-size:13px;font-weight:600}
.field .v{font-size:14px}
.upg{font-size:13.5px;margin:3px 0}
.upg .u-prob{color:#a33} .upg .u-root{color:#8a6d1a} .upg .u-mean{color:#1e6b34}
.delta-grid{display:flex;gap:8px;flex-wrap:wrap;margin-top:6px}
.delta-chip{display:inline-flex;gap:6px;align-items:baseline;font-size:12.5px;background:#f4f7fb;
  border:1px solid var(--line);border-radius:999px;padding:3px 10px;color:#33415a}
.delta-chip .dv{color:#1e6b34;font-weight:700;font-family:ui-monospace,SFMono-Regular,Consolas,monospace}
table{width:100%;border-collapse:collapse;font-size:13px}
th,td{border:1px solid var(--line);padding:6px 8px;text-align:left;vertical-align:top}
thead th{background:#f1f4f9;position:sticky;top:56px;z-index:5}
tbody tr:nth-child(even){background:#fafbfd}
.table-scroll{overflow-x:auto}
.summary{display:flex;gap:12px;flex-wrap:wrap;margin:10px 0}
.sumcard{flex:1 1 170px;border-radius:10px;padding:14px 16px;border:1px solid var(--line)}
.sumcard.operation{background:var(--op-bg);border-color:#c6dbf2}
.sumcard.notification{background:var(--nt-bg);border-color:#efdcb5}
.sumcard.error{background:var(--er-bg);border-color:#f2c4c4}
.sumcard.neutral{background:#eef7ee;border-color:#c9e3c9}
.sumcard .n{font-size:26px;font-weight:800}
.sumcard .l{font-size:13px;color:var(--muted)}
.abguide{display:grid;grid-template-columns:1fr;gap:10px;margin:10px 0}
.abguide-item{border:1px solid var(--line);border-radius:10px;padding:10px 14px;background:#fbfcfe;
  display:flex;justify-content:space-between;gap:12px;flex-wrap:wrap;align-items:center}
.abguide-head{display:flex;gap:8px;flex-wrap:wrap;align-items:baseline}
.abguide-btns{display:flex;gap:8px;flex-wrap:wrap}
.checklist{display:grid;grid-template-columns:1fr 1fr;gap:10px}
.checkitem{border:1px solid var(--line);border-radius:10px;padding:12px 14px;background:#fbfcfe}
.checkitem .q{font-weight:700}
.checkitem .h{color:var(--muted);font-size:13px}
.warnbox{background:#fff8e6;border:1px solid #f0dca4;border-radius:10px;padding:12px 16px;color:#6b531a;font-size:13.5px}
.warnbox.green{background:var(--v3-bg);border-color:#9fd3ac;color:#1e5b34}
.w9-opts{white-space:nowrap}
.w9-btn{cursor:pointer;border:1px solid #c9d6ea;background:#fff;color:#2c3e57;border-radius:7px;padding:3px 10px;font-size:12.5px;margin-right:6px}
.w9-btn.pass{background:#e6f4ea;border-color:#9fd3ac;color:#1e6b34;font-weight:700}
.w9-btn.mod{background:#fdeaea;border-color:#f0b5b5;color:#a32b2b;font-weight:700}
.w9-note{width:100%;min-width:180px;border:1px solid var(--line);border-radius:7px;padding:4px 8px;font-size:12.5px}
footer{background:#2b3a55;color:#cfd8e8;border-radius:14px;padding:22px 26px;font-size:13.5px}
footer b{color:#fff}
code{background:#eef1f6;border-radius:4px;padding:1px 6px;font-size:12.5px}
.legend{display:flex;gap:16px;flex-wrap:wrap;margin:8px 0}
.legend span{font-size:13px}
.dot{display:inline-block;width:11px;height:11px;border-radius:3px;margin-right:5px;vertical-align:middle}
.dot.v1{background:var(--v1)} .dot.v2{background:var(--v2)} .dot.v3{background:var(--v3)}
@media (max-width:900px){
  .grid2{grid-template-columns:1fr}
  .ab-row,.ab-row.two{grid-template-columns:1fr}
  .checklist{grid-template-columns:1fr}
  .field{grid-template-columns:1fr}
  thead th{position:static}
}
"""

head = """<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>F35 音景资产 · V3 审查（22 音 · V1 / V2 / V3 三版对比试听）</title>
<style>%s</style>
</head>
<body>
<div class="wrap">
<header class="top">
  <h1>F35 · Eureka 音景 V3 审查（V1 / V2 / V3 三版对比）</h1>
  <p>22 音 / 19 语义 = 20 个既有音的全量 V3 优化 + 2 个新增语义（<code>question_asked</code> / <code>root_pacing</code>）。64 段音频全部内嵌（V1 20 + V2 22 + V3 22），可离线双击试听。</p>
  <p>V3 = <b>candidate（候选）</b>，<b>未接线</b>；运行期仍指 <b>V1</b>。V1 <code>REVIEW.html</code>、V2 <code>REVIEW_V2.html</code> 及 V1/V2/V3 音频资产逐字节保留，本页仅新增。</p>
  <div>
    <span class="pill">本页为审查辅助</span>
    <span class="pill">V3 未接线 · 运行时仍 V1</span>
    <span class="pill">不代表 W9 签收</span>
    <span class="pill">不宣称 F35 闭合</span>
  </div>
  <div class="legend">
    <span><span class="dot v1"></span>V1 = 现行运行时（灰）</span>
    <span><span class="dot v2"></span>V2 = 上一候选（蓝）</span>
    <span><span class="dot v3"></span>V3 = 本次候选（绿）</span>
  </div>
</header>

<nav class="toc">
  <a href="#philosophy">一、全局设计理念（V3 强化）</a>
  <a href="#details">二、设计细节</a>
  <a href="#sounds">三、逐音卡片（22 · 三/双试听）</a>
  <a href="#matrix">四、三版对比 + A/B/C 指引</a>
  <a href="#chatbox">五、chatbox 两音专区</a>
  <a href="#w9">六、W9 辅助区</a>
  <a href="#footer">七、页脚免责</a>
</nav>
""" % CSS

sections = []

# 1. philosophy
sections.append("""
<section id="philosophy" data-section="philosophy">
  <h2>一、全局设计理念（V3 强化版）</h2>
  <p class="lead">Eureka 音景不是「配乐」，而是<strong>低干扰的操作 / 状态反馈层</strong>。判断标准是「听者能否在不看屏幕时辨认发生了什么」，而不是「好听」。V3 在 V2 的「自然 / 圆润 / 丰满 / 层次」方向上，<strong>逐条落实人类听感反馈</strong>：把残留的生硬、鼻音、电音感、时长拖滞、连发臃肿再收敛一轮。</p>

  <h3>功能反馈，不是音乐</h3>
  <ul>
    <li>每条音对应一个「人类可能错过」的事态；已有视觉信号者只做冗余增强，<strong>不替代视觉</strong>。</li>
    <li>短（75–560ms）、单声道、44.1kHz / PCM16，尽量不占注意力。</li>
    <li>单一声乐词汇：E/A 音高族 + 三族音色（SINE / TRIANGLE / MARIMBA）；V3 <b>音色集完全不含 FM</b>（manifest <code>fmFree=true</code>，运行期校验拒绝 FM）。</li>
    <li>静音不丢信息：19 项均有视觉信号，chatbox 两音也有视觉。</li>
  </ul>

  <h3>四项目标：自然 / 圆润 / 丰满 / 层次（V3 逐项再强化）</h3>
  <div class="grid2">
    <div class="panel">
      <h3>自然（去合成器锐边）</h3>
      <ul>
        <li>起音改为 <b>raised-cosine（余弦）上升，8–12ms</b>（V2 为线性 4–12ms），去掉 click 与「电火花」瞬态。</li>
        <li>二阶低通按类切在 <b>4.0–7.2kHz</b>，并在 <b>900–950Hz</b> 做温和峰切（去鼻音带）。</li>
        <li>每个音符尾部用 <b>余弦释放 25–60ms</b>，绝不截断在非零样本。</li>
      </ul>
    </div>
    <div class="panel">
      <h3>圆润（去金属 / 电音感）</h3>
      <ul>
        <li>V3 <b>完全 FM-free</b>：只保留 SINE / TRIANGLE / MARIMBA，去掉 V1/V2 残留的高频 FM 铃与方波谐波。</li>
        <li>RBJ <b>peaking EQ 峰切</b>（中心 900–950Hz，-2.5 ~ -4.0dB，Q≈1）专门削「鼻子堵住」感。</li>
        <li><code>tanh</code> 软饱和只做「增厚」（drive 1.05–1.45），不做波形折叠，不产生高频尖刺。</li>
      </ul>
    </div>
    <div class="panel">
      <h3>丰满（不是单音 ping）</h3>
      <ul>
        <li><b>分层叠加</b>：sub-octave body（操作）、SINE pad（提示）、八度/纯五补充（提示长音）。</li>
        <li>提示音用「主音 + 和声/尾韵 + 空气感」三层；连发音（#4/#5）反而收薄，避免堆叠。</li>
        <li>短暖 reverb 给空间（30–230ms，湿 3.5–20%），比 V2 更干、更贴手。</li>
      </ul>
    </div>
    <div class="panel">
      <h3>层次（三类不同增强方向）</h3>
      <ul>
        <li><b>operation = 质感</b>（body + 低通 + 极短空间），仍是「轻触」。</li>
        <li><b>notification = 和声丰满 + 余韵</b>（pad + 协和音程 + 80–230ms reverb）。</li>
        <li><b>error = 低频重量 + 柔化</b>（E2 低音区 + tanh + 4.0kHz 低通 + 950Hz 峰切 + 下解尾音）。</li>
      </ul>
    </div>
  </div>

  <h3>长时 harness「驾驶体验」：无压力、无负担</h3>
  <p>压力感主要来自三件事：<b>高频能量密度</b>、<b>瞬态峰值</b>、<b>重复音的同质度</b>。V3 在 V2 已从刺耳区搬离的基础上继续下降：</p>
  <ul>
    <li><b>高频能量密度</b>（用谱质心量化）：错误音 V1 947–1103Hz → V2 243–315Hz → <b>V3 214–278Hz</b>；P-02 6571Hz → 730Hz → <b>676Hz</b>；P-08 3317Hz → 713Hz → <b>622Hz</b>。>4kHz 能量（电音代理）继续下降。</li>
    <li><b>瞬态峰值</b>：错误音 V1 峰达 -7.7 ~ -9.6 dBFS → V2 -13.8 ~ -14.1 → <b>V3 -13.4 ~ -13.7 dBFS</b>，而 RMS 仍在 -20.7 —— <b>存在感靠低频厚度，不靠峰值惊吓</b>。</li>
    <li><b>同质度</b>：同类统一音高族与音色语法，语义靠「方向 / 长短 / 和声」区分；V3 进一步把 #7 与 #10 拉开方向（下行落定 vs 上行轻巧）。</li>
  </ul>

  <h3>可调可关；默认 100% 全开（人类裁决 D2）</h3>
  <ul>
    <li>设置面板可逐项开关 / 调音量：总开关、三类、22 个事件、chatbox 两音、焦点策略；提供「恢复默认（100%）」。</li>
    <li>层级：<code>master &gt; class &gt; event</code>；音量 = master × class × event，任一层为 0 即静音。</li>
    <li>读取配置失败 → fail-safe 静音（内存态 enabled=false），不写坏持久化；正常读取 = 100%。</li>
  </ul>

  <div class="warnbox">
    <b>V1 / V2 / V3 边界：</b>V3 为候选重设计，<code>status=candidate</code>、<code>runtimeWired=false</code>；运行时 catalog / settings / 适配器<b>仍指 V1</b>。V1 <code>REVIEW.html</code>、V2 <code>REVIEW_V2.html</code> 与 V1/V2/V3 全部音频资产逐字节保留。本页只做三版审查辅助，不改变任何接线。
  </div>
</section>
""")

# 2. details
sections.append("""
<section id="details" data-section="details">
  <h2>二、设计细节</h2>

  <div class="grid2">
    <div class="panel">
      <h3>音色与包络（V3）</h3>
      <ul>
        <li>音高 / 音色由 <b>pytheory</b>（构建期，MIT）提供：V3 仅使用 <b>SINE / TRIANGLE / MARIMBA</b>（<code>SYNTH_V3</code> 运行期校验拒绝 FM）。</li>
        <li>包络用<b>项目自有 ADSR / 指数衰减</b>：余弦起音 8–12ms + 指数衰减 + 余弦释放 25–60ms（包络族：OP、OP_SHORT、OP_BODY、NOTIF、NOTIF_SOFT、ERROR、ERROR_LOW）。</li>
        <li>参数在 <code>sounds_v3/gen_&lt;id&gt;.py</code> 固化，manifest 无时间戳，两跑 SHA 一致（可复现）。</li>
        <li>运行时零 pytheory、零新增 npm 音频依赖。</li>
      </ul>
    </div>
    <div class="panel">
      <h3>V3 后处理链（生成期固化 · 确定性）</h3>
      <ol>
        <li>按绝对偏移叠加分层（sub body / pad / 和声 / 稳定和弦），非纯串行；</li>
        <li>trim → 高通 <b>45 / 60 / 70Hz</b>（按类）；</li>
        <li><b>RBJ peaking 峰切</b>（900–950Hz / -2.5 ~ -4.0dB / Q≈1，按需）；</li>
        <li><code>tanh</code> 软饱和（operation 1.05–1.10 / notification 1.05–1.20 / error 1.45）；</li>
        <li>二阶 Butterworth 低通 <b>4.0–7.2kHz</b>（去毛刺）；</li>
        <li><b>短暖 reverb</b>（固定种子 <code>3000 + reverb_ms</code> 合成 IR，3.6kHz 低通 + 120Hz 高通 + 能量归一）；</li>
        <li>拟合目标时长 → 分类 RMS 校准（+ 逐音 offset）→ peak 封顶 → 余弦淡入/淡出；</li>
        <li>输出 16-bit PCM / 单声道 / 44.1kHz，写 manifest（SHA-256 / 时长 / peak / RMS / metrics）。</li>
      </ol>
    </div>
  </div>

  <h3>三类差异化增强（明确三者方向不同）</h3>
  <div class="table-scroll">
  <table>
    <thead><tr><th>维度</th><th><span class="badge operation">operation 操作</span></th><th><span class="badge notification">notification 提示</span></th><th><span class="badge error">error 错误</span></th></tr></thead>
    <tbody>
      <tr><td>目标</td><td>轻触确认、不打扰</td><td>温和引起注意、圆润愉悦</td><td>明确但不刺耳、不惊吓</td></tr>
      <tr><td><b>增强方向</b></td><td><b>质感</b></td><td><b>和声丰满 + 余韵</b></td><td><b>低频重量 + 柔化</b></td></tr>
      <tr><td>音区</td><td>E4–A5（短）</td><td>E3–A5（中）</td><td>E2–E3（低）</td></tr>
      <tr><td>音色 / 分层</td><td>SINE 主体 / TRIANGLE / MARIMBA 收尾；极短 sub body（低增益）</td><td>SINE pad + MARIMBA 主音 + TRIANGLE 和声；主音 + 八度/纯五 + pad 尾韵</td><td>TRIANGLE + MARIMBA + SINE sub；低频 body + 主音 + 下解尾音</td></tr>
      <tr><td>低通</td><td>约 5.4–7.2kHz</td><td>约 5.0–5.4kHz</td><td>约 4.0kHz</td></tr>
      <tr><td>峰切（去鼻音）</td><td>无（高音单音基频在带内）</td><td>950Hz -2.5dB（按需）</td><td><b>950Hz -4.0dB</b></td></tr>
      <tr><td>reverb</td><td>30–75ms / 湿 3.5–10%</td><td>80–230ms / 湿 9–20%</td><td>130–140ms / 湿 13–14%</td></tr>
      <tr><td>饱和</td><td>tanh 1.05–1.10</td><td>tanh 1.05–1.20</td><td>tanh 1.45</td></tr>
      <tr><td>RMS / peak 上限</td><td>-24 / -7 dBFS</td><td>-22 / -5 dBFS</td><td>-20.7 / -4 dBFS</td></tr>
    </tbody>
  </table>
  </div>
  <p class="small muted">为什么必须不同：如果三类都用同一套 reverb / lowpass，只有「音量大小」区分，听感仍会像同一个合成器在响；V3 让三类在音区、音色、空间、饱和、峰切、尾音方向上都不同，才形成「层次」。</p>

  <h3>响度梯度（V3 维持 V2 收窄级差）</h3>
  <ul>
    <li>V1 类 RMS 约 -24.1/-20.8/-18.6；V2 统一为 operation -24.0 / notification -22.0 / error -20.7；V3 <b>维持同一梯度</b>，保持 error &gt; notification &gt; operation。</li>
    <li><code>question_asked</code> 额外 -0.8dB（→ -22.8），<code>awaiting_elsewhere</code> 额外 -1.0dB（→ -23.0）：两者都属于「轻召唤」。</li>
    <li>peak 上限 -7 / -5 / -4 dBFS 封顶；V3 实测 peak 均低于上限，未削波。</li>
  </ul>

  <h3>单 AudioContext / 单播放出口</h3>
  <p>运行时仅 Web Audio 一路：唯一 <code>AudioContext</code>、唯一 <code>play</code> 出口、唯一事件枚举、唯一映射表、唯一配置源（<code>settings.soundscape</code>）。资产用 Web Audio 解码，不额外起播放器，不新增第二套音频通道。</p>

  <h3>门控层级与焦点策略</h3>
  <ul>
    <li><b>gate 层级</b>：总开关 &gt; 分类开关 &gt; 事件开关；音量 = master × class × event；chatbox 单独按 master × chatbox.master × chatbox.event。</li>
    <li><b>focusPolicy</b>：<code>always</code>（默认，始终播） / <code>unfocused-only-for-notification</code>（窗口失焦时只播 notification 类，非提示类改为 suppressed:focus）。</li>
    <li><b>试听（preview）</b>：绕过冷却 / 去重 / 层门控与 chatbox / 焦点层门控，但<b>遵守总 / 分类 / 事件（chatbox 遵守 chatbox）真实电平</b>，让用户听到实际音量。</li>
  </ul>

  <h3>chatbox 两音边界（D5）</h3>
  <ul>
    <li>判据：<code>!madokaEnabled &amp;&amp; phase === 'idle'</code> → 进入 chatbox 态。</li>
    <li>只放行 <b>P-01 turn_complete（输出完成）</b> 与 <b>P-04 turn_failed（异常）</b> 两个语义；其余 20 个 eureka 声音 ID（含新增 2 个）一律 <code>suppressed:layer</code>。</li>
    <li>chatbox 工具错误折叠为「异常」（复用 P-04 资产）；两音是「基础反馈」，不是 eureka 能力，也不证明 eureka 开启。</li>
    <li>总开关关闭时，chatbox 两音同样静音。</li>
  </ul>

  <h3>OS 通知静音（D4）</h3>
  <p>Electron <code>NotificationService</code> 透传 <code>silent</code>；eureka 相关通知 payload 设 <code>silent:true</code>，因此 eureka 音 = f35 自有 WAV，不与系统提示音双响；非 eureka 通知保留原行为。不新增第二套通知通道。</p>

  <h3>防骚扰（D7 · V3 不变）</h3>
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
        <li>突发聚合：500ms 窗口（P-06 / P-05 / P-08）；错误抑制窗口 1500ms（同回合 P-03/P-04 只响最高优先级一次）</li>
        <li>缺 dedupeKey：允许播放 + debug 记录（fail-open for feedback）</li>
      </ul>
    </div>
  </div>
</section>
""")

# 3. cards
cards_html = []
for i, (sid, inv, cls, isnew) in enumerate(ORDER, 1):
    cards_html.append(build_card(sid, inv, cls, isnew, i))
sections.append("""
<section id="sounds" data-section="sounds">
  <h2>三、逐音卡片（22 音：20 既有 V1/V2/V3 三试听 + 2 新增 V2/V3 双试听）</h2>
  <p class="lead">覆盖 O-01..O-09、P-01..P-08（其中 O-08 / P-03 / P-05 各 2 变体），新增 <code>question_asked</code>（候选 P-02Q）与 <code>root_pacing</code>（候选 P-12）。每卡含：编号、sound_id、inventoryId、语义 / 标签、class、priority、三（或两）版时长 · peak · RMS、构思、使用场景、<b>V2→V3 升级内涵</b>（问题 → 根因 → 手段 → 客观指标 delta），以及清晰标注 V1 / V2 / V3 的试听按钮。</p>
  <p class="note">数值口径：卡片时长 / peak / RMS 取对应 manifest（V1 <code>manifest.json</code> / V2 <code>manifest_v2.json</code> / V3 <code>manifest_v3.json</code>）；「升级内涵」的指标 delta 与对比矩阵的 centroid / attack / decay 取 <code>metrics_v1_v2_v3.csv</code>（脚本实算）。两源在个别音存在约 0.01dB / 数 Hz 的测量口径差，以各源为准。</p>
  <div class="cards">
%s
  </div>
</section>
""" % "\n".join(cards_html))

# 4. matrix
def mx_row(i, sid, inv, cls, isnew):
    r1 = MX.get(sid, {}).get("V1")
    r2 = MX.get(sid, {}).get("V2")
    r3 = MX.get(sid, {}).get("V3")

    def cells(r):
        if not r:
            return '<td class="muted">—</td>' * 5
        return ("<td>%g</td><td>%s</td><td>%s</td><td>%s</td><td>%s</td>"
                % (float(r["durationMs"]), r["peakDbfs"], r["rmsDbfs"], r["spectralCentroidHz"], r["attackMs"]))

    if r2 and r3:
        a, b = fnum(r2["spectralCentroidHz"]), fnum(r3["spectralCentroidHz"])
        d = b - a
        pct = (d / a * 100) if a else 0
        delta = '<span class="mono">%s → %s</span><br><span class="small muted">Δ %s%.1f Hz (%s%.1f%%)</span>' % (
            r2["spectralCentroidHz"], r3["spectralCentroidHz"], "+" if d >= 0 else "", d, "+" if pct >= 0 else "", pct)
    else:
        delta = '<span class="muted">—</span>'
    return ('<tr class="row-%s" data-mx-sid="%s"><td class="mono">%d</td><td class="mono">%s</td><td class="mono">%s</td>'
            '<td><span class="badge %s">%s</span></td>%s%s%s<td>%s</td></tr>'
            % (cls, sid, i, sid, inv, cls, CLS_ZH[cls], cells(r1), cells(r2), cells(r3), delta))


mx_rows = "\n".join(mx_row(i, sid, inv, cls, isnew) for i, (sid, inv, cls, isnew) in enumerate(ORDER, 1))

# A/B/C guide items
GUIDE = [
    ("difference · message_send（#3 O-03）", "V3 圆润化：10ms 余弦 attack、5.6k 低通、E3/E4 body —— 谱质心 890→806Hz、>4k -1.39dB", ["v1", "v2", "v3"], "message_send"),
    ("干净收束 · ide_panel_toggle（#6 O-06）", "V3 回到 ~85ms、reverb 70→30ms/3.5% —— 时长 -45ms、衰减 84.7→51.3ms", ["v1", "v2", "v3"], "ide_panel_toggle"),
    ("协和尾音 · turn_complete（#11 P-01）", "V3 去不协和 B5（A5 大二度），改 A4（八度/纯五）—— >4k -6.21dB、尾音纯协和", ["v1", "v2", "v3"], "turn_complete"),
    ("收尾不促 · decision_required（#12 P-02）", "V3 时长不变，末音延长到 220ms + 60ms 余弦 fade、加低频 pad —— 尾音完整不截断", ["v1", "v2", "v3"], "decision_required"),
    ("新增 · question_asked（#13 P-02Q）", "V3 更自然/丰满：12ms attack、E3/E4 body、A4 八度、950Hz -2.5dB —— 质心 -9.2%、低频 body 0.01%→1.42%（V2→V3）", ["v2", "v3"], "question_asked"),
    ("去鼻音 · tool_rejected（#14 P-03）", "V3 950Hz -4dB Q1 峰切 + E2 body + 4.0k 低通 —— 质心 243→231Hz、中频带 -1.14dB", ["v1", "v2", "v3"], "tool_rejected"),
    ("去鼻音 · tool_failed（#15 P-03）", "V3 同上（D3 尾音更柔 0.50→0.45）—— 中频带 -4.00dB、>4k -60.44dB", ["v1", "v2", "v3"], "tool_failed"),
    ("去鼻音 · turn_failed（#16 P-04）", "V3 峰切 + E2 body —— 质心 249→214Hz、中频带 -4.85dB", ["v1", "v2", "v3"], "turn_failed"),
    ("去电音 · connection_lost（#17 P-05）", "V3 4.8k 低通、950Hz -3.5dB、reverb 220→150ms/14% —— 更平滑、不湿", ["v1", "v2", "v3"], "connection_lost"),
    ("干爽尾 · connection_restored（#18 P-05）", "V3 520→420ms、衰减 181→119ms、reverb 210→80ms —— 尾部干爽不拖", ["v1", "v2", "v3"], "connection_restored"),
    ("协和同族 · subagent_terminal（#19 P-06）", "V3 与 #11 同修：去 B5、加 A4 —— >4k -5.37dB", ["v1", "v2", "v3"], "subagent_terminal"),
    ("稳定终止 · bringup_done（#20 P-07）", "V3 去生硬：E4/B4/E5 稳定强力和弦 + 平滑 release，600→500ms", ["v1", "v2", "v3"], "bringup_done"),
    ("去电音+圆润 · awaiting_elsewhere（#21 P-08）", "V3 12ms attack、5.0k 低通、950Hz -2.5dB、230ms/20% reverb —— 质心 -3.82dB>4k、中频 -3.48dB", ["v1", "v2", "v3"], "awaiting_elsewhere"),
    ("新增 · root_pacing（#22 P-12）", "V3 音型/音色不变，600→460ms、170ms/16% reverb —— 时长 -23%、衰减 297.6→160.1ms", ["v2", "v3"], "root_pacing"),
    ("新增同源 · decision_required vs question_asked", "同为 V3：裁决=下行、长、稳；提问=上行、短、轻", ["v3", "v3"], "decision_required", "question_asked"),
    ("新增区分 · root_pacing vs connection_restored", "同为 V3：起搏=E3 双击 + A3→E4；连接恢复=A3→E4→A4 三音上行", ["v3", "v3"], "root_pacing", "connection_restored"),
]

guide_html = []
for item in GUIDE:
    label = item[0]
    desc = item[1]
    vers = item[2]
    ids = list(item[3:])
    btns = []
    if len(ids) == 1:
        s = ids[0]
        for v in vers:
            btns.append('<button class="play-btn %s" data-play="%s:%s" data-label="▶ %s">▶ %s</button>'
                        % (v, v, s, v.upper(), v.upper()))
        if len(vers) == 3:
            btns.append('<button class="ab-btn" data-ab="v1:%s,v2:%s,v3:%s" data-label="▶ A/B/C 连播">▶ A/B/C 连播</button>' % (s, s, s))
        else:
            btns.append('<button class="ab-btn" data-ab="v2:%s,v3:%s" data-label="▶ B/C 连播">▶ B/C 连播</button>' % (s, s))
    else:
        s1, s2 = ids[0], ids[1]
        btns.append('<button class="play-btn v3" data-play="v3:%s" data-label="▶ %s">▶ %s</button>' % (s1, s1, s1))
        btns.append('<button class="play-btn v3" data-play="v3:%s" data-label="▶ %s">▶ %s</button>' % (s2, s2, s2))
        btns.append('<button class="ab-btn" data-ab="v3:%s,v3:%s" data-label="▶ 连播">▶ 连播</button>' % (s1, s2))
    guide_html.append('<div class="abguide-item"><div class="abguide-head"><b>%s</b><span class="small muted">%s</span></div><div class="abguide-btns">%s</div></div>'
                      % (label, desc, "".join(btns)))

sections.append("""
<section id="matrix" data-section="matrix">
  <h2>四、三版对比专区（总览矩阵 + 分类汇总 + A/B/C 试听指引）</h2>

  <h3>分类汇总</h3>
  <div class="summary">
    <div class="sumcard operation"><div class="n">10</div><div class="l">operation 操作 · RMS -24 dBFS</div></div>
    <div class="sumcard notification"><div class="n">9</div><div class="l">notification 提示 · RMS -22 dBFS</div></div>
    <div class="sumcard error"><div class="n">3</div><div class="l">error 错误 · RMS -20.7 dBFS</div></div>
    <div class="sumcard neutral"><div class="n">22</div><div class="l">可播声音 = 19 语义（V1 17 + 新增 2）</div></div>
  </div>
  <p class="lead">V1：20 个可播声音 / 17 项语义；V2：22 个可播声音 / 19 项语义；V3：22 个可播声音 / 19 项语义（同 V2 语义，全部重调）。V3 清单号 P-02Q / P-12 沿用 V2 候选，接线前需在 catalog/types 正式登记。</p>

  <h3>A/B/C 试听指引（建议先听差异最大的组合）</h3>
  <p class="lead">「A/B/C 连播」= 先 V1、再 V2、再 V3（新增语义为 B/C 连播先 V2 再 V3）。建议先听重点：#3 #6 #11 #12 #13 #14–16 #17 #18 #19 #20 #21 #22。</p>
  <div class="abguide">
%s
  </div>

  <h3>总览矩阵（22 行 · V1 / V2 / V3 关键指标并列）</h3>
  <p class="small muted">V1 / V2 / V3 的 duration、peak、RMS、centroid、attack 来自 <code>metrics_v1_v2_v3.csv</code>；新增语义的 V1 列显示「—」。末列为谱质心 V2→V3 变化。</p>
  <div class="table-scroll">
  <table>
    <thead>
      <tr>
        <th>#</th><th>sound_id</th><th>清单</th><th>类</th>
        <th colspan="5">V1（对照）</th>
        <th colspan="5">V2（上一候选）</th>
        <th colspan="5">V3（本次候选）</th>
        <th>质心 V2→V3</th>
      </tr>
      <tr>
        <th></th><th></th><th></th><th></th>
        <th>时长(ms)</th><th>peak</th><th>RMS</th><th>centroid(Hz)</th><th>attack(ms)</th>
        <th>时长(ms)</th><th>peak</th><th>RMS</th><th>centroid(Hz)</th><th>attack(ms)</th>
        <th>时长(ms)</th><th>peak</th><th>RMS</th><th>centroid(Hz)</th><th>attack(ms)</th>
        <th>Δ</th>
      </tr>
    </thead>
    <tbody>
%s
    </tbody>
  </table>
  </div>
  <p class="note">读表要点：谱质心是「尖锐 / 电音感」最直接的可计算代理——P-02 6571→730→<b>676Hz</b>，P-08 3317→713→<b>622Hz</b>，错误音 947–1103→243–315→<b>214–278Hz</b>。中频带（700–1300Hz，鼻音代理）在 #14–16 / #17 / #21 上 V2→V3 均下降。V1 <code>bringup_done</code> 的 37.71ms attack 是长 pad 造成的度量例外。</p>
</section>
""" % ("\n".join(guide_html), mx_rows))

# 5. chatbox
sections.append("""
<section id="chatbox" data-section="chatbox">
  <h2>五、chatbox 两音专区（D5 · V1 / V2 / V3 三试听）</h2>
  <p class="lead">gate = <code>!madokaEnabled &amp;&amp; phase === 'idle'</code>。chatbox 态下只放行以下两个语义，其余 20 个 eureka 声音 ID（含新增 2 个）一律 <code>suppressed:layer</code>；两音复用同一资产，属「基础反馈」而非 eureka 能力。</p>
  <div class="cards">
    <article class="card notification" id="chatbox-turn_complete" data-sound-id="turn_complete">
      <div class="card-head"><div class="card-title"><span class="sid mono">turn_complete</span>
        <span class="badge notification">提示</span><span class="chat-tag tag">chatbox 语义：输出完成</span></div></div>
      <div class="semantic">复用 P-01 资产 · 主线程回合完成</div>
      <div class="ab-row">
        <div class="ab-side v1"><div class="ab-label">V1 · 对照</div>
          <button class="play-btn v1" data-play="v1:turn_complete" data-label="▶ 试听 V1">▶ 试听 V1</button>
          <div class="ab-meta">%s</div></div>
        <div class="ab-side v2"><div class="ab-label">V2 · 上一候选</div>
          <button class="play-btn v2" data-play="v2:turn_complete" data-label="▶ 试听 V2">▶ 试听 V2</button>
          <div class="ab-meta">%s</div></div>
        <div class="ab-side v3"><div class="ab-label">V3 · 本次候选</div>
          <button class="play-btn v3" data-play="v3:turn_complete" data-label="▶ 试听 V3">▶ 试听 V3</button>
          <div class="ab-meta">%s</div></div>
      </div>
      <div class="field"><span class="k">在 chatbox 中的定位</span><div class="v">基础反馈层（任何 chat 应用都有的完成提示），不是 eureka 能力，也不证明 eureka 开启。</div></div>
      <div class="field"><span class="k">触发</span><div class="v">messages.loadingByTopic[t] true→false 且该 topic 有观测到的用户发送；error/abort 后 1.5s 内抑制。</div></div>
    </article>
    <article class="card error" id="chatbox-turn_failed" data-sound-id="turn_failed">
      <div class="card-head"><div class="card-title"><span class="sid mono">turn_failed</span>
        <span class="badge error">错误</span><span class="chat-tag tag">chatbox 语义：异常</span></div></div>
      <div class="semantic">复用 P-04 资产 · 流错误 / 异常 / 超时</div>
      <div class="ab-row">
        <div class="ab-side v1"><div class="ab-label">V1 · 对照</div>
          <button class="play-btn v1" data-play="v1:turn_failed" data-label="▶ 试听 V1">▶ 试听 V1</button>
          <div class="ab-meta">%s</div></div>
        <div class="ab-side v2"><div class="ab-label">V2 · 上一候选</div>
          <button class="play-btn v2" data-play="v2:turn_failed" data-label="▶ 试听 V2">▶ 试听 V2</button>
          <div class="ab-meta">%s</div></div>
        <div class="ab-side v3"><div class="ab-label">V3 · 本次候选</div>
          <button class="play-btn v3" data-play="v3:turn_failed" data-label="▶ 试听 V3">▶ 试听 V3</button>
          <div class="ab-meta">%s</div></div>
      </div>
      <div class="field"><span class="k">在 chatbox 中的定位</span><div class="v">基础反馈层（任何 chat 应用都有的异常提示），不是 eureka 能力，也不证明 eureka 开启。</div></div>
      <div class="field"><span class="k">触发</span><div class="v">messageBlocks 中 type==='error' → error（abort 为 paused，不出声）。</div></div>
    </article>
  </div>
  <div class="warnbox" style="margin-top:14px">
    <b>边界提醒：</b> chatbox 两音不引入任何 eureka UI / 机制，也不提供 eureka 能力；设置入口保留可达，eureka 声音设置在面板中标注「仅在 eureka 模式生效」。总开关关闭时，两音同样静音。
  </div>
</section>
""" % (meta("v1", "turn_complete"), meta("v2", "turn_complete"), meta("v3", "turn_complete"),
       meta("v1", "turn_failed"), meta("v2", "turn_failed"), meta("v3", "turn_failed")))

# 6. W9
w9_rows = []
for i, (sid, inv, cls, isnew) in enumerate(ORDER, 1):
    newtag = ' <span class="tag new">新增</span>' if isnew else ''
    w9_rows.append(
        '<tr data-w9-for="%s"><td class="mono">%d</td><td class="mono">%s</td><td class="mono">%s</td>'
        '<td><span class="badge %s">%s</span>%s</td>'
        '<td class="w9-opts"><button type="button" class="w9-btn" data-verdict="pass" data-for="%s">通过</button>'
        '<button type="button" class="w9-btn" data-verdict="mod" data-for="%s">修改</button></td>'
        '<td><input type="text" class="w9-note" placeholder="备注（本地输入，不持久化）" data-for="%s"></td></tr>'
        % (sid, i, sid, inv, cls, CLS_ZH[cls], newtag, sid, sid, sid))
sections.append("""
<section id="w9" data-section="w9">
  <h2>六、W9 辅助审查区（本地记录，不持久化）</h2>
  <p class="lead">以下为审查辅助记录，点击「通过 / 修改」并填写备注仅在本页内存中标记，<strong>不写回文件、不代表正式签收</strong>。最终 W9 结论以人类正式审批记录为准（执行者不代批）。</p>

  <h3>默认可调项（需人类单独裁决）</h3>
  <div class="checklist">
    <div class="checkitem"><div class="q">默认 100% 是否过响</div><div class="h">V3 按类 RMS 校准（op -24 / notification -22 / error -20.7 dBFS），默认全开是否整体偏响或偏吵；V2↔V3 的 100% 电平感受是否一致。</div></div>
    <div class="checkitem"><div class="q">V3 时长收紧是否符合预期</div><div class="h">#6（130→85ms）、#18（520→420ms）、#20（600→500ms）、#22（600→460ms）按反馈收紧；是否仍有偏长或偏短项。</div></div>
    <div class="checkitem"><div class="q">chatbox 是否品牌泄漏</div><div class="h">P-01 / P-04 复用是否像「基础反馈」而非 eureka 残留；V3 的协和尾音是否让 chatbox 两音更像「配乐」；如认为泄漏，可评估中性变体（不改变语义/契约）。</div></div>
    <div class="checkitem"><div class="q">focusPolicy 默认</div><div class="h">当前默认 <code>always</code>；是否改为 <code>unfocused-only-for-notification</code>（失焦时只播提示音）。</div></div>
  </div>

  <h3>逐音记录（22 行）</h3>
  <div class="table-scroll">
  <table>
    <thead><tr><th>#</th><th>sound_id</th><th>清单</th><th>类</th><th>结论（本地）</th><th>备注（本地）</th></tr></thead>
    <tbody>
@@W9ROWS@@
    </tbody>
  </table>
  </div>
  <p class="small muted">说明：本地按钮状态仅用于审查时对照，不写入任何文件；刷新页面即重置。</p>
</section>
""".replace("@@W9ROWS@@", "\n".join(w9_rows)))

# 7. footer
sections.append("""
<footer id="footer" data-section="footer">
  <p><b>页脚免责声明</b></p>
  <p>1. 本 HTML 为 <b>审查辅助</b>，用于理解 F35 音景 V1→V2→V3 的设计演进并直接试听 22 音（20 个既有音的 V1/V2/V3 + 2 个新增语义的 V2/V3）；<b>不代表 W9 已签收</b>，<b>不宣称 F35 闭合</b>。</p>
  <p>2. <b>V3 为候选、未接线</b>：运行时 catalog / settings / 适配器仍指 V1；本页不改变任何接线，也不证明 V3 已可运行。<code>manifest_v3.json</code> 标注 <code>status=candidate</code> / <code>runtimeWired=false</code> / <code>fmFree=true</code>。</p>
  <p>3. V1 审查物 <code>REVIEW.html</code>、V2 <code>REVIEW_V2.html</code>、V1/V2/V3 音频资产与 manifest 及脚本均逐字节保留；本页仅新增，未删除 / 修改 / 覆盖任何既有资产。</p>
  <p>4. 数据来自 V1/V2/V3 manifest、<code>test_reports/f35/v3_design/metrics_v1_v2_v3.csv</code>、<code>v3_design_brief.md</code>、<code>audition_v3.html</code> 与 cherry <code>services/soundscape/catalog.ts</code>；音频为项目自有的 pytheory（构建期，MIT）合成原创 WAV，无第三方采样。</p>
  <p>5. 人类逐音听感审批（W9）仍需由人类逐条给出「通过 / 修改 / 备注」，执行者不代批。本页 64 段音频全部内嵌为 data URI，可 file:// 离线双击使用，零外部 http/script/link/CDN/框架依赖。</p>
</footer>
""")

SCRIPT = r"""
<script>
(function(){
  "use strict";
  var audioEls = Array.prototype.slice.call(document.querySelectorAll('audio[data-audio-for]'));
  var byKey = {};
  audioEls.forEach(function(a){ byKey[a.getAttribute('data-audio-for')] = a; });

  var queueKeys = [];
  var queueBtn = null;
  var queueEl = null;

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
    if(queueEl){ queueEl.removeEventListener('ended', onQueueEnded); queueEl = null; }
    if(queueBtn){ queueBtn.textContent = labelOf(queueBtn); queueBtn.classList.remove('playing'); queueBtn = null; }
    queueKeys = [];
  }

  function onQueueEnded(){
    if(queueKeys.length){
      var next = queueKeys.shift();
      var el = byKey[next];
      if(!el){ clearQueue(); return; }
      queueEl = el;
      el.addEventListener('ended', onQueueEnded, {once:true});
      try { el.currentTime = 0; } catch(e){}
      var p = el.play();
      if(p && typeof p.catch === 'function'){ p.catch(function(){ clearQueue(); }); }
    } else {
      clearQueue();
    }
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
    queueEl = byKey[first] || null;
    if(!queueEl){ clearQueue(); return; }
    queueEl.addEventListener('ended', onQueueEnded, {once:true});
    playKey(first, true);
  }

  document.addEventListener('click', function(ev){
    var t = ev.target;
    if(!t || !t.closest){ return; }
    var playBtn = t.closest('.play-btn');
    if(playBtn){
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

tail = "\n</div>\n%s\n</body>\n</html>\n" % SCRIPT

html = head + "".join(sections) + tail
with open(OUT, "w", encoding="utf-8", newline="\n") as f:
    f.write(html)

size = os.path.getsize(OUT)
print("WROTE", OUT)
print("SIZE_BYTES", size)
print("SIZE_MB", round(size / 1024 / 1024, 3))
print("AUDIO_DATA_URI_COUNT", html.count("data:audio/wav;base64,"))
print("PARSE_MISSING", [sid for sid in ID2 if CARD[sid]["idea"] == "—" or CARD[sid]["use"] == "—"])
