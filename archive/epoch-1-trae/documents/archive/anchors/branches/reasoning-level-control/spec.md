# 思考档位与方言映射 · 定形面（spec.md）

> **锚位**：本目录是支线 **reasoning-level-control** 的四锚之「定形面」。
> **人类裁决（2026-12-10，逐字）**：① 方案 A「统一档位 + 复用 variant」；② auto + off/low/medium/high/max（xhigh 可选）+ 可选 token 预算；③ 代码内置方言表；④ 授权修改 ThinkingButton / thinkingTool / AgentSessionInputbar 等 cherry 文件并登记写面。
> **修订**：v2（首轮 8）→ v3（二轮 3）→ v4（三轮 1）→ v5（四轮 3）→ v6（五轮 1、六轮 1）→ **v7（七轮复审 CAUTION-PASS，HARD=0）**。
> **三值状态**：**未闭合**（W1–W4 未开工）。
> **写边界**：`modules/模块0_核适配层/`、`modules/模块i_EurekaProkaryon/`、`modules/模块16_TUI终端面/`、cherry AQ 列名文件、`.trae/specs/`、`.trae/documents/`、`current-note.md`。不碰 `public/`。

## 一、目标

1. GUI/TUI 可**显式选择统一思考档位**，无需手改 `provider_contract.json`。
2. 各方言由代码内置表承载；UI 只渲染统一档位。
3. **UI `auto` 档 = 不发字段 = provider 默认**；空 variant 沿用 `default_variant`（若配置）。
4. 不支持/不可关闭/近似，由 **catalog capabilities 标注**，UI 只提供合法档位，不静默假成功。

## 二、非目标

- 不做全 provider 逐模型矩阵；不改 aiCore chat 管线；不新增 `public/` 契约；不做 TUI 模型切换。

## 三、语义定义

| 项 | 定义 |
|---|---|
| 统一档位 | `auto` / `off` / `low` / `medium` / `high` / `max`；`xhigh` 仅 catalog 声明时出现 |
| `auto` | **显式** `variant="auto"` → 空 options（短路，跳过 default_variant） |
| 空 variant | 保持旧行为：有 `default_variant` 用之；否则空（等价 auto） |
| 承载 | 会话 `variant` 字符串（create/prompt/bind 已有） |
| 方言来源 | `provider_dialects.py`（模块i 唯一真源） |
| 优先级 | model 级 variants > provider 级 > 方言惰性补齐 > 空 |
| 合法档位来源 | UI 只渲染 catalog `model_capabilities.levels`（不含 auto 之外未声明档） |
| 不可关闭/近似 | capabilities `closable` / `approximate` 标注；UI 显示「近似/不可关闭」 |
| 未知档位 | `strict` → 显式 typed error（不静默）；`fallback` → 留痕 `variant_fallback`；`ignore` → 空 |
| agent lock | `lock_variant` 优先；GUI 读 agent.variant 显示「agent 锁定」（若本轮未接线 → O7） |

## 四、闭合判据 R1–R6（可机判，v7）

| # | 判据 | 机判方式 | 承载 |
|---|---|---|---|
| **R1** | 方言表覆盖现网契约实集（deepseek/minimax/UUID `58506e84-…`/eureka-local）+ **8 族**（deepseek/minimax/openai/anthropic/qwen/gemini/glm/openrouter）；UUID 经模型名兜底；未知不伪造。 | `test_provider_dialects.py` 表驱动 + UUID 用例 + 未知断言。 | W1a |
| **R2** | model 级优先；旧形态兼容；**Cherry merge / 模块0 normalize 均保留 model 级字段**。 | `test_provider_runner_pool.py` + `test_u0_provider_catalog.py` + `prokaryonProviderContract.reasoning.test.ts`。 | W1b/W1d/**W3a** |
| **R2c** | Cherry merge 与模块0 normalize 均不丢 model 级字段；旧契约可读。 | `prokaryonProviderContract.reasoning.test.ts` + `test_u0_provider_catalog.py`。 | W3a/W1d |
| **R3** | 显式 auto 不发 options（default_variant 非空 fixture）；空 variant 走 default；`strict` 显式失败、`fallback` 留痕。 | fake runner 三跑 + strict 抛错断言。 | W1b/W2 |
| **R4** | 核 catalog 出 model 档位名单 + capabilities（无 options 值）；桥 catalog **代理核**，核不可达 503。 | `test_provider_catalog.py` + `test_u0_provider_catalog_route.py`。 | W1c/**W1e** |
| **R5** | GUI：选择随 prompt 下发；重挂恢复；无 variants 不显示；保留式合并不丢字段；i18n key 齐。 | 三个 cherry 测试 + key 断言。 | W3a–W3e |
| **R6** | TUI：`/think` 设置并随 prompt 发 variant；状态行显示；非法档拒绝（只允许 catalog 列表）。 | `cargo test`。 | W4a–W4d |

## 五、红线 / 写边界

1. **不碰 `public/`**；契约保持旧形状可读。
2. **单一方言真源**：只在 `provider_dialects.py`；桥代理核 catalog；Cherry 不做方言映射；aiCore 既有实现不属本路径，不要求删除。
3. **不静默假成功**：未知 provider `supported=false`；不可关闭/近似由 capabilities 标注；**UI 只提供 catalog 合法档位**（非法档本地拒绝）；`strict` 显式失败；**catalog 不可达 → 控件隐藏/仅 auto，禁止回退静态全档列表**。
4. **agent lock 诚实**：锁定存在时优先；GUI/TUI 显示锁定（O7 未接线时在 UI 标注「可能被 agent 锁定」）。
5. **写面隔离**：W1 只写模块i（+ W1d/W1e 模块0）；W2 只写模块i execution（或 N/A）；W3 只写 AQ 列名 cherry 文件（含 i18n 三语）；W4 只写模块16。
6. **时间墙**：单次测试 ≤5min。

## 六、未闭合项

| # | 未闭合 | 性质 | 处置 |
|---|---|---|---|
| O1 | 真实 provider 参数接受度 | 环境 | 本 shell 无 key；**承载 W5b**（BLOCKED 如实登记）；实现后验证/人类活测 |
| O2 | 逐模型值域矩阵 | 能力边界 | 按模型族粗分；精确后置 |
| O3 | token 预算 UI | 范围 | 本轮只落内核支持 |
| O4 | TUI 模型/provider 切换 | 范围外 | 既有边界 |
| O5 | UUID provider 族识别 | 推断 | 模型名兜底；误归加 provider_family |
| **O6** | `variant_fallback` 上行 UI | 范围 | **降级为观察点**：UI 只提供合法档，非法档本地拒绝；catalog 不可达→控件隐藏/仅 auto（禁静态列表）；后端日志留痕；上行链路后置 |
| **O7** | agent lock 的 GUI 显式提示 | 范围 | 优先读 agent.variant 显示；未接线时 UI 标注「可能被 agent 锁定」，不假装生效 |
