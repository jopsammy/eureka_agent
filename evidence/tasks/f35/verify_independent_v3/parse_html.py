# -*- coding: utf-8 -*-
"""Parse REVIEW_V3.html: cards, per-card version audios, decode 64 base64 -> SHA,
compare against V1/V2/V3 manifests. Chapters + external-resource scan."""
import base64, hashlib, json, os, re, sys

MOD = r"D:\eureka_agent\modules\模块15_音景资产"
HTML = os.path.join(MOD, "REVIEW_V3.html")
t = open(HTML, encoding="utf-8").read()

m1 = json.load(open(os.path.join(MOD, "assets", "audio", "manifest.json"), encoding="utf-8"))
m2 = json.load(open(os.path.join(MOD, "assets", "audio", "v2", "manifest_v2.json"), encoding="utf-8"))
m3 = json.load(open(os.path.join(MOD, "assets", "audio", "v3", "manifest_v3.json"), encoding="utf-8"))
sha_v1 = {r["id"]: r["sha256"] for r in m1["sounds"]}
sha_v2 = {r["id"]: r["sha256"] for r in m2["sounds"]}
sha_v3 = {r["id"]: r["sha256"] for r in m3["sounds"]}

EXPECTED_ORDER = ["madoka_engage","madoka_disengage","message_send","ide_ref_dropped",
 "ide_drag_start","ide_panel_toggle","decision_submitted","tool_permission_granted",
 "tool_permission_denied","action_success","turn_complete","decision_required",
 "question_asked","tool_rejected","tool_failed","turn_failed","connection_lost",
 "connection_restored","subagent_terminal","bringup_done","awaiting_elsewhere","root_pacing"]
NEW_IDS = {"question_asked", "root_pacing"}

# --- isolate the sounds section ---
sounds_start = t.index('<section id="sounds"')
sounds_end = t.index('<section id="matrix"')
sounds_html = t[sounds_start:sounds_end]

# split into <article class="card ...">
card_blocks = re.split(r'(?=<article class="card )', sounds_html)
card_blocks = [b for b in card_blocks if b.lstrip().startswith('<article class="card ')]
print("CARD_BLOCKS=%d" % len(card_blocks))

def attr(block, name):
    m = re.search(name + r'="([^"]*)"', block)
    return m.group(1) if m else None

results = []
order = []
total_audio = 0
decoded = []  # (version, sound_id, sha)
problems = []

for b in card_blocks:
    sid = attr(b, "data-sound-id")
    idx = attr(b, "data-idx")
    cls = re.search(r'<article class="([^"]*)"', b).group(1)
    order.append(sid)
    sides = re.findall(r'class="ab-side (v1|v2|v3)([^"]*)"', b)
    side_versions = [s[0].upper() for s in sides]
    # audio tags with data-version + src
    audios = re.findall(r'<audio\b[^>]*>', b)
    aud_versions = []
    for a in audios:
        dv = re.search(r'data-version="([^"]*)"', a)
        src = re.search(r'src="data:audio/wav;base64,([^"]*)"', a)
        aud_versions.append(dv.group(1) if dv else None)
        total_audio += 1
        if src:
            raw = base64.b64decode(src.group(1))
            sha = hashlib.sha256(raw).hexdigest().upper()
            decoded.append((dv.group(1) if dv else None, sid, sha))
        else:
            problems.append("audio without base64 src in %s" % sid)
    results.append(dict(sid=sid, idx=idx, cls=cls, sides=side_versions, audio_versions=aud_versions,
                        is_new=("is-new" in cls), n_audio=len(audios),
                        has_v1_dur=attr(b,"data-v1-dur"),
                        metrics={v:{k:attr(b,"data-%s-%s"%(v,k)) for k in ("dur","peak","rms")} for v in ("v1","v2","v3")}))

# --- order check ---
print("\n=== CARD ORDER (idx: id) ===")
for r in results:
    print("  #%s %s" % (r["idx"], r["sid"]))
order_ok = order == EXPECTED_ORDER
print("ORDER_OK=%s" % order_ok)
if not order_ok:
    problems.append("card order mismatch: %s" % order)

# --- per-card version coverage ---
print("\n=== PER-CARD VERSION COVERAGE ===")
coverage_ok = True
for r in results:
    exp = ["V2","V3"] if r["sid"] in NEW_IDS else ["V1","V2","V3"]
    got = sorted(set(r["audio_versions"]))
    okv = got == sorted(exp) and r["audio_versions"] == exp
    has_new_tag = ("新增" in (t[t.index('<article class="card ', t.index('data-sound-id="%s"' % r["sid"])-80):][:0]) )  # placeholder
    print("  %-24s audio=%s sides=%s is_new=%s ok=%s" % (r["sid"], r["audio_versions"], r["sides"], r["is_new"], okv))
    if not okv:
        coverage_ok = False
        problems.append("coverage mismatch %s expected=%s got=%s" % (r["sid"], exp, r["audio_versions"]))
    # new cards must not have v1 audio
    if r["sid"] in NEW_IDS and "V1" in r["audio_versions"]:
        problems.append("new card %s unexpectedly has V1 audio" % r["sid"])
    if r["sid"] not in NEW_IDS and not r["has_v1_dur"]:
        problems.append("existing card %s missing data-v1-dur" % r["sid"])

