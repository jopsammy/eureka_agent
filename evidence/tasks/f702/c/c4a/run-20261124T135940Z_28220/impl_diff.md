# C4a 改动清单（impl_diff）——u0_capacity_params.py 单点

> 本文件在改代码**之前**写成（rules-6）。改后另附「实际 diff」段与快照比对命令。
> 写面声明：唯一产品文件 = `modules/模块0_核适配层/u0_capacity_params.py`；不改 `u0_http_bridge.py` / `u0_kernel_adapter.py` / `session/http_api.py`。

## 一、改动项（唯一一处）

| 项 | 改前 | 改后 | 类型 |
|---|---|---|---|
| `BRIDGE_SSE_CLIENT_MAX` | `_env_int(8, "EUREKA_BRIDGE_SSE_CLIENT_MAX")` | `_env_int(SSE_MAX_CONNECTIONS, "EUREKA_BRIDGE_SSE_CLIENT_MAX")` | 缺省值 + 关系式（缺省 = 上游 SSE 池容量） |

## 二、依据

1. **spec §十三-10 P4**：墙须贴近实测容量（明列「SSE 池实际容量」），只在真饱和时 503+Retry-After；正常深度并行 / 合法多实例不得触发。
2. **spec §十三-10 P2**：不得因容量机制限制硬件允许内的多实例并行。改前缺省 8 = W10-1 预算口径「N=6 实例 GES 6 + 探针 2」——这是**实例预算**，不是硬件/资源容量；硬件内多实例数随 `avail` 动态变化（AGENTS §4.15/§4.16「并行不设固定上限」）。
3. **源码事实（只读核对）**：
   - `_sse_flow` 每条下游 SSE 客户端调用一次 `connect_event_stream()`（`u0_http_bridge.py:8011`）⇒ 下游 SSE 并发与上游 SSE 连接池 **1:1**。
   - `u0_kernel_adapter.py:675` 以 `SSE_MAX_CONNECTIONS` 作为该池 `max_connections`。
   - 故下游 SSE 墙 > 上游池会导致上游池饥饿（httpx 等待超时，劣于快速 503）；墙 = 上游池即「贴近实测容量」的上界。
4. **机制已在**：503 仅路径 = `_sse_slot` token 获取失败（`u0_http_bridge.py:7987-8005`），带 `Retry-After: 1`；本改动只调阈值，不改拒绝语义。

## 三、影响面

| 面 | 影响 | 说明 |
|---|---|---|
| 桥 SSE 准入 | 缺省 8 → 48 | 正常多实例（如 16 条 SSE）不再被拒；第 49 条起 503+Retry-After |
| 桥 worker 槽 | 无 | SSE 经 α 槽位移交，不占 worker；HTTP 恒 24 |
| 上游 SSE 池 | 无（仍 48） | 墙与池对齐，不再出现「下游放行 > 上游池」的饥饿 |
| 内存 | 上限提高 | 每客户端泵缓冲硬上限 4MiB（`SSE_COALESCE_MAX_BUFFER_BYTES`）仅在停读极端态逼近；48×4MiB 为理论最坏，非稳态 |
| 既有单测 | 无硬断言 8 | `test_u0_bridge_slot_decouple.py` 显式传值；`test_r15_native_pump_reconnect.py` 用 `max(32, old)`；`test_u0_blackbox.py` 只断言 worker/backlog |
| 文档注释 | 同步一行 | 注释从「预算口径」改为「容量口径（= 上游池）+ 预算仍可 env 下调」 |

## 四、回退

- 运行期回退：`EUREKA_BRIDGE_SSE_CLIENT_MAX=8`（env 优先，逐字节恢复改前缺省）。
- 代码回退：`_snapshot_pre/u0_capacity_params.py`（本 run 目录内，sha256 见 `_snapshot_pre/MANIFEST.json`）。
- V=0 快照比对（证明只改一个文件）：

