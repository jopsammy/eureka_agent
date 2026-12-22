"""执行面运行配置（A0 只做 env / JSON，无 UI）。"""

from __future__ import annotations

import json
import os
import sys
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


# ---- f46 系统环境提示：区分「非法→回退默认」与「off→False」的严格布尔解析----
def _as_hint_bool(value, default: bool) -> bool:
    """on/true/1/yes -> True；off/false/0/no -> False；其它/None -> default。

    与 ``_as_bool`` 不同：非法值回退默认，而不是「不在 true 集即 False」。
    """
    if value is None:
        return default
    text = str(value).strip().lower()
    if text in ("on", "true", "1", "yes"):
        return True
    if text in ("off", "false", "0", "no"):
        return False
    return default


_HINT_SCOPES = ("eureka+subagents", "all", "eureka")


def _as_hint_scope(value, default: str = "eureka+subagents") -> str:
    if value is None:
        return default
    text = str(value).strip().lower()
    return text if text in _HINT_SCOPES else default


_HINT_OS = ("windows", "mac", "linux", "unknown")


def _as_hint_os(value, default: str = "") -> str:
    if value is None:
        return default
    text = str(value).strip().lower()
    return text if text in _HINT_OS else default


_HINT_CHINESE = ("true", "false", "unknown")


def _as_hint_chinese(value, default: str = "") -> str:
    if value is None:
        return default
    text = str(value).strip().lower()
    return text if text in _HINT_CHINESE else default


def default_repo_root() -> str:
    """工程根 = 本文件上溯 4 层（session -> 模块i -> modules -> 工程根）。

    不硬编码盘符；env ``EUREKA_REPO_ROOT`` 可在 ``ExecConfig.from_env`` 内覆盖。
    """
    return os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(
        os.path.abspath(__file__)))))


# ---- 阈值单源（K2 2026-12-15）：默认阈值只从模块17公开入口读取 ----------------
# 模块17 是阈值/策略单点（public/interface_stub/anyaforger_api.pyi：get_thresholds /
# threshold_version）。此处只做**读取**（经公开入口 anyaforger_public，不 import 私有实现），
# 不在本文件就地写阈值字面量；env 覆盖仅作为显式回退/消融旋钮，并在 ExecConfig
# `threshold_version` / `threshold_source` 上可观测（哪一版 + 哪些 env 覆盖）。
def _load_anyaforger_public():
    m17_dir = os.path.join(default_repo_root(), "modules", "模块17_anyaforger-system")
    if m17_dir not in sys.path:
        sys.path.insert(0, m17_dir)
    import anyaforger_public  # noqa: PLC0415
    return anyaforger_public


_ANYAFORGER_API = _load_anyaforger_public()
THRESHOLD_VERSION = str(_ANYAFORGER_API.DEFAULT_THRESHOLD_VERSION)
_ANYAFORGER_DEFAULT_THRESHOLDS = dict(_ANYAFORGER_API.get_thresholds())
THRESHOLD_SOURCE_MODULE17 = f"module17:{THRESHOLD_VERSION}"

# 阈值 env 覆盖键（仅观测/登记用；实际覆盖仍在 from_env 解析）。
_THRESHOLD_ENV_KEYS = (
    ("EUREKA_LEASE_TTL_MS", "lease_ttl_ms"),
    ("EUREKA_LEASE_DEFER_MAX_S", "lease_defer_max_s"),
    ("EUREKA_SAFETY_PROGRESS_TIMEOUT_S", "safety_progress_timeout_s"),
    ("EUREKA_SAFETY_RUN_WALL_CLOCK_S", "safety_run_wall_clock_s"),
    ("EUREKA_SAFETY_RSS_LIMIT_MB", "safety_rss_limit_mb"),
    ("EUREKA_SAFETY_AVAIL_FLOOR_MB", "safety_avail_floor_mb"),
    ("EUREKA_SAFETY_CHECK_INTERVAL_S", "safety_check_interval_s"),
)


def get_thresholds(threshold_version: str | None = None) -> dict:
    """读取阈值单点（委托模块17公开入口；未知版本由模块17抛 ProviderConfigError）。"""
    return dict(_ANYAFORGER_API.get_thresholds(threshold_version))


def threshold_version() -> str:
    """默认阈值版本（单源：模块17 DEFAULT_THRESHOLD_VERSION）。"""
    return THRESHOLD_VERSION


