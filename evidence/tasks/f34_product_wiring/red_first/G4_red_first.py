# -*- coding: utf-8 -*-
"""WP-D G4 红先证（两跑制）——exemption grant 判据可红 / 可绿。

跑法：`python test_reports/f34_product_wiring/red_first/G4_red_first.py`
（开发期直接跑；正式复跑由 G6 经 test_entry_adapter.py 承担。）

判据：
- RED：把 consumer 的 exemption 校验还原为「旧 schema 不认识 exemption」，
  GREEN 流程必须抛 AssertionError（证判据非恒真、能红）。
- GREEN：真实实现下 exemption 受理 → allow → 发放 grant → 同命令指纹可消费。
- 附：RED-clamp —— 未发放 grant 时 consume 必须 None（执行侧 clamp 默认墙）。
"""

from __future__ import annotations

import os
import sys
import tempfile
from unittest import mock

_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(
    os.path.abspath(__file__)))))
_MODULES = os.path.join(_ROOT, "modules")
if _MODULES not in sys.path:
    sys.path.insert(0, _MODULES)

import 模块0_核适配层.u0_governance_consumer as gov  # noqa: E402
import 模块0_核适配层.time_wall_grant as twg  # noqa: E402

COMMAND = "python long_task.py"
SESSION = "sess_red"
SUB_ID = "sub_exempt_red"


class _Gateway:
    def __init__(self) -> None:
        self.published = []

    def publish(self, signal: dict) -> None:
        self.published.append(signal)


def _payload() -> dict:
    return {
        "submission_type": "exemption",
        "submission_id": SUB_ID,
        "initiator": "eureka",
        "target": "bash",
        "what": "执行长静默同步命令",
        "why": "数据同步需要约 900s",
        "excluded_alternatives": ["保持默认 300s：否决"],
        "exemption": {"wall": "bash", "command": COMMAND, "timeout_s": 900, "ttl_ms": 600000},
    }


def _fresh_env():
    tmp = tempfile.TemporaryDirectory()
    events = os.path.join(tmp.name, "submission_events.jsonl")
    os.environ[twg.GRANT_PATH_ENV] = os.path.join(tmp.name, "time_wall_grants.json")
    gov.reset_submission_store(events)

    async def _noop(*_a, **_k):
        return None

    gov.configure(stage_id="S3a", homura_mode="real", spawn_fn=_noop,
                  send_prompt_fn=_noop, signal_gateway=_Gateway())
    return tmp


def _green_flow() -> None:
    r = gov.submit_governance(_payload(), session_id=SESSION)
    assert r.get("ok"), "exemption must be accepted (GREEN): %r" % (r.get("message"),)
    res = gov.resolve_submission_decision(SUB_ID, "allow", "批准 900s")
    assert res.get("verdict") == "grant", "grant must be issued after approval: %r" % (res.get("verdict"),)
    digest = twg.command_digest(COMMAND)
    hit = twg.consume_grant(session_id=SESSION, wall=twg.WALL_BASH, command_digest=digest)
    assert hit is not None, "approved command digest must consume (GREEN)"


def _red_clamp() -> None:
    """未发放 grant：consume 必须 None（执行侧 clamp 默认墙）。"""
    digest = twg.command_digest("echo no-grant")
    assert twg.consume_grant(session_id="sess-none", wall=twg.WALL_BASH,
                             command_digest=digest) is None


def main() -> None:
    # --- RED-clamp（执行侧） ---
    tmp = _fresh_env()
    try:
        _red_clamp()
        print("RED-clamp PASS: no grant -> consume None (clamp holds)")
    finally:
        tmp.cleanup()

    # --- RED（consumer 旧行为：schema 拒 exemption） ---
    tmp = _fresh_env()
    try:
        old_error = ["submission_type: 'exemption' is not one of ['contract','anchor','GN-004','advisory']"]
        with mock.patch.object(gov, "_validate_exemption_payload", lambda _p: list(old_error)):
            try:
                _green_flow()
            except AssertionError as exc:
                print("RED PASS (expected AssertionError): %s" % exc)
            else:
                print("RED FAIL: GREEN flow passed under old behavior (criterion constant)")
                raise SystemExit(2)
    finally:
        tmp.cleanup()

    # --- GREEN（新行为） ---
    tmp = _fresh_env()
    try:
        _green_flow()
        print("GREEN PASS: exemption accepted -> allow -> grant -> consume hit")
    finally:
        tmp.cleanup()


if __name__ == "__main__":
    main()


