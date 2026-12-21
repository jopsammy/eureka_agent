# -*- coding: utf-8 -*-
"""Red-first driver for the new sync-backfill exactly-once test (F40 entry).

Oracle under test: test_e28_backfill_sync_publish_exactly_once asserts that the
same-round duplicate B2 signal does not trigger a second synchronous ownership
backfill (len(backfilled) == 1).

Red side (counterfactual): clear the `ownership_republished` guard before the
second B2 event; the mechanism then republishes and `len == 1` must raise
AssertionError (proves the assertion is not constant-true / guard is load-bearing).
Green side: the real guard path must produce exactly one backfilled start.
"""
from __future__ import annotations

import asyncio
import json
import os
import sys

ROOT = r"D:\eureka_agent"
MOD = os.path.join(ROOT, "modules", "模块0_核适配层")
for p in (os.path.join(ROOT, "modules"), MOD):
    if p not in sys.path:
        sys.path.insert(0, p)

import test_u0_governance_consumer as t  # noqa: E402

gov = t.gov


def _run(red: bool) -> list:
    case = t.SubagentEventPublishTestCase("test_e28_backfill_sync_publish_exactly_once")
    case.setUp()
    try:
        gov._STATE["bus_publish_sync_fn"] = case._mock_bus_publish_sync
        suffix = "red" if red else "green"

        async def _scenario() -> list:
            await gov.request_checkpoint_anchor("S2:步1")
            gov.feed_kernel_event(t._kernel_event("session.next.text.ended", "第一步已完成", "evt_%s_a" % suffix))
            if red:
                # 反事实：抹掉恰一次状态（标志 + pending 事件上已补的归属）→ 第二次 B2
                # 会二次补发（证明断言非恒真；恰一次由 flag + 归属回填双因子承载）。
                _entry = gov._PENDING_ANCHORS["S2:步1"]
                _entry["ownership_republished"] = False
                _ev = dict(_entry.get("event") or {})
                _ev.pop("parent_session_id", None)
                _entry["event"] = _ev
            gov.feed_kernel_event(t._kernel_event("session.next.text.ended", "第一步已完成", "evt_%s_b" % suffix))
            return [
                e for _sid, e in case.published
                if e["type"] == "subagent-start" and e.get("parentSessionId") == "ses_mock"
            ]

        return asyncio.run(_scenario())
    finally:
        case.tearDown()


def main() -> int:
    out = {"schema": "f24.d10.sync_exactly_once.redfirst.v1"}
    red_starts = _run(red=True)
    red_raised = False
    red_err = ""
    try:
        assert len(red_starts) == 1, "expected exactly one sync backfill"
    except AssertionError as exc:
        red_raised = True
        red_err = repr(exc)
    out["red"] = {"backfilled": len(red_starts), "expect": "AssertionError", "raised": red_raised, "error": red_err}

    green_starts = _run(red=False)
    green_ok = len(green_starts) == 1
    out["green"] = {"backfilled": len(green_starts), "expect": 1, "ok": green_ok}
    out["pair_ok"] = bool(red_raised and green_ok)
    print(json.dumps(out, ensure_ascii=False))
    return 0 if out["pair_ok"] else 1


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    raise SystemExit(main())
