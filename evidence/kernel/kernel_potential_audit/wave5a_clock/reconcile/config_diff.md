# 配置差集（只读盘点）— wave1 / wave5a / reconcile 四臂

> 全部为**只读**读取：`~/.config/opencode/opencode.json`、项目 `D:\eureka_agent\.opencode\opencode.json`、
> 本对账生成的两份临时配置。未修改任何产品/用户配置；生成配置的 `apiKey` 一律写 `{env:DEEPSEEK_API_KEY}`，密钥不落盘。

## 1. 三层实际生效配置

旧核 `opencode serve` 启动时同时加载：**全局配置**（`XDG_CONFIG_HOME`）+ **项目配置**（按 cwd 向上找到 `D:\eureka_agent\.opencode\opencode.json`，日志行 `loading path="D:\\eureka_agent\\.opencode\\opencode.json"` 可证）。
四臂的 cwd 都在 `D:\eureka_agent` 之下，**项目配置在 wave1 / wave5a / reconcile 全部恒定存在**，不构成差分变量。

| 项 | 全局（真实 `~/.config/opencode/opencode.json`） | 项目（`.opencode/opencode.json`） |
|---|---|---|
| `plugin` | **无** | **无** |
| `mcp` | **无**（空） | **无**（空） |
| provider | `Cherry-deepseek` 模型 = **`deepseek-v4-flash` / `deepseek-v4-pro`** | `openai`（18 个模型 id，无密钥） |
| agent | general / eureka(2987 字 prompt) / GN-004 / Geass / Homura / explore | build / plan |
| 默认 model | `Cherry-deepseek/deepseek-v4-flash` | 未设 |
| 其他 | `permission`: external_directory/read=allow；`subagent_depth` | `instructions`、`snapshot` |

## 2. 本对账生成的两份临时配置

| 生成物 | 与真实全局配置的差集 | 用途 |
|---|---|---|
| `rig/realprofile/opencode/opencode.json` | 与真实全局配置**逐字段相同**，仅三处：① `provider.models` **新增** `deepseek-flash`；② `model` 设为 `Cherry-deepseek/deepseek-flash`；③ `apiKey` 改为 `{env:DEEPSEEK_API_KEY}`。**这正是 wave5a `write_temp_config()` 的语义** | 臂 R / W（=波5A 配置复现） |
| `rig/minconfig/opencode/opencode.json` | 只剩：`permission`(read/external=allow) + `provider.Cherry-deepseek`(单模型 `deepseek-flash`) + `model` + **单个**最小 `eureka` agent（prompt 63 字，工具全 deny）。**无**其他 agent、无权限矩阵、无 subagent_depth | 臂 C / D（最小配置隔离） |

## 3. 关键事实：真实配置**不声明** `deepseek-flash`

- 真实配置 `provider.models` 仅 `deepseek-v4-flash` / `deepseek-v4-pro`。
- 在真实配置下显式请求 `Cherry-deepseek/deepseek-flash`，旧核直接 `session.error: ProviderModelNotFoundError: Model not found ... Did you mean: deepseek-v4-flash?`（证据：`rig/runs/m1_smokeA/`，5/5 样本 `valid=false`，`total_ms≈40ms` 为错误后的 idle）。
- 因此 **wave5a 能跑 `deepseek-flash`，靠的正是它的临时配置新增了该模型条目**；这是「配置差异」里唯一的**功能性**差异，而非性能差异（见 §4）。
- 由此，臂 A/B（真实配置）只能使用真实配置声明的 `deepseek-v4-flash`；`deepseek-flash` 只在 realprofile / min 两臂可用。

## 4. 差集对延迟的实测影响（同窗口 2026-11-19 07:22–07:29）

| 对照 | 配置差 | total p50（probe） | 结论 |
|---|---|---|---|
| A vs C | 真实全量配置 vs 最小配置（同 `deepseek-flash` 不可比，A 用 v4） | 925 vs 914 | 无系统性差异 |
| B vs D | 同上，均有 warmup | 995 vs 760 | 最小配置反而略快，方向不支持「真实配置更慢」 |
| R vs A | realprofile(flash) vs 真实(v4)，同 eureka | 889 vs 925 | 模型别名无系统性差异 |
| P 直连 | `deepseek-flash` vs `deepseek-v4-flash` | 715.5 vs 742.2 | 两别名在 provider 侧同量级 |
| A vs B / C vs D | 无 warmup vs 有 warmup | 925→995 / 914→760 | warmup 只影响每进程首个请求；对 5 样本 p50 无一致改善 |

**结论**：plugins / MCP / agents / skills / 权限矩阵 / eureka prompt 长度（2987 vs 63 字）/ 模型别名，均不构成波1 的 ~1s 差；
配置维度可排除。真实配置与 wave5a 临时配置之间不存在性能级差集。

## 5. 复算
- 配置盘点数字：`matrix_summary.json` → `configs.*`
- 真实配置拒绝 `deepseek-flash` 的原始证据：`rig/runs/m1_smokeA/samples.jsonl`（`extra.session_error`）
- 生成配置原文：`rig/realprofile/opencode/opencode.json`、`rig/minconfig/opencode/opencode.json`
