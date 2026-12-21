# -*- coding: utf-8 -*-
import io
import json
import os

B = r"D:\eureka_agent\test_reports\f35\verify_independent_v2\results"


def load(n):
    with io.open(os.path.join(B, n), encoding="utf-8") as f:
        return json.load(f)


a = load("A_v1.json")
print("A:", json.dumps({k: a[k] for k in (
    "v1_audio_sha_match", "v1_audio_sha_total", "v1_audio_total_bytes",
    "v1_manifest_sha256", "review_html_bytes", "review_v2_html_bytes",
    "html_sizes_differ", "PASS")}, ensure_ascii=False, indent=1))
print("A failures:", json.dumps(a["failures"], ensure_ascii=False))

c = load("C_structure.json")
print("C:", json.dumps({k: c[k] for k in ("gen_file_count", "count_is_22", "all_ok", "PASS")}, ensure_ascii=False))
print("C records:", json.dumps([(r["id"], r["class"], r["target_ms"], r["event_count"], r["ok"])
                                for r in c["records"]], ensure_ascii=False, indent=1))

b1 = load("B1_full.json")
print("B1:", json.dumps({k: b1[k] for k in (
    "driver_exit_code", "sha_match", "sha_total", "generated_wav_count",
    "generated_manifest_parsed_equal", "generated_manifest_bytes_equal",
    "reference_manifest_sha", "generated_manifest_sha", "PASS")}, ensure_ascii=False, indent=1))

b2 = load("B2_spot.json")
print("B2:", json.dumps([(r["id"], r["exit_code"], r["match"]) for r in b2["records"]], ensure_ascii=False))

f = load("F_budget.json")
print("F budget:", json.dumps(f["budget"], ensure_ascii=False, indent=1))
print("F violations:", json.dumps(f["duration_band_violations"], ensure_ascii=False, indent=1))
print("F total dur v1/v2 ms:", f["duration_total_v1_ms"], f["duration_total_v2_ms"])
print("F per-sound V2 durations:", json.dumps([(r["id"], r["durationMs"], r["class"], r["in_band"])
                                               for r in f["duration_rows"]], ensure_ascii=False, indent=1))
