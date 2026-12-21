# -*- coding: utf-8 -*-
"""F41 · G-B · WP-1.1 —— mdlt_lib 契约测试 + 红先证（两跑制）。

直接运行（无需 pytest）：
    python D:\\eureka_agent\\.opencode\\skills\\mdlt-machinery\\scripts\\test_mdlt_lib.py

每个用例成对：
    GREEN <name> ok                                  （正向断言通过）
    RED <name> expected AssertionError -> got AssertionError

退出码：全绿 0 / 任一失败非 0（打印失败清单）。
证据：evidence/runs/f41/lib/test_mdlt_lib_<UTCstamp>.log
      evidence/runs/f41/lib/redfirst_summary.json
"""
from __future__ import annotations

import contextlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import traceback
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.stderr.reconfigure(encoding="utf-8", errors="replace")

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import mdlt_lib as L  # noqa: E402

REPO_ROOT = HERE.parents[3]
WHOLE_DEADLINE = None
RESULTS = []
FAILURES = []

_KEY_RE = re.compile(r"^\s*(?:api[_-]?key|key)\s*[:=]\s*(\S+)\s*$", re.IGNORECASE)


# --------------------------------------------------------------------------
# 工具
# --------------------------------------------------------------------------
class _Tee:
    def __init__(self, stream, log):
        self._stream = stream
        self._log = log

    def write(self, data):
        self._stream.write(data)
        self._log.write(data)
        return len(data)

    def flush(self):
        for stream in (self._stream, self._log):
            try:
                stream.flush()
            except Exception:
                pass

    def isatty(self):
        return False


@contextlib.contextmanager
def patched(obj, name, value):
    old = getattr(obj, name)
    setattr(obj, name, value)
    try:
        yield
    finally:
        setattr(obj, name, old)


@contextlib.contextmanager
def repo_root(path):
    old = os.environ.get("EUREKA_MDLT_REPO_ROOT")
    os.environ["EUREKA_MDLT_REPO_ROOT"] = str(path)
    try:
        yield
    finally:
        if old is None:
            os.environ.pop("EUREKA_MDLT_REPO_ROOT", None)
        else:
            os.environ["EUREKA_MDLT_REPO_ROOT"] = old


@contextlib.contextmanager
def provider_fixture(model="deepseek-flash", api_key="fixture-key-not-real"):
    root = Path(tempfile.mkdtemp(prefix="mdlt_lib_provider_"))
    try:
        (root / "deepseekapi.md").write_text(
            "api_key: %s\nmodel_id: %s\n" % (api_key, model),
            encoding="utf-8",
        )
        with repo_root(root):
            yield root
    finally:
        shutil.rmtree(root, ignore_errors=True)


@contextlib.contextmanager
def fixture(offset=7, with_runtime=True, with_user_data=True, cdp_projection="auto", seed=None):
    root = Path(tempfile.mkdtemp(prefix="mdlt_lib_fixture_"))
    try:
        runtime = root / "runtime"
        runtime.mkdir(parents=True, exist_ok=True)
        if with_runtime:
            record = {
                "ports": {
                    "bridge": 8770,
                    "vite": L.VITE_BASE + offset,
                    "cdp": (L.CDP_BASE + offset) if cdp_projection == "auto" else cdp_projection,
                    "api": L.API_BASE + offset,
                    "kernel": None,
                },
                "instanceTag": "dev-%d" % offset,
                "spectrumOffset": offset,
                "source": "test-fixture",
            }
            (runtime / ("runtime_ports_dev-%d.json" % offset)).write_text(
                json.dumps(record, ensure_ascii=False, indent=2), encoding="utf-8"
            )
        if with_user_data:
            ud = runtime / "instances" / ("dev-%d" % offset) / "userData"
            ud.mkdir(parents=True, exist_ok=True)
            if seed is not None:
                (ud / "eureka_config_seed.json").write_text(
                    json.dumps(seed, ensure_ascii=False, indent=2), encoding="utf-8"
                )
        with repo_root(root):
            yield root
    finally:
        shutil.rmtree(root, ignore_errors=True)


def _green_mocks(stack, agent_models=("deepseek-flash",)):
    """把 run_preflight 的六项依赖全部替换为确定性的假观测。"""
    stack.enter_context(patched(L, "_listen_owners", lambda port: [111, 222]))

    def fake_http(url, timeout=5.0, headers=None):
        if url.endswith("/health"):
            return {"status": 200, "body": "", "json": {"status": "ok"}, "error": None}
        if url.endswith("/v1/agents"):
            data = [
                {"id": "agent_test", "type": "eureka", "name": "eureka", "model": model}
                for model in agent_models
            ]
            return {"status": 200, "body": "", "json": {"data": data}, "error": None}
        return {"status": 404, "body": "", "json": None, "error": "HTTPError"}

    stack.enter_context(patched(L, "_http_get_json", fake_http))
    stack.enter_context(patched(L, "_probe_route", lambda offset: None))
    stack.enter_context(patched(L, "_probe_input", lambda offset: None))
    stack.enter_context(
        patched(
            L,
            "bootstrap_provider",
            lambda model: {
                "model": model,
                "api_key_present": True,
                "source_path": "<mock>",
                "model_matches": True,
            },
        )
    )
    stack.enter_context(patched(L, "_avail_mb", lambda: 20000))
    stack.enter_context(patched(L, "_self_rss_mb", lambda: 100.0))


