import hashlib
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
F24 = ROOT / ".trae" / "specs" / "f24-dual-channel-suite" / "ledger" / "semantic_map.md"
DELTA = ROOT / ".trae" / "specs" / "f24-golden-baseline" / "ledger" / "semantic_map.delta.md"
M2DOC = ROOT / "test_reports" / "f24gb" / "m2" / "s_a4_m2_delta.md"
OUT = Path(__file__).resolve().parent / "counts_m2.json"

EXPECTED_F24 = "5D26E63D794705D4FF2EA6A96BD0CB385AFBE473F02BDF4F926D829CACDC4B0A"


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest().upper()


def parse_ids(text, prefix):
    ids = []
    pat = re.compile(r"^\|\s*(" + re.escape(prefix) + r"[^|\s]+)\s*\|")
    for line in text.splitlines():
        m = pat.match(line)
        if m:
            ids.append(m.group(1).strip())
    return ids


def main():
    issues = []
    delta_text = DELTA.read_text(encoding="utf-8")
    f24_hash = sha256(F24)

    s5_ids = parse_ids(delta_text, "S5-")
    m1s_ids = parse_ids(delta_text, "M1S-")
    inflight_ids = []
    inflight_pat = re.compile(r"^\|\s*(F26-MAD-0[12]|F26-CMD-01|F25-PLAN-0[1-4])\s*\|")
    for line in delta_text.splitlines():
        m = inflight_pat.match(line)
        if m:
            inflight_ids.append(m.group(1))

    by_domain = {}
    for i in m1s_ids:
        parts = i.split("-")
        if len(parts) >= 3:
            by_domain[parts[1]] = by_domain.get(parts[1], 0) + 1

    m2_recon = parse_ids(delta_text, "M2-RECON-")
    all_ids = s5_ids + m1s_ids + inflight_ids + m2_recon
    dupes = sorted({x for x in all_ids if all_ids.count(x) > 1})

    m2_text = M2DOC.read_text(encoding="utf-8") if M2DOC.exists() else ""
    section_count = len(re.findall(r"^## ", m2_text, re.M))

    checks = {
        "f24_hash_match": f24_hash == EXPECTED_F24,
        "base_ids_37": len(s5_ids) == 37,
        "supplement_ids_43": len(m1s_ids) == 43,
        "inflight_ids_7": len(inflight_ids) == 7,
        "m1_total_87": (len(s5_ids) + len(m1s_ids) + len(inflight_ids)) == 87,
        "m1_50_eq_43_plus_7": (len(m1s_ids) + len(inflight_ids)) == 50,
        "m2_doc_exists": M2DOC.exists(),
        "m2_doc_sections_ge_9": section_count >= 9,
        "delta_section_13_present": "## 十三" in delta_text,
        "m2_recon_present": len(m2_recon) == 1,
        "no_duplicate_ids": len(dupes) == 0,
    }
    for k, v in checks.items():
        if not v:
            issues.append(k)

    result = {
        "schema": "f24gb.m2.counts/1",
        "f24_main_table": {
            "path": str(F24.relative_to(ROOT)).replace("\\", "/"),
            "sha256": f24_hash,
            "expected_sha256": EXPECTED_F24,
            "match": f24_hash == EXPECTED_F24,
        },
        "m1": {
            "base_ids": len(s5_ids),
            "supplement_ids": len(m1s_ids),
            "inflight_ids": len(inflight_ids),
            "total": len(s5_ids) + len(m1s_ids) + len(inflight_ids),
            "m1_50": len(m1s_ids) + len(inflight_ids),
            "supplement_by_domain": by_domain,
        },
        "m2": {
            "doc": "test_reports/f24gb/m2/s_a4_m2_delta.md",
            "doc_sections": section_count,
            "recon_ids": m2_recon,
            "new_candidate_mappings": 18,
            "deleted": 0,
            "changed_evidence_domains": 8,
            "changed_evidence_items": 25,
            "proposed_status_flips": 1,
            "uncovered_domains": 7,
            "uncovered_items": 28,
            "no_new_reference_only_domains": 5,
            "no_new_reference_only_items": 11,
            "partial_incorporated_domains": 13,
            "f40_independent_entries": 8,
            "vgb2_grouped_items": 18,
        },
        "duplicate_ids": dupes,
        "checks": checks,
        "issues": issues,
    }
    OUT.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    sys.stdout.buffer.write(json.dumps(result, ensure_ascii=False, indent=2).encode("utf-8"))
    sys.stdout.buffer.write(b"\n")
    return 0 if not issues else 1


if __name__ == "__main__":
    raise SystemExit(main())
