# -*- coding: utf-8 -*-
"""VERIFY-F35-V2 / D: REVIEW_V2.html integrity (42 audio data URIs, 22 cards, A/B, sections, self-contained)."""
from __future__ import annotations

import argparse
import base64
import hashlib
import io
import json
import os
import re


def sha256_bytes(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest().upper()


def section_slice(s: str, sid: str) -> str:
    m = re.search(r'<section id="%s"[^>]*>' % re.escape(sid), s)
    if not m:
        return ""
    start = m.start()
    nxt = re.search(r'<section id="', s[m.end():])
    end = m.end() + nxt.start() if nxt else len(s)
    return s[start:end]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--module-dir", default=r"D:\eureka_agent\modules\模块15_音景资产")
    ap.add_argument("--out-json", required=True)
    args = ap.parse_args()

    mod = args.module_dir
    audio_dir = os.path.join(mod, "assets", "audio")
    html_path = os.path.join(mod, "REVIEW_V2.html")
    with io.open(html_path, encoding="utf-8") as f:
        s = f.read()

    with io.open(os.path.join(audio_dir, "manifest.json"), encoding="utf-8") as f:
        v1 = json.load(f)
    with io.open(os.path.join(audio_dir, "v2", "manifest_v2.json"), encoding="utf-8") as f:
        v2 = json.load(f)
    v1_by_slot = {("v1", r["id"]): r for r in v1["sounds"]}
    v2_by_slot = {("v2", r["id"]): r for r in v2["sounds"]}

    # ---- audio data URIs ----
    b64_count = len(re.findall(r"data:audio/wav;base64,", s))
    audio_tags = re.findall(r"<audio\b([^>]*)>", s)
    decoded = []
    riff_ok = 0
    slot_mismatches = []
    for attrs in audio_tags:
        m_src = re.search(r'src="data:audio/wav;base64,([^"]+)"', attrs)
        m_for = re.search(r'data-audio-for="([^"]+)"', attrs)
        if not m_src:
            continue
        raw = base64.b64decode(m_src.group(1))
        sha = sha256_bytes(raw)
        riff = raw[:4] == b"RIFF" and raw[8:12] == b"WAVE"
        if riff:
            riff_ok += 1
        slot = m_for.group(1) if m_for else None
        expect = None
        if slot and ":" in slot:
            ver, sid = slot.split(":", 1)
            row = (v1_by_slot.get((ver, sid)) if ver == "v1" else v2_by_slot.get((ver, sid)))
            if row:
                expect = row["sha256"]
        decoded.append({"slot": slot, "sha256": sha, "bytes": len(raw), "riff_wave": riff,
                        "slot_expected_sha": expect, "slot_match": (expect == sha)})
        if expect is not None and expect != sha:
            slot_mismatches.append({"slot": slot, "expected": expect, "actual": sha})

    v1_slot_ok = sum(1 for d in decoded if d["slot"] and d["slot"].startswith("v1:") and d["slot_match"])
    v2_slot_ok = sum(1 for d in decoded if d["slot"] and d["slot"].startswith("v2:") and d["slot_match"])

    # multiset compare
    expected_multiset = {}
    for r in v1["sounds"]:
        expected_multiset[r["sha256"]] = expected_multiset.get(r["sha256"], 0) + 1
    for r in v2["sounds"]:
        expected_multiset[r["sha256"]] = expected_multiset.get(r["sha256"], 0) + 1
    decoded_multiset = {}
    for d in decoded:
        decoded_multiset[d["sha256"]] = decoded_multiset.get(d["sha256"], 0) + 1
    matched = sum(min(decoded_multiset.get(k, 0), expected_multiset.get(k, 0))
                  for k in expected_multiset)
    missing = []
    for k, n in expected_multiset.items():
        if decoded_multiset.get(k, 0) < n:
            missing.append({"sha256": k, "expected": n, "found": decoded_multiset.get(k, 0)})
    extra = []
    for k, n in decoded_multiset.items():
        if n > expected_multiset.get(k, 0):
            extra.append({"sha256": k, "decoded": n, "expected": expected_multiset.get(k, 0)})

    # ---- cards ----
    sounds_html = section_slice(s, "sounds")
    chat_html = section_slice(s, "chatbox")
    sounds_cards = re.findall(r"<article\b([^>]*)>", sounds_html)
    chat_cards = re.findall(r"<article\b([^>]*)>", chat_html)

    def parse_card(attrs):
        d = {}
        for key in ("data-sound-id", "data-inventory", "data-class",
                    "data-v1-dur", "data-v1-peak", "data-v1-rms",
                    "data-v2-dur", "data-v2-peak", "data-v2-rms"):
            m = re.search(r'%s="([^"]*)"' % key, attrs)
            d[key] = m.group(1) if m else None
        m = re.search(r'class="([^"]*)"', attrs)
        d["class_attr"] = m.group(1) if m else ""
        return d

    scards = [parse_card(a) for a in sounds_cards]
    sound_ids = [c["data-sound-id"] for c in scards]
    existing = [c for c in scards if c["data-v1-dur"]]
    new = [c for c in scards if not c["data-v1-dur"]]
    new_ids = sorted(c["data-sound-id"] for c in new)

    # per-card play controls (within sounds section)
    v1_play = len(re.findall(r'data-play="v1:[^"]+"', sounds_html))
    v2_play = len(re.findall(r'data-play="v2:[^"]+"', sounds_html))

    # new card markers: is-new class + 新增 text + v1 disabled, within each new card block
    new_marker_detail = []
    for c in new:
        sid = c["data-sound-id"]
        m = re.search(r'<article[^>]*data-sound-id="%s"[^>]*>([\s\S]*?)</article>' % re.escape(sid), sounds_html)
        block = m.group(0) if m else ""
        new_marker_detail.append({
            "id": sid,
            "is_new_class": "is-new" in c["class_attr"],
            "has_new_text": "新增" in block,
            "v1_disabled": 'ab-side v1 disabled' in block,
            "has_v1_play": ('data-play="v1:%s"' % sid) in block,
            "has_v2_play": ('data-play="v2:%s"' % sid) in block,
            "no_v1_metrics": c["data-v1-dur"] is None,
        })

    # existing cards must have v1+v2 metrics and both play buttons
    existing_detail = []
    for c in existing:
        sid = c["data-sound-id"]
        m = re.search(r'<article[^>]*data-sound-id="%s"[^>]*>([\s\S]*?)</article>' % re.escape(sid), sounds_html)
        block = m.group(0) if m else ""
        existing_detail.append({
            "id": sid,
            "has_v1_metrics": all(c[k] is not None for k in ("data-v1-dur", "data-v1-peak", "data-v1-rms")),
            "has_v2_metrics": all(c[k] is not None for k in ("data-v2-dur", "data-v2-peak", "data-v2-rms")),
            "has_v1_play": ('data-play="v1:%s"' % sid) in block,
            "has_v2_play": ('data-play="v2:%s"' % sid) in block,
        })
    existing_ok = sum(1 for c in existing_detail
                      if c["has_v1_metrics"] and c["has_v2_metrics"] and c["has_v1_play"] and c["has_v2_play"])
    new_ok = sum(1 for c in new_marker_detail
                 if c["is_new_class"] and c["has_new_text"] and c["v1_disabled"]
                 and not c["has_v1_play"] and c["has_v2_play"] and c["no_v1_metrics"])

    # ---- sections / chapters ----
    section_ids = re.findall(r'<section id="([^"]+)"', s)
    nav_links = re.findall(r'<a href="#([^"]+)"', s)
    chapter_markers = {
        "philosophy": '<id="philosophy"' in s or 'id="philosophy"' in s,
        "details": 'id="details"' in s,
        "sounds": 'id="sounds"' in s,
        "matrix": 'id="matrix"' in s,
        "chatbox": 'id="chatbox"' in s,
        "w9": 'id="w9"' in s,
        "footer": ('id="footer"' in s) or ('<footer' in s) or ('页脚' in s),
    }

    # ---- self-contained ----
    ext = {
        "http_urls": len(re.findall(r"https?://", s)),
        "link_tags": len(re.findall(r"<link\b", s, re.I)),
        "script_src": len(re.findall(r"<script\b[^>]*\bsrc=", s, re.I)),
        "img_http": len(re.findall(r'<img\b[^>]*src="https?://', s, re.I)),
        "css_import": len(re.findall(r"@import", s, re.I)),
        "css_url_http": len(re.findall(r"url\(\s*['\"]?https?://", s, re.I)),
        "script_tags": len(re.findall(r"<script\b", s, re.I)),
    }
    self_contained = all(v == 0 for k, v in ext.items() if k != "script_tags")

    result = {
        "probe": "D_html_integrity",
        "html": html_path,
        "html_bytes": os.path.getsize(html_path),
        "b64_count": b64_count,
        "audio_tag_count": len(audio_tags),
        "decoded_count": len(decoded),
        "decoded_all_riff_wave": riff_ok == len(decoded),
        "riff_wave_ok": riff_ok,
        "v1_audio_slot_match": v1_slot_ok,
        "v1_audio_slot_total": 20,
        "v2_audio_slot_match": v2_slot_ok,
        "v2_audio_slot_total": 22,
        "slot_mismatches": slot_mismatches,
        "sha_multiset_expected": len(v1["sounds"]) + len(v2["sounds"]),
        "sha_multiset_matched": matched,
        "sha_multiset_missing": missing,
        "sha_multiset_extra": extra,
        "sounds_section": {
            "article_count": len(scards),
            "unique_sound_ids": len(set(sound_ids)),
            "sound_ids": sound_ids,
            "existing_cards": len(existing),
            "existing_ok": existing_ok,
            "new_cards": len(new),
            "new_ids": new_ids,
            "new_ok": new_ok,
            "v1_play_buttons": v1_play,
            "v2_play_buttons": v2_play,
            "existing_detail": existing_detail,
            "new_marker_detail": new_marker_detail,
        },
        "chatbox_section": {
            "article_count": len(chat_cards),
            "sound_ids": [parse_card(a)["data-sound-id"] for a in chat_cards],
        },
        "section_ids": section_ids,
        "nav_links": nav_links,
        "chapter_markers": chapter_markers,
        "chapters_all_present": all(chapter_markers.values()),
        "external_refs": ext,
        "self_contained": self_contained,
    }
    result["PASS"] = bool(
        b64_count == 42 and len(audio_tags) == 42 and len(decoded) == 42
        and riff_ok == 42 and v1_slot_ok == 20 and v2_slot_ok == 22
        and matched == 42 and not missing and not extra
        and len(scards) == 22 and len(set(sound_ids)) == 22
        and len(existing) == 20 and existing_ok == 20
        and len(new) == 2 and new_ids == ["question_asked", "root_pacing"] and new_ok == 2
        and v1_play == 20 and v2_play == 22
        and result["chapters_all_present"] and self_contained
        and len(chat_cards) == 2
    )
    with io.open(args.out_json, "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=2)
    print(json.dumps({k: result[k] for k in (
        "b64_count", "audio_tag_count", "decoded_count", "decoded_all_riff_wave",
        "v1_audio_slot_match", "v2_audio_slot_match",
        "sha_multiset_matched", "chapters_all_present", "self_contained", "PASS")},
        ensure_ascii=False))
    print(json.dumps({"sounds_section": {k: result["sounds_section"][k] for k in (
        "article_count", "unique_sound_ids", "existing_cards", "existing_ok",
        "new_cards", "new_ids", "new_ok", "v1_play_buttons", "v2_play_buttons")},
        "chatbox_cards": result["chatbox_section"]["article_count"],
        "missing": len(missing), "extra": len(extra)}, ensure_ascii=False))
    return 0 if result["PASS"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