def _target(offset=7, **overrides):
    target = {
        "offset": offset,
        "vite_port": L.VITE_BASE + offset,
        "cdp_port": L.CDP_BASE + offset,
        "api_port": L.API_BASE + offset,
        "route": "#/agents",
        "input": {"textareas_visible": 2, "send_enabled": 1},
        "model": "deepseek-flash",
    }
    target.update(overrides)
    return target


def _read_api_key_value():
    path = L._repo_root() / "deepseekapi.md"
    text = path.read_text(encoding="utf-8", errors="replace")
    for line in text.splitlines():
        match = _KEY_RE.match(line)
        if match and match.group(1):
            return match.group(1)
    return None


def _check_names(result):
    return [check["name"] for check in result["checks"]]


# --------------------------------------------------------------------------
# 用例运行器
# --------------------------------------------------------------------------
def run_case(name, green_fn, red_fn, budget_s=120.0):
    if WHOLE_DEADLINE is not None and time.monotonic() > WHOLE_DEADLINE:
        FAILURES.append("%s: skipped (whole deadline)" % name)
        print("SKIP %s whole deadline exceeded" % name)
        return

    record = {"name": name, "green": False, "red": False, "duration_s": 0.0}
    started = time.monotonic()

    try:
        green_fn()
        record["green"] = True
        print("GREEN %s ok" % name)
    except Exception as exc:
        print("GREEN %s failed: %s: %s" % (name, type(exc).__name__, exc))
        FAILURES.append("GREEN %s: %s: %s" % (name, type(exc).__name__, exc))
        traceback.print_exc()

    try:
        red_fn()
        print("RED %s expected AssertionError -> got no exception" % name)
        FAILURES.append("RED %s: expected AssertionError, got no exception" % name)
    except AssertionError:
        record["red"] = True
        print("RED %s expected AssertionError -> got AssertionError" % name)
    except Exception as exc:
        print("RED %s expected AssertionError -> got %s" % (name, type(exc).__name__))
        FAILURES.append("RED %s: expected AssertionError, got %s: %s" % (name, type(exc).__name__, exc))

    record["duration_s"] = round(time.monotonic() - started, 3)
    if record["duration_s"] > budget_s:
        FAILURES.append("%s: case budget %.1fs > %.1fs" % (name, record["duration_s"], budget_s))
    RESULTS.append(record)


# --------------------------------------------------------------------------
# resolve_target_identity
# --------------------------------------------------------------------------
def _green_resolve_happy():
    with fixture(7), patched(L, "_listen_owners", lambda port: sorted({222, 111, 222})):
        first = L.resolve_target_identity(7)
        second = L.resolve_target_identity(7)
        assert set(first) == {
            "vite_port",
            "cdp_port",
            "api_port",
            "user_data_dir",
            "pid_owner",
            "config_fingerprint",
        }, first
        assert first["vite_port"] == 5180, first
        assert first["cdp_port"] == 9340, first
        assert first["api_port"] == 23340, first
        assert first["pid_owner"] == [111, 222], first
        assert first["user_data_dir"] and "dev-7" in first["user_data_dir"], first
        fingerprint = first["config_fingerprint"]
        assert isinstance(fingerprint, str) and len(fingerprint) == 16, fingerprint
        int(fingerprint, 16)
        assert first == second, "config_fingerprint must be deterministic"


def _red_resolve_happy():
    with fixture(7), patched(L, "_listen_owners", lambda port: [111]):
        result = L.resolve_target_identity(7)
        assert result["api_port"] == L.API_BASE + 8, result


def _green_resolve_negative_offset():
    try:
        L.resolve_target_identity(-1)
    except ValueError:
        return
    raise AssertionError("negative offset did not raise ValueError")


def _red_resolve_negative_offset():
    with fixture(7), patched(L, "_listen_owners", lambda port: [111]):
        try:
            L.resolve_target_identity(7)
        except ValueError:
            return
        raise AssertionError("valid offset did not raise ValueError (deliberately wrong expectation)")


def _green_resolve_missing_runtime():
    with fixture(7, with_runtime=False, with_user_data=False), patched(
        L, "_listen_owners", lambda port: []
    ):
        result = L.resolve_target_identity(7)
        assert result["user_data_dir"] is None, result
        assert result["pid_owner"] is None, result
        assert isinstance(result["config_fingerprint"], str), result
        assert len(result["config_fingerprint"]) == 16, result
        reason = result.get("undecidable_reason") or ""
        assert "runtime_ports_unavailable" in reason, reason
        assert "user_data_dir_unresolved" in reason, reason
        assert "listen_owner_unavailable" in reason, reason


def _red_resolve_missing_runtime():
    with fixture(7, with_runtime=False, with_user_data=False), patched(
        L, "_listen_owners", lambda port: []
    ):
        result = L.resolve_target_identity(7)
        assert "undecidable_reason" not in result, result


def _green_resolve_pid_owner_unavailable():
    with fixture(7), patched(L, "_listen_owners", lambda port: []):
        result = L.resolve_target_identity(7)
        assert result["pid_owner"] is None, result
        assert result["user_data_dir"] is not None, result
        assert "listen_owner_unavailable" in (result.get("undecidable_reason") or ""), result


def _red_resolve_pid_owner_unavailable():
    with fixture(7), patched(L, "_listen_owners", lambda port: []):
        result = L.resolve_target_identity(7)
        assert result["pid_owner"] == [], result


