# -*- coding: utf-8 -*-
"""Evidence producer for the f35 **V3 candidate** soundscape.

Runs entirely at build time (no live / dev / kernel / bridge). It produces,
under this directory (``test_reports/f35/v3_design/``):

  * ``metrics_v1_v2_v3.csv`` / ``metrics_v1_v2_v3.json`` — objective metrics
    recomputed directly from the WAV bytes for V1, V2 and V3, including the
    new mid-band (700-1300Hz) and high-band (>4kHz) energy fractions.
  * ``two_run_sha_diff.json`` — the V3 driver is run twice into two fresh temp
    directories; every one of the 22 WAV SHA-256 values must match each other
    and the reference manifest (22/22).
  * ``indep_repro.json`` — every ``sounds_v3/gen_<id>.py`` is run in its own
    subprocess; its WAV SHA-256 must match the reference manifest (22/22).
  * ``v1_unchanged_proof.json`` / ``v2_unchanged_proof.json`` — V1 (20) and V2
    (22) assets still match their frozen manifests byte-for-byte.
  * ``v1v2_files_unchanged_proof.json`` — every V1/V2 script / manifest /
    REVIEW*.html / notices file is byte-identical to the pre-V3 baseline
    snapshot (``v1v2_baseline_sha.json`` captured before V3 work started).
    ``modules/*/README.md`` is excluded on purpose: appending the V3 note to it
    is explicitly authorized and does not alter any V1/V2 fact.
  * ``audition_v3.html`` — a three-way V1 / V2 / V3 listening page.

Usage (build env; PYTHONPATH -> --no-deps pytheory site):
  python test_reports/f35/v3_design/produce_v3_evidence.py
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


def _find_module_dir() -> str:
    modules_root = os.path.join(REPO_ROOT, "modules")
    for name in sorted(os.listdir(modules_root)):
        if "音景资产" in name:
            return os.path.join(modules_root, name)
    raise SystemExit("cannot locate module 15 (音景资产) under %s" % modules_root)


MODULE_DIR = _find_module_dir()
SCRIPTS_DIR = os.path.join(MODULE_DIR, "scripts")
AUDIO_DIR = os.path.join(MODULE_DIR, "assets", "audio")
V1_MANIFEST = os.path.join(AUDIO_DIR, "manifest.json")
V2_MANIFEST = os.path.join(AUDIO_DIR, "v2", "manifest_v2.json")
V3_MANIFEST = os.path.join(AUDIO_DIR, "v3", "manifest_v3.json")
DRIVER = os.path.join(SCRIPTS_DIR, "gen_soundscape_v3.py")
SOUNDS_V3 = os.path.join(SCRIPTS_DIR, "sounds_v3")
BASELINE = os.path.join(HERE, "v1v2_baseline_sha.json")
_NO_WINDOW = 0x08000000 if os.name == "nt" else 0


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
    return {
        "durationMs": round(len(x) * 1000.0 / SR, 2),
        "peakDbfs": round(peak_dbfs(x), 2),
        "rmsDbfs": round(rms_dbfs(x), 2),
        "spectralCentroidHz": round(spectral_centroid_hz(x), 1),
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
    "attackMs",
    "decayMs",
    "midBandPct",
    "midBandDb",
    "highBandPct",
    "highBandDb",
    "lowBandPct",
    "sha256",
]


def collect_metrics() -> list[dict]:
    with open(V1_MANIFEST, "r", encoding="utf-8") as f:
        v1 = json.load(f)
    with open(V2_MANIFEST, "r", encoding="utf-8") as f:
        v2 = json.load(f)
    with open(V3_MANIFEST, "r", encoding="utf-8") as f:
        v3 = json.load(f)
    rows: list[dict] = []
    for row in v1["sounds"]:
        m = metrics_for(os.path.join(AUDIO_DIR, row["asset"]))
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
        m = metrics_for(os.path.join(AUDIO_DIR, "v2", row["asset"]))
        rows.append(
            {
                "sound_id": row["id"],
                "inventory_id": row["inventoryId"],
                "version": "V2",
                "class": row["class"],
                **m,
            }
        )
    for row in v3["sounds"]:
        m = metrics_for(os.path.join(AUDIO_DIR, "v3", row["asset"]))
        rows.append(
            {
                "sound_id": row["id"],
                "inventory_id": row["inventoryId"],
                "version": "V3",
                "class": row["class"],
                **m,
            }
        )
    return rows


def write_metrics(rows: list[dict]) -> None:
    csv_path = os.path.join(HERE, "metrics_v1_v2_v3.csv")
    with open(csv_path, "w", encoding="utf-8", newline="\n") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDS)
        writer.writeheader()
        for row in rows:
            writer.writerow(row)
    with open(
        os.path.join(HERE, "metrics_v1_v2_v3.json"), "w", encoding="utf-8", newline="\n"
    ) as f:
        json.dump({"rows": rows}, f, ensure_ascii=False, indent=2)
        f.write("\n")


def run_driver(out_dir: str) -> None:
    subprocess.run([sys.executable, DRIVER, "--out", out_dir], check=True, creationflags=_NO_WINDOW)


def two_run_check() -> dict:
    with open(V3_MANIFEST, "r", encoding="utf-8") as f:
        ref = json.load(f)
    rows = ref["sounds"]
    per_sound = []
    run12 = run1m = run2m = 0
    with tempfile.TemporaryDirectory(prefix="f35_v3_run1_") as d1, tempfile.TemporaryDirectory(
        prefix="f35_v3_run2_"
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
    with open(
        os.path.join(HERE, "two_run_sha_diff.json"), "w", encoding="utf-8", newline="\n"
    ) as f:
        json.dump(out, f, ensure_ascii=False, indent=2)
        f.write("\n")
    return out


def indep_check() -> dict:
    with open(V3_MANIFEST, "r", encoding="utf-8") as f:
        ref = json.load(f)
    rows = ref["sounds"]
    per_sound = []
    ok = 0
    with tempfile.TemporaryDirectory(prefix="f35_v3_indep_") as root:
        for row in rows:
            script = os.path.join(SOUNDS_V3, "gen_%s.py" % row["id"])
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
    with open(
        os.path.join(HERE, "indep_repro.json"), "w", encoding="utf-8", newline="\n"
    ) as f:
        json.dump(out, f, ensure_ascii=False, indent=2)
        f.write("\n")
    return out


def manifest_asset_proof(manifest_path: str, base_dir: str, label: str) -> dict:
    with open(manifest_path, "r", encoding="utf-8") as f:
        ref = json.load(f)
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
    with open(BASELINE, "r", encoding="utf-8") as f:
        baseline = json.load(f)["files"]
    diffs = []
    ok = 0
    checked = 0
    excluded = []
    for rel, meta in sorted(baseline.items()):
        if rel.endswith("README.md"):
            excluded.append(rel)
            continue
        checked += 1
        path = os.path.join(MODULE_DIR, rel.replace("/", os.sep))
        actual = sha256_file(path) if os.path.exists(path) else "<missing>"
        if actual == meta["sha256"]:
            ok += 1
        else:
            diffs.append(
                {
                    "path": rel,
                    "expectedSha256": meta["sha256"],
                    "actualSha256": actual,
                }
            )
    out = {
        "checked": checked,
        "unchanged": ok,
        "allUnchanged": not diffs,
        "diffs": diffs,
        "excluded": excluded,
        "excludedReason": "README.md receives the authorized V3 append; V1/V2 facts unchanged",
    }
    with open(
        os.path.join(HERE, "v1v2_files_unchanged_proof.json"),
        "w",
        encoding="utf-8",
        newline="\n",
    ) as f:
        json.dump(out, f, ensure_ascii=False, indent=2)
        f.write("\n")
    return out


FEEDBACK = {
    "madoka_engage": "保持（极轻微统一性微调，勿破坏）",
    "madoka_disengage": "保持（极轻微统一性微调，勿破坏）",
    "message_send": "更圆润：更慢 attack、去高频毛刺、加 body、短暖 reverb，保持短",
    "ide_ref_dropped": "#5→#4 连发不臃肿：削减低频 body/reverb/尾长，稍实不厚重",
    "ide_drag_start": "#5 更短更轻，频率/音色与 #4 错开，连发不堆叠",
    "ide_panel_toggle": "时长偏长、缺干净感：回到 V1 的 ~80ms，去长尾/长 reverb",
    "decision_submitted": "与 #10 几乎同音：改为下行落定，与 #10 上行轻巧可辨",
    "tool_permission_granted": "保持",
    "tool_permission_denied": "保持",
    "action_success": "保持通用轻巧，与 #7 落定区分",
    "turn_complete": "尾音不和谐：只用协和音程（去 B5 大二度），尾音平滑解决",
    "decision_required": "收尾短促：时长不变，末音更长 release / 更柔 fade，不截断",
    "question_asked": "自然化/圆润化/丰满化：慢 attack、body/和声、暖低通、适中 reverb",
    "tool_rejected": "去鼻音：无 FM、950Hz 温和峰切、加强低频 body",
    "tool_failed": "去鼻音：无 FM、950Hz 温和峰切、加强低频 body",
    "turn_failed": "去鼻音：无 FM、950Hz 温和峰切、加强低频 body",
    "connection_lost": "去电音/鼻音：去高频毛刺、中频峰切、平滑下行、reverb 勿过湿",
    "connection_restored": "尾部要干爽：缩短 release/reverb，上行解决不留拖尾",
    "subagent_terminal": "同 #11：协和音程、平滑解决、避免拍频",
    "bringup_done": "尾部生硬：稳定终止式（落在稳定主音 + body + 平滑 release）",
    "awaiting_elsewhere": "头部去电音、尾部圆润 reverb/decay，柔和召唤",
    "root_pacing": "非常理想：保持效果/感觉，压缩时长，不改语义与音型",
}


def write_audition_html(v1: dict, v2: dict, v3: dict) -> None:
    def rel(version: str, asset: str) -> str:
        return "../../../modules/%s/assets/audio/%s/%s" % (
            os.path.basename(MODULE_DIR),
            version,
            asset,
        )

    v1_by_id = {r["id"]: r for r in v1["sounds"]}
    v2_by_id = {r["id"]: r for r in v2["sounds"]}

    def cards() -> str:
        out = []
        for i, row in enumerate(v3["sounds"], 1):
            sid = row["id"]
            cls = row["class"]
            v1row = v1_by_id.get(sid)
            v2row = v2_by_id.get(sid)
            v1block = (
                '<audio controls preload="none" src="%s"></audio>' % rel("v1", v1row["asset"])
                if v1row
                else '<span class="na">V1 无此语义</span>'
            )
            # V1 assets live directly under assets/audio (no v1/ subdir).
            if v1row:
                v1block = '<audio controls preload="none" src="../../../modules/%s/assets/audio/%s"></audio>' % (
                    os.path.basename(MODULE_DIR),
                    v1row["asset"],
                )
            v2block = (
                '<audio controls preload="none" src="%s"></audio>' % rel("v2", v2row["asset"])
                if v2row
                else '<span class="na">V2 无</span>'
            )
            v3block = '<audio controls preload="none" src="%s"></audio>' % rel("v3", row["asset"])
            m = row["metrics"]
            out.append(
                """
