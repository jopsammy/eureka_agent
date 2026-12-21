# -*- coding: utf-8 -*-
"""W3 收尾 + W4 多开隔离：start_dev / guardian_config 通道 A 单测（红先证 / GREEN 集）。

隔离声明：**不启动真实进程 / 不占真实端口 / 不探测生产口**；全部以 monkeypatch + tmp_path +
fake sleep 驱动。覆盖：
- guardian_config 单点：isolation_mode / full_mode_ports / instance_guard_env；
- start_dev：resolve_isolation / hsg_port 单点；
- W4：InstanceLock（跨进程锁）、build_instance_env full/shared 端口与 env 差异；
- W3.3：cleanup_stale_runtime_ports / unlink_own_runtime_ports；
- W3.2：should_retry_hsg / run_hsg_retry_loop（有界 + 提前停）；
- W3.1：resolve_live_shared_kernel_port 的 lease TTL 消费（过期/有效/缺席/leaseId 不一致）。

运行：`python -m pytest tests/test_start_dev_w3_w4.py -q`（项目根）。
"""

import json
import os
import sys
import time

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MODULES_DIR = os.path.join(ROOT, "modules")
ADAPTER_DIR = os.path.join(MODULES_DIR, "模块0_核适配层")
for _p in (ROOT, MODULES_DIR, ADAPTER_DIR):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import guardian_config as gc  # noqa: E402
import start_dev  # noqa: E402


# ---------------------------------------------------------------------------
# 1. guardian_config 单点
# ---------------------------------------------------------------------------
def test_isolation_mode_default_and_case_insensitive():
    assert gc.isolation_mode({}) == "shared"
    assert gc.isolation_mode({"EUREKA_ISOLATION": ""}) == "shared"
    assert gc.isolation_mode({"EUREKA_ISOLATION": "FULL"}) == "full"


def test_isolation_mode_invalid_raises_value_error():
    with pytest.raises(ValueError):
        gc.isolation_mode({"EUREKA_ISOLATION": "bogus"})


# ---------------------------------------------------------------------------
# 2. full_mode_ports
# ---------------------------------------------------------------------------
def test_full_mode_ports_offset_and_env_override(monkeypatch):
    for key in ("EUREKA_PROKARYON_PORT", "EUREKA_BRIDGE_PORT", "EUREKA_HSG_PORT"):
        monkeypatch.delenv(key, raising=False)
    assert gc.full_mode_ports(7) == {"kernel": 23343, "bridge": 8777, "hsg": 8786}
    over = {
        "EUREKA_PROKARYON_PORT": "5000",
        "EUREKA_BRIDGE_PORT": "6000",
        "EUREKA_HSG_PORT": "7000",
    }
    assert gc.full_mode_ports(7, over) == {"kernel": 5000, "bridge": 6000, "hsg": 7000}
    # 只覆盖一个键：其余仍按 offset 递推
    assert gc.full_mode_ports(7, {"EUREKA_HSG_PORT": "7000"}) == {
        "kernel": 23343, "bridge": 8777, "hsg": 7000}


# ---------------------------------------------------------------------------
# 3. instance_guard_env
# ---------------------------------------------------------------------------
def test_instance_guard_env_per_instance_paths(tmp_path):
    root = str(tmp_path)
    env7 = gc.instance_guard_env(root, "dev-7")
    assert env7, "instance_guard_env 不得返回空 env"
    for key, value in env7.items():
        assert isinstance(value, str) and value, f"{key} 必须是非空字符串"
        assert os.path.join("instances", "dev-7") in value, f"{key} 未落在 instances/dev-7：{value}"
    assert "EUREKA_TRUTH_DB" in env7
    env8 = gc.instance_guard_env(root, "dev-8")
    assert env7["EUREKA_TRUTH_DB"] != env8["EUREKA_TRUTH_DB"], "truth DB 必须每 tag 独立"


# ---------------------------------------------------------------------------
# start_dev 单点包装
# ---------------------------------------------------------------------------
def test_resolve_isolation_shared_full_invalid(monkeypatch):
    monkeypatch.delenv("EUREKA_ISOLATION", raising=False)
    assert start_dev.resolve_isolation() == "shared"
    monkeypatch.setenv("EUREKA_ISOLATION", "full")
    assert start_dev.resolve_isolation() == "full"
    monkeypatch.setenv("EUREKA_ISOLATION", "bogus")
    with pytest.raises(ValueError):
        start_dev.resolve_isolation()


