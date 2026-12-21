# -*- coding: utf-8 -*-
"""Machine verification for modules/模块15_音景资产/REVIEW_V3.html.

Checks: 64 embedded WAVs (SHA set == V1 20 + V2 22 + V3 22), 22 cards in fixed order,
20 existing three-version + 2 new two-version, per-card dur/peak/rms == manifest,
matrix metrics == metrics_v1_v2_v3.csv, 7 section markers, zero external refs, file size.
"""
import base64
import csv
import hashlib
import json
import os
import re
import sys

ROOT = r"D:\eureka_agent"
MOD = os.path.join(ROOT, "modules", "模块15_音景资产")
HTML = os.path.join(MOD, "REVIEW_V3.html")
AUD = os.path.join(MOD, "assets", "audio")
CSV = os.path.join(ROOT, "test_reports", "f35", "v3_design", "metrics_v1_v2_v3.csv")

ORDER = ["madoka_engage", "madoka_disengage", "message_send", "ide_ref_dropped", "ide_drag_start",
         "ide_panel_toggle", "decision_submitted", "tool_permission_granted", "tool_permission_denied",
         "action_success", "turn_complete", "decision_required", "question_asked", "tool_rejected",
         "tool_failed", "turn_failed", "connection_lost", "connection_restored", "subagent_terminal",
         "bringup_done", "awaiting_elsewhere", "root_pacing"]
NEW = {"question_asked", "root_pacing"}


def load_manifest(p):
    with open(p, "r", encoding="utf-8") as f:
        return {s["id"]: s for s in json.load(f)["sounds"]}


V1 = load_manifest(os.path.join(AUD, "manifest.json"))
V2 = load_manifest(os.path.join(AUD, "v2", "manifest_v2.json"))
V3 = load_manifest(os.path.join(AUD, "v3", "manifest_v3.json"))
STORE = {"v1": V1, "v2": V2, "v3": V3}

MX = {}
with open(CSV, "r", encoding="utf-8") as f:
    for row in csv.DictReader(f):
        MX.setdefault(row["sound_id"], {})[row["version"]] = row

with open(HTML, "r", encoding="utf-8") as f:
    html = f.read()

fails = []
warns = []


def check(name, cond, detail=""):
    print(("PASS  " if cond else "FAIL  ") + name + (("  " + detail) if detail else ""))
    if not cond:
        fails.append(name + " " + detail)


# 1. data URI count
n_uri = html.count("data:audio/wav;base64,")
check("data:audio/wav;base64 count == 64", n_uri == 64, "got=%d" % n_uri)

# 2. decode + SHA set
b64s = re.findall(r'src="data:audio/wav;base64,([A-Za-z0-9+/=]+)"', html)
got_sha = []
for b in b64s:
    got_sha.append(hashlib.sha256(base64.b64decode(b)).hexdigest().upper())
check("decoded audio count == 64", len(got_sha) == 64, "got=%d" % len(got_sha))

exp_sets = {
    "V1": [V1[s]["sha256"].upper() for s in ORDER if s in V1],
    "V2": [V2[s]["sha256"].upper() for s in ORDER],
    "V3": [V3[s]["sha256"].upper() for s in ORDER],
}
exp_all = exp_sets["V1"] + exp_sets["V2"] + exp_sets["V3"]
got_multiset = list(got_sha)
matched, missing = {}, {}
for ver in ("V1", "V2", "V3"):
    matched[ver] = 0
    missing[ver] = []
    pool = list(got_multiset)
    for sh in exp_sets[ver]:
        if sh in pool:
            pool.remove(sh)
            matched[ver] += 1
        else:
            missing[ver].append(sh[:12])
extra = [s[:12] for s in got_multiset if s not in set(exp_all)]
print("  SHA match V1=%d/%d V2=%d/%d V3=%d/%d" % (
    matched["V1"], len(exp_sets["V1"]), matched["V2"], len(exp_sets["V2"]), matched["V3"], len(exp_sets["V3"])))
check("SHA set == V1 20 + V2 22 + V3 22",
      matched["V1"] == 20 and matched["V2"] == 22 and matched["V3"] == 22 and not extra,
      "missing=%s extra=%s" % ({k: v for k, v in missing.items() if v}, extra))

# 3. cards order + audio coverage + per-card metrics
articles = re.findall(r'<article class="card[^"]*" id="card-([a-z_]+)"[^>]*?data-idx="(\d+)"[^>]*>', html)
got_order = [a[0] for a in articles]
check("main card count == 22", len(articles) == 22, "got=%d" % len(articles))
check("card order == fixed #1..#22", got_order == ORDER,
      "first-mismatch=%s" % next((i for i, (a, b) in enumerate(zip(got_order, ORDER)) if a != b), None))

card_blocks = {}
for m in re.finditer(r'<article class="card[^"]*" id="card-([a-z_]+)"(.*?)</article>', html, re.S):
    card_blocks[m.group(1)] = m.group(2)

