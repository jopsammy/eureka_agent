"""执行面运行配置（A0 只做 env / JSON，无 UI）。"""

from __future__ import annotations

import json
import os
from dataclasses import dataclass, field, fields


def _as_int(value, default: int) -> int:
    try:
        return int(str(value).strip())
    except Exception:
        return default


def _as_float(value, default: float) -> float:
    try:
        return float(str(value).strip())
    except Exception:
        return default


def _as_bool(value, default: bool) -> bool:
    if value is None:
        return default
    return str(value).strip().lower() in ("1", "true", "yes", "on")


def _pick(env: dict, *names, default=None):
    for name in names:
        raw = env.get(name)
        if raw is not None and str(raw).strip() != "":
            return raw
    return default


@dataclass
class ExecConfig:
    host: str = "127.0.0.1"
    port: int = 0
    instance_id: str = ""
    instance_offset: int | None = None
    cdp_port: int | None = None
    kernel_port: int | None = None
    turn_steps: int = 3
    turn_step_ms: int = 20
    sse_heartbeat_ms: int = 15000
    sse_max_backlog: int = 1024
    aep_control: bool = True
    lease_ttl_ms: int = 30000
    drain_deadline_ms: int = 30000
    executor_prefix: str = "exec-"
    max_tool_rounds: int = 3
    max_model_calls: int = 4
    # interrupt 受理后等待 worker 退出的上限（毫秒）：可取消流下 worker 应在
    # read_timeout 量级内退出；该值只影响 202 响应延迟，不改变终态语义。
    interrupt_join_ms: int = 500

    @classmethod
    def from_env(cls, env: dict | None = None, json_data: dict | None = None) -> "ExecConfig":
        env = dict(os.environ if env is None else env)
        data = dict(json_data or {})
        cfg = cls()
        names = {f.name for f in fields(cls)}
        for key, value in data.items():
            if key in names:
                setattr(cfg, key, value)
        cfg.host = str(_pick(env, "EUREKA_EXEC_HOST", "AEP_HOST", default=data.get("host", cfg.host)))
        cfg.port = _as_int(_pick(env, "EUREKA_EXEC_PORT", "AEP_PORT", default=data.get("port", cfg.port)), cfg.port)
        cfg.instance_id = str(_pick(env, "EUREKA_INSTANCE_ID", default=data.get("instance_id", cfg.instance_id)))
        raw_offset = _pick(env, "EUREKA_SPECTRUM_OFFSET", "EUREKA_INSTANCE_OFFSET",
                           default=data.get("instance_offset", cfg.instance_offset))
        cfg.instance_offset = None if raw_offset is None else _as_int(raw_offset, 0)
        raw_cdp = _pick(env, "EUREKA_CDP_PORT", default=data.get("cdp_port", cfg.cdp_port))
        cfg.cdp_port = None if raw_cdp is None else _as_int(raw_cdp, 0)
        raw_kernel = _pick(env, "EUREKA_KERNEL_PORT", default=data.get("kernel_port", cfg.kernel_port))
        cfg.kernel_port = None if raw_kernel is None else _as_int(raw_kernel, 0)
        cfg.turn_steps = max(0, _as_int(_pick(env, "EUREKA_TURN_STEPS", default=data.get("turn_steps", cfg.turn_steps)),
                                       cfg.turn_steps))
        cfg.turn_step_ms = max(0, _as_int(_pick(env, "EUREKA_TURN_STEP_MS", default=data.get("turn_step_ms", cfg.turn_step_ms)),
                                         cfg.turn_step_ms))
        cfg.sse_heartbeat_ms = max(10, _as_int(_pick(env, "EUREKA_SSE_HEARTBEAT_MS",
                                                     default=data.get("sse_heartbeat_ms", cfg.sse_heartbeat_ms)),
                                              cfg.sse_heartbeat_ms))
        cfg.sse_max_backlog = max(1, _as_int(_pick(env, "EUREKA_SSE_MAX_BACKLOG",
                                                   default=data.get("sse_max_backlog", cfg.sse_max_backlog)),
                                            cfg.sse_max_backlog))
        cfg.aep_control = _as_bool(_pick(env, "EUREKA_AEP_CONTROL", default=data.get("aep_control", cfg.aep_control)),
                                   cfg.aep_control)
        cfg.lease_ttl_ms = max(1000, _as_int(_pick(env, "EUREKA_LEASE_TTL_MS",
                                                   default=data.get("lease_ttl_ms", cfg.lease_ttl_ms)),
                                            cfg.lease_ttl_ms))
        cfg.drain_deadline_ms = max(1000, _as_int(_pick(env, "EUREKA_DRAIN_DEADLINE_MS",
                                                        default=data.get("drain_deadline_ms", cfg.drain_deadline_ms)),
                                                 cfg.drain_deadline_ms))
        cfg.executor_prefix = str(_pick(env, "EUREKA_EXECUTOR_PREFIX", default=data.get("executor_prefix",
                                                                                       cfg.executor_prefix)))
        cfg.max_tool_rounds = max(1, _as_int(
            _pick(env, "EUREKA_MAX_TOOL_ROUNDS",
                  default=data.get("max_tool_rounds", cfg.max_tool_rounds)),
            cfg.max_tool_rounds))
        cfg.max_model_calls = max(1, _as_int(
            _pick(env, "EUREKA_MAX_MODEL_CALLS",
                  default=data.get("max_model_calls", cfg.max_model_calls)),
            cfg.max_model_calls))
        cfg.interrupt_join_ms = min(5000, max(0, _as_int(
            _pick(env, "EUREKA_INTERRUPT_JOIN_MS",
                  default=data.get("interrupt_join_ms", cfg.interrupt_join_ms)),
            cfg.interrupt_join_ms)))
        if not cfg.instance_id:
            cfg.instance_id = f"inst-{os.getpid()}"
        return cfg

    def executor_id_for(self, shard_id: str) -> str:
        return f"{self.executor_prefix}{shard_id}"


def load_json_config(path: str | None) -> dict:
    if not path:
        return {}
    with open(path, "r", encoding="utf-8") as handle:
        raw = json.load(handle)
    if not isinstance(raw, dict):
        raise ValueError(f"配置文件必须是 JSON object: {path}")
    return raw
