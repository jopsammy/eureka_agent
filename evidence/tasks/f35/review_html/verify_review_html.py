# -*- coding: utf-8 -*-
"""F35 审查 HTML 机判（只读）。输出证据到本目录。"""
import json
import os
import re
import sys

ROOT = r"D:\eureka_agent"
MODULE = os.path.join(ROOT, "modules", "模块15_音景资产")
HTML = os.path.join(MODULE, "REVIEW.html")
MANIFEST = os.path.join(MODULE, "manifest.json")
EVID = os.path.join(ROOT, "test_reports", "f35", "review_html")

SECTIONS = [
    ("全局设计理念", "全局理念"),
    ("设计细节", "设计细节"),
    ("逐音卡片", "逐音"),
    ("总览审查矩阵", "矩阵"),
    ("chatbox 两音专区", "chatbox"),
    ("W9 辅助审查区", "W9"),
    ("页脚免责声明", "页脚免责"),
]

def main():
    result = {"file": HTML, "checks": {}, "ids": {}, "ok": True}

    if not os.path.isfile(HTML):
        print("MISSING FILE", HTML)
        return 1
    size = os.path.getsize(HTML)
    with open(HTML, "r", encoding="utf-8") as f:
        html = f.read()

    # 1. size ~ 0.7-1.2 MB (decimal MB)
    size_mb = size / 1_000_000
    result["checks"]["size_bytes"] = size
    result["checks"]["size_mb"] = round(size_mb, 4)
    result["checks"]["size_in_range"] = 0.7 <= size_mb <= 1.2

    # 2. base64 audio occurrences == 20
    n_b64 = html.count("data:audio/wav;base64,")
    result["checks"]["base64_audio_count"] = n_b64
    result["checks"]["base64_audio_count_ok"] = (n_b64 == 20)

    # 3. sections present
    sec = {}
    for marker, short in SECTIONS:
        sec[short] = marker in html
    result["checks"]["sections"] = sec
    result["checks"]["sections_ok"] = all(sec.values())

    # 4. card ids
    with open(MANIFEST, "r", encoding="utf-8") as f:
        mani = json.load(f)
    mana = {}
    for s in mani["sounds"]:
        mana[s["id"]] = s
    manifest_ids = set(mana)

    # article tags carrying data-dur are the 20 sound cards
    card_tags = re.findall(r"<article\b[^>]*>", html)
    cards = {}
    for tag in card_tags:
        if "data-dur=" not in tag:
            continue
        sid = re.search(r'data-sound-id="([^"]+)"', tag)
        dur = re.search(r'data-dur="([^"]+)"', tag)
        peak = re.search(r'data-peak="([^"]+)"', tag)
        rms = re.search(r'data-rms="([^"]+)"', tag)
        if not (sid and dur and peak and rms):
            continue
        cards[sid.group(1)] = {
            "dur": float(dur.group(1)),
            "peak": float(peak.group(1)),
            "rms": float(rms.group(1)),
            "tag": tag,
        }
    card_ids = set(cards)
    result["checks"]["card_count"] = len(cards)
    result["checks"]["card_ids_equal_manifest"] = (card_ids == manifest_ids)
    result["ids"]["manifest"] = sorted(manifest_ids)
    result["ids"]["html"] = sorted(card_ids)
    result["ids"]["only_in_manifest"] = sorted(manifest_ids - card_ids)
    result["ids"]["only_in_html"] = sorted(card_ids - manifest_ids)

    # 5. dur/peak/rms match manifest
    mismatches = []
    for sid, c in cards.items():
        m = mana.get(sid)
        if not m:
            continue
        if abs(c["dur"] - float(m["durationMs"])) > 1e-6:
            mismatches.append([sid, "dur", c["dur"], m["durationMs"]])
        if abs(c["peak"] - float(m["peakDbfs"])) > 1e-6:
            mismatches.append([sid, "peak", c["peak"], m["peakDbfs"]])
        if abs(c["rms"] - float(m["rmsDbfs"])) > 1e-6:
            mismatches.append([sid, "rms", c["rms"], m["rmsDbfs"]])
    result["checks"]["dur_peak_rms_mismatches"] = mismatches
    result["checks"]["dur_peak_rms_ok"] = (len(mismatches) == 0)

    # 6. play buttons: one per id, values == manifest ids
    play_vals = re.findall(r'<button class="play-btn" data-play="([^"]+)"', html)
    result["checks"]["play_button_count"] = len(play_vals)
    play_set = set(play_vals)
    result["checks"]["play_buttons_cover_all"] = (play_set == manifest_ids)
    result["checks"]["play_missing"] = sorted(manifest_ids - play_set)
    result["checks"]["play_extra"] = sorted(play_set - manifest_ids)

    # 7. card ids referenced by <audio data-audio-for>
    audio_for = set(re.findall(r'data-audio-for="([^"]+)"', html))
    result["checks"]["audio_for_count"] = len(audio_for)
    result["checks"]["audio_for_cover_all"] = (audio_for == manifest_ids)

    # 8. class counts
    class_counts = {}
    for s in mani["sounds"]:
        class_counts[s["class"]] = class_counts.get(s["class"], 0) + 1
    result["checks"]["class_counts"] = class_counts
    result["checks"]["class_counts_expected"] = (class_counts.get("operation") == 10
                                                 and class_counts.get("notification") == 7
                                                 and class_counts.get("error") == 3)

    # 9. chatbox two sounds present as ids
    result["checks"]["chatbox_ids_present"] = ("turn_complete" in card_ids and "turn_failed" in card_ids)

    # 10. embedded audio bytes == source WAV bytes (sha256) per id
    import hashlib
    audio_pairs = re.findall(r'<audio id="audio-([^"]+)" data-audio-for="([^"]+)"[^>]*src="data:audio/wav;base64,([^"]+)"', html)
    embedded = {p[1]: p[2] for p in audio_pairs}
    sha_ok = []
    sha_bad = []
    for sid, m in mana.items():
        if sid not in embedded:
            sha_bad.append([sid, "missing"])
            continue
        raw = __import__("base64").b64decode(embedded[sid])
        digest = hashlib.sha256(raw).hexdigest().upper()
        if digest == m["sha256"].upper():
            sha_ok.append(sid)
        else:
            sha_bad.append([sid, digest, m["sha256"]])
    result["checks"]["embedded_audio_count"] = len(embedded)
    result["checks"]["embedded_audio_sha_match_count"] = len(sha_ok)
    result["checks"]["embedded_audio_sha_ok"] = (len(sha_ok) == 20 and len(sha_bad) == 0)
    result["checks"]["embedded_audio_sha_bad"] = sha_bad

    # 11. no template tokens / no replacement char corruption
    result["checks"]["no_placeholders_left"] = ("@@" not in html)
    result["checks"]["no_replacement_char"] = ("\ufffd" not in html)

    # overall
    bool_keys = [k for k, v in result["checks"].items() if isinstance(v, bool)]
    result["ok"] = all(result["checks"][k] for k in bool_keys)

    os.makedirs(EVID, exist_ok=True)
    with open(os.path.join(EVID, "verify_result.json"), "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=2)

    summary = [
        "F35 REVIEW.html verification",
        "file: %s" % HTML,
        "size_bytes: %d (%.4f MB)" % (size, size_mb),
        "base64_audio_count: %d" % n_b64,
        "card_count: %d (== manifest: %s)" % (len(cards), result["checks"]["card_ids_equal_manifest"]),
        "play_button_count: %d (cover all: %s)" % (len(play_vals), result["checks"]["play_buttons_cover_all"]),
        "dur_peak_rms_ok: %s (mismatches: %d)" % (result["checks"]["dur_peak_rms_ok"], len(mismatches)),
        "embedded_audio_sha_ok: %s (%d/20)" % (result["checks"]["embedded_audio_sha_ok"], len(sha_ok)),
        "sections_ok: %s" % result["checks"]["sections_ok"],
        "class_counts: %s" % class_counts,
        "no_placeholders_left: %s" % result["checks"]["no_placeholders_left"],
        "no_replacement_char: %s" % result["checks"]["no_replacement_char"],
        "OVERALL_OK: %s" % result["ok"],
    ]
    with open(os.path.join(EVID, "verify_summary.txt"), "w", encoding="utf-8") as f:
        f.write("\n".join(summary) + "\n")

    # console summary
    print("file:", HTML)
    print("size_bytes:", size, "(", result["checks"]["size_mb"], "MB )")
    print("base64 audio:", n_b64)
    print("cards:", len(cards), "== manifest:", result["checks"]["card_ids_equal_manifest"])
    print("play buttons:", len(play_vals), "cover all:", result["checks"]["play_buttons_cover_all"])
    print("dur/peak/rms ok:", result["checks"]["dur_peak_rms_ok"], "mismatches:", len(mismatches))
    print("sections:", sec)
    print("class counts:", class_counts)
    print("OVERALL OK:", result["ok"])
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