# --------------------------------------------------------------------------
# bootstrap_provider
# --------------------------------------------------------------------------
def _green_provider_contract():
    with provider_fixture():
        result = L.bootstrap_provider("deepseek-flash")
        assert result["model"] == "deepseek-flash", result
        assert result["api_key_present"] is True, result
        assert result["model_matches"] is True, result
        assert result["source_path"].endswith("deepseekapi.md"), result
        assert set(result) <= {
            "model",
            "api_key_present",
            "source_path",
            "model_matches",
            "undecidable_reason",
        }, result
        assert "undecidable_reason" not in result, result


def _red_provider_contract():
    with provider_fixture():
        result = L.bootstrap_provider("deepseek-flash")
        assert result["model_matches"] is False, result


def _green_provider_missing_file():
    root = Path(tempfile.mkdtemp(prefix="mdlt_lib_empty_"))
    try:
        with repo_root(root):
            result = L.bootstrap_provider("deepseek-flash")
            assert result["api_key_present"] is False, result
            assert result["model_matches"] is False, result
            assert result.get("undecidable_reason") == "provider_file_missing", result
    finally:
        shutil.rmtree(root, ignore_errors=True)


def _red_provider_missing_file():
    root = Path(tempfile.mkdtemp(prefix="mdlt_lib_empty_"))
    try:
        with repo_root(root):
            result = L.bootstrap_provider("deepseek-flash")
            assert result["api_key_present"] is True, result
    finally:
        shutil.rmtree(root, ignore_errors=True)


def _green_provider_model_mismatch():
    with provider_fixture():
        result = L.bootstrap_provider("deepseek-other")
        assert result["api_key_present"] is True, result
        assert result["model_matches"] is False, result
        assert "model_mismatch" in (result.get("undecidable_reason") or ""), result


def _red_provider_model_mismatch():
    with provider_fixture():
        result = L.bootstrap_provider("deepseek-other")
        assert result["model_matches"] is True, result


def _green_provider_no_key_leak():
    with provider_fixture() as root:
        key_value = _read_api_key_value()
        assert key_value, "fixture deepseekapi.md has no parsable api key"
        out_buf = []
        err_buf = []
        import io

        with contextlib.redirect_stdout(io.StringIO()) as out, contextlib.redirect_stderr(
            io.StringIO()
        ) as err:
            result = L.bootstrap_provider("deepseek-flash")
            out_buf.append(out.getvalue())
            err_buf.append(err.getvalue())
        serialized = json.dumps(result, ensure_ascii=False)
        assert key_value not in serialized, "api key leaked into return value"
        assert key_value not in repr(result), "api key leaked into repr"
        assert key_value not in out_buf[0], "api key leaked into stdout"
        assert key_value not in err_buf[0], "api key leaked into stderr"
        assert result["api_key_present"] is True, result
        assert str(root) in result["source_path"], result


def _red_provider_no_key_leak():
    with provider_fixture():
        key_value = _read_api_key_value()
        assert key_value, "fixture deepseekapi.md has no parsable api key"
        result = L.bootstrap_provider("deepseek-flash")
        assert key_value in json.dumps(result, ensure_ascii=False), "deliberately wrong expectation"


# --------------------------------------------------------------------------
# run_preflight
# --------------------------------------------------------------------------
def _green_preflight_all_green():
    with contextlib.ExitStack() as stack:
        stack.enter_context(fixture(7))
        _green_mocks(stack)
        result = L.run_preflight(_target(7))
    assert result["ok"] is True, result
    assert result["blocked_reason"] is None, result
    assert _check_names(result) == [
        "target_identity",
        "port_reconcile",
        "agent_api",
        "route_agents",
        "provider_model_input",
        "resource",
    ], result
    assert all(check["pass"] for check in result["checks"]), result


def _red_preflight_all_green():
    with contextlib.ExitStack() as stack:
        stack.enter_context(fixture(7))
        _green_mocks(stack)
        result = L.run_preflight(_target(7))
    assert result["blocked_reason"] == "resource", result


def _green_preflight_six_checks_when_first_fails():
    with contextlib.ExitStack() as stack:
        stack.enter_context(fixture(7))
        _green_mocks(stack)
        stack.enter_context(
            patched(
                L,
                "_runtime_ports_for_offset",
                lambda offset: {
                    "ports": {"vite": 5181, "cdp": 9340, "api": 23340},
                    "_path": None,
                },
            )
        )
        result = L.run_preflight(_target(7, vite_port=5181))
    assert result["ok"] is False, result
    assert result["blocked_reason"] == "target_unidentified", result
    assert len(result["checks"]) == 6, result
    assert _check_names(result)[0] == "target_identity", result
    assert result["checks"][0]["pass"] is False, result
    assert all(check["pass"] for check in result["checks"][1:]), result


def _red_preflight_six_checks_when_first_fails():
    with contextlib.ExitStack() as stack:
        stack.enter_context(fixture(7))
        _green_mocks(stack)
        result = L.run_preflight(_target(7, vite_port=5181))
    assert len(result["checks"]) == 5, result


