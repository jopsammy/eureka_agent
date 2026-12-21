# -*- coding: utf-8 -*-
"""Verify REVIEW_V4.html (machine checks). Read-only on the page/assets."""
import base64
import csv
import hashlib
import json
import os
import re
import sys

ROOT = r"D:\eureka_agent"
PAGE = os.path.join(ROOT, r"modules\模块15_音景资产\REVIEW_V4.html")
AUDIO = os.path.join(ROOT, r"modules\模块15_音景资产\assets\audio")
CSV_PATH = os.path.join(ROOT, r"test_reports\f35\v4_design\metrics_v1_v2_v3_v4.csv")
OUT = os.path.join(ROOT, r"test_reports\f35\review_v4\verify_result.json")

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
SECTIONS = ["philosophy", "details", "sounds", "matrix", "chatbox", "w9", "footer"]

s = open(PAGE, encoding="utf-8").read()
res = {"file": PAGE, "bytes": os.path.getsize(PAGE), "checks": {}, "failures": []}


def ck(name, cond, detail=None):
    res["checks"][name] = {"pass": bool(cond), "detail": detail}
    if not cond:
        res["failures"].append("%s: %s" % (name, detail))


def fnum(x):
    return float(x)


# --- 1. base64 count ---
cnt = s.count("data:audio/wav;base64,")
ck("b64_count_86", cnt == 86, cnt)

# --- 2. sections ---
missing = [x for x in SECTIONS if ('data-section="%s"' % x) not in s]
ck("sections_7", not missing, missing)

# --- 3. external refs ---
ext = []
if "http://" in s or "https://" in s:
    ext.append("http(s) literal")
if re.search(r"<link\b", s, re.I):
    ext.append("<link>")
if re.search(r"<script[^>]+src=", s, re.I):
    ext.append("<script src>")
if re.search(r"<iframe\b", s, re.I):
    ext.append("<iframe>")
for m in re.finditer(r'\bsrc="([^"]*)"', s):
    if not m.group(1).startswith("data:audio/wav;base64,"):
        ext.append("src=" + m.group(1)[:40])
for m in re.finditer(r'\bhref="([^"]*)"', s):
    if not m.group(1).startswith("#"):
        ext.append("href=" + m.group(1)[:40])
ck("external_refs_zero", not ext, ext[:5])

# --- 4. cards ---
cards = re.findall(r'<article class="card[^"]*"[^>]*data-sound-id="[^"]+".*?</article>', s, re.S)
ck("card_count_22", len(cards) == 22, len(cards))
order, card_ok = [], True
detail = []
for i, (sid, card) in enumerate(zip(SOUNDS, cards), 1):
    m_idx = re.search(r'data-idx="(\d+)"', card)
    m_sid = re.search(r'data-sound-id="([^"]+)"', card)
    if not m_idx or not m_sid or m_sid.group(1) != sid or int(m_idx.group(1)) != i:
        card_ok = False
        detail.append("order mismatch at %d" % i)
    order.append(m_sid.group(1))
ck("card_order_1_22", card_ok, order if not card_ok else "ok")

# per-card audio tags & meta
new_ok = True
for i, (sid, card) in enumerate(zip(SOUNDS, cards), 1):
    auds = re.findall(r'<audio[^>]*data-version="([^"]+)"[^>]*></audio>', card)
    if sid in NEW:
        if sorted(auds) != ["V2", "V3", "V4"]:
            new_ok = False
            detail.append("new %s audio %s" % (sid, auds))
    else:
        if sorted(auds) != ["V1", "V2", "V3", "V4"]:
            new_ok = False
            detail.append("old %s audio %s" % (sid, auds))
ck("card_audio_coverage", new_ok, detail[:4] if not new_ok else "20x4 + 2x3")

# frozen labels
frozen_ok = True
for sid in FROZEN:
    card = cards[SOUNDS.index(sid)]
    if "V4=冻结(同V3)" not in card:
        frozen_ok = False
        detail.append("missing frozen label " + sid)
    if 'data-frozen="true"' not in card:
        frozen_ok = False
        detail.append("missing data-frozen " + sid)
