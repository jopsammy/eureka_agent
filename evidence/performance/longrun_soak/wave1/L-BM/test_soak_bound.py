# -*- coding: utf-8 -*-
"""soak Wave2a L-BM 定向 RED->GREEN 测试：无界内存结构。

覆盖：
  1. bridge._message_cache 键无界（put 无上限 / TTL 过期不删键）
  2. aep controller._released_tokens 每会话列表无界
  3. aep controller._migrations 条目无界
  4. aep pool._scale_events 列表无界（且裁剪后总数计数不失真）

RED  = 修前断言失败（证明无界确实发生）
GREEN= 修后通过
"""
import os
import sys
import time
import types

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))

# --- bridge import -------------------------------------------------------
_MODULES = os.path.join(REPO, "modules")
if _MODULES not in sys.path:
    sys.path.insert(0, _MODULES)
import 模块0_核适配层.u0_http_bridge as bridge  # noqa: E402

# --- aep import ----------------------------------------------------------
_AEP = os.path.join(REPO, "modules", "模块i_EurekaProkaryon", "aep")
_AEP_SESSION = os.path.join(REPO, "modules", "模块i_EurekaProkaryon", "session")
for _p in (_AEP, _AEP_SESSION):
    if _p not in sys.path:
        sys.path.insert(0, _p)
import controller as controller_mod  # noqa: E402
import pool as pool_mod  # noqa: E402


def test_bridge_message_cache_bounded():
    bridge._message_cache.clear()
    n = 600
    for i in range(n):
        bridge._bp8_message_cache_put("ses_%d" % i, [{"m": i}])
    cap = int(getattr(bridge, "_BP8_MESSAGE_CACHE_MAX", 512))
    observed = len(bridge._message_cache)
    bridge._message_cache.clear()
    assert observed <= cap, (
        "消息缓存键无界: 写入 %d 个会话后驻留 %d 个键(上限应 <= %d)" % (n, observed, cap)
    )


def test_bridge_message_cache_expired_key_removed():
    bridge._message_cache.clear()
    stale = int(time.time() * 1000) - 10_000
    bridge._message_cache["ses_expired"] = {"cached_at_ms": stale, "data": [1]}
    got = bridge._bp8_message_cache_get("ses_expired")
    assert got is None, "过期缓存应 miss"
    present = "ses_expired" in bridge._message_cache
    bridge._message_cache.clear()
    assert not present, "TTL 过期键未被删除：过期后仍驻留(无界累积根因)"


class _FakeLease:
    def __init__(self, sid, executor, shard, token, state="active"):
        self.session_id = sid
        self.executor_id = executor
        self.shard_id = shard
        self.fencing_token = token
        self.state = state
        self.acquired_at_ms = 0
        self.expires_at_ms = 10 ** 12
        self.updated_at_ms = 0


class _FakePort:
    def __init__(self):
        self._leases = {}

    def seed(self, sid, shard="s0", token=1):
        self._leases[sid] = _FakeLease(sid, "e-" + shard, shard, token)

    def get_lease(self, sid):
        return self._leases.get(sid)

    def acquire(self, session_id, executor_id, shard_id, ttl_ms):
        prev = self._leases.get(session_id)
        tok = int(prev.fencing_token) + 1 if prev is not None else 1
        lease = _FakeLease(session_id, executor_id, shard_id, tok)
        self._leases[session_id] = lease
        return lease

    def release(self, session_id, executor_id, shard_id, fencing_token):
        lease = self._leases.get(session_id)
        if lease is None:
            lease = _FakeLease(session_id, executor_id, shard_id, int(fencing_token))
            self._leases[session_id] = lease
        return lease

    def list_leases(self):
        return list(self._leases.values())


def test_aep_released_tokens_bounded():
    ctrl = controller_mod.AepController(_FakePort(), "exec")
    sid = "sess-rel"
    ctrl.port.seed(sid)
    n = 1100
    for i in range(n):
        ctrl.release(sid, i, executor_id="e-s0", shard_id="s0")
    tokens = ctrl.released_tokens(sid)
    cap = int(getattr(controller_mod, "_RELEASED_TOKENS_MAX", 256))
    assert len(tokens) <= cap, (
        "released_tokens 无界: %d 次释放后保留 %d 个 token(上限应 <= %d)"
        % (n, len(tokens), cap)
    )
    assert len(tokens) > 0, "裁剪后不应清空整个窗口"


def test_aep_migrations_bounded():
    ctrl = controller_mod.AepController(_FakePort(), "exec")
    n = 1100
    for i in range(n):
        sid = "sess-mig-%d" % i
        ctrl.port.seed(sid, shard="s0", token=1)
        ctrl.handoff(sid, "s0", "s1", seq_watermark=1)
    cap = int(getattr(controller_mod, "_MIGRATIONS_MAX", 1024))
    observed = len(ctrl._migrations)
    assert observed <= cap, (
        "_migrations 无界: %d 次唯一迁移后保留 %d 条(上限应 <= %d)"
        % (n, observed, cap)
    )
    assert ctrl.migrations_total == n, "migrations_total 应保持累计总数 %d" % n


def test_aep_pool_scale_events_bounded_and_counters_exact():
    pool = pool_mod.Pool(manage_processes=False, shard_ids=["s-1"])
    # 构造器已记录 1 条 adopt 事件
    base_total = pool.scale_events_total
    n = 1000
    for i in range(n):
        pool._record_scale(1, 2 if i % 2 == 0 else 1, "test", False, 0)
    cap = int(getattr(pool_mod, "_SCALE_EVENTS_MAX", 512))
    retained = len(pool.scale_events())
    total = pool.scale_events_total
    assert retained <= cap, (
        "_scale_events 无界: 写入 %d 条后保留 %d(上限应 <= %d)"
        % (n, retained, cap)
    )
    assert total == base_total + n, "scale_events_total 应保持累计总数(%d+%d)" % (base_total, n)


if __name__ == "__main__":
    failures = []
    for name, fn in list(globals().items()):
        if name.startswith("test_") and callable(fn):
            try:
                fn()
                print("PASS", name)
            except AssertionError as exc:
                failures.append((name, str(exc)))
                print("FAIL", name, "->", exc)
            except Exception as exc:  # noqa: BLE001
                failures.append((name, repr(exc)))
                print("ERROR", name, "->", repr(exc))
    print("---- SUMMARY: %d failed ----" % len(failures))
    sys.exit(1 if failures else 0)
