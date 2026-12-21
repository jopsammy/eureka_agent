# -*- coding: utf-8 -*-
"""Evidence collector for the f35 V2 candidate soundscape.

Independent of the generator: recomputes objective metrics directly from the
WAV bytes, writes a V1-vs-V2 comparison CSV/JSON, and proves the V1 assets are
still byte-for-byte identical to the frozen V1 manifest.

Outputs (default ``test_reports/f35/v2_design``):
  metrics_v1_v2.csv
  metrics_v1_v2.json
  v1_unchanged_proof.json
  v2_sha256.csv
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import os

import numpy as np
from scipy.io import wavfile
from scipy.ndimage import uniform_filter1d
from scipy.signal import hilbert

SR = 44_100
REPO_ROOT = os.path.dirname(
    os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
)
MODULE_DIR = os.path.join(REPO_ROOT, "modules", "模块15_音景资产")
AUDIO_DIR = os.path.join(MODULE_DIR, "assets", "audio")
V1_MANIFEST = os.path.join(AUDIO_DIR, "manifest.json")
V2_MANIFEST = os.path.join(AUDIO_DIR, "v2", "manifest_v2.json")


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


def metrics_for(path: str) -> dict:
    x = load_mono(path)
    return {
        "durationMs": round(len(x) * 1000.0 / SR, 2),
        "peakDbfs": round(peak_dbfs(x), 2),
        "rmsDbfs": round(rms_dbfs(x), 2),
        "spectralCentroidHz": round(spectral_centroid_hz(x), 1),
        "attackMs": round(attack_ms(x), 2),
        "decayMs": round(decay_ms(x), 2),
        "sha256": sha256_file(path),
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--out-dir", default=os.path.dirname(os.path.abspath(__file__)))
    args = parser.parse_args()
    os.makedirs(args.out_dir, exist_ok=True)

    with open(V1_MANIFEST, "r", encoding="utf-8") as f:
        v1 = json.load(f)
    with open(V2_MANIFEST, "r", encoding="utf-8") as f:
        v2 = json.load(f)

    rows = []
    for row in v1["sounds"]:
        path = os.path.join(AUDIO_DIR, row["asset"])
        m = metrics_for(path)
        rows.append(
            {
                "sound_id": row["id"],
                "inventory_id": row["inventoryId"],
                "version": "V1",
                "class": row["class"],
                **m,
            }
        )
    for row in v2["sounds"]:
        path = os.path.join(AUDIO_DIR, "v2", row["asset"])
        m = metrics_for(path)
        rows.append(
            {
                "sound_id": row["id"],
                "inventory_id": row["inventoryId"],
                "version": "V2",
                "class": row["class"],
                **m,
            }
        )

    csv_path = os.path.join(args.out_dir, "metrics_v1_v2.csv")
    fields = [
        "sound_id",
        "inventory_id",
        "version",
        "class",
        "durationMs",
        "peakDbfs",
        "rmsDbfs",
        "spectralCentroidHz",
        "attackMs",
        "decayMs",
        "sha256",
    ]
    with open(csv_path, "w", encoding="utf-8", newline="\n") as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        for row in rows:
            writer.writerow(row)

    with open(os.path.join(args.out_dir, "metrics_v1_v2.json"), "w", encoding="utf-8", newline="\n") as f:
        json.dump({"rows": rows}, f, ensure_ascii=False, indent=2)
        f.write("\n")

    v1_proof = []
    v1_ok = 0
    total_bytes = 0
    for row in v1["sounds"]:
        path = os.path.join(AUDIO_DIR, row["asset"])
        actual = sha256_file(path)
        ok = actual == row["sha256"]
        if ok:
            v1_ok += 1
        total_bytes += os.path.getsize(path)
        v1_proof.append(
            {
                "id": row["id"],
                "asset": row["asset"],
                "expectedSha256": row["sha256"],
                "actualSha256": actual,
                "bytes": os.path.getsize(path),
                "unchanged": ok,
            }
        )
    with open(os.path.join(args.out_dir, "v1_unchanged_proof.json"), "w", encoding="utf-8", newline="\n") as f:
        json.dump(
            {
                "count": len(v1_proof),
                "unchanged": v1_ok,
                "allUnchanged": v1_ok == len(v1_proof),
                "totalBytes": total_bytes,
                "assets": v1_proof,
            },
            f,
            ensure_ascii=False,
            indent=2,
        )
        f.write("\n")

    with open(os.path.join(args.out_dir, "v2_sha256.csv"), "w", encoding="utf-8", newline="\n") as f:
        writer = csv.writer(f)
        writer.writerow(["sound_id", "inventory_id", "class", "asset", "sha256"])
        for row in v2["sounds"]:
            writer.writerow([row["id"], row["inventoryId"], row["class"], row["asset"], row["sha256"]])

    print(
        json.dumps(
            {
                "outDir": args.out_dir,
                "v1Count": len(v1["sounds"]),
                "v1Unchanged": v1_ok,
                "v2Count": len(v2["sounds"]),
            },
            ensure_ascii=False,
        )
    )
    return 0 if v1_ok == len(v1_proof) else 1


if __name__ == "__main__":
    raise SystemExit(main())
