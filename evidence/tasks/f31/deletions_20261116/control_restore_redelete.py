# -*- coding: utf-8 -*-
"""Control experiment for f31 H1-H5: temporarily restore the 5 cherry files from the
verified snapshot, so the affected-test failure set can be compared WITH files present
(proves the 2 failing assertions are pre-existing stale, not caused by deletion).

Phases:
  restore  : copy snapshots back, verify sha256 == manifest
  redelete : verify sha256 == manifest, then delete, verify absent

Only touches the 5 cherry paths listed in manifest.json (opencode H1 stays deleted).
"""
import hashlib
import io
import json
import os
import sys

ROOT = r"D:\eureka_agent"
EV = os.path.join(ROOT, "test_reports", "f31", "deletions_20261116")
SNAP = os.path.join(EV, "snapshots")
CHERRY_ONLY = (
    "cherry-studio-v1.9/src/renderer/src/pages/home/Messages/PermissionModeDisplay.tsx",
    "cherry-studio-v1.9/src/renderer/src/components/Eureka/EurekaQuickStartButton.tsx",
    "cherry-studio-v1.9/src/renderer/src/pages/home/components/UpdateAppButton.tsx",
    "cherry-studio-v1.9/src/main/services/CodeToolsService.ts",
    "cherry-studio-v1.9/src/main/services/__tests__/CodeToolsService.test.ts",
)


def sha256(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for c in iter(lambda: f.read(1 << 20), b""):
            h.update(c)
    return h.hexdigest()


def main():
    phase = sys.argv[1]
    manifest = json.load(io.open(os.path.join(EV, "manifest.json"), encoding="utf-8"))
    want = {e["path"]: e for e in manifest["entries"]}
    report = {"phase": phase, "items": [], "ok": True}
    for rel in CHERRY_ONLY:
        src = os.path.join(ROOT, rel.replace("/", os.sep))
        snap = os.path.join(SNAP, rel.replace("/", os.sep))
        exp = want[rel]["sha256"]
        if phase == "restore":
            os.makedirs(os.path.dirname(src), exist_ok=True)
            with open(snap, "rb") as a, open(src, "wb") as b:
                b.write(a.read())
            got = sha256(src)
            ok = got == exp
            report["items"].append({"path": rel, "action": "restored", "sha256": got, "match": ok})
        elif phase == "redelete":
            if not os.path.exists(src):
                report["items"].append({"path": rel, "action": "already_absent"})
                continue
            got = sha256(src)
            if got != exp:
                report["items"].append({"path": rel, "action": "refused_hash_mismatch", "sha256": got})
                report["ok"] = False
                continue
            os.remove(src)
            gone = not os.path.exists(src)
            report["items"].append({"path": rel, "action": "deleted", "absent": gone})
            ok = gone
        else:
            print("bad phase")
            return 2
        report["ok"] = report["ok"] and ok
    out = os.path.join(EV, "control_" + phase + ".json")
    with io.open(out, "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=2)
    print(json.dumps(report, ensure_ascii=False))
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
