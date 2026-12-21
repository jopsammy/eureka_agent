# -*- coding: utf-8 -*-
"""R17-RERUN-V4 leaf R -- OFFLINE red-first proof for runner env passthrough.

Scope (hard): this script never contacts the stack, never starts/stops dev, never uses
CDP and never samples. It only imports the two V4 runners and exercises the pure
`apply_env_passthrough` / `env_passthrough_report` / `configure_run` helpers plus the
env dicts built by `_restart_env()` / `_case_env()`.

Observation face (popper-sword step 2):
  * probe      = fake env dict with deterministic sentinel values ("sentinel::<KEY>").
  * reference  = the same dict with one key deleted (counterfactual), and a broken
                 implementation that copies nothing (old-behaviour counterfactual).
  * trigger    = direct function call; no timing, no probability.
  * baseline   = absent/empty key must NOT appear in the target env at all.

RED cases are counterfactuals: they assert the desired property against a mutated
input/implementation and MUST raise AssertionError.  If they ever pass, the GREEN
assertions are tautological.  No product verdict is produced here.
"""
from __future__ import annotations

import contextlib
import hashlib
import importlib.util
import json
import os
import sys
import time
import traceback

HERE = os.path.dirname(os.path.abspath(__file__))
OUT_PATH = os.path.join(HERE, "redfirst_env_v4.json")

RUNNER_FILES = {
    "r17_root": os.path.join(HERE, "run_r17_root_n21_v4.py"),
    "p5_ss": os.path.join(HERE, "run_p5_ss_n21_v4.py"),
}

EXPECTED_KEYS = (
    "EUREKA_LEASE_TTL_MS",
    "EUREKA_KERNEL_CONFIG_PATH",
    "EUREKA_EXEC_CONFIG",
    "EUREKA_KERNEL_WRITE_LAG_MS_MAX",
    "TASK_MAX_DEPTH",
    "MAX_TOOL_ROUNDS",
    "MAX_MODEL_CALLS",
)

CASES = []


def _shine(path: str) -> str:
    try:
        with open(path, "rb") as fh:
            return hashlib.sha256(fh.read()).hexdigest().upper()
    except OSError:
        return "unreadable"


def _load(name: str, path: str):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


def _record(runner: str, case_id: str, kind: str, description: str, fn):
    entry = {"runner": runner, "case_id": case_id, "kind": kind,
             "description": description, "ts": time.strftime("%Y-%m-%dT%H:%M:%S")}
    try:
        detail = fn()
        entry.update(ok=True, observed="pass", detail=detail)
    except AssertionError as exc:
        # A failed GREEN assertion, or a RED counterfactual that failed to raise.
        entry.update(ok=False, observed="assertion_error", detail=str(exc)[:400])
    except Exception as exc:  # noqa: BLE001
        entry.update(ok=False, observed="unexpected:%s" % type(exc).__name__,
                     detail=str(exc)[:400], traceback=traceback.format_exc()[-1200:])
    CASES.append(entry)
    return entry


def _expect_assertion(fn) -> dict:
    """Return {'raised': bool, ...} without letting AssertionError escape."""
    try:
        fn()
    except AssertionError as exc:
        return {"raised": True, "error": "AssertionError", "detail": str(exc)[:300]}
    except Exception as exc:  # noqa: BLE001
        return {"raised": False, "error": type(exc).__name__, "detail": str(exc)[:300]}
    return {"raised": False, "error": None, "detail": None}


def _fake_env(keys=EXPECTED_KEYS) -> dict:
    return {k: "sentinel::" + k for k in keys}


def _assert_all_copied(out: dict, fake: dict) -> str:
    missing = [k for k in fake if k not in out]
    assert not missing, "keys not copied: %s" % missing
    wrong = [k for k in fake if out[k] != fake[k]]
    assert not wrong, "values altered: %s" % wrong
    return "copied=%d" % len(fake)


@contextlib.contextmanager
def _env_override(values: dict, remove=EXPECTED_KEYS):
    saved = {k: os.environ.get(k) for k in remove}
    try:
        for k in remove:
            os.environ.pop(k, None)
        for k, v in values.items():
            os.environ[k] = v
        yield
    finally:
        for k in remove:
            if saved.get(k) is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = saved[k]


def _broken_no_passthrough(target: dict, source=None) -> dict:
    """Counterfactual old behaviour: only the caller's explicit env survives."""
    return target


def _broken_partial_passthrough(target: dict, source=None) -> dict:
    """Counterfactual half-fix: copies only the first three keys."""
    src = os.environ if source is None else source
    for key in EXPECTED_KEYS[:3]:
        if src.get(key):
            target[key] = src[key]
    return target


