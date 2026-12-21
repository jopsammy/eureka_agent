# -*- coding: utf-8 -*-
"""Independent verifier for F35 soundscape deliverables (VERIFY-F35).

Re-executes everything from scratch; does not consume any prior self-report.
Outputs a single JSON with per-item PASS/FAIL/UNDECIDABLE plus raw numbers.
"""
from __future__ import annotations

import ast
import base64
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
import time

MODULE = r"D:\eureka_agent\modules\模块15_音景资产"
SCRIPTS = os.path.join(MODULE, "scripts")
SOUNDS = os.path.join(SCRIPTS, "sounds")
AUDIO = os.path.join(MODULE, "assets", "audio")
MANIFEST = os.path.join(AUDIO, "manifest.json")
HTML = os.path.join(MODULE, "REVIEW.html")
PY = sys.executable


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 16), b""):
            h.update(chunk)
    return h.hexdigest().upper()


def sha256_bytes(b):
    return hashlib.sha256(b).hexdigest().upper()


with open(MANIFEST, "r", encoding="utf-8") as f:
    MANIFEST_DATA = json.load(f)
ROWS = MANIFEST_DATA["sounds"]
RESULT = {}
T0 = time.time()

# ------------------------------------------------------------------ A. STRUCTURE
gen_files = sorted(
    fn for fn in os.listdir(SOUNDS)
    if fn.startswith("gen_") and fn.endswith(".py")
)
struct = {"gen_count": len(gen_files), "files": []}
allowed_names = {"SOUND_ID", "INVENTORY_ID", "CLASS", "TARGET_MS", "NOTES"}
scaffolding_names = {"_SCRIPTS_DIR"}  # sys.path helper, not a sound parameter
all_params_ok = True
for fn in gen_files:
    path = os.path.join(SOUNDS, fn)
    src = open(path, "r", encoding="utf-8-sig").read()
    tree = ast.parse(src)
    mod_assign = {}
    imports_build_row = False
    for node in tree.body:
        if isinstance(node, ast.ImportFrom) and node.module == "soundscape_core":
            for a in node.names:
                if a.name == "build_row":
                    imports_build_row = True
        if isinstance(node, ast.Assign):
            for t in node.targets:
                if isinstance(t, ast.Name):
                    try:
                        mod_assign[t.id] = ast.literal_eval(node.value)
                    except Exception:
                        mod_assign[t.id] = "<non-literal>"
    names = set(mod_assign)
    extra = names - allowed_names - scaffolding_names
    missing = allowed_names - names
    scaffolding = sorted(names & scaffolding_names)
    sid = mod_assign.get("SOUND_ID")
    row = next((r for r in ROWS if r["id"] == sid), None)
    matches = None
    if row:
        notes_t = [tuple(n) for n in mod_assign.get("NOTES", [])]
        notes_m = [(n["pitch"], n["ms"], n["gain"], n["synth"], n["envelope"]) for n in row["notes"]]
        matches = (
            mod_assign.get("INVENTORY_ID") == row["inventoryId"]
            and mod_assign.get("CLASS") == row["class"]
            and mod_assign.get("TARGET_MS") == row["durationMs"]
            and notes_t == notes_m
        )
    ok = imports_build_row and not extra and not missing and matches
    all_params_ok = all_params_ok and ok
    struct["files"].append({
        "file": fn, "module_consts": sorted(names), "scaffolding": scaffolding,
        "extra": sorted(extra), "missing": sorted(missing),
        "imports_build_row": imports_build_row,
        "sound_id": sid, "params_match_manifest": matches, "ok": ok,
    })
# assembly driver must not carry per-sound parameter tables
drv_src = open(os.path.join(SCRIPTS, "gen_soundscape.py"), "r", encoding="utf-8-sig").read()
drv_tree = ast.parse(drv_src)
per_sound_leak = []
pitch_tokens = set()
for r in ROWS:
    for n in r["notes"]:
        pitch_tokens.add(n["pitch"])
leaked_pitches = sorted(p for p in pitch_tokens if re.search(r"['\"]%s['\"]" % re.escape(p), drv_src))
if re.search(r"\bNOTES\b", drv_src):
    per_sound_leak.append("contains NOTES token")
if leaked_pitches:
    per_sound_leak.append("contains pitch literals: %s" % leaked_pitches)
# detect any module-level list-of-tuples param table
for node in drv_tree.body:
    if isinstance(node, ast.Assign):
        try:
            val = ast.literal_eval(node.value)
        except Exception:
            continue
        if isinstance(val, (list, tuple)) and val and isinstance(val[0], (list, tuple)):
            per_sound_leak.append("module-level tuple table: %s" % [getattr(t, "id", "?") for t in node.targets])
