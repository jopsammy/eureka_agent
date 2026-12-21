# 思考档位与方言映射 · 结构面（topology.md）

> 修订：2026-12-10 v5（吸收四轮 HARD：W4b/W4d 串行 / 工作图补边 / 版本标签；五轮 HARD：轮次状态；六轮 HARD：编号错位）。

## 一、工作图（显式边清单）

```
W1a ─→ W1b ─→ W1c ─→ W1e
W1a ─→ W1d
W1b ─→ W2
W1e ─→ W3c
W1e ─→ W4b
W1e ─→ W4d（W4d 与 W4b 同写 bridge/client.rs，串行于 W4b 之后）
W3a ─→ W3c
W3b ─→ W3c
W3c ─→ W3d ─→ W3e
W4b ─→ W4c
W4b ─→ W4d ─→ W4c
W4a（独立，无出边/入边，波1）
```

## 二、点级矩阵（六列）

| 点 | 写面 | 装置/验证 | 验证批次 | 依赖 | 独立闭合判据 | 上下文 |
|---|---|---|---|---|---|---|
| W1a 方言表 | `模块i/session/provider_dialects.py`（新） | pytest | 波1 | 无 | R1 | 单上下文 |
| W1b 池解析 | `模块i/session/provider_runner_pool.py` | pytest | 波1（W1a 后） | W1a | R2/R3 | 单上下文 |
| W1c 核 catalog | `模块i/session/http_api.py` | pytest + 真端点 | 波2 | W1a/W1b | R4a | 单上下文 |
| W1d 契约写者 | `模块0/u0_provider_catalog.py` | pytest | 波2 | W1a 形状 | R2b | 单上下文 |
| W1e 桥 catalog | `模块0/u0_http_bridge.py` | pytest | 波3 | W1c | R4b | 单上下文 |
| W2 会话通路 | `模块i/session/execution.py`（仅当核对需改；否则 N/A） | pytest | 波2 | W1b | R3b | 单上下文 |
| W3a 主进程合并 | `cherry .../prokaryonProviderContract.ts` | vitest | 波1 | 无（**先与 12-09 小水杯支线确认区段令牌**） | R5a | 单上下文 |
| W3b 主进程透传 | `cherry .../EurekaAgentService.ts` | vitest | 波1 | 无 | R5b | 单上下文 |
| W3c 灯泡 | `ThinkingButton.tsx` / `thinkingTool.tsx` | vitest | 波3b | W1e/W3a/W3b | R5c | 单上下文 |
| W3d 会话持久化 | `AgentSessionInputbar.tsx` + `services/agentReasoningLevel.ts`（新） | vitest | 波3b（W3c 后） | W3c | R5d | 单上下文 |
| W3e i18n | `locales/{zh-cn,en-us,zh-tw}.json` | vitest/静态 key | 波3b（W3d 后） | W3d | R5e | 单上下文 |
| W4a TUI 命令 | `模块16 src/ui/command.rs` | cargo test | 波1 | 无 | R6a | 单上下文 |
| W4b TUI 下发 | `模块16 src/app.rs` / `src/bridge/client.rs` | cargo test | 波3b | W1e | R6b | 单上下文 |
| W4d TUI catalog | `模块16 src/bridge/client.rs`（**与 W4b 同文件，串行于 W4b 后**） | cargo test | 波3b（W4b 后） | W1e/W4b | R6d | 单上下文 |
| W4c TUI 显示 | `模块16 src/ui/layout.rs` | cargo test | 波3b（W4b/W4d 后） | W4b/W4d | R6c | 单上下文 |
| W5 验证 | 主线程 + 独立叶 | pytest/vitest/cargo/MDLT | 波4 | 全部 | R1–R6 + [V] | 主线程 |

## 三、冲突图 / 独立集（边清单 → 着色 → 组数）

**边清单（依赖边）**：W1a→W1b、W1a→W1d、W1b→W1c、W1b→W2、W1c→W1e、W1e→W3c、W1e→W4b、W1e→W4d、W3a→W3c、W3b→W3c、W3c→W3d、W3d→W3e、W4b→W4d、W4b→W4c、W4d→W4c。

**冲突边（共享写面）**：W4b ~ W4d（同 `bridge/client.rs`）；W1c 与 W1d 不同文件（无冲突）；W3a/W3b/W3c/W3d 不同文件（无冲突）。

**着色结果（组数）**：
- 波1：`{W1a→W1b（串行）}` ‖ `{W3a, W3b, W4a（并行）}` → 2 组。
- 波2：`{W1c, W1d, W2（并行）}` → 1 组（3 路）。
- 波3：`{W1e}` → 1 组。
- 波3b：`{W3c→W3d→W3e（串行）}` ‖ `{W4b→W4d→W4c（串行）}` → 2 组。
- 波4：W5。

