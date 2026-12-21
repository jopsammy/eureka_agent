# -*- coding: utf-8 -*-
"""U0 桥容量参数单点定义（F21 R10 W10-2，2026-10-08；W10-5 追加 backlog）。

用途：桥容量四参数（handler worker 槽 / listen backlog / 桥->核 SSE 上游池 /
桥->核普通请求池）的唯一权威定义点——env 解析、缺省值与关系式只在本文件维护
一次；`u0_http_bridge.py` 与 `u0_kernel_adapter.py` 单向接入本模块（本模块不
import 任何桥/适配层模块）。

预算口径（唯一来源 = test_reports/f21/r10/w10_1/budget.json，W10-1 实测 2026-10-08）：
- 单实例 ~2642MB / 15 进程；净增量 稳态 ~1.58GB / 启动峰值 ~2.9GB；boot ~80.6s；
- N 实例预算：安全 N=3（严格口径）/ N=4（推荐）；瓶颈序 = 内存 > 桥 worker >
  共享核 CPU/DB > 端口（不构成）；
- 容量关系：SSE 上游池缺省 = 2 x worker（W8 口径，防 worker 上调后池反成新瓶颈）；
  HTTP 池缺省 = 32（多实例 checkpoint/status/interrupt 突发余量）；
- listen backlog 缺省 = 128（W10-5；socketserver 旧缺省 5，见下）。

env 命名统一为 `EUREKA_BRIDGE_` 前缀（容量点同前缀）；旧名
`U0_SSE_MAX_CONNECTIONS` / `U0_HTTP_MAX_CONNECTIONS` 保留兼容读取（新名优先）；
全部参数保持 env 可覆盖（配置驱动；非法值按既有 _env_int 语义回退缺省，不 raise）。

变更档：.trae/documents/20261008_模块0_桥容量参数化增强.md（W10-2）
        .trae/documents/20261008_模块0_桥backlog与独立看护收敛.md（W10-5）
        .trae/documents/20261011_模块0_R17桥槽位解耦实施.md（F21 R17-B1，α/β/γ 参数组）
"""

import os


def _env_int(default: int, *names: str) -> int:
    """按 names 顺序读取首个「已设置」的 env 整数（调用侧新名在前 = 新名优先）。

    语义对齐桥/适配层既有 `_env_int`：已设置但非法 -> 回退 default（不 raise）；
    未设置 -> 尝试下一候选名。
    """
    for name in names:
        raw = os.environ.get(name)
        if raw is None:
            continue
        try:
            return int(raw)
        except ValueError:
            return default
    return default


def _env_float(default: float, *names: str) -> float:
    """按 names 顺序读取首个「已设置」的 env 浮点（语义同 _env_int：非法 -> default）。"""
    for name in names:
        raw = os.environ.get(name)
        if raw is None:
            continue
        try:
            return float(raw)
        except ValueError:
            return default
    return default


_TRUE_TOKENS = frozenset({"1", "on", "true", "yes"})
_FALSE_TOKENS = frozenset({"0", "off", "false", "no", ""})


def _env_bool(default: bool, *names: str) -> bool:
    """按 names 顺序读取首个「已设置」的 env 布尔（大小写不敏感）。

    语义：合法真假词（1/on/true/yes / 0/off/false/no）-> 对应值；
    未设置 -> 尝试下一候选名；无法识别 -> 回退 default（不 raise）。
    """
    for name in names:
        raw = os.environ.get(name)
        if raw is None:
            continue
        token = raw.strip().lower()
        if token in _TRUE_TOKENS:
            return True
        if token in _FALSE_TOKENS:
            return False
        return default
    return default


# 桥 handler 并发上限（BoundedSemaphore 槽位；SSE 长连接每连接占 1 槽）。
# W10-2：16 -> 24（N=6 实例 GES 6 + 探针/blackbox ~4 + 短请求余量；线程开销可忽略）。
BRIDGE_MAX_WORKERS: int = _env_int(24, "EUREKA_BRIDGE_MAX_WORKERS")

# 桥 listen backlog（TCP accept 队列深度；socketserver 旧缺省 = 5）。
# W10-5：5 -> 128。依据（F20 b6_3c §A.2/§A.6 三源互证）：worker 信号量阻塞 accept
# 时新连接堆积在内核 accept 队列，旧缺省 5 在点击风暴下瞬时饱和 ⇒ 部分连接
# 「连接级即拒」（fetch failed，ms 级）；加深 backlog 后风暴期连接先排队后服务。
# env EUREKA_BRIDGE_LISTEN_BACKLOG 可调；**置 5 = 逐字节回退旧行为**（回退口）。
# 溢出拒连发生在内核层（服务端不可见），其取证口径 = 饱和压测客户端侧分型计数
# （W10-5 套件 C4）+ 桥侧 accepted/rejected 计数器代理（u0_http_bridge）。
BRIDGE_LISTEN_BACKLOG: int = _env_int(128, "EUREKA_BRIDGE_LISTEN_BACKLOG")

