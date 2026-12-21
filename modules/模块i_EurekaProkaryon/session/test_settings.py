"""F701 设置页后端测试（校验 / 原子回滚 / 持久化 / 只读遥测 / HTTP 面）。

时间墙：conftest.py（单例 ≤30s、整轮 ≤120s，代码级 Timer + os._exit）。
"""

from __future__ import annotations

import json
import os
import sys

import pytest

_HERE = os.path.dirname(os.path.abspath(__file__))
_MODULE_DIR = os.path.dirname(_HERE)
_AEP_DIR = os.path.join(_MODULE_DIR, "aep")
for _path in (_HERE, _AEP_DIR):
    if _path not in sys.path:
        sys.path.insert(0, _path)

from e2e_harness import (http as h_http, start_exec, start_gateway,  # noqa: E402
                         stop_exec, temp_db)
from errors import ExecutionError  # noqa: E402
from pool import Pool, PoolConfig  # noqa: E402
from settings import SettingsService  # noqa: E402
from telemetry import collect_telemetry  # noqa: E402


def _pool(**kwargs) -> Pool:
    config = {
        "mode": "adaptive", "min_shards": 1, "max_shards": 4,
        "target_shards": 2, "target_sessions_per_shard": 2,
        # 夹具隔离：settings 语义测试不应被宿主机内存水位（AEP resource guard）左右（D-T4）
        "mem_watermark_mb": 1, "avail_floor_mb": 1,
    }
    config.update(kwargs)
    return Pool(PoolConfig(**config).normalize(), manage_processes=False)


def _service(pool: Pool, tmp_path, **kwargs) -> SettingsService:
    return SettingsService(pool=pool, path=str(tmp_path / "settings.json"),
                           persist=True, **kwargs)


# --------------------------------------------------------------- validation
def test_invalid_config_is_rejected_and_does_not_touch_pool(tmp_path):
    pool = _pool()
    service = _service(pool, tmp_path)
    before = (pool.config.mode, pool.config.min_shards, pool.config.max_shards,
              pool.config.high_watermark, pool.config.low_watermark)
    with pytest.raises(ExecutionError) as excinfo:
        service.put({"mode": "adaptive",
                     "config": {"high_watermark": 0.2, "low_watermark": 0.4}})
    assert excinfo.value.code == "EUREKA_BAD_CONFIG"
    assert not (tmp_path / "settings.json").exists(), "校验失败不得落盘"

    with pytest.raises(ExecutionError) as excinfo:
        service.put({"mode": "adaptive",
                     "config": {"min_shards": 5, "max_shards": 2}})
    assert excinfo.value.code == "EUREKA_BAD_CONFIG"

    after = (pool.config.mode, pool.config.min_shards, pool.config.max_shards,
             pool.config.high_watermark, pool.config.low_watermark)
    assert after == before, "校验失败必须保持旧配置"


def test_adaptive_put_persists_and_reloads(tmp_path):
    pool = _pool()
    service = _service(pool, tmp_path)
    result = service.put({
        "mode": "adaptive",
        "config": {"min_shards": 2, "max_shards": 4,
                   "target_sessions_per_shard": 3,
                   "high_watermark": 0.8, "low_watermark": 0.2,
                   "cooldown_ms": 1234},
    })
    assert result["schema_version"] == 1
    assert result["mode"] == "adaptive"
    assert result["readonly_fields"] == []
    assert pool.config.min_shards == 2 and pool.config.max_shards == 4
    assert pool.config.target_sessions_per_shard == 3
    assert pool.config.high_watermark == 0.8
    assert pool.config.scale_cooldown_ms == 1234

    path = tmp_path / "settings.json"
    raw = json.loads(path.read_text(encoding="utf-8"))
    assert raw["schema_version"] == 1
    assert raw["config"]["high_watermark"] == 0.8

    fresh = SettingsService(pool=pool, path=str(path), persist=True)
    assert fresh.load() is True
    assert fresh.get()["config"]["max_shards"] == 4
    assert fresh.get()["config"]["cooldown_ms"] == 1234


# ------------------------------------------------------------------ manual
def test_manual_pins_n_and_marks_other_fields_readonly(tmp_path):
    pool = _pool()
    service = _service(pool, tmp_path)
    assert len(pool.alive_shards()) == 2

    result = service.put({"mode": "manual", "config": {"n_shards": 4}})
    assert result["mode"] == "manual"
    assert pool.config.min_shards == pool.config.max_shards == 4
    assert pool.config.target_sessions_per_shard == 4
    assert len(pool.alive_shards()) == 4
    assert result["config"]["n_shards"] == 4
    assert "min_shards" in result["readonly_fields"]
    assert "n_shards" not in result["readonly_fields"]

    result = service.put({"mode": "manual", "config": {"n_shards": 1}})
    assert result["config"]["n_shards"] == 1
    assert len(pool.alive_shards()) == 1
    assert pool.config.min_shards == 1


def test_manual_shrink_blocked_by_live_session_rolls_back(tmp_path):
    pool = _pool(target_shards=3, max_shards=4)
    assert len(pool.alive_shards()) == 3
    pool.bind_session("live-1", "shard-3", "idle")
    service = _service(pool, tmp_path)

    with pytest.raises(ExecutionError) as excinfo:
        service.put({"mode": "manual", "config": {"n_shards": 1}})
    assert excinfo.value.code == "EUREKA_BAD_CONFIG"
    assert len(pool.alive_shards()) == 3, "缩容被阻止时必须回滚，不得半套"
    assert pool.config.mode == "adaptive"
    assert "live-1" in pool.all_sessions()
    assert not (tmp_path / "settings.json").exists()


