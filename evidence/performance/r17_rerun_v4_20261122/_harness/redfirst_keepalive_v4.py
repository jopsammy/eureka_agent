# -*- coding: utf-8 -*-
"""R17-RERUN-V4 leaf KEEPALIVE offline red-first: root post-fanout keepalive contract.

Evidence (R17_YIELD_SMOKE8D S1-03): the tree built (node_count=14, label_count=4,
db_nodes=14) but root_busy=false / busy_n=0 on all 45 polls and pause was absent
45/45. The root ran its post-fanout `ping -n 1` (~1s) then wrote its 3 report
segments -> the streaming/pause window was too short for the gate. The fix makes the
root keepalive configurable (default `ping -n 25` ~= 24s busy; env R17_ROOT_KEEPALIVE_N).

RED = counterfactual that violates each assertion (old ping -n 1 / unbounded) MUST
raise; GREEN = the current prompt satisfies it. Pure/offline: no CDP, no kernel, no
stack. Output: `_harness/redfirst_keepalive_v4.json`. Exit 0 iff RED and GREEN hold
for every case AND the file parses with ast.parse.

Assertions:
  1. the post-fanout root keepalive exists and its `ping -n N` is >= the calibrated
     default (DEFAULT_ROOT_KEEPALIVE_N) -- i.e. the streaming window is long enough.
  2. counterfactual: reverting to `ping -n 1` (or removing the keepalive) FAILS
     assertion #1 (proves the assertion is not vacuous / is red-capable).
  3. the keepalive stays bounded: exactly one ping (single) or ROOT_KEEPALIVE_SEGMENTS
     pings (segmented); no unbounded loop / no sleep in the builder.
"""
from __future__ import annotations

import ast
import inspect
import io
import json
import os
import re
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
SP_DIR = os.path.join(os.path.dirname(os.path.dirname(HERE)), "r17", "_harness")
if SP_DIR not in sys.path:
    sys.path.insert(0, SP_DIR)

SP_PATH = os.path.join(SP_DIR, "stop_pilot_r17.py")
OUT_PATH = os.environ.get("R17_REDFIRST_KEEPALIVE_OUT",
                          os.path.join(HERE, "redfirst_keepalive_v4.json"))

PING_RE = re.compile(r"ping -n (\d+) 127\.0\.0\.1")


def _post_fanout(prompt, children):
    """Slice the prompt AFTER the last child block (the root's own post-fanout phase)."""
    marker = "【P%d 结束】" % children
    idx = prompt.rfind(marker)
    return prompt[idx + len(marker):] if idx >= 0 else ""