# 桥->核 SSE 上游独立连接池（W8：与普通请求池隔离、流关闭即释放）。
# W10-2：32 -> 48 = 2 x worker 缺省（关系式在此单点表达，防池成新瓶颈）。
SSE_MAX_CONNECTIONS: int = _env_int(
    2 * BRIDGE_MAX_WORKERS,
    "EUREKA_BRIDGE_SSE_MAX_CONNECTIONS",
    "U0_SSE_MAX_CONNECTIONS",
)

# 桥->核普通请求池（keepalive 10 为独立参数、不入本单点；多实例突发余量）。
# W10-2：20 -> 32。
HTTP_MAX_CONNECTIONS: int = _env_int(
    32,
    "EUREKA_BRIDGE_HTTP_MAX_CONNECTIONS",
    "U0_HTTP_MAX_CONNECTIONS",
)

# ---- SSE 写侧批量化参数（C′ 修复批次，2026-10-10；与容量参数同点收纳） ------------
# 依据 = EP-F20F21-BRIDGE-DELIVERY-20261010（协同锚点 §8.3）：桥全局 loop 上的
# 逐帧同步 socket 调用（drain 逐帧 sendall + 逐帧 select/MSG_PEEK）在放大态下
# 冻结全桥节拍；修复 = 写合并泵（本组参数）+ liveness 探测低频化。变更档 =
# .trae/documents/20261010_模块0_桥C′写侧批量化修复.md。纪律同容量参数：
# env 前缀统一、单点定义、桥内不得就地写常量。

# 写合并泵批刷间隔（毫秒；泵线程每间隔把缓冲单次批量 sendall）。
SSE_COALESCE_FLUSH_MS: int = _env_int(20, "EUREKA_BRIDGE_COALESCE_FLUSH_MS")

# 单次 sendall 上限（字节；超大缓冲切片发送，防单次写过长）。
SSE_COALESCE_MAX_SEND_BYTES: int = _env_int(262144, "EUREKA_BRIDGE_COALESCE_MAX_SEND_BYTES")

# 泵缓冲硬上限（字节；超限丢新并计数——防下游停读时内存无界）。
SSE_COALESCE_MAX_BUFFER_BYTES: int = _env_int(4194304, "EUREKA_BRIDGE_COALESCE_MAX_BUFFER_BYTES")

# liveness 探测（select+MSG_PEEK）低频化间隔（毫秒；间隔内走缓存零系统调用）。
SSE_CLIENT_CHECK_THROTTLE_MS: int = _env_int(500, "EUREKA_BRIDGE_CLIENT_CHECK_THROTTLE_MS")

# ---- F21 R17-B1 桥槽位解耦参数组（α/β/γ，2026-10-11） -------------------------------
# 变更档 = .trae/documents/20261011_模块0_R17桥槽位解耦实施.md。
# 依据 = F21 R15 B1 设计批（.trae/documents/20261011_模块0_桥槽位解耦方案候选.md）：
# 共享桥单槽共用（24 worker 槽被 SSE 长连接挤占）+ HTTP/1.0 churn + 只读轮询风暴
# （三类端点占 3h 请求量 ~91%）⇒ 交互关键路径（GetHistory）同池排队 1.3-13.4s。
# 纪律同容量参数：env 前缀统一、单点定义、桥内不得就地写常量、缺省即生效、
# env 置回退值 = 逐字节旧行为（回退口）；counters 增量一律 add-only。

# [α] SSE 客户端专用 token 上限——SSE 不再占用 worker 槽（核订阅就绪后移交）；
# 池满新 SSE 请求快速 503（带 Retry-After，不建核订阅）。
# F702 C4a 容量哲学（spec §十三-10，V9 2026-11-24）：
#   墙 = 实测容量而非实例预算——每条下游 SSE 客户端各占 1 条上游流
#   （`_sse_flow` 逐客户端 `connect_event_stream()`），故下游可支撑并发 =
#   上游 SSE 池 `SSE_MAX_CONNECTIONS`（缺省 2 x worker）。改前缺省 8 为
#   W10-1「N=6 实例 + 探针 2」预算值（非硬件容量；P4 要求贴近实测容量，
#   P2 禁止按实例数设人为硬上限）。
#   回退口：`EUREKA_BRIDGE_SSE_CLIENT_MAX=8`（env 覆盖，逐字节恢复旧缺省）。
BRIDGE_SSE_CLIENT_MAX: int = _env_int(
    SSE_MAX_CONNECTIONS,
    "EUREKA_BRIDGE_SSE_CLIENT_MAX",
)

# [α] 槽位分离开关：off/0/false → 旧共享行为（SSE 流生命周期全程持 worker 槽，逐字节）。
BRIDGE_SLOT_PARTITION: bool = _env_bool(True, "EUREKA_BRIDGE_SLOT_PARTITION")

