# -*- coding: utf-8 -*-
"""Evidence producer for the f35 **V4 candidate** soundscape.

Runs entirely at build time (no live / dev / kernel / bridge). It produces,
under this directory (``test_reports/f35/v4_design/``):

  * ``metrics_v1_v2_v3_v4.csv`` / ``metrics_v1_v2_v3_v4.json`` — objective
    metrics recomputed directly from WAV bytes for V1/V2/V3/V4, including
    spectral flatness (buzz/noise proxy) and >4 kHz energy.
  * ``v3_v4_delta.json`` — per tuned cue V3 -> V4 metric deltas.
  * ``two_run_sha_diff.json`` — the V4 driver is run twice into fresh temp dirs;
    every WAV SHA-256 must match each other and the reference manifest (22/22).
  * ``indep_repro.json`` — every ``sounds_v4/gen_<id>.py`` is run in its own
    subprocess; its WAV SHA-256 must match the reference manifest (22/22).
  * ``frozen_v4_eq_v3_proof.json`` — the 8 frozen V4 WAVs are byte-identical to
    V3 (8/8 SHA equality, against both V4 and V3 manifests).
  * ``v1_unchanged_proof.json`` / ``v2_unchanged_proof.json`` /
    ``v3_unchanged_proof.json`` — V1 (20), V2 (22), V3 (22) assets still match
    their frozen manifests byte-for-byte.
  * ``v123_files_unchanged_proof.json`` — every V1/V2/V3 script / manifest /
    REVIEW*.html / notices file is byte-identical to the pre-V4 baseline
    (``v123_baseline_sha.json``, captured before any V4 file was written).
  * ``audition_v4.html`` — a four-way V1 / V2 / V3 / V4 listening page.
  * ``summary.json`` — overall verdict.

Usage (build env; PYTHONPATH -> --no-deps pytheory site):
  python test_reports/f35/v4_design/produce_v4_evidence.py
"""

from __future__ import annotations

import csv
import hashlib
import json
import os
import subprocess
import sys
import tempfile

import numpy as np
from scipy.io import wavfile
from scipy.ndimage import uniform_filter1d
from scipy.signal import hilbert

HERE = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
SR = 44_100
_NO_WINDOW = 0x08000000 if os.name == "nt" else 0


def find_module_dir() -> str:
    modules_root = os.path.join(REPO_ROOT, "modules")
    for name in sorted(os.listdir(modules_root)):
        if "音景资产" in name:
            return os.path.join(modules_root, name)
    raise SystemExit("cannot locate module 15 under %s" % modules_root)


MODULE_DIR = find_module_dir()
SCRIPTS_DIR = os.path.join(MODULE_DIR, "scripts")
AUDIO_DIR = os.path.join(MODULE_DIR, "assets", "audio")
V1_MANIFEST = os.path.join(AUDIO_DIR, "manifest.json")
V2_MANIFEST = os.path.join(AUDIO_DIR, "v2", "manifest_v2.json")
V3_MANIFEST = os.path.join(AUDIO_DIR, "v3", "manifest_v3.json")
V4_MANIFEST = os.path.join(AUDIO_DIR, "v4", "manifest_v4.json")
DRIVER = os.path.join(SCRIPTS_DIR, "gen_soundscape_v4.py")
SOUNDS_V4 = os.path.join(SCRIPTS_DIR, "sounds_v4")
BASELINE = os.path.join(HERE, "v123_baseline_sha.json")


def progress(msg: str) -> None:
    line = "PROGRESS " + json.dumps({"phase": msg}, ensure_ascii=False)
    path = os.environ.get("TEST_WALL_PROGRESS_FILE")
    if path:
        try:
            with open(path, "a", encoding="utf-8") as f:
                f.write(line + "\n")
        except OSError:
            pass
    print(line, flush=True)