def _green_preflight_port_mismatch():
    with contextlib.ExitStack() as stack:
        stack.enter_context(fixture(7))
        _green_mocks(stack)
        stack.enter_context(
            patched(
                L,
                "_runtime_ports_for_offset",
                lambda offset: {
                    "ports": {"vite": 5180, "cdp": 9340, "api": 9999},
                    "_path": None,
                },
            )
        )
        result = L.run_preflight(_target(7))
    assert result["ok"] is False, result
    assert result["blocked_reason"] == "port_mismatch", result
    assert len(result["checks"]) == 6, result


def _red_preflight_port_mismatch():
    with contextlib.ExitStack() as stack:
        stack.enter_context(fixture(7))
        _green_mocks(stack)
        stack.enter_context(
            patched(
                L,
                "_runtime_ports_for_offset",
                lambda offset: {
                    "ports": {"vite": 5180, "cdp": 9340, "api": 9999},
                    "_path": None,
                },
            )
        )
        result = L.run_preflight(_target(7))
    assert result["blocked_reason"] == "agent_api", result


def _green_preflight_resource_gate():
    with contextlib.ExitStack() as stack:
        stack.enter_context(fixture(7))
        _green_mocks(stack)
        result = L.run_preflight(_target(7, avail_floor_mb=10 ** 9))
    assert result["ok"] is False, result
    assert result["blocked_reason"] == "resource", result
    assert result["checks"][-1]["name"] == "resource", result
    assert result["checks"][-1]["pass"] is False, result


def _red_preflight_resource_gate():
    with contextlib.ExitStack() as stack:
        stack.enter_context(fixture(7))
        _green_mocks(stack)
        result = L.run_preflight(_target(7, avail_floor_mb=10 ** 9))
    assert result["ok"] is True, result


def _green_preflight_provider_unbound():
    with contextlib.ExitStack() as stack:
        stack.enter_context(fixture(7))
        _green_mocks(stack, agent_models=("",))
        result = L.run_preflight(_target(7))
    assert result["ok"] is False, result
    assert result["blocked_reason"] == "seed_missing", result
    provider_check = [c for c in result["checks"] if c["name"] == "provider_model_input"][0]
    assert provider_check["pass"] is False, provider_check
    assert provider_check["detail"]["agent_model_bound"] is False, provider_check
    assert provider_check["detail"]["binding"]["seed_present"] is False, provider_check
    assert provider_check["detail"]["fallback_used"] == "provider_file_modelid", provider_check


def _red_preflight_provider_unbound():
    with contextlib.ExitStack() as stack:
        stack.enter_context(fixture(7))
        _green_mocks(stack, agent_models=("",))
        result = L.run_preflight(_target(7))
    assert result["blocked_reason"] == "port_mismatch", result


def _green_preflight_time_wall():
    with contextlib.ExitStack() as stack:
        stack.enter_context(fixture(7))
        _green_mocks(stack)
        result = L.run_preflight(_target(7, wall_s=-1))
    assert result["ok"] is False, result
    assert len(result["checks"]) == 6, result
    assert result["blocked_reason"] == "target_unidentified", result
    assert all(check["detail"].get("error") == "time_wall_exceeded" for check in result["checks"]), result


def _red_preflight_time_wall():
    with contextlib.ExitStack() as stack:
        stack.enter_context(fixture(7))
        _green_mocks(stack)
        result = L.run_preflight(_target(7, wall_s=-1))
    assert result["ok"] is True, result


def _green_preflight_resolve_identity_chain():
    """自然消费链：run_preflight(resolve_target_identity(n)) 必须可用（offset 由端口谱反推）。"""
    with contextlib.ExitStack() as stack:
        stack.enter_context(fixture(7))
        _green_mocks(stack)
        target = dict(L.resolve_target_identity(7))
        target.update(
            {
                "route": "#/agents",
                "input": {"textareas_visible": 1, "send_enabled": 1},
            }
        )
        result = L.run_preflight(target)
    identity = result["checks"][0]
    assert identity["name"] == "target_identity", identity
    assert identity["pass"] is True, identity
    assert identity["detail"]["offset_source"] == "inferred", identity
    assert identity["detail"]["offset"] == 7, identity
    assert result["ok"] is True, result


def _red_preflight_resolve_identity_chain():
    with contextlib.ExitStack() as stack:
        stack.enter_context(fixture(7))
        _green_mocks(stack)
        target = dict(L.resolve_target_identity(7))
        target.update(
            {
                "route": "#/agents",
                "input": {"textareas_visible": 1, "send_enabled": 1},
            }
        )
        result = L.run_preflight(target)
    assert result["checks"][0]["pass"] is False, result


def _green_preflight_explicit_offset_source():
    """显式 offset 优先级最高：不得被端口谱反推覆盖。"""
    with contextlib.ExitStack() as stack:
        stack.enter_context(fixture(7))
        _green_mocks(stack)
        target = _target(8)
        target["offset"] = 7
        result = L.run_preflight(target)
    identity = result["checks"][0]
    assert identity["detail"]["offset_source"] == "explicit", identity
    assert identity["detail"]["offset"] == 7, identity
    assert identity["detail"]["expected"]["vite_port"] == 5180, identity
    assert identity["pass"] is False, identity


def _red_preflight_explicit_offset_source():
    with contextlib.ExitStack() as stack:
        stack.enter_context(fixture(7))
        _green_mocks(stack)
        target = _target(8)
        target["offset"] = 7
        result = L.run_preflight(target)
    assert result["checks"][0]["detail"]["offset_source"] == "inferred", result