> **组内 W4 路串行**：W4b → W4d → W4c（W4b/W4d 同文件，W4c 依赖 W4b/W4d）。
> **全局最大独立集（盲复算）**：{W1c, W1d, W2, W3a, W3b, W4a}（6 点；声明批次为更粗粒度，不矛盾）。

## 四、接口表（共享面登记）

| 接口 | 生产者 | 消费者 | 形状 | 状态 |
|---|---|---|---|---|
| `provider_contract.json` model 对象形 | Cherry 主进程（保留式合并）+ 模块0 `u0_provider_catalog`（normalize） | 模块i pool | `{model, limit?, variants?, default_variant?, capabilities?}` | 既有扩展；两写者都保留 model 级字段；**W3a/W1d 开工前与 12-09 支线确认区段令牌** |
| 核 `GET /api/provider/catalog` | 模块i pool.status → `_sanitize_provider_catalog` | 桥 / 诊断 | 含 model_variants 名单 + model_capabilities（不含 options 值） | 既有端点，扩展 add-only |
| 桥 `GET /api/providers/catalog` | 模块0 桥（W1e） | TUI / GUI 主进程 | 代理核端点，不复制方言 | 新增 |
| `capabilities` | 模块i pool | 核/桥/UI | `{supported, levels, closable, approximate, source}` | 无落盘；UI 据此只渲染合法档位并标注 |
| cherry aiCore reasoning 实现 | cherry 自有 chat 管线 | chat 路径 | — | 既有，不属本任务；豁免口径见 checklist |
| `variant_fallback` / `variant_applied` | 模块i pool | 后端诊断日志 | 结构化留痕 | 不上行 UI（O6） |

## 五、委派就绪 brief（七项契约逐点实例化）

### W1（组级语义层，可再分 W1a/b/c/d/e）
- 角色：中层；方言表 + 池解析 + 核 catalog + 契约写者 + 桥代理。
- 交付：5 文件 + 5 测试。
- 消费者：W2/W3/W4/W5。
- 验收：R1/R2/R2b/R4a/R4b + 红先证。
- 回退：`dialect:false`；桥 503 不伪造。
- 依赖：W1a→W1b→{W1c,W2}；W1a→W1d；W1c→W1e。
- 成本：单测 ≤5min。

### W2（叶）
- 角色：核会话通路只读核对；已满足→N/A。
- 交付：结论 +（如需）最小改动 + 单测。
- 消费者：W5。
- 验收：R3b。
- 回退：N/A。
- 依赖：W1b。
- 成本：1 文件。

### W3（GUI 叶组）
- 角色：只写 AQ 列名文件；不复制方言；不改 aiCore。
- 交付：合并/透传/灯泡/持久化/i18n/测试。
- 消费者：W5；用户。
- 验收：R5a–R5e。
- 回退：W3a 失败→只读；W3c/d 失败→隐藏控件。
- 依赖：W3a/W3b 波1；W1e→W3c→W3d→W3e。
- 成本：5 源 + 1 新纯函数 + 3 新测试 + 3 i18n。

### W4（TUI 叶组）
- 角色：只写模块16。
- 交付：`/think`、body variant、状态行、catalog、测试。
- 消费者：W5；用户。
- 验收：R6a–R6d。
- 回退：命令失败→仅状态行；catalog 失败→仅 auto。
- 依赖：W4a 波1；W1e→W4b→W4d→W4c（串行）。
- 成本：4 文件 + 测试。

### W5（验证，主线程 + 独立叶）
- 角色：通道 A/B + GN-004 + [V]。
- 交付：测试输出、证据、G2 同步。
- 消费者：人类。
- 验收：R1–R6 汇总 + 双通道 + [V]。
- 回退：BLOCKED 如实登记。
- 依赖：全部。
- 成本：单轮 ≤5min。

## 六、假设清单

| # | 假设 | 状态 | 重开条件 |
|---|---|---|---|
| A1 | variant 三处已落，busy 409 | 已验证 | W2 发现缺口→变实现 |
| A2 | options 顶层直传 | 已验证 | 加保护→调键 |
| A3 | Cherry merge 覆盖丢字段 | 已验证 | — |
| A4 | 模块0 normalize 只留 model/limit | 已验证 | — |
| A5 | 真实 provider 接受参数 | 推断 | O1 失败→调表 |
| A6 | vitest 新测试被 glob 纳入 | 推断 | 需登记→请示 |
| A7 | UUID 需模型名兜底 | 推断 | 误归→加字段 |

## 七、回退点

- W1 失败 → `dialect:false` 或旧字符串形。
- W3a 失败 → 只读，不隐藏入口。
- W4b 失败 → 仅状态行。
- catalog 不可达 → 控件隐藏/仅 auto，禁静态全档。

## 八、重开条件

- A5 失败 → 调方言表。
- A3 变 → 桥单写（架构分叉，呈裁）。
- catalog 形状无法统一 → 接口表重开。
- 人类要求回执上行 UI → O6 升级。