def test_hsg_port_single_point(monkeypatch):
    monkeypatch.delenv("EUREKA_HSG_PORT", raising=False)
    assert start_dev.hsg_port() == 8779, "shared 无 env 必须逐字等价 8779"
    monkeypatch.setenv("EUREKA_HSG_PORT", "8786")
    assert start_dev.hsg_port() == 8786


# ---------------------------------------------------------------------------
# 4. cleanup_stale_runtime_ports
# ---------------------------------------------------------------------------
def test_cleanup_stale_runtime_ports_only_dead_pid(tmp_path, monkeypatch):
    monkeypatch.setattr(start_dev, "_pid_alive",
                        lambda pid: int(pid) == os.getpid())
    monkeypatch.setenv("EUREKA_INSTANCE_TAG", "dev-selftest")

    dead = tmp_path / "runtime_ports_dev-dead.json"
    dead.write_text(json.dumps({"pid": 424242, "instanceTag": "dev-dead"}), encoding="utf-8")
    missing = tmp_path / "runtime_ports_dev-missing.json"
    missing.write_text(json.dumps({"ports": {}}), encoding="utf-8")
    live = tmp_path / "runtime_ports_dev-live.json"
    live.write_text(json.dumps({"pid": os.getpid(), "instanceTag": "dev-live"}), encoding="utf-8")

    removed = start_dev.cleanup_stale_runtime_ports(test_dir=str(tmp_path))

    assert removed == [str(dead)]
    assert not dead.exists(), "死 pid 文件必须删除"
    assert missing.exists(), "pid 缺失 → 保留（不判定）"
    assert live.exists(), "活 pid 文件必须保留"


# ---------------------------------------------------------------------------
# 5. unlink_own_runtime_ports
# ---------------------------------------------------------------------------
def test_unlink_own_runtime_ports_only_own(tmp_path):
    own = tmp_path / "runtime_ports_dev-7.json"
    own.write_text(json.dumps({"instanceTag": "dev-7", "pid": 1}), encoding="utf-8")
    other = tmp_path / "runtime_ports_dev-8.json"
    other.write_text(json.dumps({"instanceTag": "dev-8", "pid": 1}), encoding="utf-8")

    assert start_dev.unlink_own_runtime_ports("dev-7", str(own)) is True
    assert not own.exists()
    assert start_dev.unlink_own_runtime_ports("dev-7", str(other)) is False
    assert other.exists(), "他 tag 文件必须保留"


# ---------------------------------------------------------------------------
# 6. HSG 重试
# ---------------------------------------------------------------------------
def test_should_retry_hsg_status_matrix():
    assert set(start_dev.hsg_retry_statuses()) == {"failed", "unavailable"}
    for status in ("failed", "unavailable"):
        assert start_dev.should_retry_hsg(status) is True
    for status in ("disabled", "starting", "ready", "attached", None, "foreign"):
        assert start_dev.should_retry_hsg(status) is False


def test_run_hsg_retry_loop_recovers_on_second_attempt():
    seq = [{"status": "failed"}, {"status": "ready"}]
    sleeps = []
    res = start_dev.run_hsg_retry_loop(
        lambda: seq.pop(0), attempts=6, interval_s=0.01,
        sleep_fn=lambda s: sleeps.append(s),
        should_stop=lambda: False, log_fn=None)
    assert res == {"status": "ready", "attempts": 2}
    assert len(sleeps) == 1, "成功前只应 sleep 一次"


def test_run_hsg_retry_loop_bounded_never_exceeds_attempts():
    sleeps = []
    res = start_dev.run_hsg_retry_loop(
        lambda: {"status": "failed"}, attempts=3, interval_s=1.0,
        sleep_fn=lambda s: sleeps.append(s),
        should_stop=lambda: False, log_fn=None)
    assert res == {"status": "failed", "attempts": 3}
    assert len(sleeps) == 2, "最后一次失败后不得再 sleep"


