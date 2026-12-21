# -*- coding: utf-8 -*-
"""start_dev 默认新核（prokaryon）与旧核参数开关 —— 纯函数单测（通道 A）。

约束（time_wall，代码级）：
- 单 case ≤ 30s（autouse 夹具在 teardown 断言实际耗时）
- 整轮 ≤ 120s（模块级 watchdog：threading.Timer 到点 os._exit(3)，不静默）
- 资源：本进程 RSS < 1024MB、系统 avail ≥ 6144MB（autouse 夹具断言）
- 本文件不 spawn 进程、不联网、不读写真实 provider 配置；全部经注入/临时目录。
"""

from __future__ import annotations

import io
import json
import os
import sys
import threading
import time

import pytest

_HERE = os.path.dirname(os.path.abspath(__file__))
_ROOT = os.path.dirname(os.path.dirname(_HERE))
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)

import start_dev  # noqa: E402

FAKE_KEY = "sk-REDACTED"

_CASE_WALL_S = 30.0
_WHOLE_WALL_S = 120.0
_T0 = time.monotonic()
_watchdog = None


def _hard_abort():
    sys.stderr.write("TIME_WALL_ABORT: pytest whole-run exceeded %ss\n" % _WHOLE_WALL_S)
    sys.stderr.flush()
    os._exit(3)


def setup_module(module):  # noqa: ARG001
    global _watchdog
    _watchdog = threading.Timer(_WHOLE_WALL_S, _hard_abort)
    _watchdog.daemon = True
    _watchdog.start()


def teardown_module(module):  # noqa: ARG001
    if _watchdog is not None:
        _watchdog.cancel()


@pytest.fixture(autouse=True)
def _case_wall_and_resource():
    import psutil

    mem = psutil.virtual_memory()
    assert mem.available / 1048576.0 >= 6144, "资源门：系统 avail < 6144MB"
    proc = psutil.Process(os.getpid())
    assert proc.memory_info().rss < 1024 * 1024 * 1024, "资源门：本进程 RSS ≥ 1GB"
    started = time.monotonic()
    yield
    elapsed = time.monotonic() - started
    assert elapsed <= _CASE_WALL_S, "单 case 超墙：%.1fs > %.1fs" % (elapsed, _CASE_WALL_S)


def _get(name):
    obj = getattr(start_dev, name, None)
    assert obj is not None, "start_dev.%s 未实现（RED：功能缺失，非测试自身缺陷）" % name
    return obj


def _write_opencode_json(path, payload):
    with io.open(path, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False)
    return path


def _provider_payload(key=FAKE_KEY, base="https://api.deepseek.com/v1"):
    return {
        "model": "Cherry-deepseek/deepseek-v4-flash",
        "provider": {
            "Cherry-deepseek": {
                "options": {"apiKey": key, "baseURL": base},
            }
        },
    }


# ---------------------------------------------------------------- 后端解析
def test_default_backend_is_prokaryon():
    resolve = _get("resolve_kernel_backend")
    assert resolve(None, False) == "prokaryon"


def test_explicit_opencode_and_legacy_alias_go_opencode():
    resolve = _get("resolve_kernel_backend")
    assert resolve("opencode", False) == "opencode"
    assert resolve(None, True) == "opencode"
    assert resolve("opencode", True) == "opencode"


def test_conflicting_backend_and_legacy_fail_loud():
    resolve = _get("resolve_kernel_backend")
    err = _get("KernelArgError")
    with pytest.raises(err):
        resolve("prokaryon", True)


def test_unknown_backend_value_fail_loud():
    resolve = _get("resolve_kernel_backend")
    err = _get("KernelArgError")
    with pytest.raises(err):
        resolve("opencod", False)


# ------------------------------------------------------------- 新核口解析
def test_prokaryon_port_env_priority_and_default():
    resolve = _get("resolve_prokaryon_port")
    assert resolve({"EUREKA_PROKARYON_PORT": "24001"}) == 24001
    assert resolve({}) == 23336
    assert resolve({"EUREKA_PROKARYON_PORT": ""}) == 23336


