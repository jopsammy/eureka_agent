# F702 面-D · D6 verdict（canonical terminal 消费）

> 叶：D6（面-D `04-render-consumption`，canonical 终态消费支线）
> 运行目录：`test_reports/f702/d/d6/run-20261126T094014Z/`
> 判定：**执行面 PASS / D6 整体闭合 BLOCKED(production_caller_gate)** —— 不得写成 D6 全 PASS。
> 待独立复核（GN-004 / 面-D leader）。

## 一、三段交接

- **(1) 工程过程**：读面锚点包（5 件）+ `subagentState.ts` 现状 + 上游契约
  （`public/schema/terminal/{session_state_view,terminal_view}.schema.json` 1.1.0 / adapter
  `_TERMINAL_PAYLOAD_MARKERS` 14 字段）→ 在 `subagentState.ts` 新增 canonical terminal 映射 /
  runId 门 / `fast_terminal` 计数 → 新增 D6 套件（16）+ 红先证套件（4）→ 经 F40 适配器两跑取证。
- **(2) 交接状态**：D6.1–D6.4 = PASS（机制级，renderer 通道）；**D6.5 生产 caller = BLOCKED**
  （本叶写面仅 `subagentState.ts` + 测试，接线点越界 → 闸门包，见 §五）。D6 整体 = `BLOCKED`。
- **(3) 最终结果**：GREEN 16/16；RED 4/4（`error_type=AssertionError`，判据非恒真）；回归
  `subagentState`(62)+`subagentStateWiring`(7) 全绿（89/89，见 §六 复算）。

## 二、D6 判据逐条结论（判定值：PASS / FAIL / BLOCKED / UNDECIDABLE）

| 判据（原文） | 结论 | 证据指针（原文） |
|---|---|---|
| 注入 canonical terminal → 状态机进 **terminal（非 settling）** | **PASS** | `p2/final_probe_green/green.json`：`summary.num_passed=16`；用例「注入 terminal → 终态（非 settling）」/「对外投影不发生 settling 停留」全通过；`d6_result.json` `D6.1=PASS` |
| 旧 run 不封新 run（**runId 门**） | **PASS** | 用例「runId 门：旧 run 的 terminal 不得封新 run」（新 run 证据先登记→旧 terminal `rejected_old_run`→state 保持 running；新 run terminal 接受）；`D6.2=PASS` |
| **12/14 字段漂移 fail-closed** | **PASS** | 用例「形状漂移（12/14 字段）→ fail-closed」（移除 `transaction_id`+`fencing_token` ⇒ `parse_failed`，不落终态）；`D6.3=PASS`；`mapCanonicalTerminal` 对 confirmed/compat/reason=null/缺位均返 null |
| **`fast_terminal>0`** | **PASS** | 用例「fast_terminal 指标」：接受后 `canonicalTerminalMetrics().fastTerminal===1`；`D6.4=PASS` |
| **生产 caller 存在** | **BLOCKED** | `p2/final_probe_green/green.json` `production_caller.exists=false`（renderer 全量检索 `ingestCanonicalTerminal` 无外部调用点，除测试）；`D6.5=BLOCKED`；闸门包见 §五 |

> 迁移来源：`p1/final_probe_red/red_first.json`（RED，4 条 `AssertionError`，`all_ok=true`）；
> `p1/final2_probe_red/red_first.json`（RED 重跑，id 规范化为 `RED-1..4`）。

## 三、红先证（两跑制）复算命令

```powershell
# RED（反事实：错误行为必抛 AssertionError）
python test_reports/_harness/test_entry_adapter.py `
  --script test_reports/f702/d/d6/run-20261126T094014Z/d6_probe.py `
  --script-arg --mode --script-arg red `
  --script-arg --out --script-arg test_reports/f702/d/d6/run-20261126T094014Z/p1/final2_probe_red `
  --evidence-dir test_reports/f702/d/d6/run-20261126T094014Z/p1/final2_adapter_red `
  --json-out test_reports/f702/d/d6/run-20261126T094014Z/p1/final2_adapter_red/summary.json `
  --cwd "D:\eureka_agent" --case-timeout-s 120 --whole-timeout-s 120 `
  --step-timeout-s 30 --stall-s 30 `
  --rss-limit-mb 2048 --approval-ref "F702-D6-renderer-2048-AGENTS-4.16-2026-11-16" --mdlt-gate off

# GREEN（正向判据）
python test_reports/_harness/test_entry_adapter.py `
  --script test_reports/f702/d/d6/run-20261126T094014Z/d6_probe.py `
  --script-arg --mode --script-arg green `
  --script-arg --out --script-arg test_reports/f702/d/d6/run-20261126T094014Z/p2/final_probe_green `
  --evidence-dir test_reports/f702/d/d6/run-20261126T094014Z/p2/final_adapter_green `
  --json-out test_reports/f702/d/d6/run-20261126T094014Z/p2/final_adapter_green/summary.json `
  --cwd "D:\eureka_agent" --case-timeout-s 120 --whole-timeout-s 120 `
  --step-timeout-s 30 --stall-s 30 `
  --rss-limit-mb 2048 --approval-ref "F702-D6-renderer-2048-AGENTS-4.16-2026-11-16" --mdlt-gate off
```

