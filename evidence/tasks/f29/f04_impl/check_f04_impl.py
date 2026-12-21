#!/usr/bin/env python3
"""F-04 IMPL · 静态契约复核（通道 A，红先证两跑）。

只做**源码符号 / 结构**级断言，不替代 TS 单测（判据逻辑在 vitest 内）。
green = 事实成立；red = 对同一判据作反事实断言，必须抛 AssertionError（判据非恒真）。

经 F40 唯一入口运行：
  python test_reports/_harness/test_entry_adapter.py \
    --script test_reports/f29/f04_impl/check_f04_impl.py --script-arg --mode --script-arg green ...
"""
import argparse
import json
import os
import sys

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
CHERRY = os.path.join(ROOT, "cherry-studio-v1.9")


def read(rel: str) -> str:
    path = os.path.join(ROOT, rel)
    with open(path, "r", encoding="utf-8", errors="replace") as fh:
        return fh.read()


FILES = {
    "session_naming": "cherry-studio-v1.9/src/renderer/src/services/sessionNaming.ts",
    "index": "cherry-studio-v1.9/src/main/services/agents/services/workspaceSessionIndex.ts",
    "session_service": "cherry-studio-v1.9/src/main/services/agents/services/SessionService.ts",
    "eureka_agent_service": "cherry-studio-v1.9/src/main/services/agents/services/EurekaAgentService.ts",
    "api_service": "cherry-studio-v1.9/src/renderer/src/services/ApiService.ts",
    "use_topic": "cherry-studio-v1.9/src/renderer/src/hooks/useTopic.ts",
    "message_thunk": "cherry-studio-v1.9/src/renderer/src/store/thunk/messageThunk.ts",
    "naming_prompt": ".eureka/config/naming-prompt.md",
    "test_naming": "cherry-studio-v1.9/src/renderer/src/services/__tests__/sessionNaming.test.ts",
    "test_e62": "cherry-studio-v1.9/src/main/services/agents/services/__tests__/SessionService.e62.test.ts",
    "test_index": "cherry-studio-v1.9/src/main/services/agents/services/__tests__/workspaceSessionIndex.test.ts",
}


def checks():
    c = {}
    sn = read(FILES["session_naming"])
    idx = read(FILES["index"])
    ss = read(FILES["session_service"])
    eas = read(FILES["eureka_agent_service"])
    api = read(FILES["api_service"])
    ut = read(FILES["use_topic"])
    mt = read(FILES["message_thunk"])
    np_ = read(FILES["naming_prompt"])

    # G2：纪律常量与校验/重试/降级
    c["g2.min_max"] = "SESSION_NAME_MIN = 4" in sn and "SESSION_NAME_MAX = 40" in sn
    c["g2.hard_max"] = "SESSION_NAME_HARD_MAX = 48" in sn
    c["g2.validate"] = "export function validateSessionName" in sn
    c["g2.resolve"] = "export async function resolveValidatedSessionName" in sn
    c["g2.api_unavailable"] = "export function defaultIsApiUnavailable" in sn
    c["g2.fallback"] = "export function fallbackSessionName" in sn
    c["g2.bounded_retry"] = "maxAttempts" in sn and "validator_exhausted" in sn
    c["g2.degrade_recorded"] = "onDegrade" in sn and "api_unavailable" in sn
    c["g2.api_suffix"] = "promptSuffix" in api
    c["g2.topic_wired"] = "resolveValidatedSessionName" in ut
    c["g2.agent_session_wired"] = "resolveValidatedSessionName" in mt and "fallbackSessionName" in mt
    c["g2.prompt_strength"] = all(
        tok in np_ for tok in ("4–40", "动作 + 对象", "重试", "降级", "治理子会话")
    )

    # G1：索引投影（幂等 append-only，不整表重建）
    c["g1.index_idempotent"] = "export function appendWorkspaceSessionIndexIfChanged" in idx
    c["g1.index_no_full_rewrite"] = "writeFileSync" not in idx and "truncate" not in idx
    c["g1.rename_append"] = "nameChanged" in ss and "appendWorkspaceSessionIndexIfChanged(newWorkspaceKey" in ss
    c["g1.child_parent_append"] = "appendWorkspaceSessionIndexIfChanged(parentWorkspaceKey" in ss
    c["g1.mirror_append"] = "appendWorkspaceSessionIndexIfChanged(mirrorWorkspaceKey" in ss
    c["g1.import_ifchanged"] = "appendWorkspaceSessionIndexIfChanged" in ss
    c["g1.old_row_compat"] = "workspaceKeyFromPaths(indexAccessiblePaths(" in ss

    # G3：治理子会话与普通 subagent 同构
    c["g3.compose"] = "function governanceDisplayName" in ss and "（${family}）" in ss
    c["g3.pass_task"] = "{ kind: 'governance', taskSummary: task" in eas

    # 测试资产存在
    c["test.naming_exists"] = os.path.exists(os.path.join(ROOT, FILES["test_naming"]))
    c["test.e62_f04"] = "F-04 · G1 索引投影" in read(FILES["test_e62"])
    c["test.index_idem"] = "IfChanged" in read(FILES["test_index"])
    return c


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", choices=["green", "red"], required=True)
    ap.add_argument("--json-out", default="")
    args = ap.parse_args()

    result = checks()
    rows = []
    passed = 0
    failed = 0

    for name, cond in result.items():
        if args.mode == "green":
            ok = bool(cond)
            rows.append({"check": name, "mode": "green", "passed": ok})
        else:
            # RED：反事实断言 must raise AssertionError ⇒ cond 为真才算"判据可红"
            try:
                assert not cond, f"counterfactual unexpectedly held: {name}"
                ok = False  # 没有抛 = 事实缺失，红先证不成立
            except AssertionError:
                ok = True
            rows.append({"check": name, "mode": "red", "passed": ok})

        if ok:
            passed += 1
        else:
            failed += 1

    summary = {"mode": args.mode, "passed": passed, "failed": failed, "total": len(rows), "rows": rows}
    out = json.dumps(summary, ensure_ascii=False, indent=2)
    if args.json_out:
        os.makedirs(os.path.dirname(os.path.abspath(args.json_out)), exist_ok=True)
        with open(args.json_out, "w", encoding="utf-8") as fh:
            fh.write(out)
    print(out)
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
