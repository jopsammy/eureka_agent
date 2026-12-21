"""AEP 控制器：放置（session-affine）+ lease 获取/续期/释放 + fencing（单调）+ handoff。

关键纪律（architecture_contract@0 §四 / execution_contract@0 §四）：
- 冲突**显式失败**（409 + 机器可读 code）：不自动抢锁、不静默等待、不无条件覆盖 holder。
- `fencing_token` **单调**：gateway 的 acquire（同 holder 续租）与 renew 都使 token +1；
  调用方必须使用响应返回的新 token（旧 token 写入 → 409 `EUREKA_FENCING_STALE`）。
- 写权由 fencing token 决定，不由放置决定。

**网关能力缺口（闸门项，不自行补）**：gateway 未暴露 `/internal/lease/drain`，故 lease 无
`draining` 落账态。跨分片交接实现为 `release(旧 holder) → acquire(新 holder)`（token 仍严格 +1）。
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

ERR_BAD_REQUEST = "EUREKA_BAD_REQUEST"
ERR_LEASE_HELD = "EUREKA_LEASE_HELD"
ERR_FENCING_STALE = "EUREKA_FENCING_STALE"
ERR_SHARD_DOWN = "EUREKA_SHARD_DOWN"

# soak L-BM（2026-12-05）：控制器内存结构容量上限。旧实现只 append、从不裁剪，
# `_released_tokens`（每会话 token 列表）与 `_migrations`（每唯一迁移一条）随运行
# 无界增长。此处保留近期窗口，超出按插入顺序淘汰最旧条目。
_RELEASED_TOKENS_MAX = 256
_MIGRATIONS_MAX = 1024


class AepError(Exception):
    """AEP 显式错误（HTTP 409/400 + 机器可读 code）。"""

    def __init__(self, code: str, message: str, status: int = 409,
                 details: dict | None = None, session_id: str | None = None) -> None:
        super().__init__(message)
        self.code = code
        self.message = message
        self.status = status
        self.details = details
        self.session_id = session_id

    def to_body(self) -> dict:
        return {"code": self.code, "message": self.message,
                "session_id": self.session_id, "details": self.details}


def _wrap(exc: BaseException, session_id: str | None = None) -> AepError:
    if isinstance(exc, AepError):
        return exc
    code = getattr(exc, "code", None) or "EUREKA_SHARD_DOWN"
    status = getattr(exc, "status", 409)
    details = getattr(exc, "details", None)
    return AepError(code, str(exc), status=status, details=details,
                    session_id=getattr(exc, "session_id", session_id))


@dataclass(frozen=True)
class LeaseView:
    session_id: str
    executor_id: str
    shard_id: str
    fencing_token: int
    state: str
    acquired_at_ms: int
    expires_at_ms: int
    updated_at_ms: int

    @classmethod
    def of(cls, lease: Any) -> "LeaseView":
        return cls(
            session_id=lease.session_id,
            executor_id=lease.executor_id,
            shard_id=lease.shard_id,
            fencing_token=int(lease.fencing_token),
            state=lease.state,
            acquired_at_ms=int(lease.acquired_at_ms),
            expires_at_ms=int(lease.expires_at_ms),
            updated_at_ms=int(lease.updated_at_ms),
        )

    def to_dict(self) -> dict:
        return {
            "session_id": self.session_id,
            "executor_id": self.executor_id,
            "shard_id": self.shard_id,
            "fencing_token": int(self.fencing_token),
            "state": self.state,
            "acquired_at_ms": int(self.acquired_at_ms),
            "expires_at_ms": int(self.expires_at_ms),
            "updated_at_ms": int(self.updated_at_ms),
        }


class Placement:
    """session-affine 放置：同 (session_id, eligible) 必得同一 shard（确定性）。"""

    def __init__(self, pool: Any) -> None:
        self.pool = pool

    def eligible(self) -> list[str]:
        return self.pool.eligible_shards()

    def place(self, session_id: str) -> str:
        # 与 Pool.place 同源：容量感知 + 无槽有界等待 + 超时 fail-closed。
        return self.pool.place(session_id)


class AepController:
    def __init__(self, port: Any, executor_id: str, *, pool: Any = None,
                 lease_ttl_ms: int = 30000) -> None:
        self.port = port
        self.executor_id = executor_id
        self.pool = pool
        self.lease_ttl_ms = int(lease_ttl_ms)
        self.placement = Placement(pool) if pool is not None else None
        self._migrations: dict[tuple, dict] = {}
        self._released_tokens: dict[str, list[int]] = {}
        self.migrations_total = 0

    # ------------------------------------------------------------------ lease
    def executor_for(self, shard_id: str) -> str:
        return f"{self.executor_id}-{shard_id}" if self.executor_id else f"exec-{shard_id}"

    def acquire(self, session_id: str, shard_id: str | None = None) -> LeaseView:
        target = shard_id
        if target is None:
            if self.placement is None:
                raise AepError(ERR_SHARD_DOWN, "无放置器，无法选择分片")
            target = self.placement.place(session_id)
        try:
            lease = self.port.acquire(session_id=session_id,
                                      executor_id=self.executor_for(target),
                                      shard_id=target,
                                      ttl_ms=self.lease_ttl_ms)
        except Exception as exc:
            raise _wrap(exc, session_id) from exc
        return LeaseView.of(lease)

    def renew(self, session_id: str, fencing_token: int) -> LeaseView:
        lease = self.lease(session_id)
        if lease is None:
            raise AepError(ERR_FENCING_STALE, "无 lease", details={"actual_token": None},
                           session_id=session_id)
        try:
            renewed = self.port.renew(session_id=session_id, executor_id=lease.executor_id,
                                      shard_id=lease.shard_id,
                                      fencing_token=int(fencing_token))
        except Exception as exc:
            raise _wrap(exc, session_id) from exc
        return LeaseView.of(renewed)

    def release(self, session_id: str, fencing_token: int,
                executor_id: str | None = None, shard_id: str | None = None) -> LeaseView:
        lease = self.lease(session_id)
        executor = executor_id or (lease.executor_id if lease else None)
        shard = shard_id or (lease.shard_id if lease else None)
        if executor is None or shard is None:
            raise AepError(ERR_FENCING_STALE, "无 lease，无法定位 holder",
                           details={"actual_token": None}, session_id=session_id)
        try:
            released = self.port.release(session_id=session_id, executor_id=executor,
                                         shard_id=shard, fencing_token=int(fencing_token))
        except Exception as exc:
            raise _wrap(exc, session_id) from exc
        self._remember_released_token(session_id, int(fencing_token))
        return LeaseView.of(released)

    def lease(self, session_id: str) -> LeaseView | None:
        try:
            raw = self.port.get_lease(session_id)
        except Exception as exc:
            raise _wrap(exc, session_id) from exc
        return None if raw is None else LeaseView.of(raw)

    def leases(self) -> list[LeaseView]:
        try:
            return [LeaseView.of(lease) for lease in self.port.list_leases()]
        except Exception as exc:
            raise _wrap(exc) from exc

    def verify_write(self, session_id: str, fencing_token: int) -> LeaseView:
        lease = self.lease(session_id)
        if lease is None or lease.state != "active" or lease.fencing_token != int(fencing_token):
            raise AepError(
                ERR_FENCING_STALE, "写入被拒（token 过期 / 非 holder / 非 active）",
                details={"expected_token": int(fencing_token),
                         "actual_token": None if lease is None else lease.fencing_token},
                session_id=session_id,
            )
        return lease

    # ------------------------------------------------------------ drain/handoff
    def drain(self, session_id: str, target_shard_id: str | None = None) -> dict:
        """A0：gateway 无 draining 态 → 由 exec 侧 router 做“停路由 + 交接”，本控制器只报缺口。"""
        raise AepError(
            ERR_BAD_REQUEST,
            "gateway 未提供 lease drain 状态；跨分片交接请经 exec router（release→acquire）",
            status=400,
            details={"session_id": session_id},
            session_id=session_id,
        )

    def handoff(self, session_id: str, from_shard: str, to_shard: str,
                seq_watermark: int, target_token: int | None = None,
                old_token: int | None = None,
                old_executor: str | None = None) -> dict:
        """跨分片交接（幂等）：release(旧) → acquire(新)，token 严格 +1。"""
        if from_shard == to_shard:
            raise AepError(ERR_BAD_REQUEST, "from_shard 与 to_shard 相同")
        key = (session_id, from_shard, to_shard, target_token)
        current = self.lease(session_id)
        cached = self._migrations.get(key)
        if cached is not None and current is not None and current.state == "active" and \
                current.shard_id == to_shard and current.fencing_token == int(cached["fencing_token"]):
            result = dict(cached)
            result["idempotent"] = True
            return result

        if current is None:
            raise AepError(ERR_LEASE_HELD, "session 无 lease，无法 handoff",
                           details={"session_id": session_id})
        if current.shard_id != from_shard:
            raise AepError(ERR_LEASE_HELD, "from_shard 不是当前 holder",
                           details={"current_shard_id": current.shard_id,
                                    "holder_executor_id": current.executor_id},
                           session_id=session_id)
        holder_token = int(old_token if old_token is not None else current.fencing_token)
        holder_executor = old_executor or current.executor_id
        expected = int(target_token) if target_token is not None else holder_token + 1
        if holder_token != current.fencing_token:
            raise AepError(ERR_FENCING_STALE, "旧 token 与网关不一致",
                           details={"expected_token": holder_token,
                                    "actual_token": current.fencing_token},
                           session_id=session_id)

        try:
            if current.state == "active":
                self.port.release(session_id=session_id, executor_id=holder_executor,
                                  shard_id=from_shard, fencing_token=holder_token)
            new_lease = self.port.acquire(session_id=session_id,
                                          executor_id=self.executor_for(to_shard),
                                          shard_id=to_shard, ttl_ms=self.lease_ttl_ms)
        except Exception as exc:
            raise _wrap(exc, session_id) from exc

        if target_token is not None and int(new_lease.fencing_token) != expected:
            raise AepError(ERR_FENCING_STALE, "handoff token 非单调 +1",
                           details={"expected_token": expected,
                                    "actual_token": int(new_lease.fencing_token)},
                           session_id=session_id)
        self._remember_released_token(session_id, holder_token)

        result = {
            "session_id": session_id,
            "from_shard_id": from_shard,
            "to_shard_id": to_shard,
            "fencing_token": int(new_lease.fencing_token),
            "state": new_lease.state,
            "seq_watermark": int(seq_watermark),
            "next_expected_seq": int(seq_watermark) + 1,
            "idempotent": False,
        }
        self._remember_migration(key, result)
        self.migrations_total += 1
        if self.pool is not None:
            self.pool.record_migration()
            self.pool.migrate_session(session_id, to_shard)
        return result

    def release_quietly(self, session_id: str, fencing_token: int,
                        executor_id: str | None = None, shard_id: str | None = None) -> bool:
        try:
            self.release(session_id, fencing_token, executor_id=executor_id, shard_id=shard_id)
            return True
        except Exception:
            return False

    def _remember_released_token(self, session_id: str, token: int) -> None:
        """记录已释放 token，保留每会话最近 `_RELEASED_TOKENS_MAX` 个（soak L-BM 有界）。"""
        tokens = self._released_tokens.setdefault(session_id, [])
        tokens.append(int(token))
        overflow = len(tokens) - int(_RELEASED_TOKENS_MAX)
        if overflow > 0:
            del tokens[:overflow]

    def _remember_migration(self, key: tuple, result: dict) -> None:
        """记录迁移结果用于幂等回放，超出 `_MIGRATIONS_MAX` 按插入顺序淘汰最旧（soak L-BM）。"""
        self._migrations[key] = {k: v for k, v in result.items() if k != "idempotent"}
        overflow = len(self._migrations) - int(_MIGRATIONS_MAX)
        if overflow > 0:
            for stale_key in list(self._migrations.keys())[:overflow]:
                self._migrations.pop(stale_key, None)

    def released_tokens(self, session_id: str) -> list[int]:
        return list(self._released_tokens.get(session_id, []))

    def assert_single_active(self, session_id: str) -> int:
        return len([lease for lease in self.leases()
                    if lease.session_id == session_id and lease.state == "active"])