# ---- SSE 长连：写超时必须服从心跳间隔（R15 W1-E9） ---------------------------
# 缺陷（E5R 实证）：`http_api._serve_sse` 曾写死 `connection.settimeout(5.0)`，而心跳
# 默认 15000ms —— 写阻塞 >5s 即 `socket.timeout` → `note_sse_drop` → 客户端重连 →
# 跨聚合流再次从 -1 全量回放（96.1% 帧是回放），形成自反馈。
# 不变式：write_timeout > heartbeat + margin（任何配置值都不允许破坏）。
#
# 标定依据（可复算）：
# - E5R 观测：45.7min / 546 次 `/api/event` 建连 ⇒ 重连节奏 ≈5.02s，旧固定值 5.0s
#   正好卡在该量级上（写阻塞跨过它即掉流）。
# - margin = 5.0s = 一个"旧超时周期"：任何不超过旧量级的抖动都不可能掉流。
# - 下限 30.0s ≈ 6 × 5.02s：给"客户端慢读 + 大回放批次"留余量；同时远小于 TCP
#   重传耗尽（分钟级），不会把真死连接无限挂住。
SSE_WRITE_TIMEOUT_MARGIN_S = 5.0
SSE_WRITE_TIMEOUT_MIN_S = 30.0


def sse_heartbeat_s(heartbeat_ms: int) -> float:
    """心跳间隔（秒）；与 http_api 使用同一取整口径。"""
    return max(0.01, float(heartbeat_ms) / 1000.0)