> 证据根 run-scoped 唯一；每次复算须换新 `--evidence-dir`（适配器 `evidence_dir_not_unique` 闸门）。

## 四、装置 / 资源 / 偏差登记

- **装置**：`renderer`（jsdom）project，纯逻辑套件（不渲染 React / 不用 DOM）。**偏差**：D6 委派
  期望 RB（renderer-browser）装置；但 RB `include` 为 `vitest.config.ts` 显式白名单（A 组集成叶
  token，**不在本叶写面**），要入 RB 需改 A 组文件 → 故走既有纯逻辑 `renderer` project（与既有
  `subagentState.test.ts` 同装置），不新增配置写面。此为**装置偏差**，请独立复核确认可接受。
- **资源**：GREEN 子树峰值 RSS ≈ **1294.7MB**，RED ≈ **1288.4MB**（>1024MB）。故用
  `--rss-limit-mb 2048`（审批引用：AGENTS §4.16 renderer 重载 2048MB 永久例外 / 人类 2026-11-16 +
  本 D6 委派装置口径）。`avail` 全程 ≥ 7056MB（>6144 门）；单案 wall ≈ 4.7s（<120s）。
- **MDLT 结构闸门**：`f702_d6` recipe 尚未在 `references/recipes.yaml` 登记 → 本跑 `--mdlt-gate off`
  （authoring 期口径，非产品红）；晋升 `hard` 属 G-B lead 的 run 期前置。

## 五、闸门包（GATE · 生产接线点，D6.5 = BLOCKED）

**问题**：D6 要求「生产 caller 存在」，但真实装配点均在本叶禁写面（`subagentCallbacks.ts` /
`messageThunk.ts` / `AgentSessionMessages.tsx` 明确禁写；`turnConvergenceSentinel.ts` 不在
cherry-write-surface 且属 D8 写面）。本叶不越界写，故 D6.5 停手返回。

**候选装配点（真实、已存在）**：

| 选项 | 候选 caller | 写面归属 | 现状是否已列名 | 说明 |
|---|---|---|---|---|
| **A（默认）** | `R/pages/agents/AgentChat.tsx`（现有 `subagentStateRegistry.ingestMadokaStatus/ingestBlockStatus` 收口点） | B 组 f27（列名；「S5 内仅缺陷回归、不扩写」+ R9 临时区段） | ✅ 已列名 | 与既有状态写入同址，增量最小；需 f27/集成叶**区段令牌**（§4.15 协同） |
| B | `R/services/messageStreaming/turnConvergenceSentinel.ts`（已定向 `GET /api/session/{sid}/state`） | 面-D D8（T-render-sentinel） | ❌ 未列名 | 复用同一 V2 抓取、零额外 HTTP；但属 D8 写面且需**新授权** |
| C | 新增 renderer 服务/hook 订阅 `preload.getKernelSessionState`（F701-a INT-W13 HOST 已暴露） | 新文件 | ❌ 未列名 | 职责最清晰；需**人类授权新文件** |
| D | 暂不接线（legacy） | — | — | D6 保持 BLOCKED；canonical terminal 不生效（现状不变） |

**默认项**：**A**（复用 AgentChat 既有收口点，已列名、增量最小）；若 D8 先落，B 可降为同一
`/state` 抓取的自然接管。**不接线的后果**：D6 机制虽已就绪，但生产不消费，`fast_terminal` 仅测试态
>0，D6 无法闭合。

## 六、回归复算（非正式证据，佐证零回归）

```
node(via python subprocess) vitest run --project renderer \
  services/subagent/__tests__/subagentState \
  services/subagent/__tests__/canonicalTerminal.d6
→ 4 files / 89 tests passed（含既有 62 + wiring 7 + D6 16 + RED 4）
```

## 七、残差 / 回退

- **残差 R-D6-1**：生产接线未落（本闸门）。
- **残差 R-D6-2**：装置 = jsdom renderer（非 RB），见 §四偏差登记。
- **残差 R-D6-3**：runId 门以 `run_start_seq` 单调前进判定；若同一会话 `run_start_seq` 非单调
  （契约保证同 seq 域全序，理论不应发生）→ 旧 terminal 可被误接受；缺 run 标识时已 fail-closed。
- **残差 R-D6-4**：先到旧 terminal + 后到新 run 证据的「已闭后开」路径由既有状态机（终态不可逆 /
  reopen 原语）处理，不在 D6 runId 门范围。
- **回退（legacy）**：不启用 canonical ingest —— 新导出为附加 API，现有 `ingestKernelEvent` /
  `ingestMadokaStatus` / `ingestBlockStatus` 行为逐字未改（回归 89/89 佐证）；不调用新 API 即回到 D6 前语义。
