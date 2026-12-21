# F702 面-B · D1 修复叶 · 报告（run-20261126T061132Z）

> 角色：叶（缺陷修复叶），写面 = `T-cherry-main`（`EurekaAgentService.ts`）+ 必要测试。
> 运行形态：**main-process harness**（vitest main project + 真实隔离 prokaryon 核/桥 + 计数代理；**非 Electron/DOM live**）。
> 判定 owner = 本叶（执行），整体仍待独立复核；不宣称产品全绿。
> 证据根 = `test_reports/f702/d/d1fix/run-20261126T061132Z/`。

## 0. 结论速览

| 项 | 结果 |
|---|---|
| 改前 RED | `/session?limit=3000` → **400** `limit 必须在 1..200`（已复现，`p0_red/repro_d1.json`） |
| 修复 | legacy 兜底 limit 夹到核上限 200 + 对 limit 越界 400 单次 clamp 重试；fail-closed 保留 |
| D1 live a/b/c | PASS |
| **D1 live d（原 FAIL）** | **PASS**（`resolved=true`；404 → `limit=200` 200） |
| D2 / D3 live | PASS / PASS（`/message` 全程 0） |
| D5 映射 | 7/7 PASS |
| D1 单测 | 7/7 + 新增 4/4 = 11/11 PASS |
| 广压（202 用例集） | POST 201/202；PRE 同集合 201/202（KB-2b 既有失败，非本次引入） |
| R15 冻结区 | 4 段逐字 hash **UNCHANGED** |
| typecheck(node) | rc=0 |
| 清理 | 8 端口全 FREE；harness 临时文件已移除；共享核/桥未触 |

## 1. 改前 RED 复现

`p0_red/repro_d1.py`（隔离核 23464 + 桥 8800，最小 6 请求）→ `p0_red/repro_d1.json`：

| 请求 | 实测 |
|---|---|
| `GET /api/session?limit=200` | 404 `未知路径: GET /api/session` |
| `GET /session?limit=3000` | **400** `limit 必须在 1..200` |
| `GET /session?limit=200` | 200 `{sessions:[],next_cursor:null}` |
| `GET /session?limit=200&start=1` | 200（start 被忽略） |

改前完整 harness 的 D1 valid（引用上一 run，`p0_red/prior_harness_result.json`）：
`resolved=false`、`request_statuses=[{/api/session,limit=200,404},{/session,limit=3000,400}]`、`err="Error: kernel session list HTTP 400"`。

> 纪律偏差（如实）：首次跑 repro 时 `repro_d1.py` 内硬编码 `sys.path` 仍指向上一 run 目录，导致一次请求落回旧 run 目录并覆盖 `cleanup.json`；已据 `live_summary.cleanup` 原值还原旧 `cleanup.json`，并修正本 run 副本的 `sys.path` 后重跑（本文数据均来自修正后的本 run 目录）。

## 2. 修复方案 + diff / 行号

**改动文件（唯一产品文件）**：`cherry-studio-v1.9/src/main/services/agents/services/EurekaAgentService.ts`
- sha256 改前 `E45E24F2F48A5332CD80D31AA4FDEC2404EE3CA0CBA5F2CAFB75ACDFDDCCCA6F`
- sha256 改后 `A401C1C977DF1A6E01E7721945F65A69208A64F2A0719809A4C9A343DF208572`
- diff：`p4_integrity/changed.diff`（+59 / −6 行，4 hunks）

**关键落点**：
- `:9825-9834` 新增单一常量 `KERNEL_MIRROR_LEGACY_SERVER_MAX_LIMIT = 200`（对齐 `模块i_EurekaProkaryon/readmodel/query.py:34 _MAX_LIMIT`）+ `clampLegacyListLimit()`。
- `:9947-9969` `listKernelSessionsLegacy`：首请求 `limit = min(requested, 200)`；对 **400 且响应体含 `limit ... 1..N`** 解析服务端上限，若更小则 clamp 重发**一次**；其余失败仍 `throw`（fail-closed）。
- `:9977-9987` legacy 返回 `next_cursor` 非空 ⇒ warn（截断可见，非静默）；`rows.length >= effectiveLimit` 时 warn 改用 effectiveLimit。
- `:10046-10049` 降级日志补 `effectiveLimit`（不再只显示配置值 3000）。

**是否硬编码上限**：是，但仅**一处常量** `KERNEL_MIRROR_LEGACY_SERVER_MAX_LIMIT`（不散落多处）；并额外从 400 响应体解析服务端上限做兜底（次选方案合入）。未改 D1 resolver/计数器语义、未引入 4096 默认。

**新增测试**：`src/main/services/agents/services/__tests__/EurekaAgentService.d1LegacyLimitCap.test.ts`（4 用例：默认 3000→200 / 服务端上限 100 时 400 降级重试 / 非 limit 400 fail-closed / 5xx fail-closed）。

