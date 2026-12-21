"""WP3 zstd-9 evidence: P5 codec availability, compression ratio, compressed SA.

All numbers are ``[实证-本机]`` (this machine, generated corpus).  They are not
extrapolated to other corpora or deployment workloads.

Measurement:
* build the same 240-file corpus twice (raw vs zstd-9) with an in-memory CAS;
* publish 3 checkpoints per tree and compute SA by the **final root net change**
  (``retention.sa``), which sums ``size_stored`` of the retained blobs;
* compare retained bytes and total stored bytes; verify a DiskCAS roundtrip.
"""

from __future__ import annotations

import datetime as _dt
import os
import random
import shutil
import sys
import tempfile
from typing import Any

MODULE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if MODULE_DIR not in sys.path:
    sys.path.insert(0, MODULE_DIR)

from track_b import retention  # noqa: E402
from track_b.cas import COMPRESSION_AVAILABLE, DiskCAS, MemoryCAS, compression_status  # noqa: E402
from track_b.tree import TreeStore  # noqa: E402
from track_b.wp3_evidence import DATA_DIR, RedGreenRecorder, write_evidence  # noqa: E402

FILES = 240
FILE_SIZE = 4096


def _now() -> str:
    return _dt.datetime.now(_dt.timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def _content(index: int, version: int) -> bytes:
    rng = random.Random(index * 1000 + version)
    half = FILE_SIZE // 2
    structured = (f'{{"path":"d{index % 16}/f{index}.txt","v":{version},"seq":{index}}}\n').encode()
    body = (structured * (half // len(structured) + 1))[:half]
    noise = bytes.fromhex("".join(rng.choice("0123456789abcdef") for _ in range(half // 2)))
    return body + noise


def _build(codec: str) -> tuple[MemoryCAS, TreeStore, list[dict[str, Any]], int]:
    cas = MemoryCAS()
    tree = TreeStore(cas)
    root: str | None = None
    checkpoints: list[dict[str, Any]] = []
    raw_written = 0
    stages = [list(range(FILES)), list(range(0, FILES, 3)), list(range(1, FILES, 3))]
    for stage, indices in enumerate(stages):
        deltas = []
        for index in indices:
            data = _content(index, stage)
            raw_written += len(data)
            deltas.append(
                {
                    "path": f"d{index % 16}/f{index}.txt",
                    "kind": "add" if stage == 0 else "change",
                    "data": data,
                    "codec": codec,
                }
            )
        root = tree.apply(root, deltas)["root_oid"]
        checkpoints.append(
            {
                "seq": stage + 1,
                "checkpoint_id": f"{codec}-{stage}",
                "root_tree_oid": root,
                "created_ts": 1_700_000_000 + stage,
                "five_timepoint": None,
            }
        )
    return cas, tree, checkpoints, raw_written


def _measure(codec: str) -> dict[str, Any]:
    cas, tree, checkpoints, raw_written = _build(codec)
    working_set = raw_written + 65536
    sa = retention.sa(checkpoints, tree, cas, working_set)
    final_entries = tree.entries(checkpoints[-1]["root_tree_oid"])
    return {
        "codec": codec,
        "files": len(final_entries),
        "raw_written_bytes": raw_written,
        "working_set_bytes": working_set,
        "retained_bytes": sa["retained_bytes"],
        "emitted_bytes": sa["emitted_bytes"],
        "sa_percent": sa["sa_percent"],
        "emitted_sa_percent": sa["emitted_sa_percent"],
        "paths": sa["paths"],
        "unique_blobs": sa["unique_blobs"],
        "all_objects": cas.count_objects(),
    }


def run() -> dict[str, Any]:
    os.makedirs(DATA_DIR, exist_ok=True)
    recorder = RedGreenRecorder()
    status = compression_status()
    if not COMPRESSION_AVAILABLE:
        payload = {
            "suite": "wp3_zstd",
            "generated_at": _now(),
            "compression": status,
            "p5": retention.p5_codec_status(),
            "verdict": "UNDECIDABLE",
            "undecidable": ["zstandard is not importable on this machine; zstd-9 path degrades honestly to CUI-E-906"],
            "redgreen": [],
            "redgreen_summary": recorder.summary(),
        }
        write_evidence("zstd", payload)
        return payload

    raw = _measure("raw")
    zstd = _measure("zstd-9")
    ratio = float(raw["retained_bytes"]) / float(zstd["retained_bytes"]) if zstd["retained_bytes"] else None
    stored_ratio = float(raw["emitted_bytes"]) / float(zstd["emitted_bytes"]) if zstd["emitted_bytes"] else None

    sample = _content(7, 0)
    roundtrip_dir = tempfile.mkdtemp(prefix="wp3-zstd-", dir=DATA_DIR)
    try:
        disk = DiskCAS(roundtrip_dir)
        put = disk.put(sample, codec="zstd-9")
        roundtrip_ok = disk.get(put["oid"]) == sample
        disk_stat = disk.stat(put["oid"])
    finally:
        shutil.rmtree(roundtrip_dir, ignore_errors=True)

    def red():
        assert zstd["retained_bytes"] >= raw["retained_bytes"], "counterfactual: zstd-9 must not shrink retained bytes"

    def green():
        assert zstd["retained_bytes"] < raw["retained_bytes"]
        assert ratio is not None and ratio > 1.0
        assert roundtrip_ok is True
        assert disk_stat["content_oid"] is not None

    rec = recorder.case(
        "ZSTD-9-SA-COMPRESSED",
        red,
        green,
        "zstd-9 reduces final-root retained bytes and roundtrips on DiskCAS",
    )
    recorder.assert_all_pairs()

    payload: dict[str, Any] = {
        "suite": "wp3_zstd",
        "generated_at": _now(),
        "evidence_level": "[实证-本机]",
        "compression": status,
        "p5": retention.p5_codec_status(),
        "corpus": {
            "files": FILES,
            "file_size_bytes": FILE_SIZE,
            "versions": 3,
            "generator": "50% structured records + 50% deterministic hex noise",
        },
        "raw": raw,
        "zstd9": zstd,
        "retained_compression_ratio": ratio,
        "stored_total_compression_ratio": stored_ratio,
        "sa_note": "Dense synthetic keep-set (all 3 checkpoints kept); SA% is the raw-vs-zstd comparator here, "
        "not the P5 sparse 90d SA target (~0.85% [推断], WP4).",
        "disk_roundtrip": {"ok": roundtrip_ok, "codec": disk_stat.get("codec"), "size_raw": disk_stat.get("size_raw"), "size_stored": disk_stat.get("size_stored")},
        "redgreen": recorder.records,
        "redgreen_summary": recorder.summary(),
        "verdict": "PASS"
        if (zstd["retained_bytes"] < raw["retained_bytes"] and ratio and ratio > 1.0 and roundtrip_ok and recorder.summary()["all_pair_ok"])
        else "FAIL",
        "undecidable": [
            "Compression ratio is corpus-dependent [实证-本机]; do not extrapolate to production workloads",
            "This measures zstd-9 CPU/ratio for a generated corpus, not the 550k production build (WP4)",
        ],
        "notes": "P5 zstd-9 path confirmed; compressed SA uses final-root net change; content_oid remains raw sha256.",
    }
    write_evidence("zstd", payload)
    return payload


if __name__ == "__main__":
    result = run()
    print(f"verdict={result['verdict']}")
    print(f"available={result['compression']['available']} version={result['compression']['zstandard_version']}")
    print(f"p5_effective={result['p5']['effective']}")
    if result.get("raw") and result.get("zstd9"):
        print(f"raw_sa_percent={result['raw']['sa_percent']:.6f}")
        print(f"zstd9_sa_percent={result['zstd9']['sa_percent']:.6f}")
        print(f"retained_ratio={result['retained_compression_ratio']:.4f}")
        print(f"stored_ratio={result['stored_total_compression_ratio']:.4f}")
        print(f"roundtrip={result['disk_roundtrip']['ok']}")
    sys.exit(0 if result["verdict"] == "PASS" else 1)