def _green_preflight_offset_missing_or_inconsistent():
    """端口候选互相矛盾且无显式 offset -> target_identity=False + 归因透明。"""
    with contextlib.ExitStack() as stack:
        stack.enter_context(fixture(7))
        _green_mocks(stack)
        target = _target(7)
        target.pop("offset")
        target["vite_port"] = 5181
        result = L.run_preflight(target)
    identity = result["checks"][0]
    assert identity["pass"] is False, identity
    assert identity["detail"]["offset_inferred"] is None, identity
    assert identity["detail"]["reason"] == "offset_missing_or_inconsistent", identity


def _red_preflight_offset_missing_or_inconsistent():
    with contextlib.ExitStack() as stack:
        stack.enter_context(fixture(7))
        _green_mocks(stack)
        target = _target(7)
        target.pop("offset")
        target["vite_port"] = 5181
        result = L.run_preflight(target)
    assert result["checks"][0]["pass"] is True, result


def _get_check(result, name):
    for check in result["checks"]:
        if check["name"] == name:
            return check
    raise AssertionError("check missing: %s" % name)


def _green_preflight_agent_api_key_sent():
    """修复①：/v1/agents 必须带 x-api-key（来自 target 注入源）。"""
    with contextlib.ExitStack() as stack:
        stack.enter_context(fixture(7))
        _green_mocks(stack)
        result = L.run_preflight(_target(api_key="fixture-key-not-real"))
    api = _get_check(result, "agent_api")
    assert api["pass"] is True, api
    assert api["detail"]["auth_header_sent"] is True, api
    assert api["detail"]["key_source"] == "target.api_key", api


def _red_preflight_agent_api_key_sent():
    with contextlib.ExitStack() as stack:
        stack.enter_context(fixture(7))
        _green_mocks(stack)
        result = L.run_preflight(_target(api_key="fixture-key-not-real"))
    api = _get_check(result, "agent_api")
    assert api["detail"]["auth_header_sent"] is False, api


def _green_preflight_agent_api_unauthorized():
    """修复①：带 key 仍 401 -> BLOCKED(agent_api_unauthorized)，不与泛 fail 混同。"""
    def fake_http(url, timeout=5.0, headers=None):
        if url.endswith("/health"):
            return {"status": 200, "body": "", "json": {"status": "ok"}, "error": None}
        return {"status": 401, "body": "", "json": None, "error": "HTTPError"}

    with contextlib.ExitStack() as stack:
        stack.enter_context(fixture(7))
        _green_mocks(stack)
        stack.enter_context(patched(L, "_http_get_json", fake_http))
        result = L.run_preflight(_target(api_key="fixture-key-not-real"))
    assert result["ok"] is False, result
    assert result["blocked_reason"] == "agent_api_unauthorized", result
    assert result["checks"][0]["blocked_code"] is None, result["checks"][0]


def _red_preflight_agent_api_unauthorized():
    def fake_http(url, timeout=5.0, headers=None):
        if url.endswith("/health"):
            return {"status": 200, "body": "", "json": {"status": "ok"}, "error": None}
        return {"status": 401, "body": "", "json": None, "error": "HTTPError"}

    with contextlib.ExitStack() as stack:
        stack.enter_context(fixture(7))
        _green_mocks(stack)
        stack.enter_context(patched(L, "_http_get_json", fake_http))
        result = L.run_preflight(_target(api_key="fixture-key-not-real"))
    assert result["blocked_reason"] == "agent_api", result


def _green_preflight_agent_api_key_missing():
    """修复①：无 key 且被 401 -> BLOCKED(agent_api_key_missing)。"""
    def fake_http(url, timeout=5.0, headers=None):
        if url.endswith("/health"):
            return {"status": 200, "body": "", "json": {"status": "ok"}, "error": None}
        if not headers or not headers.get("x-api-key"):
            return {"status": 401, "body": "", "json": None, "error": "HTTPError"}
        return {"status": 200, "body": "", "json": {"data": []}, "error": None}

    with contextlib.ExitStack() as stack:
        stack.enter_context(fixture(7))
        _green_mocks(stack)
        stack.enter_context(patched(L, "_http_get_json", fake_http))
        result = L.run_preflight(_target())
    assert result["ok"] is False, result
    assert result["blocked_reason"] == "agent_api_key_missing", result
    api = _get_check(result, "agent_api")
    assert api["detail"]["auth_header_sent"] is False, api


def _red_preflight_agent_api_key_missing():
    def fake_http(url, timeout=5.0, headers=None):
        if url.endswith("/health"):
            return {"status": 200, "body": "", "json": {"status": "ok"}, "error": None}
        if not headers or not headers.get("x-api-key"):
            return {"status": 401, "body": "", "json": None, "error": "HTTPError"}
        return {"status": 200, "body": "", "json": {"data": []}, "error": None}

    with contextlib.ExitStack() as stack:
        stack.enter_context(fixture(7))
        _green_mocks(stack)
        stack.enter_context(patched(L, "_http_get_json", fake_http))
        result = L.run_preflight(_target())
    assert result["blocked_reason"] == "agent_api", result