## 3. D1 a–d live 四值（改前后对比）

装置：`p2_live_green/l3_live.py`（隔离核 23466 / 桥 8802 / 计数代理 23467/8803；真实 deepseek-flash 跑一轮 completed session）。原始：`p2_live_green/harness_result.json`、`live_summary.json`、`proxy_kernel.jsonl`。

| 判据 | 改前（上一 run） | 改后（本 run） | 四值 |
|---|---|---|---|
| a 无 4096 暗路 | `no_4096_attempt=true` 零请求 | 同 | **PASS** |
| b fail-closed | resolver + list 均抛 | 同 | **PASS** |
| c 计数器 | rejected=1 / valid succeeded=2 | 同 | **PASS** |
| **d 合法 env 恢复正常** | `resolved=false`；`err=HTTP 400`；`/session?limit=3000 → 400` | **`resolved=true`**；`/api/session limit=200 → 404`、`/session limit=200 → 200` | **PASS（FAIL→PASS）** |

D1 汇总：`mechanism_PASS=true`、`recovery_PASS=true`、`PASS=true`。

## 4. 回归

| 回归 | 命令/文件 | 结果 |
|---|---|---|
| D2 热扫/增量 | live harness D2 | **PASS**（空闲 0 req/2.6s；活跃 2.5s 内 1 次；事件驱动 +1；增量含 `start=`；安全扫按间隔不叠加） |
| D3 `/message=0` | live harness D3 | **PASS**（terminal completed `/state`×1、zero-event `/state`×3、fail-closed `/state`×3，`/message` 全 0） |
| D5 映射 | `d5FrameMapping` + `d5LiveMapping`（真帧/live 帧） | **7/7 PASS**（`p3_regress/d5_mapping_vitest.txt`） |
| D1 单测 | `d1KernelBaseUrl` + `d1LegacyLimitCap` | **11/11 PASS**（`p3_regress/d1_unit_11_vitest.txt`） |
| 广压 202 用例集 | 18 files（15 EAS + 3 channels） | **POST 201/202**（`regression_broad_202_vitest.txt`）；**PRE 201/202**（`regression_broad_202_PRE.txt`） |
| typecheck(node) | tsgo `tsconfig.node.json` | **rc=0**（`p4_integrity/typecheck_node.txt`） |
| oxlint | EAS + 新测试 | 无新增（既有 8 warnings + 8 errors 均未改区段；`p4_integrity/oxlint.txt`） |

**广压 1 失败归因**：`EurekaAgentService.terminalFrame.test.ts > KB-2b`（`expected [] to deeply equal ['ses_ext_kb2b']`）。已做改前快照 bisect（`p3_regress/bisect_pre_terminalFrame.txt`）：**PRE 源码单跑同样 1 failed/10 passed**；PRE 全集合也 201/202。⇒ 既有残差，非本次引入（登记，不修）。

## 5. 冻结区校验

`p4_integrity/frozen_verify.txt`：

```
mirror_4243_4540            UNCHANGED
stop_fresh_4573_4765        UNCHANGED
ttl_120ms_4942_4946         UNCHANGED
stop_governance_6500_6700   UNCHANGED
FROZEN_ALL_UNCHANGED=True
```

改动全部位于 R17 数据源区（≈9825–10049），不涉 R15 冻结区段。

## 6. 清理证据

`p2_live_green/cleanup.json` / `live_summary.cleanup`：
- 桥：`u0_bridge_standalone --stop`（本 run guard）rc=0，guardKilled/bridgeKilled=true，pidfileRemoved=true。
- 核：`taskkill /PID 26140 /T /F`（本脚本自起 PID）。
- 端口：kernel 23466 / bridge 8802 / kernel-proxy 23467 / bridge-proxy 8803 全 **FREE**；RED 端口 23464/8800/23465/8801 亦 FREE。
- cherry `__tests__` 临时 harness 已删除（`harness_removed=true`）。
- 未重启/未触碰共享核 23336、桥 8770、HSG 8779、4096、f42 offset11、人类 Cherry 23333；未按名清场。
- 资源：avail before 12443MB / after 12897MB（≥6144）；live 整轮 ≈38.9s（≤300s）。

## 7. 残余 / 次级观察

1. **legacy 单发不回填全量**：`listKernelSessionsLegacy` 不跟随 `next_cursor`，prokaryon 超过 200 行时仅取最新 200；已加 `next_cursor` warn（可见、非静默）。若需全量，应改为 legacy cursor 分页（会破坏热扫「单请求/拍」语义，需分路参数）。
2. **prokaryon `/session` 忽略 `start=`**：`list_sessions(cursor, limit, state)` 只认 cursor；EAS 增量传的 `start` 被忽略（D2 判据只验「已发 start」成立，不验核侧生效）。属跨面契约观察。
3. 广压 `terminalFrame KB-2b` 既有失败（PRE/POST 同），与本次无关。