# -------------------------------------------------------------- persistence
def test_corrupt_settings_fail_closed_and_untouched(tmp_path):
    path = tmp_path / "settings.json"
    path.write_text("{not-json", encoding="utf-8")
    pool = _pool()
    before = (pool.config.mode, pool.config.min_shards, pool.config.max_shards)
    service = SettingsService(pool=pool, path=str(path), persist=True)

    assert service.load() is False
    assert service.telemetry()["load_error"]
    assert (pool.config.mode, pool.config.min_shards, pool.config.max_shards) == before
    assert path.read_text(encoding="utf-8") == "{not-json", "fail-closed 不得覆写损坏文件"

    bad = tmp_path / "bad.json"
    bad.write_text(json.dumps({"mode": "adaptive",
                               "config": {"high_watermark": 0.1,
                                          "low_watermark": 0.9}}), encoding="utf-8")
    service2 = SettingsService(pool=_pool(), path=str(bad), persist=True)
    assert service2.load() is False
    assert bad.exists(), "损坏配置不得被删除"


# ---------------------------------------------------------------- telemetry
def test_telemetry_is_read_only_and_has_required_fields(tmp_path):
    pool = _pool()
    pool.bind_session("s1", "shard-1", "idle")
    service = _service(pool, tmp_path)

    before = {
        "alive": list(pool.alive_shards()),
        "scale_events": len(pool.scale_events()),
        "config": (pool.config.min_shards, pool.config.max_shards),
    }
    first = collect_telemetry(pool)
    second = collect_telemetry(pool)
    third = service.telemetry()

    for key in ("schema_version", "N", "sessions_per_process", "rss_bytes",
                "shards", "scale_count", "migration_count", "active_sessions"):
        assert key in first, f"telemetry 缺 {key}"
    assert isinstance(first["rss_bytes"], int) and first["rss_bytes"] >= 0
    assert first["shards"]["current"] == 2
    for key in ("current", "min", "max", "target"):
        assert key in first["shards"]
    assert first["N"] == second["N"] == third["N"]
    assert first["shards"] == second["shards"] == third["shards"]
    assert (list(pool.alive_shards()), len(pool.scale_events()),
            (pool.config.min_shards, pool.config.max_shards)) == \
        (before["alive"], before["scale_events"], before["config"]), \
        "遥测不得有写路径副作用"

    # 同值 PUT 后 N/分片不变（写设置本身可以改 scale_count，但遥测字段只读）
    n_before = collect_telemetry(pool)["N"]
    service.put({"mode": "adaptive",
                 "config": {"min_shards": 1, "max_shards": 4,
                            "target_sessions_per_shard": 2}})
    after = collect_telemetry(pool)
    assert after["N"] == n_before
    assert after["shards"]["current"] == 2


# ------------------------------------------------------------------- HTTP
@pytest.fixture
def stack_factory():
    created: list[tuple[object, dict, str]] = []

    def _make(shards: int = 1, **kwargs) -> dict:
        db_path = temp_db("f701_settings")
        gateway, token = start_gateway(db_path)
        stack = start_exec(gateway_url=gateway.write_url, token=token,
                           shards=shards, **kwargs)
        created.append((gateway, stack, db_path))
        return {"gateway": gateway, "token": token, "db_path": db_path, **stack}

    try:
        yield _make
    finally:
        for gateway, stack, db_path in reversed(created):
            stop_exec(stack)
            try:
                gateway.stop()
            except Exception:  # noqa: BLE001
                pass
            for suffix in ("", "-wal", "-shm"):
                try:
                    os.remove(db_path + suffix)
                except OSError:
                    pass


def test_http_settings_and_telemetry(stack_factory, tmp_path):
    stack = stack_factory(shards=1, mode="adaptive", min_shards=1, max_shards=3,
                          target_shards=1, target_sessions_per_shard=2,
                          scale_cooldown_ms=0)
    pool = stack["pool"]
    service = SettingsService(pool=pool, controller=stack["controller"],
                              migrator=stack["router"].drain,
                              path=str(tmp_path / "settings.json"), persist=True)
    stack["app"].settings = service

    status, body = h_http(stack["host"], stack["http_port"], "GET", "/settings")
    assert status == 200, body
    assert body["schema_version"] == 1
    assert body["mode"] == "adaptive"
    assert body["readonly_fields"] == []
    for key in ("min_shards", "max_shards", "target_sessions_per_shard",
                "high_watermark", "low_watermark", "cooldown_ms", "n_shards"):
        assert key in body["config"]
    for key in ("N", "sessions_per_process", "rss_bytes", "shards",
                "scale_count", "migration_count"):
        assert key in body["telemetry"]

    status, body = h_http(stack["host"], stack["http_port"], "PUT", "/settings",
                          {"mode": "adaptive",
                           "config": {"high_watermark": 0.1, "low_watermark": 0.9}})
    assert status == 400, body
    assert body["code"] == "EUREKA_BAD_CONFIG"
    assert pool.config.high_watermark == 0.75

    status, body = h_http(stack["host"], stack["http_port"], "PUT", "/settings",
                          {"mode": "manual", "config": {"n_shards": 2}})
    assert status == 200, body
    assert body["mode"] == "manual"
    assert body["config"]["n_shards"] == 2
    assert body["config"]["min_shards"] == 2
    assert "min_shards" in body["readonly_fields"]
    assert len(pool.alive_shards()) == 2

    status, telemetry = h_http(stack["host"], stack["http_port"], "GET", "/telemetry")
    assert status == 200, telemetry
    assert telemetry["schema_version"] == 1
    assert telemetry["N"] == 2
    assert telemetry["shards"]["current"] == 2

    status, health = h_http(stack["host"], stack["http_port"], "GET", "/healthz")
    assert status == 200
    assert "pool" in health and "counters" in health