def sha256_file(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest().upper()


def load_mono(path: str) -> np.ndarray:
    _rate, data = wavfile.read(path)
    if data.ndim > 1:
        data = data.mean(axis=1)
    return data.astype(np.float64) / 32768.0


def rms_dbfs(x: np.ndarray) -> float:
    if x.size == 0:
        return -120.0
    return 20.0 * np.log10(max(float(np.sqrt(np.mean(np.square(x)))), 1e-12))


def peak_dbfs(x: np.ndarray) -> float:
    if x.size == 0:
        return -120.0
    return 20.0 * np.log10(max(float(np.max(np.abs(x))), 1e-12))


def spectral_centroid_hz(x: np.ndarray) -> float:
    if x.size == 0:
        return 0.0
    win = np.hanning(len(x))
    spec = np.abs(np.fft.rfft(x * win))
    freqs = np.fft.rfftfreq(len(x), 1.0 / SR)
    total = float(spec.sum())
    return 0.0 if total <= 1e-12 else float((freqs * spec).sum() / total)


def spectral_flatness(x: np.ndarray) -> float:
    """Geometric/arithmetic mean of the power spectrum in (0, 1]."""
    if x.size == 0:
        return 0.0
    win = np.hanning(len(x))
    spec = np.abs(np.fft.rfft(x * win))
    power = (spec * spec)[1:]
    if power.size == 0:
        return 0.0
    mx = float(power.max())
    if mx <= 1e-20:
        return 0.0
    p = np.maximum(power, mx * 1e-12)
    return float(np.exp(np.mean(np.log(p))) / np.mean(p))


def envelope(x: np.ndarray) -> np.ndarray:
    if x.size == 0:
        return x
    return uniform_filter1d(np.abs(hilbert(x)), size=max(1, int(SR * 0.005)), mode="nearest")


def attack_ms(x: np.ndarray) -> float:
    if x.size == 0:
        return 0.0
    env = envelope(x)
    seg = env[: min(len(env), int(SR * 0.12))]
    peak = float(seg.max())
    if peak <= 1e-12:
        return 0.0
    diff = np.diff(seg)
    peaks = np.where((diff[:-1] > 0) & (diff[1:] <= 0))[0] + 1
    first = None
    for pi in peaks:
        if seg[pi] >= 0.50 * peak:
            first = int(pi)
            break
    if first is None:
        first = int(np.argmax(seg))
    local = float(seg[first])
    i10 = int(np.argmax(seg[: first + 1] >= 0.10 * local))
    i90 = int(np.argmax(seg[: first + 1] >= 0.90 * local))
    return max(0.0, (i90 - i10) * 1000.0 / SR)


def decay_ms(x: np.ndarray) -> float:
    if x.size == 0:
        return 0.0
    env = envelope(x)
    peak = float(env.max())
    if peak <= 1e-12:
        return 0.0
    ip = int(np.argmax(env))
    after = np.flatnonzero(env[ip:] <= 0.10 * peak)
    if after.size == 0:
        return (len(x) - ip) * 1000.0 / SR
    return float(after[0]) * 1000.0 / SR


def band_energy(x: np.ndarray, lo_hz: float, hi_hz: float) -> dict:
    if x.size == 0:
        return {"pct": 0.0, "db": -120.0}
    win = np.hanning(len(x))
    spec = np.abs(np.fft.rfft(x * win))
    power = spec * spec
    freqs = np.fft.rfftfreq(len(x), 1.0 / SR)
    total = float(power.sum())
    if total <= 1e-12:
        return {"pct": 0.0, "db": -120.0}
    mask = (freqs >= lo_hz) & (freqs <= hi_hz)
    band = float(power[mask].sum())
    return {
        "pct": round(100.0 * band / total, 3),
        "db": round(10.0 * np.log10(max(band / total, 1e-12)), 2),
    }


def metrics_for(path: str) -> dict:
    x = load_mono(path)
    mid = band_energy(x, 700.0, 1300.0)
    high = band_energy(x, 4000.0, SR / 2.0)
    low = band_energy(x, 0.0, 250.0)
    flat = spectral_flatness(x)
    return {
        "durationMs": round(len(x) * 1000.0 / SR, 2),
        "peakDbfs": round(peak_dbfs(x), 2),
        "rmsDbfs": round(rms_dbfs(x), 2),
        "spectralCentroidHz": round(spectral_centroid_hz(x), 1),
        "spectralFlatness": float("%.12g" % flat),
        "spectralFlatnessDb": round(10.0 * np.log10(max(flat, 1e-12)), 2),
        "attackMs": round(attack_ms(x), 2),
        "decayMs": round(decay_ms(x), 2),
        "midBandPct": mid["pct"],
        "midBandDb": mid["db"],
        "highBandPct": high["pct"],
        "highBandDb": high["db"],
        "lowBandPct": low["pct"],
        "sha256": sha256_file(path),
    }


FIELDS = [
    "sound_id",
    "inventory_id",
    "version",
    "class",
    "durationMs",
    "peakDbfs",
    "rmsDbfs",
    "spectralCentroidHz",
    "spectralFlatness",
    "spectralFlatnessDb",
    "attackMs",
    "decayMs",
    "midBandPct",
    "midBandDb",
    "highBandPct",
    "highBandDb",
    "lowBandPct",
    "sha256",
]


def _load_manifest(path: str) -> dict:
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def collect_metrics() -> list[dict]:
    v1 = _load_manifest(V1_MANIFEST)
    v2 = _load_manifest(V2_MANIFEST)
    v3 = _load_manifest(V3_MANIFEST)
    v4 = _load_manifest(V4_MANIFEST)
    specs = [
        ("V1", v1, AUDIO_DIR),
        ("V2", v2, os.path.join(AUDIO_DIR, "v2")),
        ("V3", v3, os.path.join(AUDIO_DIR, "v3")),
        ("V4", v4, os.path.join(AUDIO_DIR, "v4")),
    ]
    rows: list[dict] = []
    for version, manifest, base in specs:
        for row in manifest["sounds"]:
            m = metrics_for(os.path.join(base, row["asset"]))
            rows.append(
                {
                    "sound_id": row["id"],
                    "inventory_id": row["inventoryId"],
                    "version": version,
                    "class": row["class"],
                    **m,
                }
            )
        progress("metrics:" + version)
    return rows


def write_metrics(rows: list[dict]) -> None:
    with open(
        os.path.join(HERE, "metrics_v1_v2_v3_v4.csv"), "w", encoding="utf-8", newline="\n"
    ) as f:
        writer = csv.DictWriter(f, fieldnames=FIELDS)
        writer.writeheader()
        for row in rows:
            writer.writerow(row)
    with open(
        os.path.join(HERE, "metrics_v1_v2_v3_v4.json"), "w", encoding="utf-8", newline="\n"
    ) as f:
        json.dump({"rows": rows}, f, ensure_ascii=False, indent=2)
        f.write("\n")


DELTA_FIELDS = [
    "spectralCentroidHz",
    "spectralFlatness",
    "spectralFlatnessDb",
    "highBandDb",
    "attackMs",
    "decayMs",
    "durationMs",
    "rmsDbfs",
]


def write_v3_v4_delta(rows: list[dict]) -> dict:
    by = {}
    for row in rows:
        by.setdefault(row["sound_id"], {})[row["version"]] = row
    v4 = _load_manifest(V4_MANIFEST)
    tuned = set(v4.get("tunedIds") or [])
    frozen = set(v4.get("frozenIds") or [])
    per_sound = []
    for sid, versions in by.items():
        if "V3" not in versions or "V4" not in versions:
            continue
        delta = {}
        for field in DELTA_FIELDS:
            d = float(versions["V4"][field]) - float(versions["V3"][field])
            delta[field] = round(d, 6)
        per_sound.append(
            {
                "id": sid,
                "kind": "frozen" if sid in frozen else ("tuned" if sid in tuned else "unknown"),
                "v3": {k: versions["V3"][k] for k in DELTA_FIELDS},
                "v4": {k: versions["V4"][k] for k in DELTA_FIELDS},
                "deltaV4MinusV3": delta,
            }
        )
    out = {
        "note": "delta = V4 - V3; for buzz proxies lower is better (centroid, flatness, highBandDb, decay); attack may rise (rounder onset)",
        "perSound": per_sound,
    }
    with open(os.path.join(HERE, "v3_v4_delta.json"), "w", encoding="utf-8", newline="\n") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)
        f.write("\n")
    return out