def _green_preflight_cdp_projection_null():
    """修复②：runtime_ports.cdp=null -> 二源对账通过 + source_missing=cdp。"""
    with contextlib.ExitStack() as stack:
        stack.enter_context(fixture(7, cdp_projection=None))
        _green_mocks(stack)
        result = L.run_preflight(_target())
    reconcile = _get_check(result, "port_reconcile")
    assert reconcile["pass"] is True, reconcile
    assert reconcile["detail"]["source_missing"] == ["cdp"], reconcile["detail"]
    assert reconcile["detail"]["projection_complete"] is False, reconcile["detail"]
    assert reconcile["detail"]["runtime_ports_match"] is False, reconcile["detail"]


def _red_preflight_cdp_projection_null():
    with contextlib.ExitStack() as stack:
        stack.enter_context(fixture(7, cdp_projection=None))
        _green_mocks(stack)
        result = L.run_preflight(_target())
    reconcile = _get_check(result, "port_reconcile")
    assert reconcile["pass"] is False, reconcile


def _green_preflight_cdp_projection_null_conflict():
    """修复②：缺失源豁免不等于放宽——vite/api 明确冲突仍判 fail。"""
    with contextlib.ExitStack() as stack:
        stack.enter_context(fixture(7, cdp_projection=None))
        _green_mocks(stack)
        target = _target()
        target["vite_port"] = L.VITE_BASE + 8
        result = L.run_preflight(target)
    reconcile = _get_check(result, "port_reconcile")
    assert reconcile["pass"] is False, reconcile
    assert "vite" in reconcile["detail"].get("conflicts", []), reconcile["detail"]


def _red_preflight_cdp_projection_null_conflict():
    with contextlib.ExitStack() as stack:
        stack.enter_context(fixture(7, cdp_projection=None))
        _green_mocks(stack)
        target = _target()
        target["vite_port"] = L.VITE_BASE + 8
        result = L.run_preflight(target)
    reconcile = _get_check(result, "port_reconcile")
    assert reconcile["pass"] is True, reconcile


def _seed(providers):
    return {
        "schemaVersion": 1,
        "llm": {
            "providers": providers,
            "defaultModel": {"provider": "deepseek", "model": "deepseek-flash"},
        },
    }


def _provider_check(result):
    return [c for c in result["checks"] if c["name"] == "provider_model_input"][0]


def _green_binding_seed_missing():
    with contextlib.ExitStack() as stack:
        stack.enter_context(fixture(7))
        _green_mocks(stack, agent_models=("",))
        result = L.run_preflight(_target(7))
    check = _provider_check(result)
    assert check["pass"] is False, check
    assert check["detail"]["blocked_code"] == "seed_missing", check["detail"]
    assert check["detail"]["binding"]["seed_present"] is False, check["detail"]
    assert check["detail"]["remediation"], check["detail"]


def _red_binding_seed_missing():
    with contextlib.ExitStack() as stack:
        stack.enter_context(fixture(7))
        _green_mocks(stack, agent_models=("",))
        result = L.run_preflight(_target(7))
    assert _provider_check(result)["detail"]["blocked_code"] == "agent_unbound", result


def _green_binding_provider_absent():
    with contextlib.ExitStack() as stack:
        stack.enter_context(fixture(7, seed=_seed([{"id": "other-provider", "apiKey": "seed-dummy-not-real"}])))
        _green_mocks(stack, agent_models=("",))
        result = L.run_preflight(_target(7))
    check = _provider_check(result)
    assert check["detail"]["blocked_code"] == "provider_absent", check["detail"]
    assert check["detail"]["binding"]["providers_count"] == 1, check["detail"]
    assert check["detail"]["binding"]["provider_hit"] is False, check["detail"]
    assert "seed-dummy-not-real" not in json.dumps(check["detail"], ensure_ascii=False), "seed key leaked"


def _red_binding_provider_absent():
    with contextlib.ExitStack() as stack:
        stack.enter_context(fixture(7, seed=_seed([{"id": "other-provider"}])))
        _green_mocks(stack, agent_models=("",))
        result = L.run_preflight(_target(7))
    assert _provider_check(result)["detail"]["blocked_code"] == "seed_missing", result


def _green_binding_agent_unbound():
    with contextlib.ExitStack() as stack:
        stack.enter_context(fixture(7, seed=_seed([{"id": "deepseek", "apiKey": "seed-dummy-not-real"}])))
        _green_mocks(stack, agent_models=("",))
        result = L.run_preflight(_target(7))
    check = _provider_check(result)
    assert check["detail"]["blocked_code"] == "agent_unbound", check["detail"]
    assert check["detail"]["binding"]["provider_hit"] is True, check["detail"]
    assert check["detail"]["binding"]["agent_model_bound"] is False, check["detail"]
    assert "seed-dummy-not-real" not in json.dumps(check["detail"], ensure_ascii=False), "seed key leaked"


def _red_binding_agent_unbound():
    with contextlib.ExitStack() as stack:
        stack.enter_context(fixture(7, seed=_seed([{"id": "deepseek"}])))
        _green_mocks(stack, agent_models=("",))
        result = L.run_preflight(_target(7))
    assert _provider_check(result)["detail"]["blocked_code"] == "provider_absent", result


def _green_binding_bound():
    with contextlib.ExitStack() as stack:
        stack.enter_context(fixture(7))
        _green_mocks(stack, agent_models=("Cherry-deepseek:deepseek-flash",))
        result = L.run_preflight(_target(7))
    check = _provider_check(result)
    assert check["pass"] is True, check
    assert check["detail"]["binding"]["agent_model_bound"] is True, check["detail"]
    assert check["detail"]["binding"]["model_id"] == "Cherry-deepseek:deepseek-flash", check["detail"]
    assert check["detail"]["binding"]["probe"] == "not_probed", check["detail"]
    assert check["detail"]["fallback_used"] is None, check["detail"]
    assert result["ok"] is True, result


