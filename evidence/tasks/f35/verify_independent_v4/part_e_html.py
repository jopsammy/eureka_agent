# -*- coding: utf-8 -*-
"""Part E: REVIEW_V4.html structural + audio-decoding verification."""
import base64, hashlib, json, os, re

MODULE = r"D:\eureka_agent\modules\模块15_音景资产"
AUDIO = os.path.join(MODULE, "assets", "audio")
HTML = os.path.join(MODULE, "REVIEW_V4.html")

t = open(HTML, "r", encoding="utf-8").read()
size = os.path.getsize(HTML)
print("FILE_EXISTS:", os.path.exists(HTML), "SIZE_BYTES:", size, "CHARS:", len(t))

# --- cards in order ---
arts = re.findall(r'<article class="card[^"]*"[^>]*>', t, re.S)
print("CARD_COUNT(<article class=card):", len(arts))
cards = []
for a in arts:
    d = {}
    for k in ["data-sound-id", "data-idx", "data-frozen"]:
        m = re.search(k + r'="([^"]+)"', a)
        d[k] = m.group(1) if m else None
    cards.append(d)

v4 = json.load(open(os.path.join(AUDIO, "v4", "manifest_v4.json"), "r", encoding="utf-8"))
v3 = json.load(open(os.path.join(AUDIO, "v3", "manifest_v3.json"), "r", encoding="utf-8"))
v2 = json.load(open(os.path.join(AUDIO, "v2", "manifest_v2.json"), "r", encoding="utf-8"))
v1 = json.load(open(os.path.join(AUDIO, "manifest.json"), "r", encoding="utf-8"))
v4_order = [r["id"] for r in v4["sounds"]]
print("MANIFEST_V4_ORDER(1..22):", v4_order)

order_ok = len(cards) == 22 and all(
    int(c["data-idx"]) == i + 1 and c["data-sound-id"] == v4_order[i]
    for i, c in enumerate(cards)
)
print("CARD_ORDER_OK:", order_ok)
if not order_ok:
    for i, c in enumerate(cards):
        print("  card", i + 1, c, "expected idx", i + 1, "id", v4_order[i])

frozen = set(v4["frozenIds"])
frozen_flag_ok = all(
    (c["data-frozen"] == "true") == (c["data-sound-id"] in frozen) for c in cards
)
print("CARD_FROZEN_FLAG_OK:", frozen_flag_ok)

# --- audio elements ---
audios = re.findall(r'<audio\b[^>]*>', t, re.S)
print("AUDIO_COUNT:", len(audios))
b64_count = t.count("data:audio/wav;base64,")
print("B64_URI_COUNT:", b64_count, "DATA_VERSION_COUNT:", t.count("data-version="))

decoded = {}   # (version, id) -> sha
per_card_versions = {}
errors = []
for tag in audios:
    mver = re.search(r'data-version="([^"]+)"', tag)
    msid = re.search(r'data-sound-id="([^"]+)"', tag)
    msrc = re.search(r'src="data:audio/wav;base64,([A-Za-z0-9+/=]+)"', tag)
    if not (mver and msid and msrc):
        errors.append("malformed audio tag: " + tag[:120]); continue
    ver, sid = mver.group(1), msid.group(1)
    raw = base64.b64decode(msrc.group(1))
    sh = hashlib.sha256(raw).hexdigest().upper()
    decoded[(ver, sid)] = sh
    per_card_versions.setdefault(sid, []).append(ver)

print("DECODED_COUNT:", len(decoded), "DECODE_ERRORS:", len(errors))
for e in errors:
    print("  ", e)

# expected per-card version sets
new_two = {"question_asked", "root_pacing"}
ver_set_ok = True
for c in cards:
    sid = c["data-sound-id"]
    exp = ["V2", "V3", "V4"] if sid in new_two else ["V1", "V2", "V3", "V4"]
    got = sorted(per_card_versions.get(sid, []))
    if got != sorted(exp):
        ver_set_ok = False
        print("  VERSET MISMATCH", sid, "got", got, "exp", exp)
print("PER_CARD_VERSION_SETS_OK:", ver_set_ok)

