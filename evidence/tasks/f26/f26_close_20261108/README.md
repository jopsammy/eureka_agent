# f26 F26-CLOSE · 静态核对证据（2026-11-08）

> 本目录为 **静态证据记录**（无 dev / 无 live / 无脚本执行）。完整收口包 = `.trae/specs/f26-mode-switch-system/ledger/f26_close_package.md`。
> 目的：给 C1/C3/C5/C9 的「现状-证据-缺口」提供可复核的文件级锚点（file:line + 既有证据目录）。

## 一、契约与实现静态一致性（C1）

| 核对项 | 值 | 锚点 |
|---|---|---|
| `.pyi` 版本 | 1.2.0 | `public/interface_stub/U7_mode_configurator.pyi:2` |
| `RulesetPreset` 字段 | 9（含 self_compaction_exposed / decision_source / human_approval_required） | 同上 `:18-34` |
| `U3Strategy` 字段 | 7（含 decision_source / human_approval_required） | 同上 `:37-46` |
| 函数签名 | `load_preset(preset_name)` / `self_compaction_gate(mode_name)` / `is_human_approval_required(mode_name)` / `compile_to_u3_strategy(preset)` | 同上 `:57-98` |
| schema 版本 | 1.2.0；三档必填；Q1 enum/default | `public/config_template/governance_mode_preset.schema.json:1-86` |
| presets 版本 | 1.1.0；三档显式值 | `public/config_template/governance_mode_preset.presets.json` |
| 实现字段 | 9 / 7 对齐 | `modules/模块7_档位配置器/u7_mode_configurator.py:98-128` |
| 边界归一 | 缺键归一（self_compaction_exposed→False；decision_source→按档回落；human_approval_required→按档回落） | 同上 `:190-222` |
| 契约落盘记录 | D-PL-1 Geass：1.2.0/1.2.0/1.1.0，A1–A3 PASS + 红先证 | `.trae/specs/f26-mode-switch-system/ledger/geass_apply_u7.md:24-54` |

**结论**：静态一致；**最后一次 green 跑（`w4m1/wp1_u7`，2026-11-08T02:54+08）早于 1.2.0 落盘（09:06）** → 需 F40 复跑（收口包 §四 A1）。

### 已知文本陈旧（非功能）

- `modules/模块7_档位配置器/u7_mode_configurator.py:4-6` 仍写 `.pyi/schema 1.1.0`。
- `public/interface_stub/U7_mode_configurator.pyi:19` 类 docstring 写「7 字段」实列 9（Geass `geass_apply_u7.md §四-1` 已登记）。
- `modules/模块7_档位配置器/__init__.py:17-29` 未导出 `is_human_approval_required` / `default_mode_name` / `TIER_TO_PRESET`（消费者均直接 import 子模块，不破坏运行）。
- `modules/模块7_档位配置器/test_u7.py:113-118` 字段序断言为硬编码，不解析 `.pyi` 原文。

## 二、C3 正交性（review court 不被档位关闭）

| 核对项 | 结论 | 锚点 |
|---|---|---|
| `review_court_active` 强制 True | 非法即抛错（I1/I12） | `modules/模块3_控制面闸门/u7_mode_runtime.py:107-109` |
| 狂奔档免人类裁决但审查庭在岗 | strategy `human_approval_required=False`，review court 独立 | `modules/模块3_控制面闸门/madoka_orchestrator.py:272-306` |

**既有 live 证据**：`test_reports/mdlt_v2_20261104/f25f26_rerun/c3_gn004_madness.json`（dispatch_started GN-004 + execution_succeeded）；`test_reports/f26/w1/mdlt_20261103/`；`test_reports/f26/w5l1/combo_eureka_madness/`（2026-11-08 dispatch 链）。

## 三、C5 证据（W5-C5 live）

- 矩阵：`test_reports/f26/w5_c5/matrix.md`（eureka 23/23 PASS；chatbox 行为层 10；核配置 9 BLOCKED 原测；豁免 4）。
- 4 个 PASS 适配器：`adapter_preflight5` / `adapter_eureka3` / `adapter_chatbox3` / `adapter_restore`。
- 回切上下文观察：`restore_eureka/result.json`（`phase=engaging`、`#/agents`、同一 eureka 会话 `W5C5-EUREKA-…` 前序消息仍在）。
- SD-02 A：`.trae/specs/s5-finalization/ledger/decision_reconciliation/sd02_a_resolution.md`（9 项 `ACCEPTED-RESIDUAL（人类 A）`；不宣称核内部彻底关闭）。

## 四、C9 装配静态核对

- 段：`modules/模块0_核适配层/prompt_segments/command_discipline.py`（COMMAND 6 锚点 + Q1 + G0；MADNESS 预授权/委托边界）。
- 注册：`prompt_segments/__init__.py:96-107`。
- 生产写段：`modules/模块0_核适配层/u0_http_bridge.py:3515-3579, 3691-3698, 5866-5871`（apply_mode → segment_mode_for_write → sink → reload）。
- 核装配点：`cherry-studio-v1.9/src/main/services/OpenCodeKernelManager.ts:440`（`{file:.../data/prompt_segments/active.md}`）。
- 既有证据：`test_reports/f26/wp9_command/`、`test_reports/f26/w5l1/combo_eureka_command/`、`test_reports/f26/w5l1b/combo_chat_*/`、`test_reports/f26/prompt_segments_20261107/`。

## 五、非声明

- 本目录不构成任何 PASS / 闭合 / 签收。
- 未执行任何脚本；未启 dev；未跑 live；未写 `public/` / `current-note` / `DECISION_SHEET` / 产品码。
