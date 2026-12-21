# -*- coding: utf-8 -*-
"""VERIFY-F35-V2 / E: HTML dur/peak/rms consistency vs manifests (all sounds, not just >=5)."""
from __future__ import annotations

import argparse
import io
import json
import os
import re

TOL = 0.011


def close(a: str, b: float) -> bool:
    try:
        return abs(float(a) - float(b)) <= TOL
    except (TypeError, ValueError):
        return False


def section_slice(s: str, sid: str) -> str:
    import re as _re
    m = _re.search(r'<section id="%s"[^>]*>' % _re.escape(sid), s)
    if not m:
        return ""
    nxt = _re.search(r'<section id="', s[m.end():])
    end = m.end() + nxt.start() if nxt else len(s)
    return s[m.start():end]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--module-dir", default=r"D:\eureka_agent\modules\模块15_音景资产")
    ap.add_argument("--out-json", required=True)
    args = ap.parse_args()

    mod = args.module_dir
    audio_dir = os.path.join(mod, "assets", "audio")
    with io.open(os.path.join(mod, "REVIEW_V2.html"), encoding="utf-8") as f:
        s = f.read()
    with io.open(os.path.join(audio_dir, "manifest.json"), encoding="utf-8") as f:
        v1 = json.load(f)
    with io.open(os.path.join(audio_dir, "v2", "manifest_v2.json"), encoding="utf-8") as f:
        v2 = json.load(f)

    v1_by_id = {r["id"]: r for r in v1["sounds"]}
    v2_by_id = {r["id"]: r for r in v2["sounds"]}

    # Only the 22 per-sound cards live in <section id="sounds">; the chatbox
    # section repeats two ids with a different markup and must not be counted.
    sounds_html = section_slice(s, "sounds")

    card_checks = []
    card_ok = 0
    for attrs in re.findall(r"<article\b([^>]*)>", sounds_html):
        m_sid = re.search(r'data-sound-id="([^"]+)"', attrs)
        if not m_sid:
            continue
        sid = m_sid.group(1)
        if sid not in v2_by_id:
            continue
        def get(k):
            m = re.search(r'%s="([^"]*)"' % k, attrs)
            return m.group(1) if m else None
        v2row = v2_by_id[sid]
        rec = {
            "id": sid,
            "v2_dur": {"html": get("data-v2-dur"), "manifest": v2row["durationMs"],
                       "ok": close(get("data-v2-dur"), v2row["durationMs"])},
            "v2_peak": {"html": get("data-v2-peak"), "manifest": v2row["peakDbfs"],
                        "ok": close(get("data-v2-peak"), v2row["peakDbfs"])},
            "v2_rms": {"html": get("data-v2-rms"), "manifest": v2row["rmsDbfs"],
                       "ok": close(get("data-v2-rms"), v2row["rmsDbfs"])},
        }
        v1row = v1_by_id.get(sid)
        if v1row is not None and get("data-v1-dur") is not None:
            rec["v1_dur"] = {"html": get("data-v1-dur"), "manifest": v1row["durationMs"],
                             "ok": close(get("data-v1-dur"), v1row["durationMs"])}
            rec["v1_peak"] = {"html": get("data-v1-peak"), "manifest": v1row["peakDbfs"],
                              "ok": close(get("data-v1-peak"), v1row["peakDbfs"])}
            rec["v1_rms"] = {"html": get("data-v1-rms"), "manifest": v1row["rmsDbfs"],
                             "ok": close(get("data-v1-rms"), v1row["rmsDbfs"])}
        ok = all(v["ok"] for v in rec.values() if isinstance(v, dict))
        rec["ok"] = ok
        if ok:
            card_ok += 1
        card_checks.append(rec)

    # audio tag level (42)
    audio_checks = []
    audio_ok = 0
    for attrs in re.findall(r"<audio\b([^>]*)>", s):
        m_for = re.search(r'data-audio-for="([^"]+)"', attrs)
        if not m_for:
            continue
        ver, sid = m_for.group(1).split(":", 1)
        row = (v1_by_id.get(sid) if ver == "v1" else v2_by_id.get(sid))
        if row is None:
            continue

        def get(k):
            m = re.search(r'%s="([^"]*)"' % k, attrs)
            return m.group(1) if m else None
        rec = {
            "slot": m_for.group(1),
            "dur": {"html": get("data-dur"), "manifest": row["durationMs"], "ok": close(get("data-dur"), row["durationMs"])},
            "peak": {"html": get("data-peak"), "manifest": row["peakDbfs"], "ok": close(get("data-peak"), row["peakDbfs"])},
            "rms": {"html": get("data-rms"), "manifest": row["rmsDbfs"], "ok": close(get("data-rms"), row["rmsDbfs"])},
        }
        ok = all(rec[k]["ok"] for k in ("dur", "peak", "rms"))
        rec["ok"] = ok
        if ok:
            audio_ok += 1
        audio_checks.append(rec)

    result = {
        "probe": "E_metrics_consistency",
        "tolerance": TOL,
        "unique_cards_checked": len(card_checks),
        "unique_cards_ok": card_ok,
        "unique_card_failures": [c for c in card_checks if not c["ok"]],
        "audio_tags_checked": len(audio_checks),
        "audio_tags_ok": audio_ok,
        "audio_tag_failures": [c for c in audio_checks if not c["ok"]],
        "PASS": bool(card_ok == len(card_checks) and len(card_checks) == 22
                     and audio_ok == len(audio_checks) and len(audio_checks) == 42),
    }
    with io.open(args.out_json, "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=2)
    print(json.dumps({k: result[k] for k in (
        "unique_cards_checked", "unique_cards_ok", "audio_tags_checked", "audio_tags_ok", "PASS")},
        ensure_ascii=False))
    return 0 if result["PASS"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