struct["driver_has_no_per_sound_table"] = (len(per_sound_leak) == 0)
struct["driver_leak_detail"] = per_sound_leak
struct["PASS"] = bool(len(gen_files) == 20 and all_params_ok and struct["driver_has_no_per_sound_table"])
RESULT["A_structure"] = struct

# ---------------------------------------------------------- B2. FULL REBUILD (self-run)
env = dict(os.environ)
full = {"runs": []}
with tempfile.TemporaryDirectory(prefix="f35_indep_full_") as tmp:
    log = os.path.join(tmp, "gen.log")
    p = subprocess.run(
        [PY, os.path.join(SCRIPTS, "gen_soundscape.py"), "--out", tmp],
        capture_output=True, text=True, env=env,
    )
    ok = 0
    mism = []
    for row in ROWS:
        path = os.path.join(tmp, row["asset"])
        actual = sha256_file(path) if os.path.exists(path) else "<missing>"
        if actual == row["sha256"]:
            ok += 1
        else:
            mism.append({"id": row["id"], "expected": row["sha256"], "actual": actual})
    gen_manifest = os.path.join(tmp, "manifest.json")
    manifest_equal = False
    if os.path.exists(gen_manifest):
        manifest_equal = json.load(open(gen_manifest, "r", encoding="utf-8")) == MANIFEST_DATA
    full.update({
        "cmd": [PY, "scripts/gen_soundscape.py", "--out", "<tmp>"],
        "returncode": p.returncode,
        "stdout": p.stdout.strip(),
        "stderr": p.stderr.strip(),
        "sha_match": ok, "total": len(ROWS), "mismatches": mism,
        "regenerated_manifest_equal": manifest_equal,
    })
full["PASS"] = bool(ok == len(ROWS) and manifest_equal and p.returncode == 0)
RESULT["B2_full_rebuild"] = full

# ---------------------------------------------------------- B3. INDEP SINGLES (self-run)
pick = ["madoka_engage", "message_send", "turn_failed", "tool_rejected", "bringup_done"]
singles = {"picked": pick, "runs": []}
all_ok = True
for sid in pick:
    row = next(r for r in ROWS if r["id"] == sid)
    with tempfile.TemporaryDirectory(prefix="f35_indep_one_%s_" % sid) as tmp:
        script = os.path.join(SOUNDS, "gen_%s.py" % sid)
        p = subprocess.run([PY, script, "--out", tmp], capture_output=True, text=True, env=env)
        path = os.path.join(tmp, row["asset"])
        actual = sha256_file(path) if os.path.exists(path) else "<missing>"
        match = actual == row["sha256"]
        all_ok = all_ok and match and p.returncode == 0
        singles["runs"].append({
            "id": sid, "returncode": p.returncode,
            "stdout": p.stdout.strip(), "stderr": p.stderr.strip(),
            "expected": row["sha256"], "actual": actual, "match": match,
        })
singles["PASS"] = all_ok
RESULT["B3_indep_singles"] = singles

# ---------------------------------------------------------- B4 + D. DISK vs MANIFEST
disk = {"rows": [], "mtime": {}}
disk_ok = 0
for row in ROWS:
    path = os.path.join(AUDIO, row["asset"])
    actual = sha256_file(path) if os.path.exists(path) else "<missing>"
    match = actual == row["sha256"]
    disk_ok += 1 if match else 0
    disk["rows"].append({"id": row["id"], "asset": row["asset"], "match": match,
                         "actual": actual, "expected": row["sha256"],
                         "mtime": time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(os.path.getmtime(path)))})
disk["sha_match"] = disk_ok
disk["total"] = len(ROWS)
disk["manifest_mtime"] = time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(os.path.getmtime(MANIFEST)))
disk["manifest_sha"] = sha256_file(MANIFEST)
disk["PASS"] = disk_ok == len(ROWS)
RESULT["B4_D_disk_vs_manifest"] = disk

# ---------------------------------------------------------- C. HTML INTEGRITY
html = {"path": HTML}
if not os.path.exists(HTML):
    html["PASS"] = False
    html["error"] = "missing"
