#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v4 red-first two-run proof (W58-A leaf A2): >=3 RED/GREEN pairs.

Each pair has:
  * RED   -- a counterfactual assertion that MUST raise ``AssertionError``
             (proves the criterion can fail / is not always-true);
  * GREEN -- the positive assertion that MUST pass.

Pairs
-----
A. RED ``cv_max_over_f(10) >= 2.3`` (r=10 spike cannot reach CV 2.3);
   GREEN ``cv_two_point(0.01, 50) >= 3`` (r=50 @ 1% does).
B. RED ``cv_max_over_f(30) >= 3`` (r=30 max ~2.65 < 3);
   GREEN ``cv_two_point(f*, 30) >= 2.6`` (true argmax f* = 1/31 -> 2.647).
   NOTE: the SPEC's "f~1.2%" beside +-2.65 is a mislabel; at f=0.012 the CV is
   2.3425 (<2.6). The GREEN uses the true argmax so the assertion is valid; both
   values are recorded in the result JSON.
C. RED ``cv_max_over_f(50) > 6`` (r=50 spike cannot exceed CV 6);
   GREEN ``empirical spike r=200 @ f=3/1600 >= 6`` (6.27 -> CV=6 reachable).
D. RED ``v_of("50x") == 1.0``; GREEN ``v_of("50x") == 50.0`` (value axis).

