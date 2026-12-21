"""设置页后端：Adaptive / Manual 配置 + 校验 + 原子应用 + 持久化。

- **Adaptive**：min/max/target sessions per shard/high/low watermark/cooldown 可写；
- **Manual**：`n_shards` 可写（min=max=target=n），其余只读；
- **Fixed**：钉死 N，已处于 fixed 时不允许通过设置页扩缩；
- **原子应用**：先校验 → 暂存旧配置 → 应用 → 失败整体回滚（配置 + N），不半套；
- **持久化**：`settings.json`（默认模块 `data/`，可用 `EUREKA_AEP_SETTINGS_PATH` 覆写），
  启动加载；文件损坏 → fail-closed，保持当前运行配置不动并记录 `load_error`。

HTTP 层只做传输，校验与回滚全部在本模块内完成。
"""

from __future__ import annotations

import json
import os
import threading
from pathlib import Path
from typing import Any, Callable

from errors import ExecutionError

from autoscaler import AutoscaleConfig, clamp, shrink_to
from pool import PoolConfig, read_avail_mb
from telemetry import SCHEMA_VERSION, collect_telemetry

_MODULE_DIR = Path(__file__).resolve().parent.parent
SETTINGS_SCHEMA_VERSION = SCHEMA_VERSION
MAX_SHARDS_HARD_LIMIT = 64

READONLY_MANUAL = (
    "min_shards",
    "max_shards",
    "target_sessions_per_shard",
    "high_watermark",
    "low_watermark",
    "cooldown_ms",
    "avail_floor_mb",
    "mem_watermark_mb",
)
READONLY_FIXED = ("n_shards",) + READONLY_MANUAL


def default_settings_path() -> str:
    raw = os.environ.get("EUREKA_AEP_SETTINGS_PATH")
    if raw and str(raw).strip():
        return str(raw).strip()
    truth_db = str(os.environ.get("EUREKA_TRUTH_DB") or "").strip()
    if truth_db:
        return str(Path(truth_db).expanduser().resolve().parent / "settings.json")
    user_data = str(os.environ.get("EUREKA_USER_DATA_DIR") or "").strip()
    if user_data:
        return str(Path(user_data).expanduser() / "kernel" / "settings.json")
    return str(_MODULE_DIR / "data" / "settings.json")


def _as_int(value: Any, name: str) -> int:
    if isinstance(value, bool):
        raise ExecutionError("EUREKA_BAD_CONFIG", f"{name} 必须是整数（不得为 bool）")
    try:
        number = int(value)
    except Exception as exc:  # noqa: BLE001
        raise ExecutionError("EUREKA_BAD_CONFIG", f"{name} 必须是整数") from exc
    return number