def run_driver(out_dir: str) -> None:
    subprocess.run([sys.executable, DRIVER, "--out", out_dir], check=True, creationflags=_NO_WINDOW)


def two_run_check() -> dict:
    ref = _load_manifest(V4_MANIFEST)
    rows = ref["sounds"]
    per_sound = []
    run12 = run1m = run2m = 0
    with tempfile.TemporaryDirectory(prefix="f35_v4_run1_") as d1, tempfile.TemporaryDirectory(
        prefix="f35_v4_run2_"
    ) as d2:
        run_driver(d1)
        progress("two_run:run1_done")
        run_driver(d2)
        progress("two_run:run2_done")
        for row in rows:
            p1 = os.path.join(d1, row["asset"])
            p2 = os.path.join(d2, row["asset"])
            s1 = sha256_file(p1) if os.path.exists(p1) else "<missing>"
            s2 = sha256_file(p2) if os.path.exists(p2) else "<missing>"
            eq12 = s1 == s2
            eq1m = s1 == row["sha256"]
            eq2m = s2 == row["sha256"]
            run12 += 1 if eq12 else 0
            run1m += 1 if eq1m else 0
            run2m += 1 if eq2m else 0
            per_sound.append(
                {
                    "id": row["id"],
                    "manifestSha256": row["sha256"],
                    "run1Sha256": s1,
                    "run2Sha256": s2,
                    "run1EqRun2": eq12,
                    "run1EqManifest": eq1m,
                    "run2EqManifest": eq2m,
                }
            )
    out = {
        "count": len(rows),
        "run1EqRun2": run12,
        "run1EqManifest": run1m,
        "run2EqManifest": run2m,
        "allMatch": run12 == len(rows) and run1m == len(rows) and run2m == len(rows),
        "perSound": per_sound,
    }
    with open(os.path.join(HERE, "two_run_sha_diff.json"), "w", encoding="utf-8", newline="\n") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)
        f.write("\n")
    return out


