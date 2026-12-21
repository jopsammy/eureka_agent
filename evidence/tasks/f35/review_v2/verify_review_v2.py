# -*- coding: utf-8 -*-
"""Machine verification for modules/模块15_音景资产/REVIEW_V2.html (F35 V2 review).

Checks (all required by the task):
  1. data:audio/wav;base64, count == 42 (20 V1 + 22 V2)
  2. card id set: 20 existing == V1 manifest ids; 22 == V2 manifest ids; 2 new ids exist
  3. per-audio / per-card dur / peak / RMS == corresponding manifest
  4. matrix row metrics (V1/V2) == metrics_v1_v2.csv
  5. 7 required section markers
  6. external references == 0; all audio src are data URIs
  7. record output file size
  8. V1 20 WAV SHA-256 unchanged vs V1 manifest (V1 assets untouched)
     V2 22 WAV SHA-256 match manifest_v2.json
  9. class counts: operation 10 / notification 9 / error 3
 10. all 20 existing cards have both V1 and V2 audio; 2 new cards have only V2

Exit 0 = PASS; exit 1 = FAIL. Wall: internal 60s deadline + progress heartbeat.
Writes only test_reports/f35/review_v2/verify_result.json.
"""

import csv
import hashlib
import json
import os
import re
import sys
import time
from html.parser import HTMLParser

BASE = r"D:\eureka_agent"
MOD = os.path.join(BASE, "modules", "模块15_音景资产")
AUD = os.path.join(MOD, "assets", "audio")
AUD_V2 = os.path.join(AUD, "v2")
HTML = os.path.join(MOD, "REVIEW_V2.html")
CSV_PATH = os.path.join(BASE, "test_reports", "f35", "v2_design", "metrics_v1_v2.csv")
OUT_JSON = os.path.join(BASE, "test_reports", "f35", "review_v2", "verify_result.json")

NEW_IDS = {"question_asked", "root_pacing"}
SECTIONS = {"philosophy", "details", "sounds", "matrix", "chatbox", "w9", "footer"}

START = time.monotonic()
DEADLINE_S = 60


def tick(step):
    if time.monotonic() - START > DEADLINE_S:
        raise TimeoutError("internal deadline exceeded at step: %s" % step)
    pf = os.environ.get("TEST_WALL_PROGRESS_FILE")
    if pf:
        try:
            with open(pf, "a", encoding="utf-8") as fh:
                fh.write('PROGRESS {"step": "%s", "elapsed_s": %.3f}\n' % (step, time.monotonic() - START))
        except OSError:
            pass


def fail(checks, name, detail):
    checks.append({"name": name, "ok": False, "detail": detail})
    print("FAIL", name, "-", detail)


def ok(checks, name, detail=""):
    checks.append({"name": name, "ok": True, "detail": detail})
    print("PASS", name, ("- " + detail) if detail else "")


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest().upper()


def parse_attrs(tag):
    return dict(re.findall(r'([A-Za-z_][\w-]*)="([^"]*)"', tag))