def sse_write_timeout_s(heartbeat_ms: int, configured_ms: int = 0) -> float:
    """SSE 连接写超时（秒）。

    缺省（``configured_ms<=0``）= ``max(30s, heartbeat*2 + 5s)``；
    显式配置时仍强制 ``> heartbeat + 5s``（心跳与超时不得互不知情）。
    """
    heartbeat = sse_heartbeat_s(heartbeat_ms)
    floor = heartbeat + SSE_WRITE_TIMEOUT_MARGIN_S
    try:
        configured = float(configured_ms) / 1000.0 if int(configured_ms or 0) > 0 else 0.0
    except (TypeError, ValueError):
        configured = 0.0
    if configured > 0:
        return max(configured, floor)
    return max(SSE_WRITE_TIMEOUT_MIN_S, heartbeat * 2.0 + SSE_WRITE_TIMEOUT_MARGIN_S)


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
    # SSE 连接写超时（毫秒）；0 = 由 sse_heartbeat_ms 派生（见 sse_write_timeout_s）。
    sse_write_timeout_ms: int = 0
    aep_control: bool = True
    # 阈值默认值 = 模块17 单源（get_thresholds，anyaforger-thresholds/1）；不在本文件写常量。
    # 阈值来源可观测字段（from_env 会按 env 覆盖更新 threshold_source）。
    threshold_version: str = THRESHOLD_VERSION
    threshold_source: str = THRESHOLD_SOURCE_MODULE17
    lease_ttl_ms: int = _ANYAFORGER_DEFAULT_THRESHOLDS["lease_ttl_ms"]
    # 2026-12-11（模块17 anyaforger · stall-aware）：写平面卡顿时租约续租失败的有界顺延上界（秒）。
    # 顺延窗口内保回合、不判死；越界转 unknown + 升级（不无限续命）。默认来自模块17 单源。
    lease_defer_max_s: float = _ANYAFORGER_DEFAULT_THRESHOLDS["lease_defer_max_s"]
    drain_deadline_ms: int = 30000
    executor_prefix: str = "exec-"
    # F701-a（人类裁决）：默认不设上限（None = 不受固定上限）；显式配置仅保留旋钮，不再拒绝工具。
    max_tool_rounds: "int | None" = None
    max_model_calls: "int | None" = None
    # interrupt 受理后等待 worker 退出的上限（毫秒）：可取消流下 worker 应在
    # read_timeout 量级内退出；该值只影响 202 响应延迟，不改变终态语义。
    interrupt_join_ms: int = 500
    # AEP 自适应扩缩后台回路（默认 adaptive；manual/fixed 模式下只观测不动作）。
    autoscale_enabled: bool = True
    autoscale_interval_ms: int = 1000
    # B1 / G02 非计数安全阀（F702）：断路判据按「无进展 / 墙钟 / 资源 / interrupt」，
    # 不按「第 N 轮 / 第 N 次调用」截断。0 = 关闭该阀（仅消融/测试用；生产默认开启）。
    # V1：连续 safety_progress_timeout_s 秒无新 assistant/tool 输出 -> 终止本 run。
    # 2026-12-09（批③）人类裁决：由 1200s 下调为 300s（**待标定**）。看护线程改为
    # 「活动墙 + suspend 扣除」：question / task(SU-01) / 外部 IO(SU-04) 等合法等待均扣除，
    # 故约束是「> 最长未被归类为 suspend 的快工具」而非「> 同步 task 阻塞上界」。
    # 默认阈值单源 = 模块17 anyaforger-thresholds/1（V1/V2/V3 判据与终端语义经 policy.decide）；
    # env EUREKA_SAFETY_* 仅显式覆盖（见 threshold_source 可观测）。
    safety_progress_timeout_s: float = _ANYAFORGER_DEFAULT_THRESHOLDS["safety_progress_timeout_s"]
    # V2：单 run 累计墙钟 safety_run_wall_clock_s 秒 -> 终止本 run（墙钟预算，非轮次上限）。
    safety_run_wall_clock_s: float = _ANYAFORGER_DEFAULT_THRESHOLDS["safety_run_wall_clock_s"]
    # V3：进程 RSS > safety_rss_limit_mb 或系统 avail < safety_avail_floor_mb -> 终止本 run。
    safety_rss_limit_mb: int = _ANYAFORGER_DEFAULT_THRESHOLDS["safety_rss_limit_mb"]
    safety_avail_floor_mb: int = _ANYAFORGER_DEFAULT_THRESHOLDS["safety_avail_floor_mb"]
    # 安全阀采样周期（秒）。
    safety_check_interval_s: float = _ANYAFORGER_DEFAULT_THRESHOLDS["safety_check_interval_s"]
    # B9 / G10：_sessions 容量上限（有界淘汰）。0 = 关闭淘汰（回退开关）；
    # 默认 2048 远大于正常并发 N=103，不会淘汰正常并发；超限时按 LRU 淘汰「非活跃」会话。
    max_sessions: int = 2048
    # L-KM（2026-12-05）：`sess.prompts` 幂等热缓存上限（0 = 关闭上限 = 旧行为）。
    # 仅约束内存热缓存；durable 账本与消息历史读取语义不变。
    prompt_cache_max: int = 512
    # L-MSG（2026-12-05）：`sess.messages` 每会话内存热窗口上限（0 = 关闭 = 旧行为）。
    # 仅约束执行面「内存热窗口」；超窗旧消息按需从 durable 账本分页回读，读取/模型语义不变。
    session_messages_hot_max: int = 512
    # 仅红先证消融（默认 False）：True = 淘汰时忽略活跃保护（用于证明判据可红）。
    # 生产 / 正式跑必须保持 False（不得以此绕过「绝不淘汰活跃 run」）。
    session_evict_ignore_active: bool = False
    # ---- 新核 rules / skill 能力（2026-11-29）---------------------------------
    # 以下均为「相对 repo 根 / 逗号分隔」原样配置；空字符串 = 由 prompt_assembly
    # 按 repo 根派生缺省（见 prompt_assembly.py），保持旧行为可回退。
    # repo_root：工程根；缺省由 default_repo_root() 派生，env EUREKA_REPO_ROOT 可覆盖。
    repo_root: str = ""
    # 持久 instructions：逗号分隔 glob（`.eureka/rules/*.md`）。
    instructions_globs: str = ""
    # skill 发现目录：逗号分隔（`.eureka/skills`）。
    skills_dirs: str = ""
    # agent 人设覆盖目录：存在 `<dir>/<agent>.md` 时优先。
    agent_prompts_dir: str = ""
    # f45 自定义 agent 目录（扁平 `*.md`）：空 = 由 AgentRegistry 从 repo_root
    # 派生缺省 `<repo_root>/.eureka/agents`（不破坏旧行为）；env EUREKA_AGENTS_DIR。
    agents_dir: str = ""
    # 桥写档位段 active.md；缺省 env EUREKA_PROMPT_SEGMENT_PATH，否则模块0 缺省路径。
    prompt_segment_path: str = ""
    # ---- f46 系统环境提示 -----------------------------------------------------
    # enabled：env EUREKA_SYSTEM_HINT > data > True（非法回退默认，非法≠off）。
    system_hint_enabled: bool = True
    # scope：eureka+subagents | all | eureka；env EUREKA_SYSTEM_HINT_SCOPE > data > 默认。
    system_hint_scope: str = "eureka+subagents"
    # os：windows | mac | linux | unknown；空 = 自动检测。
    system_hint_os: str = ""
    # chinese：true | false | unknown；空 = 自动检测。
    system_hint_chinese: str = ""
    # text：非空 = 逐字覆盖模板提示；空 = 由模板生成。
    system_hint_text: str = ""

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
        cfg.sse_write_timeout_ms = max(0, _as_int(
            _pick(env, "EUREKA_SSE_WRITE_TIMEOUT_MS",
                  default=data.get("sse_write_timeout_ms", cfg.sse_write_timeout_ms)),
            cfg.sse_write_timeout_ms))
        cfg.aep_control = _as_bool(_pick(env, "EUREKA_AEP_CONTROL", default=data.get("aep_control", cfg.aep_control)),
                                   cfg.aep_control)
        cfg.lease_ttl_ms = max(1000, _as_int(_pick(env, "EUREKA_LEASE_TTL_MS",
                                                   default=data.get("lease_ttl_ms", cfg.lease_ttl_ms)),
                                            cfg.lease_ttl_ms))
        # 2026-12-11（stall-aware）：有界顺延上界（秒）。0 = 不设到顶升级上界（不建议；
        # 顺延仍不判死，回收/安全阀兜底）。默认 120s。
        cfg.lease_defer_max_s = max(0.0, _as_float(_pick(env, "EUREKA_LEASE_DEFER_MAX_S",
                                                         default=data.get("lease_defer_max_s",
                                                                          cfg.lease_defer_max_s)),
                                                   cfg.lease_defer_max_s))
        cfg.drain_deadline_ms = max(1000, _as_int(_pick(env, "EUREKA_DRAIN_DEADLINE_MS",
                                                        default=data.get("drain_deadline_ms", cfg.drain_deadline_ms)),
                                                 cfg.drain_deadline_ms))
        cfg.executor_prefix = str(_pick(env, "EUREKA_EXECUTOR_PREFIX", default=data.get("executor_prefix",
                                                                                       cfg.executor_prefix)))
        raw_tool_rounds = _pick(env, "EUREKA_MAX_TOOL_ROUNDS",
                                default=data.get("max_tool_rounds"))
        cfg.max_tool_rounds = (None if raw_tool_rounds in (None, "")
                               else max(1, _as_int(raw_tool_rounds, 1)))
        raw_model_calls = _pick(env, "EUREKA_MAX_MODEL_CALLS",
                                default=data.get("max_model_calls"))
        cfg.max_model_calls = (None if raw_model_calls in (None, "")
                               else max(1, _as_int(raw_model_calls, 1)))
        cfg.interrupt_join_ms = min(5000, max(0, _as_int(
            _pick(env, "EUREKA_INTERRUPT_JOIN_MS",
                  default=data.get("interrupt_join_ms", cfg.interrupt_join_ms)),
            cfg.interrupt_join_ms)))
        cfg.autoscale_enabled = _as_bool(
            _pick(env, "EUREKA_AUTOSCALE", default=data.get("autoscale_enabled",
                                                            cfg.autoscale_enabled)),
            cfg.autoscale_enabled)
        cfg.autoscale_interval_ms = max(50, _as_int(
            _pick(env, "EUREKA_AUTOSCALE_INTERVAL_MS",
                  default=data.get("autoscale_interval_ms", cfg.autoscale_interval_ms)),
            cfg.autoscale_interval_ms))
        cfg.safety_progress_timeout_s = max(0.0, _as_float(
            _pick(env, "EUREKA_SAFETY_PROGRESS_TIMEOUT_S",
                  default=data.get("safety_progress_timeout_s", cfg.safety_progress_timeout_s)),
            cfg.safety_progress_timeout_s))
        cfg.safety_run_wall_clock_s = max(0.0, _as_float(
            _pick(env, "EUREKA_SAFETY_RUN_WALL_CLOCK_S",
                  default=data.get("safety_run_wall_clock_s", cfg.safety_run_wall_clock_s)),
            cfg.safety_run_wall_clock_s))
        cfg.safety_rss_limit_mb = max(0, _as_int(
            _pick(env, "EUREKA_SAFETY_RSS_LIMIT_MB",
                  default=data.get("safety_rss_limit_mb", cfg.safety_rss_limit_mb)),
            cfg.safety_rss_limit_mb))
        cfg.safety_avail_floor_mb = max(0, _as_int(
            _pick(env, "EUREKA_SAFETY_AVAIL_FLOOR_MB",
                  default=data.get("safety_avail_floor_mb", cfg.safety_avail_floor_mb)),
            cfg.safety_avail_floor_mb))
        cfg.safety_check_interval_s = max(0.05, _as_float(
            _pick(env, "EUREKA_SAFETY_CHECK_INTERVAL_S",
                  default=data.get("safety_check_interval_s", cfg.safety_check_interval_s)),
            cfg.safety_check_interval_s))
        # 阈值版本/来源可观测（K2 单源证据）：默认 module17:<version>；env 覆盖显式列名。
        overridden = [env_key for env_key, _field in _THRESHOLD_ENV_KEYS
                      if str(env.get(env_key) or "").strip() != ""]
        overridden += [f"data:{field_name}" for _env_key, field_name in _THRESHOLD_ENV_KEYS
                       if field_name in data and data.get(field_name) is not None]
        cfg.threshold_version = THRESHOLD_VERSION
        cfg.threshold_source = THRESHOLD_SOURCE_MODULE17 + (
            f"+env_override({','.join(overridden)})" if overridden else "")
        cfg.max_sessions = max(0, _as_int(
            _pick(env, "EUREKA_MAX_SESSIONS",
                  default=data.get("max_sessions", cfg.max_sessions)),
            cfg.max_sessions))
        cfg.session_evict_ignore_active = _as_bool(
            _pick(env, "EUREKA_SESSION_EVICT_IGNORE_ACTIVE",
                  default=data.get("session_evict_ignore_active",
                                    cfg.session_evict_ignore_active)),
            cfg.session_evict_ignore_active)
        # L-KM（2026-12-05）：prompts 幂等热缓存上限；0 = 无界（旧行为）。
        cfg.prompt_cache_max = max(0, _as_int(
            _pick(env, "EUREKA_PROMPT_CACHE_MAX",
                  default=data.get("prompt_cache_max", cfg.prompt_cache_max)),
            cfg.prompt_cache_max))
        # L-MSG（2026-12-05）：sess.messages 内存热窗口上限；0 = 无界（旧行为）。
        cfg.session_messages_hot_max = max(0, _as_int(
            _pick(env, "EUREKA_SESSION_MESSAGES_HOT_MAX",
                  default=data.get("session_messages_hot_max",
                                  cfg.session_messages_hot_max)),
            cfg.session_messages_hot_max))
        cfg.repo_root = str(_pick(env, "EUREKA_REPO_ROOT",
                                  default=data.get("repo_root", cfg.repo_root)) or "")
        if not cfg.repo_root:
            cfg.repo_root = default_repo_root()
        cfg.instructions_globs = str(_pick(
            env, "EUREKA_INSTRUCTIONS_GLOBS",
            default=data.get("instructions_globs", cfg.instructions_globs)) or "")
        cfg.skills_dirs = str(_pick(
            env, "EUREKA_SKILLS_DIRS",
            default=data.get("skills_dirs", cfg.skills_dirs)) or "")
        cfg.agent_prompts_dir = str(_pick(
            env, "EUREKA_AGENT_PROMPTS_DIR",
            default=data.get("agent_prompts_dir", cfg.agent_prompts_dir)) or "")
        cfg.agents_dir = str(_pick(
            env, "EUREKA_AGENTS_DIR",
            default=data.get("agents_dir", cfg.agents_dir)) or "")
        cfg.prompt_segment_path = str(_pick(
            env, "EUREKA_PROMPT_SEGMENT_PATH",
            default=data.get("prompt_segment_path", cfg.prompt_segment_path)) or "")
        # f46 系统环境提示：env > data(setattr 已生效于 cfg) > 默认。
        hint_default = _as_hint_bool(cfg.system_hint_enabled, True)
        raw_hint = _pick(env, "EUREKA_SYSTEM_HINT", default=None)
        cfg.system_hint_enabled = _as_hint_bool(raw_hint, hint_default)
        raw_scope = _pick(env, "EUREKA_SYSTEM_HINT_SCOPE", default=None)
        cfg.system_hint_scope = (_as_hint_scope(cfg.system_hint_scope)
                                 if raw_scope is None else _as_hint_scope(raw_scope))
        raw_os = _pick(env, "EUREKA_SYSTEM_HINT_OS", default=None)
        cfg.system_hint_os = (_as_hint_os(cfg.system_hint_os)
                              if raw_os is None else _as_hint_os(raw_os))
        raw_chinese = _pick(env, "EUREKA_SYSTEM_HINT_CHINESE", default=None)
        cfg.system_hint_chinese = (_as_hint_chinese(cfg.system_hint_chinese)
                                   if raw_chinese is None else _as_hint_chinese(raw_chinese))
        raw_hint_text = _pick(env, "EUREKA_SYSTEM_HINT_TEXT", default=None)
        cfg.system_hint_text = (str(cfg.system_hint_text or "").strip()
                                if raw_hint_text is None else str(raw_hint_text).strip())
        if not cfg.instance_id:
            cfg.instance_id = f"inst-{os.getpid()}"
        return cfg

    def executor_id_for(self, shard_id: str) -> str:
        return f"{self.executor_prefix}{shard_id}"


