# F702 面-D · D6 verdict（生产装配点补齐 · U-1=A）

> 叶：D6 续接（同任务，人类裁决 **U-1=A**：canonical terminal ingest 接到 `AgentChat.tsx` 既有收口点）
> 运行目录：`test_reports/f702/d/d6/run-20261126T102842Z/`
> 判定：**代码 + 生产 caller 已落（扫描 PASS）；本轮正式 F40 两跑 = `BLOCKED(resource_avail_low)`**
> （系统 avail 5405–5901MB < 6144MB 硬门，未 spawn）；**dev 直跑已绿**（见 §三，非正式证据）。
> 待独立复核（GN-004 / 面-D leader）；正式复跑须待 `avail≥6144MB`。

## 一、三段交接

- **(1) 工程过程**：复核上一轮 `subagentState.ts` 产物（`mapCanonicalTerminal/observeCanonicalRun/
  ingestCanonicalTerminal/settleCanonicalTerminal/canonicalTerminalMetrics`）→ 定位 `AgentChat.tsx`
  既有 `ingestMadokaStatus/ingestBlockStatus` 收口点（周期性自愈反查 `getGovernanceChildStatus` 旁）
  → 确认该处**本身不含** canonical V2 视图，但 renderer **既有通路** `window.api.agentSessionStream.
  getKernelSessionState`（F701-a INT-W13 HOST，preload/主进程已存在，**非新建通道**）可获取
  `SessionStateView` → 新增最小装配点 `probeCanonicalTerminalIngest` 并在收口段调用 → 新增接线套件（3）。
- **(2) 交接状态**：代码接线 **完成**；生产 caller 扫描 **PASS**（`caller_scan.json`）；接线套件
  **dev 3/3 PASS**；**正式 F40 GREEN/RED = BLOCKED(resource_avail_low)**（未 spawn，见 §四）。
- **(3) 最终结果**：见 §二/§三/§四/§五。

## 二、改动文件与区段（**只改收口区段 + 一处辅助导出**）

| 文件 | 区段 | 改动 |
|---|---|---|
| `cherry-studio-v1.9/src/renderer/src/pages/agents/AgentChat.tsx` | `runHygienePass` 自愈反查收口 `.then` 内（`capturedStatus` 之后、`getGovernanceChildStatus` 之前） | **+1 行** `probeCanonicalTerminalIngest(childSessionId, attemptNow)`（保留既有 Madoka 兜底；无 API 时 no-op） |
| 同上 | `EMPTY_AUTHORITY_BLOCKS` 之后、组件定义之前 | **+ 辅助导出** `probeCanonicalTerminalIngest`（既有 `getKernelSessionState` 通路 → `subagentStateRegistry.ingestCanonicalTerminal`；fail-closed；一行回退） |
| `.../services/subagent/__tests__/canonicalTerminal.d6.wiring.test.ts` | 新文件 | 接线套件（3）：经 caller → terminal（非 settling）/ runId 门 / fail-closed |
| `.trae/documents/20261126_模块0_F702_D6_canonical终态消费.md` | 变更档 | 追加 U-1=A 接线与结果 |

> 未改既有 `ingestMadokaStatus/ingestBlockStatus/反查/清理` 逻辑；未写主进程/session/bridge/public/模块12。

## 三、生产 caller 命中证据

- `caller_scan.json`（静态扫描，排除 `subagentState.ts` 本体与 `__tests__`）：
  `{"needle":"ingestCanonicalTerminal","caller_hits":[".../pages/agents/AgentChat.tsx"],"agentchat_hit":true,"exists":true}`
- 代码位置：`AgentChat.tsx` 收口段 `probeCanonicalTerminalIngest(childSessionId, attemptNow)` +
  辅助导出内 `subagentStateRegistry.ingestCanonicalTerminal(...)`。

## 四、正式 F40 两跑（本轮）= BLOCKED(resource_avail_low)

| 模式 | 适配器 summary | 结论 |
|---|---|---|
| RED | `p1/adapter_red/summary.json` → `resource_avail_low`（avail≈5901MB） | **BLOCKED**（未 spawn） |
| GREEN | `p2/adapter_green/summary.json` → `resource_avail_low`（avail≈5523MB） | **BLOCKED**（未 spawn） |