def indep_check() -> dict:
    ref = _load_manifest(V4_MANIFEST)
    rows = ref["sounds"]
    per_sound = []
    ok = 0
    with tempfile.TemporaryDirectory(prefix="f35_v4_indep_") as root:
        for row in rows:
            script = os.path.join(SOUNDS_V4, "gen_%s.py" % row["id"])
            out_dir = os.path.join(root, row["id"])
            subprocess.run([sys.executable, script, "--out", out_dir], check=True, creationflags=_NO_WINDOW)
            path = os.path.join(out_dir, row["asset"])
            actual = sha256_file(path) if os.path.exists(path) else "<missing>"
            match = actual == row["sha256"]
            ok += 1 if match else 0
            per_sound.append(
                {
                    "id": row["id"],
                    "script": os.path.relpath(script, REPO_ROOT).replace("\\", "/"),
                    "manifestSha256": row["sha256"],
                    "indepSha256": actual,
                    "match": match,
                }
            )
            progress("indep:" + row["id"])
    out = {"count": len(rows), "match": ok, "allMatch": ok == len(rows), "perSound": per_sound}
    with open(os.path.join(HERE, "indep_repro.json"), "w", encoding="utf-8", newline="\n") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)
        f.write("\n")
    return out


def frozen_eq_v3() -> dict:
    v4 = _load_manifest(V4_MANIFEST)
    v3 = _load_manifest(V3_MANIFEST)
    v3_by_id = {r["id"]: r for r in v3["sounds"]}
    v4_by_id = {r["id"]: r for r in v4["sounds"]}
    frozen_ids = v4.get("frozenIds") or []
    ok = 0
    assets = []
    for sid in frozen_ids:
        v4row = v4_by_id[sid]
        v3row = v3_by_id[sid]
        s4 = sha256_file(os.path.join(AUDIO_DIR, "v4", v4row["asset"]))
        s3 = sha256_file(os.path.join(AUDIO_DIR, "v3", v3row["asset"]))
        match = s4 == s3 == v3row["sha256"] == v4row["sha256"]
        ok += 1 if match else 0
        assets.append(
            {
                "id": sid,
                "v4Sha256": s4,
                "v3Sha256": s3,
                "v3ManifestSha256": v3row["sha256"],
                "v4ManifestSha256": v4row["sha256"],
                "identical": match,
            }
        )
    out = {"count": len(frozen_ids), "identical": ok, "allIdentical": ok == len(frozen_ids), "assets": assets}
    with open(
        os.path.join(HERE, "frozen_v4_eq_v3_proof.json"), "w", encoding="utf-8", newline="\n"
    ) as f:
        json.dump(out, f, ensure_ascii=False, indent=2)
        f.write("\n")
    return out