@pytest.mark.parametrize("bad", ["0", "65536", "-1", "abc", "23336.5", "  "])
def test_prokaryon_port_invalid_fail_loud(bad):
    resolve = _get("resolve_prokaryon_port")
    err = _get("KernelArgError")
    with pytest.raises(err):
        resolve({"EUREKA_PROKARYON_PORT": bad})


# --------------------------------------------------------------- env 注入
def test_prokaryon_env_injections():
    build = _get("build_prokaryon_kernel_env")
    env = build(
        {"PATH": "x", "AEP_MODE": "fixed"},
        port=23336,
        truth_db=r"D:\tmp\truth.db",
        provider={"api_key": FAKE_KEY, "base_url": "https://api.deepseek.com/v1"},
        contract_path=r"D:\repo\provider_contract.json",
        model_ref="Cherry-deepseek/deepseek-v4-flash",
    )
    assert env["EUREKA_KERNEL_BACKEND"] == "prokaryon"
    assert env["EUREKA_KERNEL_PORT"] == "23336"
    assert env["EUREKA_KERNEL_BASE_URL"] == "http://127.0.0.1:23336"
    assert env["EUREKA_KERNEL_DEFAULT_MODEL"] == "deepseek:deepseek-flash"
    assert env["EUREKA_MODEL_RUNNER"] == "active"
    assert env["F701_MODEL_STREAM"] == "1"
    assert env["EUREKA_MODEL_REF"] == "Cherry-deepseek/deepseek-v4-flash"
    assert env["EUREKA_PROVIDER_CONTRACT"] == r"D:\repo\provider_contract.json"
    assert env["EUREKA_TRUTH_DB"] == r"D:\tmp\truth.db"
    assert env["DEEPSEEK_API_KEY"] == FAKE_KEY
    assert env["PATH"] == "x"


def test_prokaryon_env_does_not_inject_aep_overrides():
    build = _get("build_prokaryon_kernel_env")
    base = {
        "AEP_MODE": "fixed",
        "AEP_MIN": "1",
        "AEP_MAX": "1",
        "AEP_TARGET": "1",
        "AEP_TARGET_SHARDS": "1",
        "EUREKA_AEP_MODE": "fixed",
        "EUREKA_AEP_MIN_SHARDS": "1",
        "EUREKA_AEP_MAX_SHARDS": "1",
        "EUREKA_AEP_TARGET_SHARDS": "1",
        "AEP_TARGET_SESSIONS_PER_SHARD": "1",
    }
    env = build(
        base,
        port=23336,
        truth_db=r"D:\tmp\truth.db",
        provider={"api_key": FAKE_KEY, "base_url": "https://api.deepseek.com/v1"},
        contract_path=r"D:\repo\provider_contract.json",
        model_ref="Cherry-deepseek/deepseek-v4-flash",
    )
    for key in base:
        assert key not in env, "不得注入/继承改变 AEP 默认值的变量：%s" % key


# ------------------------------------------------------------ provider 读取
def test_provider_config_reads_key_without_leaking(tmp_path):
    read = _get("read_provider_config")
    path = _write_opencode_json(str(tmp_path / "opencode.json"), _provider_payload())
    cred = read(path)
    assert cred["api_key"] == FAKE_KEY
    assert cred["base_url"] == "https://api.deepseek.com/v1"


def test_provider_config_missing_file_fail_loud(tmp_path):
    read = _get("read_provider_config")
    err = _get("ProviderConfigError")
    missing = str(tmp_path / "nope.json")
    with pytest.raises(err) as excinfo:
        read(missing)
    msg = str(excinfo.value)
    assert "opencode.json" in msg or "不可读" in msg
    assert FAKE_KEY not in msg


def test_provider_config_bad_json_fail_loud(tmp_path):
    read = _get("read_provider_config")
    err = _get("ProviderConfigError")
    path = str(tmp_path / "bad.json")
    with io.open(path, "w", encoding="utf-8") as f:
        f.write("{not-json:" + FAKE_KEY)
    with pytest.raises(err) as excinfo:
        read(path)
    assert FAKE_KEY not in str(excinfo.value)