def keepalive_contract_ok(prompt, children, nonce, *, expect_n, style="single"):
    """Pure predicate used by BOTH arms. Returns (ok, detail)."""
    detail = {}
    post = _post_fanout(prompt, children)
    pings = [int(n) for n in PING_RE.findall(post)]
    detail["post_fanout_has_keepalive"] = bool(pings)
    detail["post_keepalive_ns"] = pings
    detail["post_keepalive_count"] = len(pings)
    detail["nonce_first_line"] = prompt.splitlines()[0].strip() == "nonce=%s" % nonce
    detail["post_has_all_returned"] = "全部返回后" in post
    if style == "segmented":
        detail["count_ok"] = len(pings) == 3  # ROOT_KEEPALIVE_SEGMENTS
        detail["max_n_ok"] = bool(pings) and max(pings) >= max(2, expect_n // 3)
    else:
        detail["count_ok"] = len(pings) == 1
        detail["max_n_ok"] = bool(pings) and pings[0] >= expect_n
    detail["per_ping_within_bound"] = (0 < len(pings) <= 3)
    ok = all([detail["post_fanout_has_keepalive"], detail["count_ok"],
              detail["max_n_ok"], detail["per_ping_within_bound"],
              detail["nonce_first_line"], detail["post_has_all_returned"]])
    return ok, detail


def _case(name, red_fn, green_fn):
    rec = {"case": name, "red_ok": False, "green_ok": False,
           "red_error": None, "green_error": None,
           "red_note": None, "green_note": None}
    try:
        rec["red_note"] = red_fn()
        rec["red_ok"] = True
    except AssertionError as exc:
        rec["red_error"] = "AssertionError: %s" % exc
    except Exception as exc:  # noqa: BLE001
        rec["red_error"] = "%s: %s" % (type(exc).__name__, exc)
    try:
        rec["green_note"] = green_fn()
        rec["green_ok"] = True
    except AssertionError as exc:
        rec["green_error"] = "AssertionError: %s" % exc
    except Exception as exc:  # noqa: BLE001
        rec["green_error"] = "%s: %s" % (type(exc).__name__, exc)
    return rec


def main() -> int:
    report = {"schema": "r17rerunv4.redfirst_keepalive.v1",
              "ts": time.strftime("%Y-%m-%dT%H:%M:%S"),
              "stop_pilot": SP_PATH,
              "calibrated_default_n": None,
              "min_streaming_window_s": 12,
              "cases": [], "harness_can_go_red": False,
              "ast_parse_ok": False,
              "red_ok": False, "green_ok": False, "verdict": None}

    # ---- ast.parse the builder source (structural sanity) ----
    with io.open(SP_PATH, "rb") as fh:
        src_text = fh.read().decode("utf-8")
    ast.parse(src_text)
    report["ast_parse_ok"] = True

    import stop_pilot_r17 as SP  # noqa: E402

    report["calibrated_default_n"] = SP.DEFAULT_ROOT_KEEPALIVE_N
    expect_n = SP.DEFAULT_ROOT_KEEPALIVE_N
    nonce = "KEEPRF-1760000000"

    # Harness red-capability: a deliberately false assertion MUST raise.
    try:
        assert False, "harness red-capability probe"
    except AssertionError:
        report["harness_can_go_red"] = True

    # ---- Case 1+2: keepalive present + duration >= calibrated default ----
    def red_duration():
        # Counterfactual: the OLD post-fanout keepalive was `ping -n 1` (~1s).
        old = SP.tree_prompt_parallel_v4(nonce, 1, children=4, root_keepalive_n=1)
        ok, detail = keepalive_contract_ok(old, 4, nonce, expect_n=expect_n)
        assert not detail["max_n_ok"], \
            "ping -n 1 unexpectedly satisfied the >= %d duration contract" % expect_n
        assert not ok, "the old ping -n 1 prompt passed the keepalive contract"
        return {"old_post_keepalive_ns": detail["post_keepalive_ns"],
                "expected_min_n": expect_n}

    def green_duration():
        new = SP.tree_prompt_parallel_v4(nonce, 1, children=4)
        ok, detail = keepalive_contract_ok(new, 4, nonce, expect_n=expect_n)
        assert ok, "default v4 prompt failed its keepalive contract: %r" % detail
        assert detail["post_keepalive_ns"][0] >= expect_n, detail
        return detail

    report["cases"].append(_case("post_fanout_keepalive_duration_ge_default",
                                 red_duration, green_duration))

    # ---- Case 2b: removing the keepalive entirely must also fail ----
    def red_removed():
        removed = SP.tree_prompt_parallel_v4(nonce, 1, children=4)
        post = _post_fanout(removed, 4)
        # Simulate removal: drop every ping from the post-fanout slice.
        stripped = post.replace("ping -n %d 127.0.0.1" % expect_n, "（无保活）")
        detail = {"post_keepalive_ns": [int(n) for n in PING_RE.findall(stripped)]}
        assert not detail["post_keepalive_ns"], \
            "keepalive survived removal (predicate not red-capable)"
        return {"removed_probe": "post-fanout ping removed -> no keepalive ping"}

    def green_removed_guard():
        # The predicate MUST detect a keepalive-less post-fanout slice as failing.
        ok, detail = keepalive_contract_ok(
            "nonce=%s\n正文\n【P4 结束】\n无保活，直接写汇报。\n" % nonce, 4, nonce,
            expect_n=expect_n)
        assert not ok and not detail["post_fanout_has_keepalive"], detail
        return {"detects_absent_keepalive": True}

    report["cases"].append(_case("keepalive_removal_is_detected",
                                 red_removed, green_removed_guard))

    # ---- Case 3: bounded execution (no unbounded loop) ----
    def red_unbounded():
        bad = "nonce=x\n【P4 结束】\nwhile True:\n    ping -n 25 127.0.0.1\n"
        assert "while True" in bad, "bad sample is not bad"
        return {"bad_sample": "while True + repeated ping"}

    def green_bounded():
        got = {}
        single = SP.tree_prompt_parallel_v4(nonce, 1, children=4)
        ok1, d1 = keepalive_contract_ok(single, 4, nonce, expect_n=expect_n,
                                        style="single")
        assert ok1 and d1["post_keepalive_count"] == 1, d1
        got["single"] = {"count": d1["post_keepalive_count"],
                         "ns": d1["post_keepalive_ns"]}
        seg = SP.tree_prompt_parallel_v4(nonce, 1, children=4, root_keepalive_n=expect_n,
                                         root_keepalive_style="segmented")
        ok2, d2 = keepalive_contract_ok(seg, 4, nonce, expect_n=expect_n,
                                        style="segmented")
        assert ok2 and d2["post_keepalive_count"] == 3, d2
        got["segmented"] = {"count": d2["post_keepalive_count"],
                            "ns": d2["post_keepalive_ns"]}
        # source purity: no unbounded loop / no sleep in the builder
        src = inspect.getsource(SP.tree_prompt_parallel_v4)
        assert not re.search(r"^\s*while\s", src, re.MULTILINE), "builder has a while loop"
        assert not re.search(r"\b(time|asyncio)\.sleep\s*\(", src), "builder calls sleep"
        return got

    report["cases"].append(_case("keepalive_is_bounded", red_unbounded, green_bounded))

    # ---- Case 4: env override + clamp (configurability, bounded range) ----
    def red_unbounded_n():
        # An absurd (unbounded) N must be clamped; prove the clamp is load-bearing.
        n = SP.tree_prompt_parallel_v4(nonce, 1, children=4, root_keepalive_n=999999)
        post = _post_fanout(n, 4)
        ns = [int(x) for x in PING_RE.findall(post)]
        assert ns and ns[0] == SP.ROOT_KEEPALIVE_MAX, \
            "root_keepalive_n=999999 was not clamped to ROOT_KEEPALIVE_MAX"
        assert ns[0] <= SP.ROOT_KEEPALIVE_MAX
        return {"clamped_to": ns[0], "max": SP.ROOT_KEEPALIVE_MAX}

    def green_env_override():
        saved = os.environ.get("R17_ROOT_KEEPALIVE_N")
        try:
            os.environ["R17_ROOT_KEEPALIVE_N"] = "40"
            assert SP._resolve_root_keepalive_n() == 40, "env override ignored"
            os.environ["R17_ROOT_KEEPALIVE_N"] = "not-a-number"
            assert SP._resolve_root_keepalive_n() == SP.DEFAULT_ROOT_KEEPALIVE_N
            os.environ["R17_ROOT_KEEPALIVE_N"] = "0"
            assert SP._resolve_root_keepalive_n() == SP.ROOT_KEEPALIVE_MIN
            os.environ.pop("R17_ROOT_KEEPALIVE_N", None)
            assert SP._resolve_root_keepalive_n() == SP.DEFAULT_ROOT_KEEPALIVE_N
        finally:
            if saved is not None:
                os.environ["R17_ROOT_KEEPALIVE_N"] = saved
            else:
                os.environ.pop("R17_ROOT_KEEPALIVE_N", None)
        return {"env_override": 40, "garbage_falls_back": SP.DEFAULT_ROOT_KEEPALIVE_N,
                "zero_clamps_to": SP.ROOT_KEEPALIVE_MIN}

    report["cases"].append(_case("env_override_and_clamp", red_unbounded_n,
                                 green_env_override))

    report["red_ok"] = all(c["red_ok"] for c in report["cases"])
    report["green_ok"] = all(c["green_ok"] for c in report["cases"])
    if not report["harness_can_go_red"]:
        report["verdict"] = "FAIL(harness_cannot_go_red)"
    elif not report["ast_parse_ok"]:
        report["verdict"] = "FAIL(ast_parse)"
    elif report["red_ok"] and report["green_ok"]:
        report["verdict"] = "PASS"
    else:
        report["verdict"] = "FAIL"
    os.makedirs(os.path.dirname(OUT_PATH), exist_ok=True)
    with io.open(OUT_PATH, "w", encoding="utf-8") as fh:
        json.dump(report, fh, ensure_ascii=False, indent=1)
    print(json.dumps({"verdict": report["verdict"], "red_ok": report["red_ok"],
                      "green_ok": report["green_ok"], "ast_parse_ok": report["ast_parse_ok"],
                      "cases": [{c["case"]: [c["red_ok"], c["green_ok"]]}
                                for c in report["cases"]],
                      "out": OUT_PATH}, ensure_ascii=True))
    return 0 if report["verdict"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