# [β] 只读端点微合流 TTL（毫秒；in-flight 合流 + 成功载荷微缓存；0 = 整体关闭，
# 逐字节旧行为）。缺省 500（范围设计 500-1000 取下沿——对 1s/10s 级轮询节奏无观察
# 差异，最小化语义新鲜度代价）；只缓存成功载荷（错误/unknown 不缓存，fail-closed 纪律）。
BRIDGE_READ_COALESCE_TTL_MS: int = _env_int(500, "EUREKA_BRIDGE_READ_COALESCE_TTL_MS")

# ---- B1 桥接 worker 饥饿修复参数组（2026-12-04，Eureka 会话假死事故） --------------
# 变更档 = .trae/documents/20261204_模块0_Eureka会话假死桥接线程饥饿修复.md。
# 背景：核 /session/status 变慢时，`_handle_session_status`（/api/session/status）与
#   `_handle_native_active_sessions`（/api/session/active）共用只读合流键
#   `session-status`：1 leader 实算 + N follower 等待，旧 follower 等待上限 300s
#   （`_ReadCoalescer._WAIT_TIMEOUT_S`）与核读超时（`KERNEL_READ_TIMEOUT=300`）对齐；
#   每个请求各占 1 个 worker 槽（`BRIDGE_MAX_WORKERS=24`）⇒ 24 worker 被成片占满 300s
#   ⇒ 桥整体不可达（含纯进程内、无核依赖的 /healthz）。这是线程饥饿，非核退出。
# 修复 = ① status/active 专用并发上限（超限快速 503，防饥饿扩散到全部 worker）；
#        ② status/active 读取单次有界失败（leader 核读 + follower 等待同界，超界 504）。
# 纪律同容量参数：env 前缀统一、单点定义、桥内不得就地写常量。
# 回退口：
#   - EUREKA_BRIDGE_SESSION_STATUS_MAX_CONCURRENCY=0 → 关闭专用上限（旧无界并发）；
#   - EUREKA_BRIDGE_SESSION_STATUS_TIMEOUT_S=300     → 恢复旧 300s 等待/读超时（近似旧行为）。

# status/active 同时可进入只读合流路径的最大请求数（缺省 4，远小于 worker 24）：
# 即使核慢，最多 4 个 worker 被 status 长期占用，其余保留给交互关键路径与 /healthz
# （可服务性护栏）。0 = 关闭专用上限（逐字节旧行为：无上限并发）。
BRIDGE_SESSION_STATUS_MAX_CONCURRENCY: int = _env_int(
    4, "EUREKA_BRIDGE_SESSION_STATUS_MAX_CONCURRENCY",
)

# status/active 单次读取有界上限（秒；leader 核读 + follower 等待共用同一界）。
# 缺省 8.0（范围设计 5–10s 取中）：核慢时 status 有界失败（504），不再挂 300s。
# <=0 → 不设界（旧行为；生产不建议；回退请置 300）。
BRIDGE_SESSION_STATUS_TIMEOUT_S: float = _env_float(
    8.0, "EUREKA_BRIDGE_SESSION_STATUS_TIMEOUT_S",
)

# [γ] HTTP/1.1 keep-alive 开关：off/0/false → HTTP/1.0 per-connection 槽
# （逐字节旧行为；回退口）。开启时 `_BridgeHandler` 升级 HTTP/1.1 + 槽位按请求持有
# （空闲 keep-alive 连接不占 worker 槽）+ 空闲超时回收 + 未读体排水。
BRIDGE_HTTP_KEEPALIVE: bool = _env_bool(True, "EUREKA_BRIDGE_HTTP_KEEPALIVE")

# [γ] 连接准入上限（仅 keep-alive per-request 模式生效）：空闲连接不占 worker 槽后，
# 由本参数界住连接/线程数；槽满时 accept 循环阻塞 → 内核 backlog 排队（W10-5 背压
# 链语义保持，仅阈值从 worker 槽数（24）改为本值）。缺省 128（= 现役 listen backlog
# 同量级；线程栈为虚拟内存，RSS 增量 KB 级/连接——W10-2 线程开销结论）。
BRIDGE_MAX_CONNECTIONS: int = _env_int(128, "EUREKA_BRIDGE_MAX_CONNECTIONS")

# [γ] 空闲 keep-alive 连接回收超时（秒；连接静默等待下一请求的 socket 读超时；
# 0 = 不设空闲超时）。缺省 30：远大于 Node/undici 客户端 keepAliveTimeout（~4s）
# 与浏览器连接池回收节奏 ⇒ 服务端不成为"先关方"，避免客户端复用竞态。
BRIDGE_KEEPALIVE_IDLE_TIMEOUT_S: float = _env_float(30.0, "EUREKA_BRIDGE_KEEPALIVE_IDLE_TIMEOUT_S")
