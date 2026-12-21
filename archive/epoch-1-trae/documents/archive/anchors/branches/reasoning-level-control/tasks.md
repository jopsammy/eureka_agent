# 思考档位与方言映射 · 执行面（tasks.md）

> 修订 **v8 收口**（2026-12-10）：W1/W3/W4 实现落盘 + 通道 A 机测；W5d 人类活测未发生 → 整体仍 **未闭合**。

## 执行结果

- [x] T0-1 变更档（status → 已完成）
- [x] T0-2 `cherry-write-surface.md` AQ 组（含追加 7 文件）
- [x] W1a `provider_dialects.py`（8 族 + 未知降级）
- [x] W1b `provider_runner_pool.py`（四层优先级 + auto 短路 + strict/fallback）
- [x] W1c `http_api.py`（catalog add-only model_variants/model_capabilities）
- [x] W1d `u0_provider_catalog.py`（normalize 保留 model 级字段）
- [x] W1e `u0_http_bridge.py`（`GET /api/providers/catalog` 代理核）
- [x] W2 `execution.py` = **N/A**（create/prompt/bind 三来源与 lock_variant 已存在，未改）
- [x] W3a `prokaryonProviderContract.ts`（保留式合并）
- [x] W3b `EurekaAgentService.ts`（invoke 透传 variant）
- [x] W3c `ThinkingButton.tsx` / `thinkingTool.tsx`（catalog 驱动，不可达不渲染）
- [x] W3d `AgentSessionInputbar.tsx` + `agentReasoningLevel.ts`（持久化 + 下发）
- [x] W3e i18n 三语（`eureka.reasoning.*`）
- [x] 接线补充 `SessionMessageService.ts` / `messageThunk.ts` / `types/agent.ts` / `Inputbar/types.ts` / `ipc.ts` / `preload/index.ts`
- [x] W4a `command.rs`（`/think`）
- [x] W4b `app.rs` / `bridge/client.rs`（variant 下发）
- [x] W4c `layout.rs`（状态行 `think:<level>`）
- [x] W4d `client.rs`（catalog 拉取 + 失败仅 auto）
- [x] W5a 通道 A（主线程独立复跑）：pytest **133 passed**；cherry vitest **43 passed**（3 files）；cargo **527 passed / 1 failed**
- [ ] W5b 通道 B = **BLOCKED**（本 shell 无真实 key；MDLT 未执行）
- [x] W5c GN-004：v1–v6 HARD → v7 **CAUTION-PASS（HARD=0）**
- [ ] W5d 人类活测/签收 = **未发生**（GUI 选档→核生效→重挂恢复；TUI `/think`）
- [x] W5e 变更档结果 + current-note G2

## 通道 A 明细

| 套件 | 结果 | 证据 |
|---|---|---|
| pytest（模块i/模块0 核心 8 文件） | **133 passed** | 主线程独立复跑 6.08s |
| cherry vitest（3 个新增 reasoning 测试） | **43 passed / 3 files** | 主线程独立复跑 |
| cargo test（模块16） | **527 passed / 1 failed / 1 ignored** | 失败 = `app::completion::tests::portsel_query_budget_large_index_red_first`（FileIndex 50k debug 性能预算 ≤30ms；completion 不引用 COMMAND_TABLE，非本次文件；隔离亦失败 → 环境敏感/既有 flaky，登记不宣称全绿） |

## 未闭合/残差

- W5b 通道 B BLOCKED（无 key）；真实 provider 对 reasoning 参数的接受度仍属 O1。
- W5d 人类活测未发生（GUI 需构建/重启；TUI 需 `/think` 实发）。
- **组件挂载测试未建**（ThinkingButton/AgentSessionInputbar 的 `*.reasoning.test.tsx` 需 `vitest.config.ts` renderer-browser 登记 = A 组 token，按裁决停手）；现覆盖 = 纯逻辑 + 既有 jsdom 回归。
- **W4 `bridge/client.rs` 恢复风险**：编辑中编码损坏后从 2026-12-05 基线快照恢复，主线程 grep 确认 fork/limits/prompt_tokens/providerID/variant/model_ref/usage 关键字均在（2317 行），但**无不可变 git 基线可做逐行 diff**；建议合流前人工复核。
- cargo 性能预算测试 1 failed（非本次文件；隔离失败，环境敏感）。
- 真实 UI 观感/档位语义最终价值由人类 W5d 确认。

## 台账（task_id）

| 阶段 | [P]组 | subagent_type | actual_agent_id | 预期产物 | 第二落点 | 组级包/owner | 失败回退点 | 状态 |
|---|---|---|---|---|---|---|---|---|
| 勘察 K1–K4 | — | general | ses_da471385effeoTRFhqEoyHJreD / ses_da4711d94ffeRIjyC4RkjY0xPK / ses_da4710745ffe5qUVS3yxfIqh0g / ses_da470ece5ffe7yDMNXNmraQF56 | 只读报告 | 本文件 | — | — | 已完成 |
| W1-prep + W1 | P1/P2/P3 | general | ses_da461d01bffe8iYAF2UEeJHbO2（含续接） | 方言表/池/catalog/写者/桥 | 变更档 | W1 lead | dialect:false | 已完成 |
| W2 | P2 | — | 主线程只读核对 | N/A（已存在） | 本文件 | W1 lead | — | 已完成（N/A） |
| W3 | P1/P3b | general | ses_da439d774ffewIk0RskmGCy0df（含续接） | GUI 入口/持久化/i18n | 变更档 | W3 lead | 隐藏控件 | 已完成 |
| W4 | P1/P3b | general | ses_da439c449ffeyT8E2sBjb6cLMi（含续接） | /think/状态行/catalog | 变更档 | W4 lead | 仅状态行 | 已完成 |
| W5a | — | 主线程 | — | 通道 A 结果 | checklist | 主线程 | — | 已完成 |
| W5d | — | 人类 | — | 活测/签收 | current-note | — | — | 待启动 |