def main():
    checks = []
    tick("start")

    with open(os.path.join(AUD, "manifest.json"), encoding="utf-8") as fh:
        v1m = json.load(fh)
    with open(os.path.join(AUD_V2, "manifest_v2.json"), encoding="utf-8") as fh:
        v2m = json.load(fh)
    v1 = {s["id"]: s for s in v1m["sounds"]}
    v2 = {s["id"]: s for s in v2m["sounds"]}

    with open(CSV_PATH, encoding="utf-8-sig", newline="") as fh:
        metrics = {(r["sound_id"], r["version"]): r for r in csv.DictReader(fh)}

    raw = open(HTML, "rb").read()
    text = raw.decode("utf-8")
    tick("loaded")

    # 1. data URI count
    n_data = text.count("data:audio/wav;base64,")
    if n_data == 42:
        ok(checks, "data_uri_count_42", "42")
    else:
        fail(checks, "data_uri_count_42", "got %d" % n_data)

    # 2. sections
    got_sections = set(re.findall(r'data-section="([^"]+)"', text))
    if SECTIONS <= got_sections:
        ok(checks, "sections_7", ",".join(sorted(got_sections)))
    else:
        fail(checks, "sections_7", "missing %s" % sorted(SECTIONS - got_sections))

    # 3. audio tags
    audio_tags = re.findall(r"<audio\b[^>]*>", text)
    audios = [parse_attrs(t) for t in audio_tags]
    v1_audios = [a for a in audios if a.get("data-version") == "v1"]
    v2_audios = [a for a in audios if a.get("data-version") == "v2"]
    if len(v1_audios) == 20 and len(v2_audios) == 22 and len(audios) == 42:
        ok(checks, "audio_versions_20_22", "v1=%d v2=%d" % (len(v1_audios), len(v2_audios)))
    else:
        fail(checks, "audio_versions_20_22", "v1=%d v2=%d total=%d" % (len(v1_audios), len(v2_audios), len(audios)))

    all_src_data = all(a.get("src", "").startswith("data:audio/wav;base64,") for a in audios)
    if all_src_data:
        ok(checks, "all_audio_src_data_uri")
    else:
        fail(checks, "all_audio_src_data_uri", "non data URI src found")

    # 4. per-audio metadata vs manifests
    bad = []
    for a in audios:
        sid = a.get("data-sound-id")
        ver = a.get("data-version")
        src = v1 if ver == "v1" else v2
        if sid not in src:
            bad.append("%s %s missing in manifest" % (ver, sid))
            continue
        exp = (src[sid]["durationMs"], src[sid]["peakDbfs"], src[sid]["rmsDbfs"])
        got = (float(a.get("data-dur")), float(a.get("data-peak")), float(a.get("data-rms")))
        if any(abs(x - y) > 1e-9 for x, y in zip(exp, got)):
            bad.append("%s %s exp=%s got=%s" % (ver, sid, exp, got))
    if not bad:
        ok(checks, "per_audio_dur_peak_rms_match_manifest", "42/42")
    else:
        fail(checks, "per_audio_dur_peak_rms_match_manifest", "; ".join(bad[:5]))

    # 5. card ids
    cards = re.findall(r'<article class="card[^"]*" id="card-([^"]+)" data-sound-id="([^"]+)"', text)
    card_ids = [c[1] for c in cards]
    set_cards = set(card_ids)
    existing = set_cards - NEW_IDS
    if len(cards) == 22 and len(set_cards) == 22:
        ok(checks, "card_count_22_unique", "22")
    else:
        fail(checks, "card_count_22_unique", "count=%d unique=%d" % (len(cards), len(set_cards)))

    if existing == set(v1.keys()) == (set(v2.keys()) - NEW_IDS):
        ok(checks, "existing_20_match_v1_and_v2", "20/20")
    else:
        fail(checks, "existing_20_match_v1_and_v2",
             "missing_v1=%s extra_v1=%s missing_v2=%s" % (
                 sorted(set(v1) - existing), sorted(existing - set(v1)), sorted((set(v2) - NEW_IDS) - existing)))

    if NEW_IDS <= set_cards and NEW_IDS <= set(v2.keys()):
        ok(checks, "new_2_present", ",".join(sorted(NEW_IDS)))
    else:
        fail(checks, "new_2_present", "new ids missing")

    # 6. card-level manifest values (data-v1-* / data-v2-*)
    bad = []
    card_tag_re = re.compile(r"<article class=\"card[^\"]*\" id=\"card-[^\"]+\"[^>]*>")
    for tag in card_tag_re.findall(text):
        a = parse_attrs(tag)
        sid = a.get("data-sound-id")
        if sid in v1:
            exp = (v1[sid]["durationMs"], v1[sid]["peakDbfs"], v1[sid]["rmsDbfs"])
            got = (float(a.get("data-v1-dur")), float(a.get("data-v1-peak")), float(a.get("data-v1-rms")))
            if any(abs(x - y) > 1e-9 for x, y in zip(exp, got)):
                bad.append("v1 %s exp=%s got=%s" % (sid, exp, got))
        exp2 = (v2[sid]["durationMs"], v2[sid]["peakDbfs"], v2[sid]["rmsDbfs"])
        got2 = (float(a.get("data-v2-dur")), float(a.get("data-v2-peak")), float(a.get("data-v2-rms")))
        if any(abs(x - y) > 1e-9 for x, y in zip(exp2, got2)):
            bad.append("v2 %s exp=%s got=%s" % (sid, exp2, got2))
    if not bad:
        ok(checks, "per_card_dur_peak_rms_match_manifest", "22 cards")
    else:
        fail(checks, "per_card_dur_peak_rms_match_manifest", "; ".join(bad[:5]))

    # 7. matrix rows == CSV
    rows = re.findall(r"<tr class=\"row-[^\"]*\" data-mx-sid=\"([^\"]+)\"([^>]*)>", text)
    if len(rows) == 22:
        ok(checks, "matrix_rows_22", "22")
    else:
        fail(checks, "matrix_rows_22", "got %d" % len(rows))
    bad = []
    for sid, rest in rows:
        a = parse_attrs("<x%s>" % rest)
        for ver, key in (("V1", "data-mx-v1"), ("V2", "data-mx-v2")):
            row = metrics.get((sid, ver))
            if not row:
                if key in a:
                    bad.append("%s %s has %s but CSV missing" % (sid, ver, key))
                continue
            exp = "|".join([row["durationMs"], row["peakDbfs"], row["rmsDbfs"],
                            row["spectralCentroidHz"], row["attackMs"], row["decayMs"]])
            if a.get(key) != exp:
                bad.append("%s %s exp=%s got=%s" % (sid, ver, exp, a.get(key)))
    if not bad:
        ok(checks, "matrix_metrics_match_csv", "22 rows x V1/V2")
    else:
        fail(checks, "matrix_metrics_match_csv", "; ".join(bad[:5]))

    # 8. class counts
    counts = {}
    for sid in v2:
        counts[v2[sid]["class"]] = counts.get(v2[sid]["class"], 0) + 1
    if counts == {"operation": 10, "notification": 9, "error": 3}:
        ok(checks, "class_counts_10_9_3", str(counts))
    else:
        fail(checks, "class_counts_10_9_3", str(counts))

    # 9. A/B coverage: existing cards have v1+v2 audio; new only v2
    have = {}
    for a in audios:
        have.setdefault(a.get("data-sound-id"), set()).add(a.get("data-version"))
    bad = []
    for sid in v1:
        if not {"v1", "v2"} <= have.get(sid, set()):
            bad.append(sid)
    for sid in NEW_IDS:
        if have.get(sid, set()) != {"v2"}:
            bad.append("new:" + sid)
    if not bad:
        ok(checks, "ab_coverage_20_pairs_plus_2_new", "20 pairs + 2 new")
    else:
        fail(checks, "ab_coverage_20_pairs_plus_2_new", ",".join(sorted(bad)))

    # 10. no external references
    low = text.lower()
    ext = []
    for pat in ("http://", "https://", "//cdn", "@import", "<link", "<iframe", "<img"):
        if pat in low:
            ext.append(pat)
    if re.search(r"<script\b[^>]*\bsrc=", low):
        ext.append("<script src>")
    if ext:
        fail(checks, "external_references_zero", ",".join(ext))
    else:
        ok(checks, "external_references_zero")

    # 11. placeholders
    if "__CSS__" in text or "__CARDS__" in text or "__MATRIX__" in text or "__W9__" in text or "__AB__" in text:
        fail(checks, "no_unresolved_placeholders")
    else:
        ok(checks, "no_unresolved_placeholders")

    # 11b. HTML tag balance
    class Balance(HTMLParser):
        VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "param", "source", "track", "wbr"}

        def __init__(self):
            HTMLParser.__init__(self, convert_charrefs=True)
            self.stack = []
            self.errors = []

        def handle_starttag(self, tag, attrs):
            if tag not in self.VOID:
                self.stack.append(tag)

        def handle_startendtag(self, tag, attrs):
            pass

        def handle_endtag(self, tag):
            if tag in self.VOID:
                return
            if not self.stack:
                self.errors.append("extra </%s>" % tag)
                return
            if self.stack[-1] == tag:
                self.stack.pop()
                return
            if tag in self.stack:
                while self.stack and self.stack[-1] != tag:
                    self.errors.append("unclosed <%s> before </%s>" % (self.stack.pop(), tag))
                self.stack.pop()
            else:
                self.errors.append("stray </%s>" % tag)

    bal = Balance()
    bal.feed(text)
    if not bal.errors and not bal.stack:
        ok(checks, "html_tag_balance")
    else:
        fail(checks, "html_tag_balance", ("errors=%s open=%s" % (bal.errors[:5], bal.stack[:5])))

    # 12. V1 WAV hashes unchanged; V2 hashes match manifest
    bad = []
    for sid, s in v1.items():
        p = os.path.join(AUD, s["asset"])
        if sha256_file(p) != s["sha256"].upper():
            bad.append("v1:" + sid)
    for sid, s in v2.items():
        p = os.path.join(AUD_V2, s["asset"])
        if sha256_file(p) != s["sha256"].upper():
            bad.append("v2:" + sid)
    if not bad:
        ok(checks, "wav_sha256_20_v1_22_v2", "42/42")
    else:
        fail(checks, "wav_sha256_20_v1_22_v2", ",".join(bad))

    # 13. V1 REVIEW.html recorded (existence + size + hash)
    v1_review = os.path.join(MOD, "REVIEW.html")
    v1r = {"exists": os.path.exists(v1_review)}
    if v1r["exists"]:
        v1r["size"] = os.path.getsize(v1_review)
        v1r["sha256"] = sha256_file(v1_review)
    ok(checks, "v1_review_recorded", json.dumps(v1r, ensure_ascii=False))

    tick("checks_done")

    size = len(raw)
    passed = all(c["ok"] for c in checks)
    result = {
        "status": "PASS" if passed else "FAIL",
        "html": HTML,
        "size_bytes": size,
        "size_human": "%.2f MB" % (size / 1024.0 / 1024.0),
        "data_uri_count": n_data,
        "section_markers": sorted(got_sections),
        "card_count": len(cards),
        "v1_audio": len(v1_audios),
        "v2_audio": len(v2_audios),
        "checks": checks,
        "wall_s": round(time.monotonic() - START, 3),
    }
    with open(OUT_JSON, "w", encoding="utf-8") as fh:
        json.dump(result, fh, ensure_ascii=False, indent=2)
    print(json.dumps({k: result[k] for k in ("status", "size_bytes", "size_human", "data_uri_count",
                                             "card_count", "v1_audio", "v2_audio", "wall_s")},
                     ensure_ascii=False, indent=2))
    return 0 if passed else 1


if __name__ == "__main__":
    try:
        sys.exit(main())
    except TimeoutError as e:
        print("TIMEOUT:", e)
        sys.exit(1)