def _red_binding_bound():
    with contextlib.ExitStack() as stack:
        stack.enter_context(fixture(7))
        _green_mocks(stack, agent_models=("Cherry-deepseek:deepseek-flash",))
        result = L.run_preflight(_target(7))
    assert _provider_check(result)["detail"]["blocked_code"] == "agent_unbound", result


def _green_ensure_seed_missing():
    with fixture(7):
        result = L.ensure_provider_binding({"offset": 7})
    assert result["ok"] is False, result
    assert result["blocked_code"] == "seed_missing", result
    assert isinstance(result["generator_available"], bool), result
    assert "start_dev" in (result["remediation"] or ""), result


def _red_ensure_seed_missing():
    with fixture(7):
        result = L.ensure_provider_binding({"offset": 7})
    assert result["ok"] is True, result


def _green_ensure_seed_written():
    payload = _seed([{"id": "deepseek", "apiKey": "seed-dummy-not-real"}])
    with fixture(7):
        result = L.ensure_provider_binding({"offset": 7, "seed_payload": payload})
        seed_file = os.path.join(result["seed_path"])
        assert os.path.isfile(seed_file), result
        text = open(seed_file, encoding="utf-8").read()
    assert result["ok"] is True, result
    assert result["action"] == "seed_written", result
    assert "seed-dummy-not-real" not in json.dumps(result, ensure_ascii=False), "seed key leaked"
    assert "deepseek" in text


def _red_ensure_seed_written():
    payload = _seed([{"id": "deepseek"}])
    with fixture(7):
        result = L.ensure_provider_binding({"offset": 7, "seed_payload": payload})
    assert result["action"] == "seed_missing", result


RUNNER = os.path.join(os.path.dirname(os.path.abspath(L.__file__)), "mdlt_runner.py")


def _run_binding(extra_args, probe=None):
    import tempfile
    args = [sys.executable, RUNNER, "--ensure-binding"]
    tmpdir = None
    if probe is not None:
        tmpdir = tempfile.mkdtemp(prefix="mdlt_binding_probe_")
        probe_path = os.path.join(tmpdir, "probe.json")
        with open(probe_path, "w", encoding="utf-8") as fh:
            json.dump(probe, fh)
        args += ["--offset", "7", "--binding-probe", probe_path]
    args += extra_args
    try:
        proc = subprocess.run(args, capture_output=True, text=True, timeout=60)
        return proc.returncode, proc.stdout, proc.stderr
    finally:
        if tmpdir:
            shutil.rmtree(tmpdir, ignore_errors=True)


def _green_ensure_binding_ok_runtime():
    rc, out, err = _run_binding([], probe={"ok": True, "agents": [
        {"type": "eureka", "model": "Cherry-deepseek:deepseek-flash"}]})
    assert rc == 0, (rc, out, err)
    payload = json.loads(out.strip().splitlines()[-1])
    assert payload["ok"] is True, payload
    assert payload["action"] == "bound_via_runtime", payload
    assert payload["binding"]["agent_model_bound"] is True, payload


def _red_ensure_binding_ok_runtime():
    rc, out, err = _run_binding([], probe={"ok": True, "agents": [
        {"type": "eureka", "model": "Cherry-deepseek:deepseek-flash"}]})
    assert rc == 2, (rc, out, err)


def _green_ensure_binding_blocked():
    rc, out, err = _run_binding([], probe={"ok": True, "agents": [{"type": "eureka", "model": ""}]})
    assert rc == 2, (rc, out, err)
    payload = json.loads(out.strip().splitlines()[-1])
    assert payload["ok"] is False, payload
    assert payload["blocked_code"] == "agent_unbound", payload
    assert payload["remediation"], payload


def _red_ensure_binding_blocked():
    rc, out, err = _run_binding([], probe={"ok": True, "agents": [{"type": "eureka", "model": ""}]})
    assert rc == 0, (rc, out, err)


def _green_ensure_binding_arg_error():
    rc, out, err = _run_binding([])
    assert rc == 3, (rc, out, err)
    assert "ARG_ERROR" in err, (rc, out, err)


def _red_ensure_binding_arg_error():
    rc, out, err = _run_binding([])
    assert rc == 2, (rc, out, err)


