import json
import re
from pathlib import Path

OUT = Path(r"D:\eureka_agent\cherry-studio-v1.9\out")
REPORT = Path(r"D:\eureka_agent\test_reports\spawn_fix_20261215\verify\grep_evidence.txt")
lines = []


def add(s=""):
    lines.append(s)


# locate AgentPage chunk
agent = None
for p in (OUT / "renderer" / "assets").glob("AgentPage-*.js"):
    if "spawn-instance-button" in p.read_text(encoding="utf-8", errors="replace"):
        agent = p
        break
add(f"AgentPage chunk with spawn-instance-button: {agent}")
if agent:
    txt = agent.read_text(encoding="utf-8", errors="replace")
    idx = txt.find("spawn-instance-button")
    add("--- snippet around spawn-instance-button ---")
    add(txt[max(0, idx - 1800): idx + 600])
    # search gate pattern
    for m in re.finditer(r"prod", txt):
        pass
    for pat in [r"dev\s*=\s*!1", r"prod\s*=\s*!0", r"prod\s*=\s*true", r"dev\s*\|\|\s*!0", r"dev\s*\|\|\s*prod", r"!\s*\(\s*dev\s*\|\|\s*!0\s*\)"]:
        found = re.findall(pat, txt)
        add(f"pattern {pat!r}: {found[:5]}")

main_js = OUT / "main" / "index.js"
add(f"\nout/main/index.js exists={main_js.exists()} size={main_js.stat().st_size if main_js.exists() else None} mtime={main_js.stat().st_mtime if main_js.exists() else None}")
if main_js.exists():
    mt = main_js.read_text(encoding="utf-8", errors="replace")
    for needle in [
        "start_dev_state 报告启动失败",
        "start_dev_state.json",
        "start_dev_state",
        "EUREKA_DEV_USER_DATA",
        "explicitDevUserData",
        "resolveDataRoot(\"user_data\"",
        "isStartDevStateFresh",
    ]:
        idx = mt.find(needle)
        add(f"\n### needle={needle!r} found={idx >= 0} idx={idx}")
        if idx >= 0:
            add(mt[max(0, idx - 700): idx + 700])

REPORT.write_text("\n".join(lines), encoding="utf-8")
print("wrote", REPORT, "bytes", REPORT.stat().st_size)
