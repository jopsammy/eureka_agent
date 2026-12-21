# f28 做干净第二轮 · 闸门包（2026-11-04）

> 呈上级 / GN-004 / 人类。**本叶不自宣 f28 闭合、不代人类签收。** 证据总入口 = `README.md`。
> **GN-004（clean2）**：首轮 **阻断**（H-1/H-2/H-3/H-4）→ 第二轮 **阻断**（H-1R/H-2R/H-4R 文本一致性）→ 第三轮 **警示放行（H-4 待人类/Geass）**；`task_id = ses_e5d1b2d6cffeWZa2rRWbE2Bwp0`。**警示放行 ≠ f28 闭合 ≠ 人类签收。**

## G-1 本轮达成（可复核）

| 项 | 结果 | 证据 |
|---|---|---|
| C3 生产桥消费路由表（9 handler） | `u0_http_bridge` 的 9 个能力 handler 全部经 `_build_capability_request`（`CAPABILITY_ROUTES` 唯一来源），不再是手写 f-string；12 能力矩阵中 regenerate/branch 为复用、export 本地 | `post_manifest.json` / `diff.patch` / `route_coverage.json` |
| C3 路由覆盖 + 真机 200/403 | 12 能力：11 个有核路径能力 / 10 条唯一 method+path（9 专用 handler + regenerate/branch 复用 + export 本地）；compact 403（贤者）→200（指挥）；其余 200 | `route_coverage.json` / `c3_routes_live.json` / `c3_parts_live.json` |
| C6 UI 头取证 | dev-26 真实 UI fork：捕获 `X-Eureka-Request-Id` / `X-Eureka-Idempotency-Key`（两次完全一致） | `mdlt_dev26.json.ui_headers` |
| C6 同 key 同 child | 同 key 两次 UI fork → 账本 **1 行** → 同一 child `ses_e5d222c0…` | `mdlt_dev26.json.ledger_fork` |
| C6 红先证 | 旧共享桥 8770 同请求头两次 → 两个不同 child，且 `kernel GET` 均 200 | `mdlt_dev26.json.red_first_old_bridge_verified` |
| C8 渲染面 MDLT | 提示词注入（needle 在 DOM/核均可检索）→ UI fork/revert → 桥（Fetch 改写）/核（revert 状态）/账本逐环机判 | `mdlt_dev26.json` |
| C8 回退演练（修正，非判据达成） | `rollback_drill2.py`：clean2 增量 pre 字节恢复 + 桥特性禁用切割 + i18n 仅删 f28 key + RED；drill verdict=true，但 **C8 回退判据未达成**（渲染层全量回退/回退后能力冒烟未做） | `rollback_drill.json` |
| C7 | public 46 文件聚合与 11-03 快照一致；opencode 自 11-01 零修改 | `c7_fingerprint.json` |

## G-2 未闭合 / 残余

1. **C6 账本失效边**：删除 fork child 后，同 key 仍回放已删 child id（账本 append-only 无失效/复活策略）。
2. **C6 跨层其余能力**：revert/compact 等重复触发的端到端幂等未机判。
3. **C1/C2/C4/C5**：按 rev.2 残余（WP0 收口、模块3 令牌、C4-e 归 f29、C5 项集合/reload/f29 对账）。
4. **C7 public 半项**：无 pre-f28 基线；`git` 无任何 commit（public 未跟踪），无法取历史基线 → 当前不可判定。
5. **通道 A 全局全绿**：他车道 `message.subagent` i18n 键序红（f28 自身已清零）；`typecheck:web` 2 条既有测试错误。
6. **上一轮回退演练假绿**：`clean_20261103/rollback_drill.py` 的 `routes_removed` 为无切割即通过的字符串检查；本轮已修正并登记（流程缺陷，非产品缺陷）。
7. **H-4 架构残余（待人类/Geass）**：`u0_capability_ledger` 直接 import `模块3.capability_keys`（spec I4 / 红线 5）；`u0_session_capability_bridge.map_error` 仍仅测试消费，未接入生产 `_dispatch`。

## G-3 需人类 / GN-004 裁决（选择题）

| # | 问题 | 选项 |
|---|---|---|
| Q1 | C1 WP0 是否认定 `test_reports/f28/w0/` 为等价证据并补正式收口记录？ | A 认定并补文档（建议）/ B 重跑 WP0 / C 维持未闭合 |
| Q2 | C2 模块3 能力语义与运行时幂等：f26→f28 令牌何时释放？ | A 释放令牌后追加批（建议）/ B 收窄 C2 判据（降低判据）/ C 维持未闭合 |
| Q3 | C6 账本失效边是否纳入本轮必修？ | A 追加批修「删除失效 + 跨层重复触发」（价值对齐，建议）/ B 接受残余并登记（明示价值损失）/ C 维持未闭合 |
| Q4 | C7 public 无 pre 基线：是否接受「当前快照 + 窗口冲突登记」为已登记缺口？ | A 接受（建议）/ B 要求补历史基线（需人类提供来源）/ C 维持当前不可判定 |
| Q5 | 他车道 `message.subagent` i18n 键序红是否由对应车道修？ | A 转对应车道（建议）/ B 授权 f28 修（跨车道写面）/ C 接受残余 |
| Q6 | 上一轮回退演练假绿如何处置？ | A 认可本批修正并登记（建议）/ B 要求独立 GN-004 复核该演练 / C 其他 |
| Q7 | H-4：`模块0 → 模块3` 直接 import（I4/红线 5）与 `map_error` test-only | A 人类/Geass 登记例外（建议，附理由）/ B 改 public 契约或注入式派生 / C 维持未闭合 |

## G-4 建议选项（f28 去向）

| 选项 | 内容 | 代价 |
|---|---|---|
| **A（建议）** | 认可 C3 机器面达成 + C6 fork 子项（限测试面）+ C8 通道 B 渲染面（回退判据未达成）；f28 保持未闭合；C1/C2/C4/C5/C6 残余/C7 按 G-2 追加批或待裁 | 低；f28 仍不能签收 |
| B | 要求先补 C6 账本失效边 + 跨层重复触发，再评估 C6 | 中；触及模块0 账本 |
| C | 要求先解决他车道 i18n 红再谈 C8 全绿 | 低；跨车道 |
| D | 维持 f28 不推进，等待人类总裁 | 0 |

> **底线**：本包任何「部分闭合 / 收窄」裁决都不等于 f28 闭合；签收仍须全部判据闭合 + GN-004 T3 + 人类 [V]f28-1。