ck("frozen_8_labeled", frozen_ok, detail[:4] if not frozen_ok else "8/8")

# card meta vs manifest
m = {}
for ver, path in (("V1", "manifest.json"), ("V2", "v2/manifest_v2.json"),
                  ("V3", "v3/manifest_v3.json"), ("V4", "v4/manifest_v4.json")):
    mm = json.load(open(os.path.join(AUDIO, path), encoding="utf-8"))
    m[ver] = {x["id"]: x for x in mm["sounds"]}

meta_ok, meta_bad = True, []
for sid, card in zip(SOUNDS, cards):
    for ver in (["V2", "V3", "V4"] if sid in NEW else ["V1", "V2", "V3", "V4"]):
        mv = m[ver][sid]
        # find the matching ab-side block's ab-meta
        pat = r'data-play="%s:%s".*?<div class="ab-meta">([^<]*)</div>' % (ver.lower(), sid)
        mm2 = re.search(pat, card, re.S)
        if not mm2:
            meta_ok = False
            meta_bad.append("no meta %s %s" % (sid, ver))
            continue
        txt = mm2.group(1)
        nums = re.findall(r"-?\d+(?:\.\d+)?", txt)
        got = [float(x) for x in nums[:3]]
        exp = [float(mv["durationMs"]), float(mv["peakDbfs"]), float(mv["rmsDbfs"])]
        if len(got) != 3 or any(abs(a - b) > 1e-6 for a, b in zip(got, exp)):
            meta_ok = False
            meta_bad.append("%s %s got %s exp %s" % (sid, ver, got, exp))
ck("card_meta_matches_manifest", meta_ok, meta_bad[:5] if not meta_ok else "86/86")

# --- 5. matrix vs CSV ---
rows = {(r["sound_id"], r["version"]): r for r in csv.DictReader(open(CSV_PATH, encoding="utf-8"))}
tbl = re.search(r'<table class="maxtrix">.*?</table>', s, re.S).group(0)
trs = re.findall(r'<tr data-sound-id="([^"]+)"[^>]*>(.*?)</tr>', tbl, re.S)
mtx_ok = True
mtx_bad = []
if len(trs) != 22:
    mtx_ok = False
    mtx_bad.append("row count %d" % len(trs))
for sid, tr in trs:
    tds = re.findall(r'<td[^>]*>(.*?)</td>', tr, re.S)
    # strip tags
    tds = [re.sub(r"<[^>]+>", "", x).strip() for x in tds]
    # expected: 4 prefix + V1(5 or 1 colspan) + V2 5 + V3 5 + V4 5 + 2
    if sid in NEW:
        if len(tds) != 4 + 1 + 15 + 2:
            mtx_ok = False
            mtx_bad.append("%s td count %d" % (sid, len(tds)))
            continue
        v = {v: None for v in ("V1", "V2", "V3", "V4")}
        v["V2"], v["V3"], v["V4"] = tds[5:10], tds[10:15], tds[15:20]
    else:
        if len(tds) != 4 + 20 + 2:
            mtx_ok = False
            mtx_bad.append("%s td count %d" % (sid, len(tds)))
            continue
        v = {"V1": tds[4:9], "V2": tds[9:14], "V3": tds[14:19], "V4": tds[19:24]}
    for ver in ("V1", "V2", "V3", "V4"):
        if ver == "V1" and sid in NEW:
            if "—" not in tds[4]:
                mtx_ok = False
                mtx_bad.append("%s V1 not dash" % sid)
            continue
        r = rows[(sid, ver)]
        exp = [r["durationMs"], r["peakDbfs"], r["rmsDbfs"], r["spectralCentroidHz"], r["attackMs"]]
        if v[ver] != exp:
            mtx_ok = False
            mtx_bad.append("%s %s got %s exp %s" % (sid, ver, v[ver], exp))
ck("matrix_matches_csv", mtx_ok, mtx_bad[:4] if not mtx_ok else "86 rows/cols")