def test_provider_config_missing_provider_or_empty_fields_fail_loud(tmp_path):
    read = _get("read_provider_config")
    err = _get("ProviderConfigError")
    cases = [
        {"provider": {}},
        {"provider": {"Cherry-deepseek": {"options": {"apiKey": "", "baseURL": "https://x/v1"}}}},
        {"provider": {"Cherry-deepseek": {"options": {"apiKey": FAKE_KEY, "baseURL": ""}}}},
        {"provider": {"Cherry-deepseek": {"options": {}}}},
    ]
    for idx, payload in enumerate(cases):
        path = _write_opencode_json(str(tmp_path / ("c%d.json" % idx)), payload)
        with pytest.raises(err) as excinfo:
            read(path)
        assert FAKE_KEY not in str(excinfo.value), "错误信息不得回显 key"


# ------------------------------------------------------------------ 路径
def test_prokaryon_paths_defaults_and_env_override(tmp_path):
    resolve = _get("resolve_prokaryon_paths")
    defaults = resolve("dev-59", {})
    assert defaults["truth_db"].endswith(os.path.join("data", "truth_eureka.db"))
    assert defaults["truth_db"].startswith(os.path.join(_ROOT, "modules"))
    assert defaults["contract_path"].endswith("provider_contract.json")
    assert defaults["sidecar_path"].endswith("prokaryon_kernel_dev-59.json")
    assert defaults["log_path"].endswith("prokaryon_kernel_dev-59.log")
    assert defaults["model_ref"] == "Cherry-deepseek/deepseek-v4-flash"

    over = resolve("dev-59", {
        "EUREKA_TRUTH_DB": str(tmp_path / "t.db"),
        "EUREKA_PROKARYON_LOG_DIR": str(tmp_path / "logs"),
        "EUREKA_PROVIDER_CONTRACT": str(tmp_path / "c.json"),
        "EUREKA_MODEL_REF": "Cherry-deepseek/other",
    })
    assert over["truth_db"] == str(tmp_path / "t.db")
    assert over["contract_path"] == str(tmp_path / "c.json")
    assert over["model_ref"] == "Cherry-deepseek/other"
    assert os.path.dirname(over["sidecar_path"]) == str(tmp_path / "logs")


# ------------------------------------------------- runtime_ports kernel 刷新
def test_refresh_runtime_ports_kernel_merge(tmp_path):
    refresh = _get("refresh_runtime_ports_kernel")
    path = str(tmp_path / "runtime_ports_dev-59.json")
    original = {
        "instanceTag": "dev-59",
        "spectrumOffset": 59,
        "asOf": "2026-01-01T00:00:00+00:00",
        "ports": {"vite": 5232, "api": 23392, "cdp": 9392, "kernel": None, "bridge": 8770},
    }
    with io.open(path, "w", encoding="utf-8") as f:
        json.dump(original, f, ensure_ascii=False)

    refresh(path, 23336, log_fn=lambda *a, **k: None)

    with io.open(path, "r", encoding="utf-8") as f:
        merged = json.load(f)
    assert merged["ports"]["kernel"] == 23336
    assert merged["ports"]["vite"] == 5232
    assert merged["ports"]["api"] == 23392
    assert merged["ports"]["cdp"] == 9392
    assert merged["ports"]["bridge"] == 8770
    assert merged["instanceTag"] == "dev-59"
    assert merged["spectrumOffset"] == 59
    assert merged["asOf"] != "2026-01-01T00:00:00+00:00"


def test_refresh_runtime_ports_kernel_bad_port_warns_not_raises(tmp_path):
    refresh = _get("refresh_runtime_ports_kernel")
    path = str(tmp_path / "rp.json")
    with io.open(path, "w", encoding="utf-8") as f:
        json.dump({"ports": {"kernel": None}}, f)
    logs = []
    refresh(path, "not-a-port", log_fn=lambda msg, level="INFO": logs.append((level, msg)))
    with io.open(path, "r", encoding="utf-8") as f:
        assert json.load(f)["ports"]["kernel"] is None
    assert any(level == "WARN" for level, _ in logs)


# ------------------------------------------------ ensure_prokaryon_kernel
class _FakeProc:
    def __init__(self, pid):
        self.pid = pid
        self.returncode = None

    def poll(self):
        return self.returncode