def manifest_asset_proof(manifest_path: str, base_dir: str, label: str) -> dict:
    ref = _load_manifest(manifest_path)
    rows = ref["sounds"]
    ok = 0
    total_bytes = 0
    assets = []
    for row in rows:
        path = os.path.join(base_dir, row["asset"])
        actual = sha256_file(path) if os.path.exists(path) else "<missing>"
        unchanged = actual == row["sha256"]
        ok += 1 if unchanged else 0
        if os.path.exists(path):
            total_bytes += os.path.getsize(path)
        assets.append(
            {
                "id": row["id"],
                "asset": row["asset"],
                "expectedSha256": row["sha256"],
                "actualSha256": actual,
                "bytes": os.path.getsize(path) if os.path.exists(path) else 0,
                "unchanged": unchanged,
            }
        )
    out = {
        "count": len(rows),
        "unchanged": ok,
        "allUnchanged": ok == len(rows),
        "totalBytes": total_bytes,
        "assets": assets,
    }
    with open(
        os.path.join(HERE, "%s_unchanged_proof.json" % label), "w", encoding="utf-8", newline="\n"
    ) as f:
        json.dump(out, f, ensure_ascii=False, indent=2)
        f.write("\n")
    return out


def baseline_files_proof() -> dict:
    baseline = _load_manifest(BASELINE)["files"]
    diffs = []
    ok = 0
    checked = 0
    for rel, meta in sorted(baseline.items()):
        checked += 1
        path = os.path.join(MODULE_DIR, rel.replace("/", os.sep))
        actual = sha256_file(path) if os.path.exists(path) else "<missing>"
        if actual == meta["sha256"]:
            ok += 1
        else:
            diffs.append({"path": rel, "expectedSha256": meta["sha256"], "actualSha256": actual})
    out = {
        "checked": checked,
        "unchanged": ok,
        "allUnchanged": not diffs,
        "diffs": diffs,
        "baseline": os.path.basename(BASELINE),
        "excluded": ["README.md", "requirements.txt"],
        "excludedReason": "README.md receives the authorized V4 append (V1/V2/V3 facts unchanged); requirements.txt is build tooling",
    }
    with open(
        os.path.join(HERE, "v123_files_unchanged_proof.json"), "w", encoding="utf-8", newline="\n"
    ) as f:
        json.dump(out, f, ensure_ascii=False, indent=2)
        f.write("\n")
    return out


FEEDBACK = {
    "madoka_engage": "冻结（与 V3 逐字节相同）",
    "madoka_disengage": "冻结（与 V3 逐字节相同）",
    "message_send": "尾部电音毛刺 → 尾段去毛刺、平滑收尾",
    "ide_ref_dropped": "冻结（与 V3 逐字节相同）",
    "ide_drag_start": "冻结（与 V3 逐字节相同）",
    "ide_panel_toggle": "冻结（与 V3 逐字节相同）",
    "decision_submitted": "冻结（与 V3 逐字节相同）",
    "tool_permission_granted": "中部略有毛刺 → 微调去毛刺",
    "tool_permission_denied": "中部略有毛刺 → 微调去毛刺",
    "action_success": "冻结（与 V3 逐字节相同）",
    "turn_complete": "全程电音/毛刺重 → 整体圆润化",
    "decision_required": "尾部电音毛刺显著、尾部生硬 → 尾部圆润、平滑收束（560ms 不变）",
    "question_asked": "丰满 OK，尾部电音强 → 尾部圆润化",
    "tool_rejected": "前中段电音重 → 圆润自然化",
    "tool_failed": "前中段电音重 → 圆润自然化",
    "turn_failed": "全段电音重 → 整体圆润自然化",
    "connection_lost": "前端电音过强 → 前端圆润化",
    "connection_restored": "前端电音过强 → 前端圆润化",
    "subagent_terminal": "冻结（与 V3 逐字节相同）",
    "bringup_done": "全段电音重 → 整体圆润自然化（保留确定性/就绪终止式）",
    "awaiting_elsewhere": "前端电音过强 → 前端圆润化",
    "root_pacing": "最尾部有微弱电音、不够圆润 → 尾部圆润化（460ms 不变）",
}