def _assert_builder_is_wired(mod, builder) -> str:
    """Prove the builder actually CALLS the passthrough.

    The builders start from the source env, so merely finding the keys in the
    output is tautological. Here the passthrough is spied and becomes the only
    supplier of the sentinel values; if the call site is removed, keys vanish.
    """
    fake = _fake_env()
    calls = []
    original = mod.apply_env_passthrough

    def spy(target, source=None):
        calls.append(1)
        return original(target, fake)

    mod.apply_env_passthrough = spy
    try:
        env = builder()
    finally:
        mod.apply_env_passthrough = original
    assert calls, "builder never called apply_env_passthrough"
    _assert_all_copied(env, fake)
    return "passthrough_calls=%d" % len(calls)


def _run_module_cases(name: str, mod) -> int:
    """Return the number of failed cases for this module."""

    def green(case_id, desc, fn):
        return _record(name, case_id, "GREEN", desc, fn)

    def red(case_id, desc, fn):
        def wrapper():
            res = _expect_assertion(fn)
            assert res["raised"] is True, (
                "counterfactual did NOT raise: %r" % (res,))
            return res
        entry = _record(name, case_id, "RED", desc, wrapper)
        if entry["ok"]:
            entry["observed"] = "assertion_error_as_expected"
        return entry

    missing = [k for k in ("apply_env_passthrough", "env_passthrough_report",
                           "configure_run", "_restart_env", "_case_env")
               if not hasattr(mod, k)]
    if missing:
        _record(name, "api_present", "GREEN",
                "runner exposes passthrough/config API",
                lambda: (_ for _ in ()).throw(AssertionError("missing: %s" % missing)))
        return 1

    green("green_all_keys_copied",
          "all six operator keys are copied verbatim into the target env",
          lambda: _assert_all_copied(
              mod.apply_env_passthrough({"UNRELATED": "keep"}, _fake_env()),
              _fake_env()))

    def green_unrelated():
        src = dict(_fake_env())
        src["DEEPSEEK_API_KEY"] = "dummy-not-a-real-key"
        src["UNRELATED"] = "keep"
        out = mod.apply_env_passthrough({}, src)
        assert "UNRELATED" not in out, "unrelated var copied"
        assert "DEEPSEEK_API_KEY" not in out, "unlisted var copied"
        _assert_all_copied(out, _fake_env())
        return "copied=%d, unlisted filtered" % len(_fake_env())
    green("green_unrelated_not_copied",
          "only the listed keys are copied (no wholesale env copy)",
          green_unrelated)

    def green_absent():
        assert mod.apply_env_passthrough({}, {}) == {}, "empty source injected keys"
        out = mod.apply_env_passthrough({}, {"EUREKA_LEASE_TTL_MS": ""})
        assert out == {}, "empty value was injected: %r" % (out,)
        out = mod.apply_env_passthrough({}, {"EUREKA_LEASE_TTL_MS": None})
        assert out == {}, "None value was injected: %r" % (out,)
        return "absent/empty not injected"
    green("green_absent_or_empty_not_injected",
          "absent or empty operator keys do not create empty keys",
          green_absent)

    def green_exec_config():
        assert "EUREKA_EXEC_CONFIG" in tuple(mod.PASSTHROUGH_ENV_KEYS), (
            "EUREKA_EXEC_CONFIG missing from PASSTHROUGH_ENV_KEYS")
        sentinel = "sentinel::EUREKA_EXEC_CONFIG"
        out = mod.apply_env_passthrough({}, {"EUREKA_EXEC_CONFIG": sentinel})
        assert out.get("EUREKA_EXEC_CONFIG") == sentinel, (
            "EUREKA_EXEC_CONFIG not copied verbatim")
        assert "EUREKA_EXEC_CONFIG" not in mod.apply_env_passthrough({}, {}), (
            "absent EUREKA_EXEC_CONFIG was injected")
        assert "EUREKA_EXEC_CONFIG" not in mod.apply_env_passthrough(
            {}, {"EUREKA_EXEC_CONFIG": ""}), "empty EUREKA_EXEC_CONFIG was injected"
        assert "EUREKA_EXEC_CONFIG" not in mod.apply_env_passthrough(
            {}, {"EUREKA_EXEC_CONFIG": None}), "None EUREKA_EXEC_CONFIG was injected"
        return "EUREKA_EXEC_CONFIG listed + copied; absent/empty/None skipped"
    green("green_exec_config_passthrough",
          "EUREKA_EXEC_CONFIG is listed, copied verbatim, and never injected when absent",
          green_exec_config)

    def green_restart():
        # The builder starts from the source env, so "keys are present" alone is
        # tautological. Spy on the passthrough call and make it the ONLY supplier.
        _assert_builder_is_wired(mod, lambda: mod._restart_env(source={}))
        env2 = mod._restart_env(source={})
        leaked = [k for k in EXPECTED_KEYS if k in env2]
        assert not leaked, "absent keys leaked into restart env: %s" % leaked
        return "restart builder wiring OK"
    green("green_restart_env_passthrough",
          "kernel/bridge/start_dev restart env calls the passthrough (effect, not inheritance)",
          green_restart)

    def green_case():
        _assert_builder_is_wired(mod, lambda: mod._case_env(source={}))
        env2 = mod._case_env(source={})
        leaked = [k for k in EXPECTED_KEYS if k in env2]
        assert not leaked, "absent keys leaked into case env: %s" % leaked
        return "case builder wiring OK"
    green("green_case_env_passthrough",
          "adapter case env calls the passthrough (no drift)",
          green_case)

    def green_report():
        fake = _fake_env()
        with _env_override(fake):
            rep = mod.env_passthrough_report()
        assert sorted(rep) == sorted(EXPECTED_KEYS)
        assert all(isinstance(v, bool) for v in rep.values())
        assert all(rep.values()), "set keys must report True"
        blob = json.dumps(rep, ensure_ascii=False)
        assert "sentinel::" not in blob, "report leaked values"
        with _env_override({}):
            rep2 = mod.env_passthrough_report()
        assert not any(rep2.values()), "absent keys must report False"
        return "report=keys+bool only"
    green("green_report_has_no_values",
          "preflight report is keys + is-set, never values",
          green_report)

    def green_configure():
        prev = (mod.BATCH_NAME, mod.MAX_SEGMENTS, mod.MAX_ATTEMPTS)
        prev_cache = os.environ.get("R17_CDP_CACHE")
        prev_rp_cache = mod.rp.CACHE_PATH
        try:
            eff = mod.configure_run("REDFIRST_OFFLINE_PROBE", 3, 7)
            assert mod.OUT_ROOT.endswith(os.path.join("runs", "REDFIRST_OFFLINE_PROBE"))
            assert mod.MAX_SEGMENTS == 3 and mod.MAX_ATTEMPTS == 7
            assert mod.STOP_CONDITIONS["max_segments"] == 3
            assert mod.STOP_CONDITIONS["max_attempts"] == 7
            assert eff["batch_name"] == "REDFIRST_OFFLINE_PROBE"
            assert eff["max_segments"] == 3 and eff["max_attempts"] == 7
            names = ("OUT_ROOT", "SAMPLES_PATH", "SEGMENTS_PATH", "SUMMARY_PATH",
                     "REPORT_PATH", "CDP_HEALTH_PATH", "DRIVER_LOG_DIR",
                     "SEG_EVIDENCE_ROOT", "CACHE_PATH")
            stale = [n for n in names
                     if not str(getattr(mod, n)).startswith(mod.OUT_ROOT)]
            assert not stale, "globals not rebound under OUT_ROOT: %s" % stale
            assert mod.SAMPLES_PATH.endswith("samples.jsonl")
            assert os.environ.get("R17_CDP_CACHE") == mod.CACHE_PATH
            assert mod.rp.CACHE_PATH == mod.CACHE_PATH, "rp.CACHE_PATH not rebound"

            def bad(name):
                try:
                    mod.configure_run(name)
                except ValueError:
                    return True
                return False
            assert (bad("../evil") and bad("a/b") and bad("..")
                    and bad("CON") and bad("trailing.") and bad("bad\x01name"))
            return "batch-name + overrides + all globals"

        finally:
            mod.configure_run(prev[0], prev[1], prev[2])
            mod.rp.CACHE_PATH = prev_rp_cache
            if prev_cache is not None:
                os.environ["R17_CDP_CACHE"] = prev_cache
            else:
                os.environ.pop("R17_CDP_CACHE", None)
    green("green_configure_batch_name_and_budgets",
          "CLI batch name binds runs/<NAME>; budget overrides reach STOP_CONDITIONS",
          green_configure)

    def red_deleted():
        reduced = [k for k in EXPECTED_KEYS if k != "EUREKA_LEASE_TTL_MS"]
        fake = _fake_env(reduced)
        out = mod.apply_env_passthrough({}, fake)
        assert "EUREKA_LEASE_TTL_MS" in out, (
            "deleted key unexpectedly present -> the GREEN assertion would be "
            "tautological")
    red("red_deleted_key_assert_fails",
        "counterfactual: deleting EUREKA_LEASE_TTL_MS makes the presence assertion fail",
        red_deleted)

    def red_exec_config_absent():
        reduced = [k for k in EXPECTED_KEYS if k != "EUREKA_EXEC_CONFIG"]
        fake = _fake_env(reduced)
        out = mod.apply_env_passthrough({}, fake)
        assert "EUREKA_EXEC_CONFIG" in out, (
            "deleted EUREKA_EXEC_CONFIG unexpectedly present -> the absence "
            "assertion would be tautological")
    red("red_exec_config_absent_assert_fails",
        "counterfactual: deleting EUREKA_EXEC_CONFIG makes the presence assertion fail",
        red_exec_config_absent)

    def red_exec_config_unlisted():
        fake = _fake_env()
        # Simulate a runner whose passthrough list still lacks the new key.
        reduced_list = tuple(k for k in mod.PASSTHROUGH_ENV_KEYS
                             if k != "EUREKA_EXEC_CONFIG")
        out = {}
        for key in reduced_list:
            if fake.get(key):
                out[key] = fake[key]
        assert "EUREKA_EXEC_CONFIG" in out, (
            "an unlisted EUREKA_EXEC_CONFIG was unexpectedly copied -> the listing "
            "assertion would be tautological")
    red("red_exec_config_unlisted_detected",
        "counterfactual: a passthrough list without EUREKA_EXEC_CONFIG fails the listing assertion",
        red_exec_config_unlisted)

    def red_impl():
        fake = _fake_env()
        out = _broken_no_passthrough({}, fake)
        _assert_all_copied(out, fake)
    red("red_no_passthrough_impl_detected",
        "counterfactual: an implementation that copies nothing fails the assertion",
        red_impl)

    def red_partial():
        fake = _fake_env()
        out = _broken_partial_passthrough({}, fake)
        _assert_all_copied(out, fake)
    red("red_partial_passthrough_impl_detected",
        "counterfactual: a half-fix (3/6 keys) fails the assertion",
        red_partial)

    def red_unwired_restart():
        # Old builder shape: copies the source but never invokes the passthrough.
        def unwired(source=None):
            env = dict({} if source is None else source)
            env.update({"R17_OFFSET": "70"})
            return env
        _assert_builder_is_wired(mod, lambda: unwired(source={}))
    red("red_unwired_restart_builder_detected",
        "counterfactual: a restart builder without the passthrough call fails",
        red_unwired_restart)

    def red_unwired_case():
        def unwired(source=None):
            env = dict({} if source is None else source)
            env.update({"R17_OFFSET": "70"})
            return env
        _assert_builder_is_wired(mod, lambda: unwired(source={}))
    red("red_unwired_case_builder_detected",
        "counterfactual: a case-env builder without the passthrough call fails",
        red_unwired_case)

    failed = [c for c in CASES if c["runner"] == name and not c["ok"]]
    return len(failed)


