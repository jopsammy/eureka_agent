from __future__ import annotations

import json
import os
from datetime import datetime
from pathlib import Path

ROOT = Path(r"D:\eureka_agent")
TARGETS = [
    ROOT / "public",
    ROOT / ".eureka",
    ROOT / ".trae" / "rules",
    ROOT / "AGENTS.md",
    ROOT / "current-note.md",
    ROOT / "modules" / "模块i_EurekaProkaryon" / "contracts" / "provider_contract.json",
    ROOT / "opencode",
    Path(r"C:\Users\jopsa\AppData\Roaming\CherryStudio"),
]
THRESHOLD = datetime(2026, 12, 16, 15, 50, 0).timestamp()


def fmt(ts: float) -> str:
    return datetime.fromtimestamp(ts).strftime("%Y-%m-%d %H:%M:%S")


out = {}
for p in TARGETS:
    if not p.exists():
        out[str(p)] = {"exists": False}
        continue
    latest = None
    latest_path = None
    recent = []
    count = 0
    if p.is_file():
        st = p.stat()
        out[str(p)] = {"exists": True, "type": "file", "mtime": fmt(st.st_mtime),
                       "size": st.st_size, "recent_count": int(st.st_mtime > THRESHOLD)}
        continue
    for dp, dirs, files in os.walk(p):
        for fn in files:
            fp = os.path.join(dp, fn)
            try:
                st = os.stat(fp)
            except OSError:
                continue
            count += 1
            if latest is None or st.st_mtime > latest:
                latest = st.st_mtime
                latest_path = fp
            if st.st_mtime > THRESHOLD:
                recent.append((fmt(st.st_mtime), fp))
    recent.sort(reverse=True)
    out[str(p)] = {
        "exists": True,
        "type": "dir",
        "file_count": count,
        "latest_mtime": fmt(latest) if latest else None,
        "latest_path": latest_path,
        "recent_count_after_15_50": len(recent),
        "recent_sample": recent[:10],
    }

Path(__file__).with_name("artifact_mtimes_result.json").write_text(
    json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
print(json.dumps(out, ensure_ascii=False, indent=2))