else:
    html["size_bytes"] = os.path.getsize(HTML)
    raw = open(HTML, "rb").read()
    text = raw.decode("utf-8", errors="replace")
    b64_count = text.count("data:audio/wav;base64,")
    audio_tag_count = text.count("<audio")
    payloads = re.findall(r"data:audio/wav;base64,([^\"'\s>]+)", text)
    dec = []
    sha_list = []
    for pl in payloads:
        try:
            b = base64.b64decode(pl, validate=True)
            sha_list.append(sha256_bytes(b))
            dec.append(len(b))
        except Exception as e:
            dec.append("decode_error:%r" % e)
    manifest_sha_set = set(r["sha256"] for r in ROWS)
    got_set = set(s for s in sha_list if isinstance(s, str) and re.fullmatch(r"[0-9A-F]{64}", s))
    intersection = manifest_sha_set & got_set
    missing = sorted(manifest_sha_set - got_set)
    extra = sorted(got_set - manifest_sha_set)
    # card ids
    ids = re.findall(r"data-sound-id=\"([^\"]+)\"", text)
    id_set = set(ids)
    manifest_ids = set(r["id"] for r in ROWS)
    ids_equal = id_set == manifest_ids
    # section markers
    sections = {
        "全局设计理念": ("设计理念" in text),
        "设计细节": ("设计细节" in text),
        "逐音": ("逐音" in text),
        "矩阵": ("矩阵" in text),
        "chatbox": ("chatbox" in text.lower()),
        "W9": ("W9" in text),
        "免责": ("免责" in text or "免责声明" in text),
    }
    # self-contained: external refs
    ext_http = re.findall(r"https?://[^\s\"'<>]+", text)
    ext_script_src = re.findall(r"<script[^>]+src=[\"']([^\"']+)[\"']", text, re.I)
    ext_link_href = re.findall(r"<link[^>]+href=[\"']([^\"']+)[\"']", text, re.I)
    ext_script_src = [s for s in ext_script_src if s.lower().startswith(("http", "//"))]
    ext_link_href = [s for s in ext_link_href if s.lower().startswith(("http", "//"))]
    html.update({
        "b64_count": b64_count, "audio_tag_count": audio_tag_count,
        "payload_count": len(payloads),
        "decoded_len_min": min([d for d in dec if isinstance(d, int)] or [0]),
        "decoded_len_max": max([d for d in dec if isinstance(d, int)] or [0]),
        "sha_match_count": len(intersection), "total": len(ROWS),
        "missing_sha": missing, "extra_sha": extra,
        "card_ids_count": len(ids), "card_ids_equal": ids_equal,
        "missing_ids": sorted(manifest_ids - id_set), "extra_ids": sorted(id_set - manifest_ids),
        "sections": sections, "sections_all": all(sections.values()),
        "external_http_refs": ext_http,
        "external_script_src": ext_script_src, "external_link_href": ext_link_href,
        "self_contained": (len(ext_http) == 0 and len(ext_script_src) == 0 and len(ext_link_href) == 0),
    })
    html["PASS"] = bool(
        b64_count == 20 and len(intersection) == 20 and not missing and not extra
        and ids_equal and html["sections_all"] and html["self_contained"]
    )
RESULT["C_html"] = html

RESULT["elapsed_sec"] = round(time.time() - T0, 2)
RESULT["VERDICTS"] = {k: RESULT[k].get("PASS") for k in
                      ["A_structure", "B2_full_rebuild", "B3_indep_singles",
                       "B4_D_disk_vs_manifest", "C_html"]}
RESULT["ALL_PASS"] = all(v is True for v in RESULT["VERDICTS"].values())

out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "verify_result.json")
with open(out, "w", encoding="utf-8") as f:
    json.dump(RESULT, f, ensure_ascii=False, indent=2)
print(json.dumps(RESULT["VERDICTS"], ensure_ascii=False))
print("ALL_PASS=", RESULT["ALL_PASS"])
print("A gen_count=%d driver_no_table=%s" % (RESULT["A_structure"]["gen_count"], RESULT["A_structure"]["driver_has_no_per_sound_table"]))
print("B2 full sha=%d/%d manifest_equal=%s rc=%d" % (RESULT["B2_full_rebuild"]["sha_match"], RESULT["B2_full_rebuild"]["total"], RESULT["B2_full_rebuild"]["regenerated_manifest_equal"], RESULT["B2_full_rebuild"]["returncode"]))
print("B3 singles ok=%s" % (RESULT["B3_indep_singles"]["PASS"]))
print("B4 disk sha=%d/%d" % (RESULT["B4_D_disk_vs_manifest"]["sha_match"], RESULT["B4_D_disk_vs_manifest"]["total"]))
print("C b64=%d audio_tags=%d sha=%d/20 ids_equal=%s sections_all=%s self_contained=%s size=%d" % (
    RESULT["C_html"].get("b64_count", -1), RESULT["C_html"].get("audio_tag_count", -1),
    RESULT["C_html"].get("sha_match_count", -1), RESULT["C_html"].get("card_ids_equal"),
    RESULT["C_html"].get("sections_all"), RESULT["C_html"].get("self_contained"),
    RESULT["C_html"].get("size_bytes", -1)))
print("wrote", out)