def test_run_hsg_retry_loop_stops_early():
    res = start_dev.run_hsg_retry_loop(
        lambda: {"status": "failed"}, attempts=5, interval_s=0.0,
        sleep_fn=lambda s: None,
        should_stop=lambda: True, log_fn=None)
    assert res["attempts"] == 0 and res["status"] == "stopped"


# ---------------------------------------------------------------------------
# 7. InstanceLock
# ---------------------------------------------------------------------------
def test_instance_lock_exclusive_and_releasable(tmp_path):
    lock_path = str(tmp_path / ".instance.lock")
    first = start_dev.InstanceLock("dev-7", path=lock_path)
    second = start_dev.InstanceLock("dev-7", path=lock_path)

    assert first.acquire() is True
    try:
        assert second.acquire() is False, "同实例第二持有者必须失败"
        with open(lock_path, "r", encoding="utf-8") as f:
            payload = json.load(f)
        assert payload["pid"] == os.getpid()
        assert payload["tag"] == "dev-7"
    finally:
        first.release()

    assert second.acquire() is True, "释放后必须可获取"
    second.release()


# ---------------------------------------------------------------------------
# 8. lease TTL 消费（resolve_live_shared_kernel_port）
# ---------------------------------------------------------------------------
LEASE_ID = "lease-abc"


def _write_lease(path, port):
    with open(path, "w", encoding="utf-8") as f:
        json.dump({"kind": "kernel_lease", "leaseId": LEASE_ID, "state": "ready",
                   "pid": 4242, "actualPort": port, "canonicalPort": 4096}, f)


def _write_ttl(lease_path, *, renewed_at_ms, ttl_ms=30000, lease_id=LEASE_ID):
    with open(str(lease_path) + ".ttl.json", "w", encoding="utf-8") as f:
        json.dump({"schema": "eureka-kernel-lease-ttl/v1", "kind": "kernel_lease_ttl",
                   "leaseId": lease_id, "ttlMs": ttl_ms,
                   "renewedAtMs": renewed_at_ms, "state": "ready"}, f)


@pytest.fixture
def ttl_env(tmp_path, monkeypatch):
    lease_path = str(tmp_path / "kernel_instance.json")
    monkeypatch.setenv("EUREKA_KERNEL_LEASE_PATH", lease_path)
    monkeypatch.setattr(start_dev, "_pid_alive", lambda pid: True)
    monkeypatch.setattr(start_dev, "_kernel_port_alive",
                        lambda port, timeout_s=3.5: True)
    monkeypatch.setattr(start_dev, "port_owner", lambda port: None)
    _write_lease(lease_path, 4097)
    return lease_path


def test_ttl_absent_keeps_lease(ttl_env):
    assert not os.path.isfile(ttl_env + ".ttl.json")
    assert start_dev.resolve_live_shared_kernel_port()[:2] == (4097, "lease")


def test_ttl_valid_keeps_lease(ttl_env):
    now_ms = int(time.time() * 1000)
    _write_ttl(ttl_env, renewed_at_ms=now_ms - 1000, ttl_ms=30000)
    assert start_dev.resolve_live_shared_kernel_port()[:2] == (4097, "lease")


def test_ttl_expired_falls_back_to_canonical(ttl_env):
    now_ms = int(time.time() * 1000)
    _write_ttl(ttl_env, renewed_at_ms=now_ms - 60000, ttl_ms=30000)
    assert start_dev.resolve_live_shared_kernel_port()[:2] == (4096, "canonical")


def test_ttl_lease_id_mismatch_falls_back(ttl_env):
    now_ms = int(time.time() * 1000)
    _write_ttl(ttl_env, renewed_at_ms=now_ms - 1, ttl_ms=30000, lease_id="other-lease")
    assert start_dev.resolve_live_shared_kernel_port()[:2] == (4096, "canonical")


# ---------------------------------------------------------------------------
# 9. shared 逐字不变（build_instance_env 静态断言）
# ---------------------------------------------------------------------------
_SHARED_CLEAN_KEYS = (
    "EUREKA_ISOLATION", "EUREKA_SPECTRUM_OFFSET", "EUREKA_INSTANCE_TAG",
    "EUREKA_PROKARYON_PORT", "EUREKA_BRIDGE_PORT", "EUREKA_HSG_PORT",
    "EUREKA_KERNEL_LEASE_PATH", "EUREKA_BRIDGE_STANDALONE_GUARD_PATH",
    "EUREKA_TRUTH_DB", "EUREKA_KERNEL_STANDALONE_GUARD_PATH",
)