# --- 6. audio decode & sha ---
auds = re.findall(r'<audio[^>]*data-sound-id="([^"]+)"[^>]*data-version="([^"]+)"[^>]*src="data:audio/wav;base64,([A-Za-z0-9+/=]+)"', s)
if len(auds) < 86:
    auds = re.findall(r'<audio[^>]*src="data:audio/wav;base64,([A-Za-z0-9+/=]+)"[^>]*data-sound-id="([^"]+)"[^>]*data-version="([^"]+)"', s)
    auds = [(a[1], a[2], a[0]) for a in auds]
ck("decode_86", len(auds) == 86, len(auds))
sha_ok, sha_bad = True, []
seen = {}
for sid, ver, b in auds:
    raw = base64.b64decode(b)
    h = hashlib.sha256(raw).hexdigest().upper()
    seen[(sid, ver)] = h
    exp = m[ver][sid]["sha256"].upper()
    if h != exp:
        sha_ok = False
        sha_bad.append("%s %s %s != %s" % (sid, ver, h[:10], exp[:10]))
ck("decoded_sha_matches_manifest", sha_ok, sha_bad[:4] if not sha_ok else "86/86")

frozen_eq = all(seen.get((sid, "V4")) == seen.get((sid, "V3")) for sid in FROZEN)
ck("frozen_v4_sha_eq_v3", frozen_eq, "8/8" if frozen_eq else [sid for sid in FROZEN if seen.get((sid, "V4")) != seen.get((sid, "V3"))])

res["sha_set_counts"] = {
    "unique_total": len(set(seen.values())),
    "V1": sum(1 for k in seen if k[1] == "V1"),
    "V2": sum(1 for k in seen if k[1] == "V2"),
    "V3": sum(1 for k in seen if k[1] == "V3"),
    "V4": sum(1 for k in seen if k[1] == "V4"),
}

# --- 7. section content markers ---
markers = {
    "philosophy": ["功能反馈", "默认 100%", "44.1kHz"],
    "details": ["sine 主导", "低阶谐波", "4 阶", "smoothstep", "silent:true", "AudioContext"],
    "matrix": ["总览矩阵", "四版试听指引", "分类汇总"],
    "chatbox": ["turn_complete", "turn_failed", "suppressed:layer"],
    "w9": ["逐音记录（22 行）", "默认可调项"],
    "footer": ["不代表 W9 已签收", "不宣称 F35 闭合", "未接线"],
}
mk_bad = []
for sec, words in markers.items():
    for w in words:
        if w not in s:
            mk_bad.append("%s:%s" % (sec, w))
ck("section_markers", not mk_bad, mk_bad)

# --- 8. V1/V2/V3 baseline untouched ---
base_json = os.path.join(ROOT, r"test_reports\f35\v4_design\v123_baseline_sha.json")
mod_dir = os.path.join(ROOT, r"modules\模块15_音景资产")
base_ok, base_bad = True, []
if os.path.exists(base_json):
    bj = json.load(open(base_json, encoding="utf-8"))
    for rel, meta in bj["files"].items():
        fp = os.path.join(mod_dir, rel.replace("/", os.sep))
        if not os.path.exists(fp):
            base_ok = False
            base_bad.append("missing " + rel)
            continue
        h = hashlib.sha256(open(fp, "rb").read()).hexdigest().upper()
        if h != meta["sha256"].upper():
            base_ok = False
            base_bad.append("changed " + rel)
    ck("v123_baseline_untouched", base_ok, "%d/%d" % (len(bj["files"]) - len(base_bad), len(bj["files"])))
    res["baseline"] = {"count": len(bj["files"]), "mismatch": base_bad}
else:
    ck("v123_baseline_untouched", False, "baseline file missing")

res["ok"] = not res["failures"]
json.dump(res, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(json.dumps({"ok": res["ok"], "failures": res["failures"], "bytes": res["bytes"],
                  "checks": {k: v["pass"] for k, v in res["checks"].items()},
                  "sha_set_counts": res["sha_set_counts"]}, ensure_ascii=False, indent=1))
sys.exit(0 if res["ok"] else 1)