def write_audition_html() -> None:
    v1 = _load_manifest(V1_MANIFEST)
    v2 = _load_manifest(V2_MANIFEST)
    v3 = _load_manifest(V3_MANIFEST)
    v4 = _load_manifest(V4_MANIFEST)
    mod_name = os.path.basename(MODULE_DIR)

    def src(version: str, asset: str) -> str:
        base = "assets/audio" if version == "v1" else "assets/audio/%s" % version
        return "../../../modules/%s/%s/%s" % (mod_name, base, asset)

    v1_by_id = {r["id"]: r for r in v1["sounds"]}
    v2_by_id = {r["id"]: r for r in v2["sounds"]}
    v3_by_id = {r["id"]: r for r in v3["sounds"]}
    frozen = set(v4.get("frozenIds") or [])

    cards = []
    for i, row in enumerate(v4["sounds"], 1):
        sid = row["id"]
        cls = row["class"]
        v1block = (
            '<audio controls preload="none" src="%s"></audio>' % src("v1", v1_by_id[sid]["asset"])
            if sid in v1_by_id
            else '<span class="na">V1 无此音</span>'
        )
        v2block = (
            '<audio controls preload="none" src="%s"></audio>' % src("v2", v2_by_id[sid]["asset"])
            if sid in v2_by_id
            else '<span class="na">V2 无此音</span>'
        )
        v3block = '<audio controls preload="none" src="%s"></audio>' % src("v3", v3_by_id[sid]["asset"])
        v4block = '<audio controls preload="none" src="%s"></audio>' % src("v4", row["asset"])
        m = row["metrics"]
        frozen_tag = '<span class="tag frozen">冻结 V4==V3</span>' if sid in frozen else '<span class="tag tuned">V4 调优</span>'
        cards.append(
            """
<article class="card %s" id="card-%s">
  <div class="head"><span class="idx">#%d</span><span class="sid">%s</span>
    <span class="badge %s">%s</span><span class="inv mono">%s</span>%s</div>
  <p class="fb">%s</p>
  <div class="row"><b>V1</b>%s</div>
  <div class="row"><b>V2</b>%s</div>
  <div class="row"><b>V3</b>%s</div>
  <div class="row v4"><b>V4</b>%s</div>
  <div class="mx mono">V4 %sms · peak %sdBFS · rms %sdBFS · centroid %sHz · flatness %.2e (%sdB) · high(&gt;4k) %s%% / %sdB · attack %sms · decay %sms</div>
</article>"""
            % (
                cls,
                sid,
                i,
                sid,
                cls,
                {"operation": "操作", "notification": "提示", "error": "错误"}[cls],
                row["inventoryId"],
                frozen_tag,
                FEEDBACK.get(sid, ""),
                v1block,
                v2block,
                v3block,
                v4block,
                row["durationMs"],
                row["peakDbfs"],
                row["rmsDbfs"],
                m["spectralCentroidHz"],
                m["spectralFlatness"],
                m["spectralFlatnessDb"],
                m["highBandPct"],
                m["highBandDb"],
                m["attackMs"],
                m["decayMs"],
            )
        )

    html = """<!DOCTYPE html>
<html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>F35 音景四版对比 V1 / V2 / V3 / V4（V4 candidate · 未接线）</title>
<style>
:root{--bg:#f6f7f9;--panel:#fff;--ink:#1f2430;--muted:#5b6472;--line:#dfe3ea;--op:#2b6cb0;--nt:#b7791f;--er:#c53030;--v4:#2f855a;}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);font-family:-apple-system,BlinkMacSystemFont,"Segoe UI","Microsoft YaHei","PingFang SC",sans-serif;line-height:1.6;font-size:15px}
.wrap{max-width:1150px;margin:0 auto;padding:26px 20px 80px}
header.top{background:linear-gradient(135deg,#2b3a55,#3a4a6b);color:#fff;border-radius:14px;padding:24px 26px;margin-bottom:20px}
header.top h1{margin:0 0 6px;font-size:23px}header.top p{margin:3px 0;color:#dfe6f2;font-size:13.5px}
.card{background:var(--panel);border:1px solid var(--line);border-left:6px solid var(--muted);border-radius:12px;padding:14px 16px;margin-bottom:14px}
.card.operation{border-left-color:var(--op)}.card.notification{border-left-color:var(--nt)}.card.error{border-left-color:var(--er)}
.head{display:flex;gap:10px;align-items:center;flex-wrap:wrap;margin-bottom:6px}
.idx{font-weight:700;color:var(--v4)}.sid{font-family:ui-monospace,Consolas,monospace;font-weight:600}
.inv{color:var(--muted);font-size:12px}
.badge{font-size:12px;padding:1px 8px;border-radius:999px;font-weight:600}
.badge.operation{color:var(--op);background:#e8f1fb}.badge.notification{color:var(--nt);background:#fdf4e3}.badge.error{color:var(--er);background:#fdeaea}
.tag{font-size:12px;padding:1px 8px;border-radius:999px;font-weight:700}
.tag.frozen{color:#3d4a5c;background:#eef2f8;border:1px solid #c9d3e0}
.tag.tuned{color:#1e6b34;background:#e7f4ec;border:1px solid #9fd3ac}
.fb{color:var(--muted);font-size:13.5px;margin:4px 0 8px}
.row{display:flex;gap:10px;align-items:center;margin:4px 0}.row b{min-width:34px;color:var(--muted);font-size:13px}
.row.v4 b{color:var(--v4)}
.na{color:#9aa3af;font-size:12px}
.mx{color:var(--muted);font-size:12px;margin-top:8px}
.mono{font-family:ui-monospace,Consolas,monospace}
</style></head><body><div class="wrap">
<header class="top">
<h1>F35 音景 · 四版对比 V1 / V2 / V3 / V4</h1>
<p>V4 = 候选（candidate），未接线。8 音与 V3 逐字节相同（冻结）；14 音去电音毛刺 / 圆润自然化。</p>
<p>V4 手段：去掉 tanh 饱和 · sine 主导 + 低阶谐波 · 4 阶陡低通 · smoothstep 包络 · 平滑短 IR reverb · 末端 smoothstep fade。指标由真实 WAV 实算。</p>
<p>响度梯度：operation ≈ -24 / notification ≈ -22 / error ≈ -20.7 dBFS RMS。</p>
</header>
%s
</div></body></html>
""" % "\n".join(cards)
    with open(os.path.join(HERE, "audition_v4.html"), "w", encoding="utf-8", newline="\n") as f:
        f.write(html)