> 依据 AGENTS §4.16：`avail < 6144MB` ⇒ 立即停手、不叠加新负载（未 spawn，未产生产品红/绿）。
> 期间系统可用内存 5405–5901MB（大量 `opencode.exe` / `electron-vite dev` 共享负载，非本叶启动，按 §4.15 不清理他人）。

## 五、dev 直跑（**非正式证据**，供复跑前佐证）

```
# 1) 接线套件（经 AgentChat caller）——3/3 PASS（本地 2026-11-26 18:27）
node(via python subprocess) vitest run --project renderer \
  services/subagent/__tests__/canonicalTerminal.d6.wiring.test.ts
# 2) 上一轮正式证据（primitive，仍有效：subagentState.ts 本轮未改）
test_reports/f702/d/d6/run-20261126T094014Z/  （GREEN 16/16；RED 4/4）
```

## 六、判据逐条（沿用 D6 原文；本轮聚焦 D6.5）

| 判据 | 结论 | 证据 |
|---|---|---|
| terminal（非 settling） | **PASS**（dev 3/3 + 上轮正式 16/16） | `...094014Z/p2/final_probe_green/green.json` + 本轮 wiring dev |
| runId 门 | **PASS**（dev 含「经 caller 旧 run 不封新 run」） | wiring dev / 上轮 `D6.2` |
| 12/14 漂移 fail-closed | **PASS** | 上轮 `D6.3` |
| `fast_terminal>0` | **PASS** | 上轮 `D6.4` |
| **生产 caller 存在** | **PASS（静态扫描）** | `caller_scan.json`（AgentChat.tsx 命中） |

> 正式机测四值：本轮 **BLOCKED(resource_avail_low)** —— 不得写 PASS；待 `avail≥6144MB` 复跑转正式。

## 七、红先证复算命令（待资源恢复后执行；RED 用既有 redfirst 套件）

```powershell
python test_reports/_harness/test_entry_adapter.py --script test_reports/f702/d/d6/run-20261126T102842Z/d6_probe.py ^
 --script-arg --mode --script-arg red ^
 --script-arg --out --script-arg test_reports/f702/d/d6/run-20261126T102842Z/p1/rerun_probe_red ^
 --evidence-dir test_reports/f702/d/d6/run-20261126T102842Z/p1/rerun_adapter_red ^
 --json-out test_reports/f702/d/d6/run-20261126T102842Z/p1/rerun_adapter_red/summary.json ^
 --cwd "D:\eureka_agent" --case-timeout-s 120 --whole-timeout-s 120 --step-timeout-s 30 --stall-s 30 ^
 --rss-limit-mb 2048 --approval-ref "F702-D6-renderer-2048-AGENTS-4.16-2026-11-16" --mdlt-gate off

# GREEN：同形，--mode green，落 p2/rerun_*（套件含 unit + wiring 两文件）
```
> 每次复跑须换新 `--evidence-dir`（适配器 `evidence_dir_not_unique` 闸门）。

## 八、残差 / 回退 / 闸门包

- **残差 R-D6-1**：本轮正式 F40 两跑 BLOCKED(resource_avail_low)；须资源恢复后复跑转正式（dev 已绿）。
- **残差 R-D6-2**：装置 = jsdom renderer（非 RB）；RB include 属 A 组集成叶 token（人类 U-3=A 认可纯逻辑 jsdom）。
- **残差 R-D6-3**：接线套件直接驱动导出 `probeCanonicalTerminalIngest`（不挂载 React 树），未覆盖完整 AgentChat 挂载路径；
  挂载级行为由既有 `AgentChat.test.tsx`（RB）守护（本轮未跑，非资源/写面原因之外）。
- **回退（legacy）**：删收口段 1 行调用即回 D6 前语义；辅助导出保留无副作用。
- **闸门包**：无新增（人类 U-1=A 已裁；本轮在 f27 B 组已列名文件、仅收口区段增量，未见他线占用证据）。
  §4.15 资源协同：`avail<6144` 属跨线资源门，已停手；建议共享核/桥与各 dev 实例稳定后再复跑。