CASES = [
    ("resolve_target_identity.happy", _green_resolve_happy, _red_resolve_happy),
    ("resolve_target_identity.negative_offset", _green_resolve_negative_offset, _red_resolve_negative_offset),
    ("resolve_target_identity.missing_runtime_ports", _green_resolve_missing_runtime, _red_resolve_missing_runtime),
    ("resolve_target_identity.pid_owner_unavailable", _green_resolve_pid_owner_unavailable, _red_resolve_pid_owner_unavailable),
    ("bootstrap_provider.contract", _green_provider_contract, _red_provider_contract),
    ("bootstrap_provider.missing_file", _green_provider_missing_file, _red_provider_missing_file),
    ("bootstrap_provider.model_mismatch", _green_provider_model_mismatch, _red_provider_model_mismatch),
    ("bootstrap_provider.no_key_leak", _green_provider_no_key_leak, _red_provider_no_key_leak),
    ("run_preflight.all_green", _green_preflight_all_green, _red_preflight_all_green),
    ("run_preflight.six_checks_when_first_fails", _green_preflight_six_checks_when_first_fails, _red_preflight_six_checks_when_first_fails),
    ("run_preflight.port_mismatch", _green_preflight_port_mismatch, _red_preflight_port_mismatch),
    ("run_preflight.resource_gate", _green_preflight_resource_gate, _red_preflight_resource_gate),
    ("run_preflight.provider_unbound", _green_preflight_provider_unbound, _red_preflight_provider_unbound),
    ("run_preflight.time_wall", _green_preflight_time_wall, _red_preflight_time_wall),
    ("run_preflight.resolve_identity_chain", _green_preflight_resolve_identity_chain, _red_preflight_resolve_identity_chain),
    ("run_preflight.explicit_offset_source", _green_preflight_explicit_offset_source, _red_preflight_explicit_offset_source),
    ("run_preflight.offset_missing_or_inconsistent", _green_preflight_offset_missing_or_inconsistent, _red_preflight_offset_missing_or_inconsistent),
    ("run_preflight.agent_api_key_sent", _green_preflight_agent_api_key_sent, _red_preflight_agent_api_key_sent),
    ("run_preflight.agent_api_unauthorized", _green_preflight_agent_api_unauthorized, _red_preflight_agent_api_unauthorized),
    ("run_preflight.agent_api_key_missing", _green_preflight_agent_api_key_missing, _red_preflight_agent_api_key_missing),
    ("run_preflight.cdp_projection_null", _green_preflight_cdp_projection_null, _red_preflight_cdp_projection_null),
    ("run_preflight.cdp_projection_null_conflict", _green_preflight_cdp_projection_null_conflict, _red_preflight_cdp_projection_null_conflict),
    ("provider_binding.seed_missing", _green_binding_seed_missing, _red_binding_seed_missing),
    ("provider_binding.provider_absent", _green_binding_provider_absent, _red_binding_provider_absent),
    ("provider_binding.agent_unbound", _green_binding_agent_unbound, _red_binding_agent_unbound),
    ("provider_binding.bound", _green_binding_bound, _red_binding_bound),
    ("provider_binding.ensure_seed_missing", _green_ensure_seed_missing, _red_ensure_seed_missing),
    ("provider_binding.ensure_seed_written", _green_ensure_seed_written, _red_ensure_seed_written),
    ("ensure_binding.ok_runtime", _green_ensure_binding_ok_runtime, _red_ensure_binding_ok_runtime),
    ("ensure_binding.blocked", _green_ensure_binding_blocked, _red_ensure_binding_blocked),
    ("ensure_binding.arg_error", _green_ensure_binding_arg_error, _red_ensure_binding_arg_error),
]


# --------------------------------------------------------------------------
# 证据落盘 / 主流程
# --------------------------------------------------------------------------
def _evidence_paths():
    stamp = time.strftime("%Y%m%dT%H%M%SZ", time.gmtime())
    configured = os.environ.get("EUREKA_MDLT_EVIDENCE_DIR")
    evidence_dir = Path(configured) if configured else (REPO_ROOT / "evidence" / "runs" / "f41" / "lib")
    evidence_dir.mkdir(parents=True, exist_ok=True)
    return (
        evidence_dir / ("test_mdlt_lib_%s.log" % stamp),
        evidence_dir / "redfirst_summary.json",
    )


def _write_summary(path, started):
    summary = {
        "generated_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "script": str(Path(__file__).resolve()),
        "lib": str(Path(L.__file__).resolve()),
        "cases_total": len(RESULTS),
        "green_count": sum(1 for record in RESULTS if record["green"]),
        "red_count": sum(1 for record in RESULTS if record["red"]),
        "total_duration_s": round(time.monotonic() - started, 3),
        "ok": not FAILURES,
        "failures": list(FAILURES),
        "cases": RESULTS,
    }
    path.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")


def main():
    global WHOLE_DEADLINE
    started = time.monotonic()
    WHOLE_DEADLINE = started + 240.0
    log_path, summary_path = _evidence_paths()

    log_file = open(log_path, "w", encoding="utf-8")
    old_stdout, old_stderr = sys.stdout, sys.stderr
    sys.stdout = _Tee(old_stdout, log_file)
    sys.stderr = _Tee(old_stderr, log_file)
    try:
        print("EVIDENCE %s" % log_path)
        print("SUMMARY %s" % summary_path)
        for name, green_fn, red_fn in CASES:
            run_case(name, green_fn, red_fn)
    finally:
        try:
            _write_summary(summary_path, started)
        finally:
            sys.stdout, sys.stderr = old_stdout, old_stderr
            log_file.close()

    total = round(time.monotonic() - started, 3)
    print("CASES %d | GREEN %d | RED %d | TOTAL %.3fs" % (
        len(RESULTS),
        sum(1 for record in RESULTS if record["green"]),
        sum(1 for record in RESULTS if record["red"]),
        total,
    ))
    print("EVIDENCE %s" % log_path)
    print("SUMMARY %s" % summary_path)
    if FAILURES:
        print("FAILURES (%d):" % len(FAILURES))
        for failure in FAILURES:
            print(" - %s" % failure)
        return 1
    print("ALL GREEN")
    return 0


if __name__ == "__main__":
    sys.exit(main())
