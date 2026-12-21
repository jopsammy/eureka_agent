# -*- coding: utf-8 -*-
"""C-04 verification: module15 soundscape assets + catalog wiring (static, no live)."""
import hashlib
import io
import json
import os
import re
import sys
import time

ROOT = r"D:\eureka_agent"
MOD = os.path.join(ROOT, "modules", "模块15_音景资产")
CHERRY = os.path.join(ROOT, "cherry-studio-v1.9")
CATALOG = os.path.join(CHERRY, "src/renderer/src/services/soundscape/catalog.ts")
OUT = os.path.join(ROOT, "test_reports", "f31", "f31a_removal_batch2", "verify_c04")

checks = []


def add(name, ok, detail):
    checks.append({"name": name, "ok": bool(ok), "detail": detail})


def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for c in iter(lambda: f.read(65536), b""):
            h.update(c)
    return h.hexdigest().upper()


def main():
    os.makedirs(OUT, exist_ok=True)
    audio = os.path.join(MOD, "assets", "audio")
    mpath = os.path.join(audio, "manifest.json")

    add("module15:dir-exists", os.path.isdir(MOD), MOD)
    for rel in ["README.md", "DESIGN_PHILOSOPHY.md", "THIRD_PARTY_NOTICES.md",
                "requirements.txt", "manifest.json", "scripts/gen_soundscape.py"]:
        p = os.path.join(MOD, rel)
        add("module15:file:" + rel, os.path.exists(p), p[len(MOD) + 1:])

    # cherry copy removed
    add("cherry:old-asset-dir-removed", not os.path.exists(os.path.join(CHERRY, "src/renderer/src/assets/audio/f35")), "gone")
    add("cherry:generator-moved", not os.path.exists(os.path.join(CHERRY, "scripts/f35/gen_soundscape.py")), "gone")

    # manifest + sha integrity (audio semantics unchanged)
    m = json.load(io.open(mpath, encoding="utf-8"))
    add("manifest:count-20", m.get("count") == 20, "count=%r" % m.get("count"))
    add("manifest:20-entries", len(m.get("sounds", [])) == 20, "entries=%d" % len(m.get("sounds", [])))
    bad = []
    wavs = sorted(f for f in os.listdir(audio) if f.endswith(".wav"))
    add("assets:20-wav", len(wavs) == 20, "wavs=%d" % len(wavs))
    for s in m["sounds"]:
        p = os.path.join(audio, s["asset"])
        if not os.path.exists(p):
            bad.append(s["asset"] + ":missing")
            continue
        if sha(p) != s["sha256"].upper():
            bad.append(s["asset"] + ":sha-mismatch")
    add("assets:sha256-matches-manifest", not bad, "bad=%r" % bad[:5])
    # root manifest identical
    add("manifest:root-copy-identical", sha(os.path.join(MOD, "manifest.json")) == sha(mpath), "sha equal")

    # catalog wiring resolves into module15
    cat = io.open(CATALOG, encoding="utf-8").read()
    specs = re.findall(r"from '([^']*\.wav\?url)'", cat)
    add("catalog:20-static-imports", len(specs) == 20, "imports=%d" % len(specs))
    unresolved = []
    catdir = os.path.dirname(CATALOG)
    for sp in specs:
        rel = sp[len("../../"):] if sp.startswith("../../") else sp
        target = os.path.normpath(os.path.join(catdir, sp.replace("?url", "")))
        if not os.path.exists(target):
            unresolved.append((sp, target))
    add("catalog:imports-resolve", not unresolved, "unresolved=%r" % unresolved[:3])
    add("catalog:points-to-module15", all("模块15_音景资产" in sp for sp in specs), "all module15")
    add("catalog:no-old-f35-dir-ref", "../../assets/audio/f35/" not in cat, "old ref absent")

    all_ok = all(c["ok"] for c in checks)
    result = {"generated_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"), "all_ok": all_ok, "checks": checks}
    with io.open(os.path.join(OUT, "summary.json"), "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=1)
    with io.open(os.path.join(OUT, "checks.txt"), "w", encoding="utf-8") as f:
        for c in checks:
            f.write("[%s] %s :: %s\n" % ("PASS" if c["ok"] else "FAIL", c["name"], c["detail"]))
    print(json.dumps(result, ensure_ascii=False, indent=1)[:4000])
    return 0 if all_ok else 1


if __name__ == "__main__":
    sys.exit(main())