# compare decoded SHAs against manifests
def cmp_version(ver, manifest):
    man = {r["id"]: r["sha256"] for r in manifest["sounds"]}
    match = miss = extra = 0
    miss_ids, bad_ids = [], []
    for sid, sh in man.items():
        if (ver, sid) in decoded:
            if decoded[(ver, sid)] == sh:
                match += 1
            else:
                bad_ids.append(sid)
        else:
            miss += 1; miss_ids.append(sid)
    html_ids = {sid for (v, sid) in decoded if v == ver}
    extra_ids = sorted(html_ids - set(man))
    extra = len(extra_ids)
    return {"version": ver, "manifest_count": len(man), "match": match,
            "missing": miss, "missing_ids": miss_ids, "sha_mismatch_ids": bad_ids,
            "extra": extra, "extra_ids": extra_ids}

cmp = [cmp_version("V1", v1), cmp_version("V2", v2), cmp_version("V3", v3), cmp_version("V4", v4)]
print("\n=== decoded vs manifest per version ===")
for c in cmp:
    print(c)

all_manifest_shas = set(r["sha256"] for r in v1["sounds"]) | set(r["sha256"] for r in v2["sounds"]) | set(r["sha256"] for r in v3["sounds"]) | set(r["sha256"] for r in v4["sounds"])
html_shas = set(decoded.values())
print("\nTOTAL_MANIFEST_SHAS(union):", len(all_manifest_shas), "TOTAL_HTML_SHAS(set):", len(html_shas))
print("HTML_MISSING_VS_UNION:", sorted(all_manifest_shas - html_shas))
print("HTML_EXTRA_VS_UNION:", sorted(html_shas - all_manifest_shas))

# frozen 8: V4 decoded SHA == V3 decoded SHA
print("\n=== frozen 8: decoded V4 == decoded V3 ===")
fr_ok = 0
for sid in v4["frozenIds"]:
    s4 = decoded.get(("V4", sid)); s3 = decoded.get(("V3", sid))
    eq = s4 is not None and s4 == s3
    fr_ok += 1 if eq else 0
    print("%-22s V4=%s V3=%s eq=%s" % (sid, s4, s3, eq))
print("FROZEN_DECODED_EQ: %d/8" % fr_ok)

# external resources
ext = {
    "http://": t.count("http://"),
    "https://": t.count("https://"),
    "<link": t.count("<link"),
    "<script src": t.count("<script src"),
    "<script": t.count("<script"),
    "src=\"http": t.count('src="http'),
}
print("\nEXTERNAL:", ext)

# 7 chapters
h2s = [re.sub(r"<[^>]+>", "", m.group(1)).strip() for m in re.finditer(r"<h2[^>]*>(.*?)</h2>", t, re.S)]
cn = ["一", "二", "三", "四", "五", "六", "七"]
chap_ok = len(h2s) == 7 and all(h.startswith(cn[i] + "、") for i, h in enumerate(h2s))
print("\nH2_COUNT:", len(h2s), "CHAPTER_PREFIX_OK:", chap_ok)
for h in h2s:
    print("  ", h[:60])

# frozen cards annotation: count cards containing 冻结(同V3)
card_blocks = re.split(r'<article class="card', t)
frozen_annot_ok = True
frozen_annot = 0
for blk in card_blocks[1:]:
    sid_m = re.search(r'data-sound-id="([^"]+)"', blk)
    if not sid_m:
        continue
    sid = sid_m.group(1)
    has = "V4=冻结(同V3)" in blk.split("</article>")[0]
    if sid in frozen:
        if has:
            frozen_annot += 1
        else:
            frozen_annot_ok = False
            print("  FROZEN CARD MISSING ANNOT:", sid)
print("\nFROZEN_CARD_ANNOTATED: %d/8 OK=%s" % (frozen_annot, frozen_annot_ok))

verdict = (size == 3410786 and len(arts) == 22 and order_ok and frozen_flag_ok and
           len(audios) == 86 and b64_count == 86 and len(decoded) == 86 and not errors and
           ver_set_ok and fr_ok == 8 and all(c["match"] == c["manifest_count"] and c["missing"] == 0 and c["sha_mismatch_ids"] == [] for c in cmp) and
           not (all_manifest_shas - html_shas) and not (html_shas - all_manifest_shas) and
           ext["http://"] == 0 and ext["https://"] == 0 and ext["<link"] == 0 and ext["<script src"] == 0 and
           chap_ok and frozen_annot_ok)
print("\nPART_E_VERDICT:", "PASS" if verdict else "FAIL")

json.dump({"size": size, "cards": cards, "cmp": cmp, "frozen_decoded_eq": fr_ok,
           "external": ext, "h2": h2s, "verdict": "PASS" if verdict else "FAIL"},
          open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "part_e_summary.json"), "w", encoding="utf-8"),
          ensure_ascii=False, indent=2)