<article class="card %s" id="card-%s">
  <div class="head"><span class="idx">#%d</span><span class="sid">%s</span>
    <span class="badge %s">%s</span><span class="inv mono">%s</span></div>
  <p class="fb">人类反馈：%s</p>
  <div class="row"><b>V1</b>%s</div>
  <div class="row"><b>V2</b>%s</div>
  <div class="row v3"><b>V3</b>%s</div>
  <div class="mx mono">V3 %sms · peak %sdBFS · rms %sdBFS · centroid %sHz · mid(700-1300) %.3f%% / %sdB · high(&gt;4k) %.3f%% / %sdB · attack %sms · decay %sms</div>
</article>"""
                % (
                    cls,
                    sid,
                    i,
                    sid,
                    cls,
                    {"operation": "操作", "notification": "提示", "error": "错误"}[cls],
                    row["inventoryId"],
                    FEEDBACK.get(sid, ""),
                    v1block,
                    v2block,
                    v3block,
                    row["durationMs"],
                    row["peakDbfs"],
                    row["rmsDbfs"],
                    m["spectralCentroidHz"],
                    m["midBandPct"],
                    m["midBandDb"],
                    m["highBandPct"],
                    m["highBandDb"],
                    m["attackMs"],
                    m["decayMs"],
                )
            )
        return "\n".join(out)

    html = """<!DOCTYPE html>
