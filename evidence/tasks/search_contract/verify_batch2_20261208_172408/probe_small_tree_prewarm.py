"""独立小树探针（R4b 复核③）：不复用作者测试，独立验证『预热后首查 source=manifest』。

流程：临时小树 → warm_manifest → 等就绪 → dispatch glob → 断言 source=manifest / FOUND / scanned==0。
代码级时间墙（deadline=10s）+ 清理临时索引。无窗、无共享栈、只读产品代码。
"""
from __future__ import annotations

import os
import sys
import tempfile
import time
from pathlib import Path
from types import SimpleNamespace

SESSION = r"D:\eureka_agent\modules\模块i_EurekaProkaryon\session"
AEP = r"D:\eureka_agent\modules\模块i_EurekaProkaryon\aep"
for p in (SESSION, AEP):
    if p not in sys.path:
        sys.path.insert(0, p)

import builtin_tools as bt  # noqa: E402
import search_manifest as sm  # noqa: E402

DEADLINE_S = 10.0
result = {"verdict": "UNDECIDABLE", "reason": ""}

with tempfile.TemporaryDirectory() as tmp:
    tmp = Path(tmp)
    os.environ["EUREKA_INDEX_DIR"] = str(tmp / "idx")
    os.environ.pop("EUREKA_SEARCH_MANIFEST", None)
    os.environ.pop("EUREKA_SEARCH_PREWARM", None)
    sm._reset_failure_state()

    root = tmp / "ws"
    root.mkdir()
    for i in range(6):
        (root / f"a{i}.txt").write_text("needle\n", encoding="utf-8")

    bt.REPO_ROOT = str(root)
    exclude = tuple(bt._search_exclude_names())

    scheduled = sm.warm_manifest(root, exclude=exclude)
    result["warm_scheduled"] = scheduled

    deadline = time.monotonic() + DEADLINE_S
    ready = False
    while time.monotonic() < deadline:
        if sm.query_paths_nonblocking(str(root), exclude=exclude)["available"]:
            ready = True
            break
        time.sleep(0.05)
    result["manifest_ready"] = ready
    if not ready:
        result["reason"] = "manifest 未在 deadline 内就绪"
    else:
        r = bt.dispatch_tool(
            "glob", {"pattern": "**/*.txt", "path": "."},
            context={"session": SimpleNamespace(agent="eureka")})
        c = r.get("content", {})
        result["glob_source"] = c.get("source")
        result["glob_state"] = c.get("state")
        result["glob_scanned"] = (c.get("coverage") or {}).get("scanned")
        ok = (scheduled is True and c.get("source") == "manifest"
              and c.get("state") == "FOUND"
              and (c.get("coverage") or {}).get("scanned") == 0)
        result["verdict"] = "PASS" if ok else "FAIL"

print(result)
sys.exit(0 if result["verdict"] == "PASS" else 1)