def test_ensure_prokaryon_kernel_reuses_healthy_kernel(tmp_path):
    ensure = _get("ensure_prokaryon_kernel")
    sidecar = str(tmp_path / "side.json")
    spawn_calls = []

    payload = ensure(
        {"PATH": "x"},
        port=23336,
        truth_db=str(tmp_path / "truth.db"),
        log_path=str(tmp_path / "k.log"),
        sidecar_path=sidecar,
        log_fn=lambda *a, **k: None,
        health_fn=lambda p: True,
        listening_fn=lambda p: True,
        owner_fn=lambda p: 4242,
        spawn_fn=lambda: spawn_calls.append(1) or _FakeProc(9),
    )
    assert payload["reused"] is True
    assert payload["owned"] is False
    assert payload["pid"] == 4242
    assert payload["port"] == 23336
    assert payload["base_url"] == "http://127.0.0.1:23336"
    assert spawn_calls == []
    with io.open(sidecar, "r", encoding="utf-8") as f:
        on_disk = json.load(f)
    assert on_disk["pid"] == 4242 and on_disk["reused"] is True
    assert set(["pid", "port", "base_url", "truth_db", "log_path", "owned", "reused",
                "startedAt"]).issubset(on_disk.keys())


def test_ensure_prokaryon_kernel_occupied_unhealthy_fail_loud(tmp_path):
    ensure = _get("ensure_prokaryon_kernel")
    err = _get("ProkaryonStartError")
    with pytest.raises(err):
        ensure(
            {"PATH": "x"},
            port=23336,
            truth_db=str(tmp_path / "truth.db"),
            log_path=str(tmp_path / "k.log"),
            sidecar_path=str(tmp_path / "side.json"),
            log_fn=lambda *a, **k: None,
            health_fn=lambda p: False,
            listening_fn=lambda p: True,
            owner_fn=lambda p: 4242,
            spawn_fn=lambda: _FakeProc(9),
        )


def test_ensure_prokaryon_kernel_wait_timeout_cleans_only_own_pid(tmp_path):
    ensure = _get("ensure_prokaryon_kernel")
    err = _get("ProkaryonStartError")
    killed = []
    clock = {"t": 0.0}

    def _now():
        clock["t"] += 0.2
        return clock["t"]

    with pytest.raises(err):
        ensure(
            {"PATH": "x"},
            port=23336,
            truth_db=str(tmp_path / "truth.db"),
            log_path=str(tmp_path / "k.log"),
            sidecar_path=str(tmp_path / "side.json"),
            log_fn=lambda *a, **k: None,
            deadline_s=0.5,
            stall_s=5.0,
            poll_s=0.01,
            health_fn=lambda p: False,
            listening_fn=lambda p: False,
            owner_fn=lambda p: None,
            spawn_fn=lambda: _FakeProc(4321),
            kill_fn=lambda pid: killed.append(pid),
            now_fn=_now,
            sleep_fn=lambda s: None,
            log_size_fn=lambda p: 0,
        )
    assert killed == [4321], "失败清理只能按本次自起 PID，且不得按名/按端口模糊杀"
    assert not os.path.exists(str(tmp_path / "side.json")), "失败路径不得落 owned 侧车"


def test_ensure_prokaryon_kernel_stall_early_exit(tmp_path):
    ensure = _get("ensure_prokaryon_kernel")
    err = _get("ProkaryonStartError")
    killed = []
    clock = {"t": 0.0}

    def _now():
        clock["t"] += 25.0
        return clock["t"]

    with pytest.raises(err) as excinfo:
        ensure(
            {"PATH": "x"},
            port=23336,
            truth_db=str(tmp_path / "truth.db"),
            log_path=str(tmp_path / "k.log"),
            sidecar_path=str(tmp_path / "side.json"),
            log_fn=lambda *a, **k: None,
            deadline_s=90.0,
            stall_s=30.0,
            poll_s=0.01,
            health_fn=lambda p: False,
            listening_fn=lambda p: False,
            owner_fn=lambda p: None,
            spawn_fn=lambda: _FakeProc(777),
            kill_fn=lambda pid: killed.append(pid),
            now_fn=_now,
            sleep_fn=lambda s: None,
            log_size_fn=lambda p: 0,
        )
    assert "stall" in str(excinfo.value).lower()
    assert killed == [777]