<html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>F35 音景 V1 / V2 / V3 三版对比（V3 candidate · 未接线）</title>
<style>
:root{--bg:#f6f7f9;--panel:#fff;--ink:#1f2430;--muted:#5b6472;--line:#dfe3ea;--op:#2b6cb0;--nt:#b7791f;--er:#c53030;--v3:#2f855a;}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);font-family:-apple-system,BlinkMacSystemFont,"Segoe UI","Microsoft YaHei","PingFang SC",sans-serif;line-height:1.6;font-size:15px}
.wrap{max-width:1150px;margin:0 auto;padding:26px 20px 80px}
header.top{background:linear-gradient(135deg,#2b3a55,#3a4a6b);color:#fff;border-radius:14px;padding:24px 26px;margin-bottom:20px}
header.top h1{margin:0 0 6px;font-size:23px}header.top p{margin:3px 0;color:#dfe6f2;font-size:13.5px}
.card{background:var(--panel);border:1px solid var(--line);border-left:6px solid var(--muted);border-radius:12px;padding:14px 16px;margin-bottom:14px}
.card.operation{border-left-color:var(--op)}.card.notification{border-left-color:var(--nt)}.card.error{border-left-color:var(--er)}
.head{display:flex;gap:10px;align-items:center;flex-wrap:wrap;margin-bottom:6px}
.idx{font-weight:700;color:var(--v3)}.sid{font-family:ui-monospace,Consolas,monospace;font-weight:600}
.badge{font-size:12px;padding:1px 8px;border-radius:999px;border:1px solid var(--line)}
.badge.operation{color:var(--op);background:#e8f1fb}.badge.notification{color:var(--nt);background:#fdf4e3}.badge.error{color:var(--er);background:#fdeaea}
.inv{color:var(--muted);font-size:12px}.fb{font-size:13px;color:var(--muted);margin:4px 0 10px}
.row{display:flex;gap:10px;align-items:center;margin:5px 0}.row b{width:34px;color:var(--muted);font-size:13px}
.row.v3 b{color:var(--v3)}
audio{height:34px;width:100%;max-width:520px}.na{font-size:12px;color:var(--muted);font-style:italic}
.mx{margin-top:8px;font-size:11.5px;color:var(--muted);background:#f7f9fc;border:1px dashed var(--line);border-radius:8px;padding:6px 10px}
.note{font-size:13px;color:var(--muted);background:#f7f9fc;border:1px dashed var(--line);border-radius:8px;padding:10px 12px;margin-bottom:16px}
</style></head><body><div class="wrap">
<header class="top">
<h1>F35 音景 V1 / V2 / V3 三版对比</h1>
<p>V3 = candidate（未接线）：在 V2 基础上逐条落实人类反馈；V1 为现行、V2 为上一候选，二者均逐字节保留。</p>
<p>判据建议：自然/圆润/丰满/层次、电音感/鼻音感/生硬感、语义可辨、连发不臃肿、长时无压力。</p>
</header>
<div class="note">听感裁决由人类完成；本页只提供并排试听与客观指标，不代批。指标由脚本从真实 WAV 实算。</div>
__CARDS__
</div></body></html>""".replace("__CARDS__", cards())

    with open(os.path.join(HERE, "audition_v3.html"), "w", encoding="utf-8", newline="\n") as f:
        f.write(html)


def main() -> int:
    progress("start")
    with open(V1_MANIFEST, "r", encoding="utf-8") as f:
        v1 = json.load(f)
    with open(V2_MANIFEST, "r", encoding="utf-8") as f:
        v2 = json.load(f)
    with open(V3_MANIFEST, "r", encoding="utf-8") as f:
        v3 = json.load(f)

    progress("metrics")
    rows = collect_metrics()
    write_metrics(rows)

    progress("two_run")
    two = two_run_check()
    progress("indep")
    indep = indep_check()

    progress("unchanged")
    v1proof = manifest_asset_proof(V1_MANIFEST, AUDIO_DIR, "v1")
    v2proof = manifest_asset_proof(V2_MANIFEST, os.path.join(AUDIO_DIR, "v2"), "v2")
    files = baseline_files_proof()

    progress("html")
    write_audition_html(v1, v2, v3)

    summary = {
        "v1Assets": {"count": v1proof["count"], "unchanged": v1proof["unchanged"]},
        "v2Assets": {"count": v2proof["count"], "unchanged": v2proof["unchanged"]},
        "v3Assets": {"count": len(v3["sounds"])},
        "twoRun": {
            "run1EqRun2": two["run1EqRun2"],
            "run1EqManifest": two["run1EqManifest"],
            "run2EqManifest": two["run2EqManifest"],
            "allMatch": two["allMatch"],
        },
        "indep": {"match": indep["match"], "allMatch": indep["allMatch"]},
        "v1v2Files": {
            "checked": files["checked"],
            "unchanged": files["unchanged"],
            "allUnchanged": files["allUnchanged"],
            "excluded": files["excluded"],
        },
        "verdict": "PASS"
        if (
            two["allMatch"]
            and indep["allMatch"]
            and v1proof["allUnchanged"]
            and v2proof["allUnchanged"]
            and files["allUnchanged"]
        )
        else "FAIL",
    }
    with open(os.path.join(HERE, "summary.json"), "w", encoding="utf-8", newline="\n") as f:
        json.dump(summary, f, ensure_ascii=False, indent=2)
        f.write("\n")
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    progress("done")
    return 0 if summary["verdict"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