_ANYAFORGER_STATUS_REQUIRED_METHODS = ("threshold_version", "thresholds", "decide")


def _probe_anyaforger_provider(api) -> tuple[bool, str | None]:
    """经公开入口 ``create_provider`` 探测 provider 可用性（只读、无副作用、fail-soft）。"""
    try:
        create_provider = getattr(api, "create_provider", None)
        if not callable(create_provider):
            return False, "create_provider_unavailable"
        provider = create_provider({})
        if provider is None:
            return False, "create_provider_returned_none"
        missing = [name for name in _ANYAFORGER_STATUS_REQUIRED_METHODS
                   if not callable(getattr(provider, name, None))]
        if missing:
            return False, f"provider_missing_methods({','.join(missing)})"
        return True, None
    except Exception as exc:  # noqa: BLE001 - 探测失败只回报不可用
        return False, f"{type(exc).__name__}: {exc}"


def anyaforger_status(config=None) -> dict:
    """模块17 anya 公开状态读面（/healthz.anyforger；只读、幂等、fail-soft）。

    - 动态经公开入口 ``anyaforger_public`` 读取（不 import 私有实现/内部状态文件）；
    - ``threshold_version`` 与 ``config.THRESHOLD_VERSION`` 单源一致；
    - ``threshold_source`` 取给定 ExecConfig（缺省按当前 env 构造）的当前值，
      使 env 覆盖可见；import / 探测失败返回结构化不可用而非抛异常。
    """
    api = None
    public_api_loaded = False
    import_error: str | None = None
    try:
        api = _load_anyaforger_public()
        public_api_loaded = True
    except Exception as exc:  # noqa: BLE001 - import 失败返回结构化不可用
        import_error = f"{type(exc).__name__}: {exc}"

    provider_ready = False
    if public_api_loaded and api is not None:
        provider_ready, provider_error = _probe_anyaforger_provider(api)
        if provider_error and import_error is None:
            import_error = provider_error

    version = None
    if public_api_loaded and api is not None:
        try:
            raw_version = getattr(api, "__version__", None)
            version = None if raw_version is None else str(raw_version)
        except Exception:  # noqa: BLE001 - 版本读取失败只降级为 None
            version = None

    threshold_source = THRESHOLD_SOURCE_MODULE17
    try:
        resolved = config if config is not None else ExecConfig.from_env()
        raw_source = getattr(resolved, "threshold_source", None)
        if isinstance(raw_source, str) and raw_source.strip():
            threshold_source = raw_source
    except Exception as exc:  # noqa: BLE001 - 配置解析失败仍回报默认来源
        if import_error is None:
            import_error = f"{type(exc).__name__}: {exc}"

    return {
        "public_api_loaded": bool(public_api_loaded),
        "provider_ready": bool(provider_ready),
        "version": version,
        "threshold_version": THRESHOLD_VERSION,
        "threshold_source": threshold_source,
        "import_error": import_error,
    }


def load_json_config(path: str | None) -> dict:
    if not path:
        return {}
    with open(path, "r", encoding="utf-8") as handle:
        raw = json.load(handle)
    if not isinstance(raw, dict):
        raise ValueError(f"配置文件必须是 JSON object: {path}")
    return raw
