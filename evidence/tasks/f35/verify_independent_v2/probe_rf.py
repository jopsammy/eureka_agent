# -*- coding: utf-8 -*-
"""VERIFY-F35-V2 / RF (red-first): prove the probes can actually fail (oracle is not tautological).

Two-run discipline: mutated inputs must produce FAIL (rc=1); pristine copies must PASS (rc=0).
Nothing under the product module is modified - everything happens in temp copies.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

BASE = r"D:\eureka_agent\test_reports\f35\verify_independent_v2"


def run(argv):
    p = subprocess.run(argv, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=120)
    return p.returncode, p.stdout.decode("utf-8", "replace"), p.stderr.decode("utf-8", "replace")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--module-dir", default=r"D:\eureka_agent\modules\模块15_音景资产")
    ap.add_argument("--out-json", required=True)
    ap.add_argument("--probe", default=BASE)
    args = ap.parse_args()

    mod = args.module_dir
    root = tempfile.mkdtemp(prefix="f35v2_rf_")
    cases = []

    def mk(name, with_scripts=False):
        d = os.path.join(root, name)
        os.makedirs(os.path.join(d, "assets", "audio", "v2"), exist_ok=True)
        shutil.copy2(os.path.join(mod, "assets", "audio", "manifest.json"), os.path.join(d, "assets", "audio"))
        shutil.copy2(os.path.join(mod, "assets", "audio", "v2", "manifest_v2.json"),
                     os.path.join(d, "assets", "audio", "v2"))
        shutil.copy2(os.path.join(mod, "REVIEW.html"), d)
        shutil.copy2(os.path.join(mod, "REVIEW_V2.html"), d)
        if with_scripts:
            shutil.copytree(os.path.join(mod, "scripts"), os.path.join(d, "scripts"))
        return d

    def record(case, expected_rc, actual_rc, note):
        cases.append({"case": case, "expected_rc": expected_rc, "actual_rc": actual_rc,
                      "ok": expected_rc == actual_rc, "note": note})

    try:
        py = sys.executable

        # --- GREEN baselines (pristine copies must pass) ---
        g = mk("green")
        rc, _, err = run([py, os.path.join(args.probe, "probe_d_html.py"),
                          "--module-dir", g, "--out-json", os.path.join(root, "g_d.json")])
        record("GREEN_D", 0, rc, err[-300:])
        rc, _, err = run([py, os.path.join(args.probe, "probe_e_metrics.py"),
                          "--module-dir", g, "--out-json", os.path.join(root, "g_e.json")])
        record("GREEN_E", 0, rc, err[-300:])

        # --- RED A: tamper one V1 manifest sha ---
        a = mk("red_a")
        mp = os.path.join(a, "assets", "audio", "manifest.json")
        obj = json.load(open(mp, encoding="utf-8"))
        obj["sounds"][0]["sha256"] = obj["sounds"][0]["sha256"][:-1] + (
            "0" if obj["sounds"][0]["sha256"][-1] != "0" else "1")
        json.dump(obj, open(mp, "w", encoding="utf-8"), ensure_ascii=False)
        rc, _, err = run([py, os.path.join(args.probe, "probe_a_v1.py"),
                          "--module-dir", a, "--out-json", os.path.join(root, "a.json")])
        record("RED_A_tampered_manifest_sha", 1, rc, err[-300:])

        # --- RED C: drop one per-sound script ---
        c = mk("red_c", with_scripts=True)
        os.remove(os.path.join(c, "scripts", "sounds_v2", "gen_action_success.py"))
        rc, _, err = run([py, os.path.join(args.probe, "probe_c_structure.py"),
                          "--module-dir", c, "--out-json", os.path.join(root, "c.json"),
                          "--dump-dir", os.path.join(root, "c_dump")])
        record("RED_C_missing_gen_script", 1, rc, err[-300:])

        # --- RED D1: remove one <audio> tag (b64 count -> 41) ---
        d1 = mk("red_d1")
        hp = os.path.join(d1, "REVIEW_V2.html")
        s = open(hp, encoding="utf-8").read()
        s2 = re.sub(r"<audio\b[^>]*></audio>", "", s, count=1)
        open(hp, "w", encoding="utf-8").write(s2)
        rc, _, err = run([py, os.path.join(args.probe, "probe_d_html.py"),
                          "--module-dir", d1, "--out-json", os.path.join(root, "d1.json")])
        record("RED_D1_missing_audio_tag", 1, rc, err[-300:])

        # --- RED D2: tamper one V2 manifest sha ---
        d2 = mk("red_d2")
        mp2 = os.path.join(d2, "assets", "audio", "v2", "manifest_v2.json")
        obj2 = json.load(open(mp2, encoding="utf-8"))
        obj2["sounds"][0]["sha256"] = obj2["sounds"][0]["sha256"][:-1] + (
            "0" if obj2["sounds"][0]["sha256"][-1] != "0" else "1")
        json.dump(obj2, open(mp2, "w", encoding="utf-8"), ensure_ascii=False)
        rc, _, err = run([py, os.path.join(args.probe, "probe_d_html.py"),
                          "--module-dir", d2, "--out-json", os.path.join(root, "d2.json")])
        record("RED_D2_tampered_v2_sha", 1, rc, err[-300:])

        # --- RED E: tamper one card's V2 duration in HTML ---
        e = mk("red_e")
        hp2 = os.path.join(e, "REVIEW_V2.html")
        s = open(hp2, encoding="utf-8").read()
        s = s.replace('data-v2-dur="360.0"', 'data-v2-dur="361.7"', 1)
        open(hp2, "w", encoding="utf-8").write(s)
        rc, _, err = run([py, os.path.join(args.probe, "probe_e_metrics.py"),
                          "--module-dir", e, "--out-json", os.path.join(root, "e.json")])
        record("RED_E_tampered_card_metric", 1, rc, err[-300:])

    finally:
        shutil.rmtree(root, ignore_errors=True)

    result = {
        "probe": "RF_red_first",
        "python": sys.executable,
        "cases": cases,
        "PASS": all(c["ok"] for c in cases),
    }
    with open(args.out_json, "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=2)
    print(json.dumps({"cases": [(c["case"], c["expected_rc"], c["actual_rc"], c["ok"]) for c in cases],
                      "PASS": result["PASS"]}, ensure_ascii=False))
    return 0 if result["PASS"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