```powershell
# 改后
python - <<'PY'
import hashlib,pathlib
a=pathlib.Path(r"D:\eureka_agent\test_reports\f702\c\c4a\run-20261124T135940Z_28220\_snapshot_pre\u0_capacity_params.py").read_bytes()
b=pathlib.Path(r"D:\eureka_agent\modules\模块0_核适配层\u0_capacity_params.py").read_bytes()
print("changed", a!=b, "sha_before", hashlib.sha256(a).hexdigest()[:16], "sha_after", hashlib.sha256(b).hexdigest()[:16])
PY
```

## 五、实际 diff（改后回填）

```
@@ BRIDGE_SSE_CLIENT_MAX
-# [α] SSE 客户端专用 token 上限——SSE 不再占用 worker 槽（核订阅就绪后移交）；
-# 池满新 SSE 请求快速 503（带 Retry-After，不建核订阅）。缺省 8：覆盖 N=6 实例
-# GES 6 条 + 探针/兜底 2 条（W10-1 预算口径；不含 HTTP 请求——HTTP 恒有 24 槽）。
-BRIDGE_SSE_CLIENT_MAX: int = _env_int(8, "EUREKA_BRIDGE_SSE_CLIENT_MAX")
+# [α] SSE 客户端专用 token 上限——SSE 不再占用 worker 槽（核订阅就绪后移交）；
+# 池满新 SSE 请求快速 503（带 Retry-After，不建核订阅）。
+# F702 C4a 容量哲学（spec §十三-10，V9 2026-11-24）：
+#   墙 = 实测容量而非实例预算 —— 每条下游 SSE 客户端各占 1 条上游流
+#   （_sse_flow 逐客户端 connect_event_stream），故下游可支撑并发 = 上游 SSE 池
+#   SSE_MAX_CONNECTIONS（缺省 2 x worker）。改前缺省 8 为 W10-1「N=6 实例 +
+#   探针 2」预算值，非硬件容量（P4 要求贴近实测容量；P2 禁止按实例数设硬上限）。
+#   回退口：EUREKA_BRIDGE_SSE_CLIENT_MAX=8（env 覆盖，逐字节恢复旧缺省）。
+BRIDGE_SSE_CLIENT_MAX: int = _env_int(
+    SSE_MAX_CONNECTIONS,
+    "EUREKA_BRIDGE_SSE_CLIENT_MAX",
+)
```

（改后以快照比对 + 本段为准；实际文本见 `impl_diff_after.md` 或 `sat_test/green/*`。）

## 六、回填验证（改后实测）

| 项 | 值 |
|---|---|
| sha256（改前快照） | `BD01A0DA02370B56A69AE3886FF97B19C0CC83BB3B37C75ADD3C4B99534AA004`（9230B） |
| sha256（改后现值） | `6A79AC4770E985F8816362FC8447355F99B5A6209864BBB50F3FB9516FED3015` |
| 解析值 | `SSE_MAX_CONNECTIONS=48` / `BRIDGE_SSE_CLIENT_MAX=48` / `equal=True`（`_env_int` 第二参 = 上游池） |
| 单文件证明 | `modules/模块0_核适配层/` 下 22:00 后仅有 `u0_capacity_params.py` 一个产品文件变更（模块14 文件 = 他支线并发写，非本叶） |
| env 回退 | `EUREKA_BRIDGE_SSE_CLIENT_MAX=8` → 解析 8（probe `P2-ENV-OVERRIDABLE` 以 64 演示通道；8 同理） |

**补充回归（开发者冒烟，按 F40 入口纪律不计正式证据）**：

```
python -m pytest modules/模块0_核适配层/test_u0_bridge_capacity_params.py \
                  modules/模块0_核适配层/test_u0_bridge_slot_decouple.py -q
# -> 21 passed, 1 failed
```

唯一失败 = `test_a2_sse_handoff_frees_worker_slot`，根因**与本改动无关、且为环境性**：
该测试用 `BRIDGE_SSE_CLIENT_MAX=4`（显式，不读缺省），失败点是 `/healthz` 首调耗时
**4072.7ms**（b7 块首载）> 测试 2.0s 读超时；同进程后续 healthz 均 1.1-1.4ms。
（本 run 的探针在全新 server 上首调 healthz 用 10s 超时，故 P1 检查不受影响。）