cov_ok = True
metric_ok = True
metric_detail = []
for sid in ORDER:
    blk = card_blocks.get(sid, "")
    keys = set(re.findall(r'data-audio-for="([^"]+)"', blk))
    if sid in NEW:
        want = {"v2:" + sid, "v3:" + sid}
        if keys != want:
            cov_ok = False
            print("  card %s NEW audio keys %s != %s" % (sid, keys, want))
    else:
        want = {"v1:" + sid, "v2:" + sid, "v3:" + sid}
        if keys != want:
            cov_ok = False
            print("  card %s audio keys %s != %s" % (sid, keys, want))
    vers = ("v2", "v3") if sid in NEW else ("v1", "v2", "v3")
    for ver in vers:
        s = STORE[ver][sid]
        for attr, val in (("dur", "durationMs"), ("peak", "peakDbfs"), ("rms", "rmsDbfs")):
            mm = re.search(r'data-%s-%s="([^"]+)"' % (ver, attr), blk)
            if not mm:
                metric_ok = False
                metric_detail.append("%s %s-%s missing" % (sid, ver, attr))
                continue
            if abs(float(mm.group(1)) - float(s[val])) > 1e-6:
                metric_ok = False
                metric_detail.append("%s %s-%s %s!=%s" % (sid, ver, attr, mm.group(1), s[val]))
check("20 existing have V1/V2/V3, 2 new have V2/V3 audio", cov_ok)
check("per-card dur/peak/rms == manifest", metric_ok, "; ".join(metric_detail[:6]))

# 4. matrix vs csv
rows = re.findall(r'<tr class="row-[^"]*" data-mx-sid="([a-z_]+)".*?</tr>', html, re.S)
check("matrix rows == 22", len(rows) == 22, "got=%d" % len(rows))
mx_ok = True
mx_detail = []
tr_blocks = re.findall(r'<tr class="row-[^"]*" data-mx-sid="([a-z_]+)".*?</tr>', html, re.S)
# need full blocks
row_blocks = dict()
for m in re.finditer(r'<tr class="row-[^"]*" data-mx-sid="([a-z_]+)"[^>]*>(.*?)</tr>', html, re.S):
    row_blocks[m.group(1)] = m.group(2)


def td_texts(block):
    tds = re.findall(r'<td[^>]*>(.*?)</td>', block, re.S)
    out = []
    for t in tds:
        out.append(re.sub(r"<[^>]+>", "", t).replace("&gt;", ">").replace("&lt;", "<").replace("&amp;", "&").strip())
    return out


for sid in ORDER:
    blk = row_blocks.get(sid, "")
    tds = td_texts(blk)
    # 4 identity + 5 + 5 + 5 + 1 = 20
    if len(tds) != 20:
        mx_ok = False
        mx_detail.append("%s td count %d" % (sid, len(tds)))
        continue
    for vi, ver in enumerate(("V1", "V2", "V3")):
        csvrow = MX.get(sid, {}).get(ver)
        base = 4 + vi * 5
        seg = tds[base:base + 5]
        if not csvrow:
            if any(x != "—" for x in seg):
                mx_ok = False
                mx_detail.append("%s %s should be dash but=%s" % (sid, ver, seg))
            continue
        want = [csvrow["durationMs"], csvrow["peakDbfs"], csvrow["rmsDbfs"],
                csvrow["spectralCentroidHz"], csvrow["attackMs"]]
        for got, w in zip(seg, want):
            try:
                if abs(float(got) - float(w)) > 0.05:
                    mx_ok = False
                    mx_detail.append("%s %s %s!=%s" % (sid, ver, got, w))
            except ValueError:
                mx_ok = False
                mx_detail.append("%s %s nonnum %r" % (sid, ver, got))
check("matrix metrics == metrics_v1_v2_v3.csv", mx_ok, "; ".join(mx_detail[:8]))

# 5. section markers
wanted_sections = ["philosophy", "details", "sounds", "matrix", "chatbox", "w9", "footer"]
present = re.findall(r'data-section="([a-z0-9]+)"', html)
check("7 section markers present", all(w in present for w in wanted_sections),
      "present=%s" % sorted(set(present)))

# 6. external refs == 0
patterns = {
    "http://": html.count("http://"),
    "https://": html.count("https://"),
    "<link": html.lower().count("<link"),
    "<script src": html.lower().count("<script src"),
    "@import": html.count("@import"),
    'src="http': html.count('src="http'),
    "url(http": html.count("url(http"),
    "//cdn": html.count("//cdn"),
}
bad = {k: v for k, v in patterns.items() if v}
check("external references == 0", not bad, str(bad))
# every src= must be data: (audio) — no other src
srcs = re.findall(r'\bsrc="([^"]*)"', html)
non_data = [s[:30] for s in srcs if not s.startswith("data:audio/wav;base64,")]
check("all src are self-contained data URIs", not non_data, str(non_data[:5]))

# 7. file size
size = os.path.getsize(HTML)
print("  FILE_SIZE bytes=%d  MB=%.3f" % (size, size / 1024 / 1024))

print()
if fails:
    print("RESULT: FAIL (%d)" % len(fails))
    for f in fails:
        print("  -", f)
    sys.exit(1)
print("RESULT: PASS")
