# 等价性验证（不跑 MDLT 矩阵）

## 四值判据

| # | 判据 | 结果 | 证据 |
|---|---|---|---|
| E1 | 核 `/agent` 含 eureka（前端消费的 agent 清单非空） | **PASS** | `/agent` 200，14 项含 `eureka(all)`；`/v1/agents` 200 `total=1`，`updated_at` 已为合法 ISO-Z |
| E2 | 核 session 列表与 DB 计数一致且非空 | **PASS** | API 100 条（分页上限），**100/100 id 在活跃 DB `opencode-dev.db` 中逐字命中**；DB session=7663 / eureka=2536 / message=29347 / part=81527 |
| E3 | 桥 history/session 代理返回正常（非空/非 500） | **PASS** | `/healthz` 200 `kernelChannel=up`；`/api/session/status` 200；`/api/session/<sid>/message` 200 且含真实消息与 assistant `OK` |
| E4 | Cherry UI 显示 eureka agent + 历史/活动会话 | **PASS** | `verify/dom_final.json`：`agentCount=12`（"eureka" 文本节点）、会话列表含 `RECOVERY-EQUIV-20261112` / `New session - 2026-11-12T09:35:19`，聊天区 assistant `OK`（Tokens 55↑40↓15） |
| S1 | 单条轻量发消息 smoke（真实链路） | **PASS** | UI 注入 → cherry 主进程 → 核 → 真模型 → assistant `OK`；`verify/smoke_v4_after_config_fix.json`：`session_visible=true / dom_hit=true / kernel_session_bound=true / assistant_reply=true` |

## 器械自检

| 观测类型 | 自检 | 结果 |
|---|---|---|
| reload | `timeOrigin` 变化 + 页面重载 | PASS（CDP `Page.reload` 后 DOM 重建，`#/agents` 路由保留） |
| DOM | 目标锚点命中数 > 0 | PASS（`agentCount=12`、session 名称逐字命中、textarea 命中） |
| 注入 | 注入内容在核侧可检索到 | PASS（`/api/session/<sid>/message` 返回 `SMOKE-EQUIV2-20261112...`） |
| 进程 | 目标 PID/端口 owner 与预期一致 | PASS（4096→29028、8770→17960、9384/23384→34960；人类 23333→32184 未动） |

## 红先证（判据非恒真）

| 判据 | RED（反事实/修复前实态） | GREEN |
|---|---|---|
| agent 清单可见 | 修复前 `preReload.hasEureka` 依赖页面框架文本、agent 实体缺失；同源 API `updated_at="2026-11-12 08:56:35"` 被 zod 拒绝（app-error `Not a valid Agents array` @16:59:49 起持续） | 修复后 `/v1/agents` ISO 合法；DOM 出现 agent 实体与会话列表 |
| 发消息有回复 | 修复前两次 smoke：kernel 消息 +1 但**无 assistant**，核日志 `ProviderModelNotFoundError` | 修复后 assistant `OK` |

> 说明：DOM 判据的 RED 侧采用「修复前同源 API 被拒 + DOM 无 agent 实体」的真实观测，而非人为改写期望；由于 DB 已修复，本次未再回放 null 值（避免二次污染），以 16:56–17:07 的持续报错日志作为红侧证据。

## 页面级观察

- agent 详情面板「模型」显示 `选择模型`：dev-51 渲染层 provider 列表中仅 `cherryin`（0 models、无 key），故模型下拉为空；**不影响发送**（会话/agent 绑定模型 + 核侧 provider 可用，smoke 已 PASS）。
- 该情形属 fixture 档案缺省，非回归；若需 UI 选模型，需人类为该实例配置 provider。
