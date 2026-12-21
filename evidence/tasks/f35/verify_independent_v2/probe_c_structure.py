# -*- coding: utf-8 -*-
"""VERIFY-F35-V2 / C: sounds_v2/gen_*.py count == 22, each holds only its own params + imports core_v2."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re


def sha256_text(t: str) -> str:
    return hashlib.sha256(t.encode("utf-8")).hexdigest().upper()


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--module-dir", default=r"D:\eureka_agent\modules\模块15_音景资产")
    ap.add_argument("--out-json", required=True)
    ap.add_argument("--dump-dir", required=True)
    args = ap.parse_args()

    sdir = os.path.join(args.module_dir, "scripts", "sounds_v2")
    files = sorted(n for n in os.listdir(sdir) if re.fullmatch(r"gen_.+\.py", n))
    os.makedirs(args.dump_dir, exist_ok=True)

    records = []
    bad = []
    for name in files:
        sid = name[len("gen_"):-len(".py")]
        path = os.path.join(sdir, name)
        with open(path, "r", encoding="utf-8") as f:
            text = f.read()
        checks = {
            "filename_matches_sound_id": ('SOUND_ID = "%s"' % sid) in text,
            "imports_core_v2": bool(re.search(r"from\s+soundscape_core_v2\s+import", text)),
            "has_SoundSpec": "SoundSpec(" in text and "SPEC = SoundSpec(" in text,
            "has_generate": "def generate(out_dir" in text,
            "no_direct_numpy": not re.search(r"^\s*import\s+numpy", text, re.M),
            "no_direct_pytheory": not re.search(r"^\s*(import|from)\s+pytheory", text, re.M),
            "no_render_def": "def render" not in text,
            "no_write_pcm": "write_pcm16" not in text,
            "no_build_row_def": not re.search(r"^def\s+build_row", text, re.M),
        }
        m_id = re.search(r'^SOUND_ID = "([^"]+)"', text, re.M)
        m_inv = re.search(r'^INVENTORY_ID = "([^"]+)"', text, re.M)
        m_cls = re.search(r'^CLASS = "([^"]+)"', text, re.M)
        m_ms = re.search(r'^TARGET_MS = (\d+)', text, re.M)
        m_ev = re.search(r'^EVENTS = \[(.*?)^\]', text, re.M | re.S)
        n_events = len(re.findall(r'\(\s*"[A-G]#?\d"', m_ev.group(1))) if m_ev else None
        ok = all(checks.values())
        if not ok:
            bad.append({"file": name, "checks": checks})
        records.append({
            "file": name,
            "id": sid,
            "sound_id": m_id.group(1) if m_id else None,
            "inventory_id": m_inv.group(1) if m_inv else None,
            "class": m_cls.group(1) if m_cls else None,
            "target_ms": int(m_ms.group(1)) if m_ms else None,
            "event_count": n_events,
            "bytes": os.path.getsize(path),
            "sha256": sha256_text(text),
            "checks": checks,
            "ok": ok,
        })

    spot = ["action_success", "question_asked", "root_pacing"]
    dumped = []
    for sid in spot:
        src = os.path.join(sdir, "gen_%s.py" % sid)
        if os.path.exists(src):
            dst = os.path.join(args.dump_dir, "gen_%s.py" % sid)
            with open(src, "r", encoding="utf-8") as f, open(dst, "w", encoding="utf-8") as g:
                g.write(f.read())
            dumped.append(dst)

    result = {
        "probe": "C_structure",
        "sounds_dir": sdir,
        "gen_file_count": len(files),
        "count_is_22": len(files) == 22,
        "all_ok": not bad,
        "bad": bad,
        "records": records,
        "spot_dumped": dumped,
        "PASS": bool(len(files) == 22 and not bad),
    }
    with open(args.out_json, "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=2)
    print(json.dumps({"gen_file_count": len(files), "all_ok": not bad,
                      "bad": bad, "PASS": result["PASS"]}, ensure_ascii=False))
    return 0 if result["PASS"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