def main() -> int:
    progress("start")
    rows = collect_metrics()
    write_metrics(rows)
    progress("metrics:written")
    delta = write_v3_v4_delta(rows)
    progress("delta:written")

    two = two_run_check()
    indep = indep_check()
    frozen = frozen_eq_v3()
    p1 = manifest_asset_proof(V1_MANIFEST, AUDIO_DIR, "v1")
    p2 = manifest_asset_proof(V2_MANIFEST, os.path.join(AUDIO_DIR, "v2"), "v2")
    p3 = manifest_asset_proof(V3_MANIFEST, os.path.join(AUDIO_DIR, "v3"), "v3")
    files = baseline_files_proof()
    write_audition_html()
    progress("audition:written")

    verdict = all(
        [
            two["allMatch"],
            indep["allMatch"],
            frozen["allIdentical"],
            p1["allUnchanged"],
            p2["allUnchanged"],
            p3["allUnchanged"],
            files["allUnchanged"],
        ]
    )
    summary = {
        "verdict": "PASS" if verdict else "FAIL",
        "v4Count": _load_manifest(V4_MANIFEST)["count"],
        "twoRun": {"run1EqRun2": two["run1EqRun2"], "run1EqManifest": two["run1EqManifest"], "run2EqManifest": two["run2EqManifest"], "allMatch": two["allMatch"]},
        "indep": {"match": indep["match"], "count": indep["count"], "allMatch": indep["allMatch"]},
        "frozenV4EqV3": {"identical": frozen["identical"], "count": frozen["count"], "allIdentical": frozen["allIdentical"]},
        "v1Unchanged": {"unchanged": p1["unchanged"], "count": p1["count"], "allUnchanged": p1["allUnchanged"]},
        "v2Unchanged": {"unchanged": p2["unchanged"], "count": p2["count"], "allUnchanged": p2["allUnchanged"]},
        "v3Unchanged": {"unchanged": p3["unchanged"], "count": p3["count"], "allUnchanged": p3["allUnchanged"]},
        "v123FilesUnchanged": {"unchanged": files["unchanged"], "checked": files["checked"], "allUnchanged": files["allUnchanged"]},
        "metricsRows": len(rows),
        "deltaSounds": len(delta["perSound"]),
    }
    with open(os.path.join(HERE, "summary.json"), "w", encoding="utf-8", newline="\n") as f:
        json.dump(summary, f, ensure_ascii=False, indent=2)
        f.write("\n")
    progress("done")
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0 if verdict else 1


if __name__ == "__main__":
    raise SystemExit(main())