print("COVERAGE_OK=%s" % coverage_ok)
print("TOTAL_AUDIO=%d (expect 64)" % total_audio)

# --- decoded SHA vs manifests ---
print("\n=== DECODED SHA vs MANIFEST ===")
sha_bad = []
for dv, sid, sha in decoded:
    exp = {"V1": sha_v1, "V2": sha_v2, "V3": sha_v3}.get(dv, {}).get(sid)
    if exp is None:
        sha_bad.append((dv, sid, sha, "<no manifest row>"))
    elif exp != sha:
        sha_bad.append((dv, sid, sha, exp))
print("decoded_segments=%d  sha_mismatches=%d" % (len(decoded), len(sha_bad)))
for x in sha_bad:
    print("   BAD %s %s got=%s exp=%s" % x)
    problems.append("decoded sha mismatch %s" % (x,))

got_set = set((dv, sid, sha) for dv, sid, sha in decoded)
expected_set = set()
for sid, sha in sha_v1.items(): expected_set.add(("V1", sid, sha))
for sid, sha in sha_v2.items(): expected_set.add(("V2", sid, sha))
for sid, sha in sha_v3.items(): expected_set.add(("V3", sid, sha))
print("expected_union=%d got=%d" % (len(expected_set), len(got_set)))
missing = expected_set - got_set
extra = got_set - expected_set
print("missing=%d extra=%d" % (len(missing), len(extra)))
for x in sorted(missing): print("   MISSING", x)
for x in sorted(extra): print("   EXTRA", x)
if missing or extra:
    problems.append("HTML audio set != V1+V2+V3 union")

# --- new card tagging ("新增"/"无 V1") & v1 metric presence in HTML for new ---
print("\n=== NEW CARD TAGGING ===")
for sid in NEW_IDS:
    i = t.index('data-sound-id="%s"' % sid)
    seg = t[i-120:i+2600]
    has_new = ("新增" in seg) or ("无 V1" in seg) or ("无V1" in seg)
    print("  %s tag_new_present=%s (class is-new=%s)" % (sid, has_new, "is-new" in seg))
    if not has_new:
        problems.append("new card %s lacks 新增/无V1 marking" % sid)

# --- chapters --- (7 chapter markers = 6 <section> + 1 <footer data-section>)
print("\n=== CHAPTERS ===")
sections = re.findall(r'<section id="([^"]+)"', t)
data_sections = re.findall(r'data-section="([^"]+)"', t)
anchors = re.findall(r'href="#([^"]+)"', t)
idset = set(re.findall(r'id="([^"]+)"', t))
h2s = re.findall(r'<h2>(.*?)</h2>', t)
print("sections(%d): %s" % (len(sections), sections))
print("data-sections(%d): %s" % (len(data_sections), data_sections))
print("nav anchors(%d): %s" % (len(anchors), anchors))
print("all anchors resolve=%s" % all(a in idset for a in anchors))
print("h2 count=%d" % len(h2s))
chapters_ok = (len(data_sections) == 7 and len(anchors) == 7 and all(a in idset for a in anchors))
if not chapters_ok:
    problems.append("chapter markers != 7 or unresolved anchors: sections=%s data=%s anchors=%s" % (sections, data_sections, anchors))

# --- external resource scan ---
print("\n=== EXTERNAL RESOURCE SCAN ===")
http = re.findall(r'https?://', t)
script_src = re.findall(r'<script\b[^>]*\bsrc\s*=', t)
link_href = re.findall(r'<link\b', t)
img_src_ext = re.findall(r'<img\b[^>]*\bsrc\s*=\s*"https?:', t)
print("http_or_https=%d script_with_src=%d link_tags=%d external_img=%d" % (len(http), len(script_src), len(link_href), len(img_src_ext)))
external_ok = (len(http)==0 and len(script_src)==0 and len(link_href)==0 and len(img_src_ext)==0)
print("EXTERNAL_OK=%s" % external_ok)
if not external_ok:
    problems.append("external resources present")

# report script tag count + whether inline
all_scripts = re.findall(r'<script\b[^>]*>', t)
print("total <script> tags=%d ; attrs=%s" % (len(all_scripts), all_scripts))

print("\n=== PROBLEM SUMMARY ===")
if problems:
    for p in problems: print("  -", p)
else:
    print("  none")

overall = order_ok and coverage_ok and not sha_bad and not missing and not extra and chapters_ok and external_ok
print("\nOVERALL E:", "PASS" if overall else "FAIL")
sys.exit(0 if overall else 1)