class SettingsService:
    def __init__(self, *, pool, autoscaler=None, controller=None,
                 migrator: Callable[[str, str], Any] | None = None,
                 path: str | None = None, persist: bool | None = None,
                 clock: Callable[[], int] | None = None) -> None:
        self.pool = pool
        self.autoscaler = autoscaler
        self.controller = controller
        self.migrator = migrator
        self.path = str(path or default_settings_path())
        if persist is None:
            persist = bool(path is not None or os.environ.get("EUREKA_AEP_SETTINGS_PATH"))
        self.persist = bool(persist)
        self._clock = clock
        self._lock = threading.RLock()
        self._load_error: str | None = None
        self._current: dict = self._config_from_pool()

    # ------------------------------------------------------------ read side
    def _current_n(self) -> int:
        return len(self.pool.alive_shards())

    def _config_from_pool(self) -> dict:
        cfg = self.pool.config
        current = self._current_n()
        return {
            "mode": str(getattr(cfg, "mode", "adaptive")),
            "min_shards": int(cfg.min_shards),
            "max_shards": int(cfg.max_shards),
            "target_sessions_per_shard": int(cfg.target_sessions_per_shard),
            "high_watermark": float(cfg.high_watermark),
            "low_watermark": float(cfg.low_watermark),
            "cooldown_ms": int(cfg.scale_cooldown_ms),
            "avail_floor_mb": int(cfg.avail_floor_mb),
            "mem_watermark_mb": int(cfg.mem_watermark_mb),
            "n_shards": int(current),
        }

    @staticmethod
    def readonly_fields(mode: str) -> list[str]:
        if mode == "adaptive":
            return []
        if mode == "manual":
            return list(READONLY_MANUAL)
        return list(READONLY_FIXED)

    def telemetry(self) -> dict:
        data = collect_telemetry(self.pool, controller=self.controller)
        data["load_error"] = self._load_error
        return data

    def get(self) -> dict:
        with self._lock:
            config = dict(self._current)
            config["n_shards"] = self._current_n()
            return {
                "schema_version": SETTINGS_SCHEMA_VERSION,
                "mode": config["mode"],
                "config": config,
                "telemetry": self.telemetry(),
                "readonly_fields": self.readonly_fields(config["mode"]),
            }

    # ----------------------------------------------------------- validation
    def _validate(self, payload: dict) -> tuple[str, AutoscaleConfig, int]:
        if not isinstance(payload, dict):
            raise ExecutionError("EUREKA_BAD_CONFIG", "请求体必须是 JSON object")
        current_mode = str(self._current.get("mode", "adaptive"))
        mode = str(payload.get("mode") or current_mode).strip().lower()
        raw = payload.get("config")
        if raw is None:
            raw = {key: value for key, value in payload.items()
                   if key not in ("mode", "config")}
        if not isinstance(raw, dict):
            raise ExecutionError("EUREKA_BAD_CONFIG", "config 必须是 JSON object")

        base = AutoscaleConfig.from_dict(self._current)
        cfg = AutoscaleConfig.from_dict(raw, base=base)
        cfg.mode = mode
        current_n = self._current_n()

        if mode == "manual" or mode == "fixed":
            n = _as_int(raw.get("n_shards", current_n), "n_shards")
            if not (1 <= n <= MAX_SHARDS_HARD_LIMIT):
                raise ExecutionError("EUREKA_BAD_CONFIG",
                                     f"n_shards 必须在 1..{MAX_SHARDS_HARD_LIMIT}")
            if mode == "fixed" and current_mode == "fixed" and n != current_n:
                raise ExecutionError("EUREKA_BAD_CONFIG",
                                     "fixed 模式不允许扩缩（n_shards 只读）")
            for key in ("min_shards", "max_shards", "target_sessions_per_shard"):
                if key in raw and _as_int(raw[key], key) != n:
                    raise ExecutionError(
                        "EUREKA_BAD_CONFIG",
                        f"{mode} 模式下 {key} 只读且必须等于 n_shards={n}")
            cfg.min_shards = n
            cfg.max_shards = n
            cfg.target_sessions_per_shard = n
            cfg = cfg.validate()
            return mode, cfg, n

        if mode != "adaptive":
            raise ExecutionError("EUREKA_BAD_CONFIG",
                                 f"mode 必须是 adaptive / manual / fixed，实际 {mode!r}")
        if cfg.max_shards > MAX_SHARDS_HARD_LIMIT:
            raise ExecutionError("EUREKA_BAD_CONFIG",
                                 f"max_shards 不得超过 {MAX_SHARDS_HARD_LIMIT}")
        cfg = cfg.validate()
        n = clamp(current_n, cfg.min_shards, cfg.max_shards)
        return mode, cfg, n

    # ------------------------------------------------------------ apply side
    def _pool_config(self, mode: str, cfg: AutoscaleConfig, n: int) -> PoolConfig:
        return PoolConfig(
            mode=mode,
            min_shards=int(cfg.min_shards),
            max_shards=int(cfg.max_shards),
            target_sessions_per_shard=int(cfg.target_sessions_per_shard),
            mem_watermark_mb=int(cfg.mem_watermark_mb),
            avail_floor_mb=int(cfg.avail_floor_mb),
            scale_cooldown_ms=int(cfg.cooldown_ms),
            watermark_pct=float(cfg.high_watermark),
            high_watermark=float(cfg.high_watermark),
            low_watermark=float(cfg.low_watermark),
            target_shards=int(n) if mode in ("manual", "fixed") else None,
        ).normalize()

    def _reconcile(self, mode: str, target: int) -> int:
        current = self._current_n()
        if mode in ("manual", "fixed"):
            want = int(target)
        else:
            want = clamp(current, int(self.pool.config.min_shards),
                         int(self.pool.config.max_shards))
        if want > current:
            result = self.pool.scale(want, "settings")
            done = int(result.get("n_current", current))
            if done != want:
                raise ExecutionError(
                    "EUREKA_BAD_CONFIG",
                    "配置应用未完成（扩容被资源门/上限拒绝）",
                    details={"want": want, "current": done,
                             "resource_guard": result.get("resource_guard")})
        elif want < current:
            result = shrink_to(self.pool, want, migrator=self.migrator,
                               reason="settings:shrink")
            done = int(result.get("n_current", current))
            if done != want:
                raise ExecutionError(
                    "EUREKA_BAD_CONFIG",
                    "配置应用未完成（缩容被活跃 session / 迁移失败阻止）",
                    details={"want": want, "current": done,
                             "reason": result.get("reason")})
        return self._current_n()

    def _persist(self, mode: str, cfg: AutoscaleConfig, n: int) -> None:
        if not self.persist:
            return
        payload = {
            "schema_version": SETTINGS_SCHEMA_VERSION,
            "mode": mode,
            "config": {**cfg.to_dict(), "n_shards": int(n)},
        }
        path = Path(self.path)
        tmp = path.with_name(path.name + ".tmp")
        try:
            path.parent.mkdir(parents=True, exist_ok=True)
            with open(tmp, "w", encoding="utf-8") as handle:
                json.dump(payload, handle, ensure_ascii=False, indent=2, sort_keys=True)
                handle.flush()
                os.fsync(handle.fileno())
            os.replace(tmp, path)
        except Exception as exc:  # noqa: BLE001
            try:
                if tmp.exists():
                    tmp.unlink()
            except OSError:
                pass
            raise ExecutionError("EUREKA_BAD_CONFIG",
                                 f"设置持久化失败: {type(exc).__name__}: {exc}") from exc

    def _apply(self, mode: str, cfg: AutoscaleConfig, n: int, *,
               persist: bool = True) -> dict:
        old_pool_cfg = self.pool.config
        old_auto_cfg = self.autoscaler.config if self.autoscaler is not None else None
        old_n = self._current_n()
        new_pool_cfg = self._pool_config(mode, cfg, n)
        try:
            self.pool.apply_config(new_pool_cfg)
            if self.autoscaler is not None:
                self.autoscaler.apply_config(cfg)
            done = self._reconcile(mode, n)
            if persist:
                self._persist(mode, cfg, done)
            self._current = {
                **cfg.to_dict(),
                "mode": mode,
                "n_shards": int(done),
            }
            return self.get()
        except Exception:
            # 原子回滚：配置优先恢复；N 尽力恢复（失败不掩盖原异常）。
            try:
                self.pool.apply_config(old_pool_cfg)
            except Exception:  # noqa: BLE001
                pass
            if self.autoscaler is not None and old_auto_cfg is not None:
                try:
                    self.autoscaler.apply_config(old_auto_cfg)
                except Exception:  # noqa: BLE001
                    pass
            try:
                now = self._current_n()
                if now < old_n:
                    self.pool.scale(old_n, "settings_rollback")
                elif now > old_n:
                    shrink_to(self.pool, old_n, migrator=self.migrator,
                              reason="settings_rollback")
            except Exception:  # noqa: BLE001
                pass
            raise

    def put(self, payload: dict) -> dict:
        with self._lock:
            mode, cfg, n = self._validate(payload)
            return self._apply(mode, cfg, n, persist=True)

    def load(self) -> bool:
        """启动加载；缺失返回 False（保持现状），损坏 fail-closed（不应用、不覆写）。"""
        if not self.persist:
            return False
        with self._lock:
            path = Path(self.path)
            if not path.exists():
                return False
            try:
                with open(path, "r", encoding="utf-8") as handle:
                    payload = json.load(handle)
                if not isinstance(payload, dict):
                    raise ValueError("settings.json 必须是 JSON object")
                mode, cfg, n = self._validate(payload)
                self._apply(mode, cfg, n, persist=False)
                self._load_error = None
                return True
            except Exception as exc:  # noqa: BLE001 - fail-closed：保持现状
                self._load_error = f"{type(exc).__name__}: {exc}"
                return False