Writes ``a2_redgreen_result.json`` + ``RED.log`` + ``GREEN.log``.
Instrument only: no §6 measurement, no product red/green. Claim: model-conditional.
"""

from __future__ import annotations

import argparse
import datetime as _dt
import json
import os
import sys
import threading
import time
import traceback
from typing import Any

# ---------------------------------------------------------------------------
# path bootstrap
# ---------------------------------------------------------------------------
def _bootstrap_workspace() -> str:
    here = os.path.dirname(os.path.abspath(__file__))
    ws = os.path.abspath(os.path.join(here, "..", "..", "..", "..", ".."))
    if ws not in sys.path:
        sys.path.insert(0, ws)
    return ws


WORKSPACE = _bootstrap_workspace()

try:
    from modules.模块14_崔判官系统.bench.f38b.v4 import cv_map, risk_family, value_axis  # type: ignore
    IMPORT_MODE = "package"
except Exception:  # noqa: BLE001
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import cv_map  # type: ignore
    import risk_family  # type: ignore
    import value_axis  # type: ignore
    IMPORT_MODE = "sibling"

SEED_DEFAULT = 20261128
WATCHDOG_S = 240.0
RSS_LIMIT_MB = 1024.0


def _rss_mb() -> float:
    try:
        import psutil  # type: ignore
        return float(psutil.Process(os.getpid()).memory_info().rss) / 1.0e6
    except Exception:  # noqa: BLE001
        return float("nan")


class Watchdog:
    def __init__(self, limit_s: float, out_dir: str):
        self.limit_s = float(limit_s)
        self.out_dir = out_dir
        self.fired = False
        self._stop = threading.Event()
        self._thread: threading.Thread | None = None

    def start(self) -> None:
        def _run() -> None:
            if self._stop.wait(self.limit_s):
                return
            self.fired = True
            try:
                os.makedirs(self.out_dir, exist_ok=True)
                with open(os.path.join(self.out_dir, "a2_redgreen_watchdog.json"),
                          "w", encoding="utf-8") as fh:
                    json.dump({"status": "UNDECIDABLE", "reason": "watchdog_timeout",
                               "limit_s": self.limit_s, "rss_mb_last": _rss_mb()},
                              fh, ensure_ascii=False, indent=2)
            finally:
                os._exit(124)

        self._thread = threading.Thread(target=_run, daemon=True)
        self._thread.start()

    def stop(self) -> None:
        self._stop.set()


class Deadline:
    def __init__(self, limit_s: float):
        self.t0 = time.monotonic()
        self.limit_s = float(limit_s)

    def check(self) -> None:
        if time.monotonic() - self.t0 > self.limit_s:
            raise TimeoutError("redgreen deadline exceeded (%.0fs)" % self.limit_s)


def _write_json(path: str, payload: Any) -> None:
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        json.dump(payload, fh, ensure_ascii=False, indent=2)
        fh.write("\n")


# ---------------------------------------------------------------------------
# harness
# ---------------------------------------------------------------------------
class RedGreenHarness:
    def __init__(self, deadline_s: float):
        self.t0 = time.monotonic()
        self.deadline_s = deadline_s
        self.results: list[dict[str, Any]] = []
        self.red_lines: list[str] = []
        self.green_lines: list[str] = []

    def pair(self, name: str, red_fn, green_fn, recompute_cmd: str,
             note: str = "") -> dict[str, Any]:
        if time.monotonic() - self.t0 > self.deadline_s:
            raise TimeoutError("redgreen deadline exceeded (%.0fs)" % self.deadline_s)

        green_passed = False
        green_val: Any = None
        green_err: str | None = None
        try:
            green_val = green_fn()
            green_passed = True
        except AssertionError as exc:
            green_err = "green raised AssertionError: %s" % (exc,)
        except Exception as exc:  # noqa: BLE001
            green_err = "green raised non-AssertionError %r" % (exc,)

        red_raised = False
        red_msg: str | None = None
        try:
            red_fn()
        except AssertionError as exc:
            red_raised = True
            red_msg = str(exc)
        except Exception as exc:  # noqa: BLE001
            red_msg = "red raised non-AssertionError %r" % (exc,)
            red_raised = False

        pair_ok = bool(green_passed and red_raised)
        rec = {
            "name": name,
            "green_pass": green_passed,
            "green_value": green_val,
            "red_raised_assertion": red_raised,
            "red_assertion_message": red_msg,
            "pair_ok": pair_ok,
            "recompute_cmd": recompute_cmd,
            "note": note,
        }
        if not green_passed:
            rec["green_error"] = green_err
        self.results.append(rec)

        self.red_lines.append("[RED  ] %s :: raised=%s :: %s"
                              % (name, red_raised, red_msg))
        self.green_lines.append("[GREEN] %s :: passed=%s :: value=%s%s"
                               % (name, green_passed, green_val,
                                  "" if green_passed else " err=%s" % green_err))
        return rec

    def all_ok(self) -> bool:
        return all(r["pair_ok"] for r in self.results)

    def dump(self) -> dict[str, Any]:
        return {
            "n_pairs": len(self.results),
            "all_pairs_ok": self.all_ok(),
            "results": self.results,
        }


# ---------------------------------------------------------------------------
# the pairs
# ---------------------------------------------------------------------------
def _build_pairs(h: RedGreenHarness, seed: int) -> None:
    # ---- pair A -----------------------------------------------------------
    def a_red():
        mx, _f = cv_map.cv_max_over_f(10.0)
        assert mx >= 2.3, "COUNTERFACTUAL: r=10 spike reaches CV 2.3 (actual max %.4f)" % mx

    def a_green():
        cv = cv_map.cv_two_point(0.01, 50.0)
        assert cv >= 3.0, "r=50 f=1%% must give CV>=3 (got %.4f)" % cv
        return round(cv, 6)

    h.pair(
        "A_r10_cannot_reach_2p3__r50_f1pct_reaches_3",
        a_red, a_green,
        recompute_cmd='python -c "import sys;sys.path.insert(0,r\'%s\');'
                      'from modules.模块14_崔判官系统.bench.f38b.v4 import cv_map;'
                      'print(cv_map.cv_max_over_f(10.0), cv_map.cv_two_point(0.01,50.0))"' % WORKSPACE,
        note="RED r=10 max<2.3; GREEN r=50@1% CV=3.27",
    )

    # ---- pair B -----------------------------------------------------------
    def b_red():
        mx, _f = cv_map.cv_max_over_f(30.0)
        assert mx >= 3.0, "COUNTERFACTUAL: r=30 spike reaches CV 3.0 (actual max %.4f)" % mx

    def b_green():
        f_star = 1.0 / 31.0  # true closed-form argmax for r=30
        cv = cv_map.cv_two_point(f_star, 30.0)
        assert cv >= 2.6, "r=30 @ argmax f=1/31 must give CV>=2.6 (got %.4f)" % cv
        return round(cv, 6)

    h.pair(
        "B_r30_cannot_reach_3__r30_argmax_reaches_2p6",
        b_red, b_green,
        recompute_cmd='python -c "import sys;sys.path.insert(0,r\'%s\');'
                      'from modules.模块14_崔判官系统.bench.f38b.v4 import cv_map;'
                      'print(cv_map.cv_max_over_f(30.0), cv_map.cv_two_point(1.0/31.0,30.0),'
                      ' cv_map.cv_two_point(0.012,30.0))"' % WORKSPACE,
        note=("SPEC 'f~1.2%' beside 2.65 is a mislabel: cv_two_point(0.012,30)=2.3425<2.6; "
              "true argmax f=1/31=3.23% -> 2.647 (GREEN)."),
    )

    # ---- pair C -----------------------------------------------------------
    def c_red():
        mx, _f = cv_map.cv_max_over_f(50.0)
        assert mx > 6.0, "COUNTERFACTUAL: r=50 spike exceeds CV 6 (actual max %.4f)" % mx

    def c_green():
        x = risk_family.spike_hazard(1600, 3.0 / 1600.0, 200.0, seed=seed)
        cv = risk_family.cv(x)
        assert cv >= 6.0, "r=200 f=3/1600 must reach CV>=6 (got %.4f)" % cv
        return round(cv, 6)

    h.pair(
        "C_r50_cannot_exceed_6__r200_concentrated_reaches_6",
        c_red, c_green,
        recompute_cmd='python -c "import sys;sys.path.insert(0,r\'%s\');'
                      'from modules.模块14_崔判官系统.bench.f38b.v4 import cv_map, risk_family;'
                      'x=risk_family.spike_hazard(1600,3.0/1600.0,200.0,seed=0);'
                      'print(cv_map.cv_max_over_f(50.0), risk_family.cv(x))"' % WORKSPACE,
        note=("r<=50 cannot exceed 6; r=200 (in matrix) exceeds 6 -> ceiling 6 is a "
              "target threshold reached by a highly concentrated spike."),
    )

    # ---- pair D (value axis) ---------------------------------------------
    def d_red():
        assert value_axis.v_of("50x") == 1.0, "COUNTERFACTUAL: 50x maps to v=1.0"

    def d_green():
        assert value_axis.v_of("50x") == 50.0
        assert value_axis.v_of("1x") == 1.0
        assert value_axis.v_of(10) == 10.0
        return {"1x": value_axis.v_of("1x"), "50x": value_axis.v_of("50x"),
                "10": value_axis.v_of(10)}

    h.pair(
        "D_value_axis_50x_not_1__value_axis_50x_is_50",
        d_red, d_green,
        recompute_cmd='python -c "import sys;sys.path.insert(0,r\'%s\');'
                      'from modules.模块14_崔判官系统.bench.f38b.v4 import value_axis;'
                      'print(value_axis.v_of(\'50x\'), value_axis.v_of(1), value_axis.v_of(10))"' % WORKSPACE,
        note="RED 50x==1.0 false; GREEN 1x=1,5x=5,10x=10,50x=50",
    )


# ---------------------------------------------------------------------------
# main
# ---------------------------------------------------------------------------
def run(out_dir: str, seed: int) -> dict[str, Any]:
    start = time.monotonic()
    deadline_s = WATCHDOG_S - 10.0
    os.makedirs(out_dir, exist_ok=True)
    h = RedGreenHarness(deadline_s)
    _build_pairs(h, seed)
    dl = Deadline(deadline_s)
    dl.check()

    rss = _rss_mb()
    rss_known = rss == rss
    result = h.dump()
    result.update({
        "label": "v4 红先证两跑（器械自检，非产品结论）",
        "claim": "model-conditional",
        "not_product_conclusion": True,
        "import_mode": IMPORT_MODE,
        "workspace": WORKSPACE,
        "seed": int(seed),
        "watchdog_s": WATCHDOG_S,
        "rss_limit_mb": RSS_LIMIT_MB,
        "rss_mb": round(rss, 3) if rss_known else None,
        "rss_over_limit": bool(rss_known and rss > RSS_LIMIT_MB),
        "elapsed_s": round(time.monotonic() - start, 4),
        "status": "PASS" if h.all_ok() else "FAIL",
        "three_value": "可证(反事实断言可抛)+实测(生成器/映射值)",
    })

    _write_json(os.path.join(out_dir, "a2_redgreen_result.json"), result)
    with open(os.path.join(out_dir, "RED.log"), "w", encoding="utf-8", newline="\n") as fh:
        fh.write("# v4 RED log (counterfactual assertions that MUST raise AssertionError)\n")
        fh.write("\n".join(h.red_lines) + "\n")
    with open(os.path.join(out_dir, "GREEN.log"), "w", encoding="utf-8", newline="\n") as fh:
        fh.write("# v4 GREEN log (positive assertions that MUST pass)\n")
        fh.write("\n".join(h.green_lines) + "\n")
    return result


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="v4 red-first two-run proof")
    parser.add_argument("--out-dir", required=True)
    parser.add_argument("--seed", type=int, default=SEED_DEFAULT)
    args = parser.parse_args(argv)

    wd = Watchdog(WATCHDOG_S, args.out_dir)
    wd.start()
    try:
        result = run(args.out_dir, args.seed)
        print("status=%s n_pairs=%d all_pairs_ok=%s import_mode=%s rss_mb=%s"
              % (result["status"], result["n_pairs"], result["all_pairs_ok"],
                 result["import_mode"], result["rss_mb"]))
        for r in result["results"]:
            print("  %-56s red_raised=%-5s green_pass=%-5s pair_ok=%s"
                  % (r["name"], r["red_raised_assertion"], r["green_pass"], r["pair_ok"]))
        return 0 if result["status"] == "PASS" else 1
    except Exception as exc:  # noqa: BLE001 - fail closed
        detail = {"status": "UNDECIDABLE", "reason": "internal_error",
                  "error": str(exc), "traceback": traceback.format_exc(),
                  "ts": _dt.datetime.now(_dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")}
        try:
            _write_json(os.path.join(args.out_dir, "a2_redgreen_error.json"), detail)
        except OSError:
            pass
        print("status=UNDECIDABLE reason=internal_error error=%s" % exc)
        return 1
    finally:
        wd.stop()


if __name__ == "__main__":
    sys.exit(main())
