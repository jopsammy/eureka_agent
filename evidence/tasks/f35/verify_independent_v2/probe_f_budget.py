# -*- coding: utf-8 -*-
"""VERIFY-F35-V2 / F: budget + duration bands (reported as facts, NOT a pass criterion)."""
from __future__ import annotations

import argparse
import io
import json
import os


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--module-dir", default=r"D:\eureka_agent\modules\模块15_音景资产")
    ap.add_argument("--out-json", required=True)
    args = ap.parse_args()

    mod = args.module_dir
    audio_dir = os.path.join(mod, "assets", "audio")
    v2_dir = os.path.join(audio_dir, "v2")
    with io.open(os.path.join(audio_dir, "manifest.json"), encoding="utf-8") as f:
        v1 = json.load(f)
    with io.open(os.path.join(v2_dir, "manifest_v2.json"), encoding="utf-8") as f:
        v2 = json.load(f)

    v1_wav_bytes = sum(os.path.getsize(os.path.join(audio_dir, r["asset"])) for r in v1["sounds"])
    v2_sizes = {r["id"]: os.path.getsize(os.path.join(v2_dir, r["asset"])) for r in v2["sounds"]}
    v2_wav_bytes = sum(v2_sizes.values())
    v2_manifest_bytes = os.path.getsize(os.path.join(v2_dir, "manifest_v2.json"))
    v2_notices_bytes = os.path.getsize(os.path.join(v2_dir, "THIRD_PARTY_NOTICES.md"))

    budget = {
        "v1_spec_estimate_bytes": 490000,
        "v1_spec_upper_bytes": 600000,
        "v1_actual_bytes": v1_wav_bytes,
        "v2_actual_bytes": v2_wav_bytes,
        "v2_over_v1_spec_upper": v2_wav_bytes > 600000,
        "v2_over_v1_spec_estimate": v2_wav_bytes > 490000,
        "v2_ratio_to_upper": round(v2_wav_bytes / 600000.0, 4),
        "v2_plus_manifest_notices_bytes": v2_wav_bytes + v2_manifest_bytes + v2_notices_bytes,
        "note": "V1 spec budget is for 20 sounds (est ~490KB / upper <=600KB); V2 is 22 sounds, candidate only, NOT wired.",
    }

    def band_for(r):
        sid = r["id"]
        cls = r["class"]
        if sid in ("madoka_engage", "madoka_disengage"):
            return (300.0, 320.0, "motif(300-320)")
        if sid in ("question_asked", "root_pacing"):
            return (250.0, 600.0, "new(notification 250-600)")
        if cls == "operation":
            return (60.0, 180.0, "operation(60-180)")
        if cls == "notification":
            return (250.0, 600.0, "notification(250-600)")
        if cls == "error":
            return (180.0, 500.0, "error(180-500)")
        return (None, None, "unknown")

    dur_rows = []
    violations = []
    for r in v2["sounds"]:
        lo, hi, band = band_for(r)
        dur = r["durationMs"]
        ok = (lo is not None and lo <= dur <= hi)
        row = {"id": r["id"], "class": r["class"], "durationMs": dur,
               "band": band, "lo": lo, "hi": hi, "in_band": ok,
               "bytes": v2_sizes[r["id"]], "isNewSemantic": r["id"] in ("question_asked", "root_pacing")}
        dur_rows.append(row)
        if not ok:
            violations.append(row)

    # V2 total duration vs V1 (informational)
    total_dur_v1 = sum(r["durationMs"] for r in v1["sounds"])
    total_dur_v2 = sum(r["durationMs"] for r in v2["sounds"])

    result = {
        "probe": "F_budget_duration",
        "budget": budget,
        "v2_manifest_bytes": v2_manifest_bytes,
        "v2_notices_bytes": v2_notices_bytes,
        "v2_per_sound_bytes": v2_sizes,
        "duration_total_v1_ms": total_dur_v1,
        "duration_total_v2_ms": total_dur_v2,
        "duration_rows": dur_rows,
        "duration_band_violations": violations,
        "note": "Duration comparison uses V1 spec time bands; deviations are reported as facts and are NOT a pass criterion for this review.",
    }
    with io.open(args.out_json, "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=2)
    print(json.dumps({
        "v1_actual_bytes": v1_wav_bytes,
        "v2_actual_bytes": v2_wav_bytes,
        "v2_over_600000": budget["v2_over_v1_spec_upper"],
        "v2_ratio_to_upper": budget["v2_ratio_to_upper"],
        "duration_violation_count": len(violations),
        "duration_violations": [{"id": v["id"], "class": v["class"], "ms": v["durationMs"], "band": v["band"]} for v in violations],
    }, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