def test_build_instance_env_shared_has_no_full_injection(monkeypatch):
    for key in _SHARED_CLEAN_KEYS:
        monkeypatch.delenv(key, raising=False)
    env, ports, tag, offset, rp_path = start_dev.build_instance_env(
        False, kernel_backend="prokaryon", prokaryon_port=23336, isolation="shared")
    for key in ("EUREKA_KERNEL_LEASE_PATH", "EUREKA_BRIDGE_STANDALONE_GUARD_PATH",
                "EUREKA_TRUTH_DB"):
        assert key not in env, f"shared 不得注入 {key}"
    assert ports["bridge"] == start_dev._rp.base_no_offset("bridge")
    assert ports["kernel"] == 23336, "shared 必须保持传入核口"


def test_build_instance_env_full_isolates_bridge_and_paths(monkeypatch):
    for key in _SHARED_CLEAN_KEYS:
        monkeypatch.delenv(key, raising=False)
    monkeypatch.setenv("EUREKA_ISOLATION", "full")
    monkeypatch.setenv("EUREKA_SPECTRUM_OFFSET", "7")
    monkeypatch.setenv("EUREKA_INSTANCE_TAG", "dev-7")
    env, ports, tag, offset, rp_path = start_dev.build_instance_env(
        False, kernel_backend="prokaryon", prokaryon_port=23343, isolation="full")
    assert ports["bridge"] == start_dev._rp.base("bridge")
    assert ports["kernel"] == 23343
    assert env["EUREKA_KERNEL_LEASE_PATH"]
    assert os.path.join("instances", "dev-7") in env["EUREKA_TRUTH_DB"]
    assert env.get("EUREKA_BRIDGE_BIND_MODE") == "strict"


# ---------------------------------------------------------------------------
# 10. W3 修正：stop 等待端口必须排除他实例 owner 的相邻端口（api1 撞号）
# ---------------------------------------------------------------------------
def test_stop_wait_ports_excludes_foreign_api1(monkeypatch):
    state = {
        "pid": 999999,
        "ports": {"vite": 5256, "api": 23416, "api1": 23417},
        "hsg": {"port": 8779, "owned": False},
        "bridge": {"port": 8770, "owned": False},
        "kernel": {"port": 23336},
    }
    owners = {5256: 111, 23416: 111, 23417: 222}  # 23417 属他实例
    monkeypatch.setattr(start_dev, "port_owner", lambda p: owners.get(int(p)))
    got = start_dev._stop_wait_ports(state, "shared", {111}, strict_filter=True)
    assert 23417 not in got, "他实例 owner 的 api1 不得计入本实例等待端口"
    assert 5256 in got and 23416 in got


def test_stop_wait_ports_keeps_mode_ports_and_free_ports(monkeypatch):
    state = {
        "pid": 999999,
        "ports": {"vite": 5260, "api": 23420, "api1": 23421},
        "hsg": {"port": 8866, "owned": True},
        "bridge": {"port": 8857, "owned": False},
        "kernel": {"port": 23423},
    }
    # 555 为本实例（如 dev / hsg），其余端口空闲（owner None）
    monkeypatch.setattr(start_dev, "port_owner", lambda p: 555 if int(p) == 8866 else None)
    got = start_dev._stop_wait_ports(state, "full", {555}, strict_filter=True)
    for p in (5260, 23420, 23421, 8866, 8857, 23423):
        assert p in got, f"full 模式等待端口应包含 {p}"


def test_stop_wait_ports_non_strict_keeps_legacy_set(monkeypatch):
    state = {"ports": {"vite": 1, "api": 2, "api1": 3},
             "hsg": {"port": 4, "owned": True},
             "bridge": {"port": 5, "owned": True},
             "kernel": {"port": 6}}
    monkeypatch.setattr(start_dev, "port_owner", lambda p: 777)
    got = start_dev._stop_wait_ports(state, "shared", set(), strict_filter=False)
    assert got == [1, 2, 3, 4, 5]
