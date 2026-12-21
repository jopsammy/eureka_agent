# -*- coding: utf-8 -*-
"""E2 blind re-derivation probes for CS-15 / OB-31 / OB-32 / OB-33 (read-only).

Each subject has a RED side (the stale judgement as registered: expects the old
defect/construct to still be present -> AssertionError on current source) and a
GREEN side (the corrected judgement on current source -> pass). Run both to prove
the judge is discriminating (two-run red-first proof).

Usage:
  python judge_probes.py cs15-red|cs15-green
  python judge_probes.py ob31-window|ob31-fixed
  python judge_probes.py ob32-window|ob32-fixed
  python judge_probes.py ob33-window|ob33-fixed
"""
import re
import sys

ROOT = r"d:\eureka_agent"
TIMING = ROOT + r"\modules\模块0_核适配层\test_u0_timing.py"
BRIDGE = ROOT + r"\modules\模块0_核适配层\u0_http_bridge.py"
TREE = ROOT + r"\modules\模块8_IDE协同面\src\IdeFileTree.tsx"
U6 = ROOT + r"\cherry-studio-v1.9\src\renderer\src\pages\agents\components\u6\U6AdjudicationCenter.tsx"
CHAT = ROOT + r"\cherry-studio-v1.9\src\renderer\src\pages\agents\AgentChat.tsx"
KERNEL = ROOT + r"\cherry-studio-v1.9\src\main\services\OpenCodeKernelManager.ts"
TOOL = ROOT + r"\.opencode\tool\governance_submit.ts"


def lines(path):
    with open(path, "r", encoding="utf-8", errors="replace") as f:
        return f.read().split("\n")


def window(path, a, b):
    ls = lines(path)
    return "\n".join(ls[a - 1:min(b, len(ls))])


def find_line(path, pattern):
    rx = re.compile(pattern)
    for i, s in enumerate(lines(path), 1):
        if rx.search(s):
            return i
    return None


def require(cond, msg):
    assert cond, msg


def cs15_red():
    body = window(TIMING, 373, 387)
    require("_reject_if_madoka_off" in body,
            "RED: fake host 373-387 should (per stale fixture) carry _reject_if_madoka_off")


def cs15_green():
    handler_call = find_line(BRIDGE, r"self\._reject_if_madoka_off\(\"u0-bridge-spawn\"\)")
    method_def = find_line(BRIDGE, r"def _reject_if_madoka_off\(self")
    require(handler_call is not None, "GREEN: handler must call _reject_if_madoka_off")
    require(method_def is not None, "GREEN: product class must define _reject_if_madoka_off")
    fake_a = window(TIMING, 297, 311)
    fake_b = window(TIMING, 373, 387)
    require("_reject_if_madoka_off" not in fake_a, "GREEN: TestT12 fake host lacks the interface")
    require("_reject_if_madoka_off" not in fake_b, "GREEN: S3b fake host lacks the interface")
    print("OK cs15-green handler_call=%d method_def=%d fixtures_missing=%s"
          % (handler_call, method_def, [297, 373]))


def ob31_window():
    body = window(TREE, 62, 76)
    require("startsWith" in body and "replace(/" in body,
            "RED: OB-31 window 62-76 should (per stale anchor) hold strict-prefix construct")


def ob31_fixed():
    norm = find_line(TREE, r"path\.replace\(/\\\\/g, '/'\)")
    lower = find_line(TREE, r"normalizeIdeRefPath\(path\)\.toLowerCase\(\)")
    chain = find_line(TREE, r"export function ideTreeAncestorChain")
    require(norm is not None, "GREEN: backslash normalisation present")
    require(lower is not None, "GREEN: drive-letter case-insensitive match present")
    require(chain is not None, "GREEN: ancestor chain builder present")
    print("OK ob31-fixed norm=%d lower=%d chain=%d" % (norm, lower, chain))


def ob32_window():
    body = window(U6, 300, 339)
    require("sessionId" in body or "useAppSelector" in body,
            "RED: OB-32 window 300-339 should (per stale anchor) hold global selector / no session dim")


def ob32_fixed():
    prop = find_line(U6, r"export function U6AdjudicationCenter\(\{ sessionId \}")
    filt = find_line(U6, r"channel_session_id === sessionId")
    store = find_line(U6, r"centerLevelBySessionId")
    chat = find_line(CHAT, r"<U6AdjudicationCenter sessionId=\{activeSessionId\} />")
    require(prop is not None, "GREEN: sessionId prop present")
    require(filt is not None, "GREEN: per-session filter present")
    require(store is not None, "GREEN: per-session level store present")
    require(chat is not None, "GREEN: AgentChat passes sessionId")
    print("OK ob32-fixed prop=%d filter=%d store=%d agentchat=%d" % (prop, filt, store, chat))


def ob33_window():
    body = window(KERNEL, 207, 238)
    require(("enum" in body) or ("submission_type" in body) or ("advisory" in body),
            "RED: OB-33 window 207-238 should (per stale anchor) hold the tool enum / three-family list")


def ob33_fixed():
    enum = find_line(TOOL, r'\.enum\(\["contract", "anchor", "GN-004", "advisory"\]\)')
    payload = find_line(TOOL, r"const ADVISORY_PAYLOAD")
    skip = find_line(TOOL, r"skip_human_review")
    prompt = find_line(KERNEL, r"advisory 上交")
    require(enum is not None, "GREEN: repo governance tool enum includes advisory")
    require(payload is not None, "GREEN: advisory payload defined")
    require(skip is not None, "GREEN: skip_human_review field defined")
    require(prompt is not None, "GREEN: kernel prompt text includes advisory guidance")
    print("OK ob33-fixed enum=%d payload=%d skip=%d prompt=%d" % (enum, payload, skip, prompt))


MODES = {
    "cs15-red": cs15_red, "cs15-green": cs15_green,
    "ob31-window": ob31_window, "ob31-fixed": ob31_fixed,
    "ob32-window": ob32_window, "ob32-fixed": ob32_fixed,
    "ob33-window": ob33_window, "ob33-fixed": ob33_fixed,
}


def main():
    if len(sys.argv) != 2 or sys.argv[1] not in MODES:
        print("usage: judge_probes.py <%s>" % "|".join(sorted(MODES)))
        return 2
    MODES[sys.argv[1]]()
    return 0


if __name__ == "__main__":
    sys.exit(main())