def main() -> int:
    started = time.monotonic()
    modules = {}
    load_info = {}
    for name, path in RUNNER_FILES.items():
        entry = {"path": path, "sha256": _shine(path)}
        try:
            modules[name] = _load("redfirst_" + name, path)
            entry["import_ok"] = True
        except Exception as exc:  # noqa: BLE001
            entry.update(import_ok=False,
                         error="%s: %s" % (type(exc).__name__, str(exc)[:300]))
        load_info[name] = entry

    failures = 0
    for name, mod in modules.items():
        failures += _run_module_cases(name, mod)

    green_n = sum(1 for c in CASES if c["kind"] == "GREEN" and c["ok"])
    red_n = sum(1 for c in CASES if c["kind"] == "RED" and c["ok"])
    green_fail = [c for c in CASES if c["kind"] == "GREEN" and not c["ok"]]
    red_fail = [c for c in CASES if c["kind"] == "RED" and not c["ok"]]
    payload = {
        "schema": "r17rerunv4.redfirst_env.v1",
        "ts": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "offline_only": True,
        "stack_contacted": False,
        "sampled": False,
        "product_verdict": None,
        "no_product_closure_claim": True,
        "env_passthrough_keys": list(EXPECTED_KEYS),
        "no_values_recorded": True,
        "runners": load_info,
        "cases": CASES,
        "summary": {
            "green_n": green_n,
            "green_fail_n": len(green_fail),
            "red_n": red_n,
            "red_fail_n": len(red_fail),
            "all_ok": (failures == 0 and not green_fail and not red_fail
                       and len(modules) == len(RUNNER_FILES)),
            "wall_s": round(time.monotonic() - started, 3),
        },
        "red_first_note": (
            "RED cases are counterfactuals (one key deleted, or a no-op/partial "
            "passthrough implementation). They must raise AssertionError; if they pass, "
            "the GREEN assertions are tautological."),
    }
    with open(OUT_PATH, "w", encoding="utf-8") as fh:
        json.dump(payload, fh, ensure_ascii=False, indent=1)
    print(json.dumps({"ok": payload["summary"]["all_ok"],
                      "out": OUT_PATH, **payload["summary"]},
                     ensure_ascii=False, indent=1))
    return 0 if payload["summary"]["all_ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
