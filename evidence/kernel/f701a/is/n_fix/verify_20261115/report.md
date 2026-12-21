# F701-a-IS · N 修正独立复核报告（2026-11-15）

> 复核叶：N 修正独立复核叶（fresh，非实现者）→ 向 F701-a-PL 汇报。
> 只读产品；写面 = `test_reports/f701a/is/n_fix/verify_20261115/**`。
> 每个节点已显式召回 `G0-zero-mask-meta-discipline-ritual`（Zero/lelouch）、`popper-sword`、`popper-sword-coding`。
> **未采信实现者自述**：结论以本目录内代码勘察 + 独立构造/变异执行 + 证据复核为准。

## 0. 结论

**N 修正 = `部分采信`。**

- 核心采集界语义化 + N=160 可达 + 测试语义：独立复核成立。
- 未采信/未闭合项：① V4 r2 冻结 JSON 内部仍有 200/FPS 旧口径残片；② 浏览器模式 24/24 的**独立重跑**在本会话被 `BLOCKED(resource_rss_high)`（实现者自己的 runner 重跑同样 BLOCKED，属环境/器械，不是产品红/绿）；③ `public/`、`.anchors/` 的零改动在本次 bash 权限下**无法直接 stat**（观测受限，非确认）。

## 1. 常量语义（逐条 file:line）

| 断言 | 证据 | 判定 |
|---|---|---|
| `DEFAULT_SUBTREE_COLLECT_LIMIT=256`（≥160） | `useChildSessions.ts:38` | ✅ |
| `MAX_SUBTREE_NODES` 标 `@deprecated` 且不再是截断依据 | `useChildSessions.ts:57-61`；截断判定只用 `maxNodes`（`:112`、`:161`） | ✅ |
| 全仓引用核查：产品逻辑不再消费 `MAX_SUBTREE_NODES` | 全仓（`cherry-studio-v1.9/src`、`modules/`）仅 `useChildSessions.ts:33/61` 定义 + 测试 `R3TruncationOrphan.r3.test.ts:22/71/73`；无其他 import/引用 | ✅ |
| resolver 单点、可配置 | `resolveSubtreeCollectLimit()` `:47-55` 是唯一读取 `globalThis.__eureka_subtree_collect_limit` 的点；collector 默认参数 `:109` + 非有限 fallback `:112` 均走它 | ✅ |
| 默认值语义 | 默认 256（`>=160`）；>256 时显式 `truncated=true` + `nextParents` | ✅ |

残余（不影响判定）：
- 注释/锚点仍写 `useChildSessions.ts:30`（`:34`、checklist §16.1 第 543 行），实际 `MAX_SUBTREE_NODES` 已移到 `:61`——**陈旧行号**，应更正。
- `@deprecated` 仅是 TS/IDE 提示，不是编译阻断；仓内已无消费点。

## 2. BFS 有界性

有界性结构（`:105-178`）：

- 每轮循环顶部检查 deadline：`:136-139`（超时置 `time_budget` 并 break）。
- `limit` 在逐行处理时生效：`:161-168`（超限行 → `omitted` + `overflowIds` + `truncatedReason='limit'`）。
- 队列只接收「已收集（≤maxNodes）的 child id」：`:169-170`；`visited` 去重：`:150-151`。
- 结论：**正常路径无无界循环**。队列长度 ≤ `1 + maxNodes + |resumeParents|`；`visitedIds` 单次调用内以「已观测去重行」为界，不会因环自增（`:211-232` 测试覆盖环）。
- `visitedIds` 排除 overflow（`:174`）→ 续采会重新观测 overflow 行，但不会产生重复 `childSessions`（Node 探针实测 160 唯一）。

**三条 caveat（如实登记，非阻断）**：

1. `time_budget` **不覆盖单个 `list()` 调用**：`await list(...)`（`:143`）没有超时/可中断；若该调用悬挂，deadline 只能在两次 parent 迭代之间触发。`time_budget` 因此不是严格意义上的整轮硬墙（单次查询级不可抢占）。
2. deadline 也**不覆盖单行循环体**（`:148-171`）：一个 parent 返回巨量行时，该批处理会跑完才在下一轮检查 deadline。
3. `resumeParents`（`:124-127`）未去重/未上限：外部调用方可传入超长数组，此时迭代上界随 `|resumeParents|` 增长（仍未无限，但超出 `limit` 语义）。仓内当前无 resume 调用方（UI 未接），风险为未来调用面。

## 3. 显式性与计数守恒

| 项 | 证据 | 判定 |
|---|---|---|
| collector 返回 `omitted/truncated/truncatedReason/nextParents/visitedIds` | `:69-85`、`:174-177` | ✅ |
| hook 透出 `omitted/truncated/truncatedReason/nextParents`（另 `orphans`） | `:180-193`、`:201-205`、`:247-252`、`:351` | ✅ |
| overflow 行计入 `omitted` | `:161-168` | ✅ |
| 守恒 `seen === childSessions.length + omitted + orphans.length`（含 overflow） | 每行先 `seen+=1`（`:152`），随后三桶互斥（`:156-168`）；Node 探针与测试均实测 | ✅ |
| 空/畸形/错父行 → `orphans`，不入 childSessions/队列 | `:153-160` | ✅ |

口径说明：无有效 `id` 的行在 `:150` 被跳过，**不计入 seen/任何桶**；与注释「已观测的去重行总数」一致（非法 id 不算可观测行）。
`seen`/`visitedIds` 只在 collector 返回，hook 未透出——任务要求的四个字段（omitted/truncated/truncatedReason/nextParents）已全部透出，不构成缺口。

## 4. N=160 可达 / N=200 未测

独立构造（非实现者 flat-160 fixture）：`probe_n160.node.ts` 构造 **10 层 / 160 节点**树（层大小 4/8/12/16/20/24/24/20/16/16），默认界 256、默认时间预算：

```json
{"childSessions":160,"seen":160,"omitted":0,"truncated":false,"truncatedReason":null,
 "visitedIds":160,"calls":161,"queriedDeepest":true}
```

- `calls=161` = root + 160 节点；`queriedDeepest=true`（查询了 L10-1）= 器械自检：确实逐层下探，不是只查根层。
- overflow/续采：limit=100 时 `first=100/omitted=60`，`visitedIds` 不含 `f-101`；续采合并 **160 且唯一 160**。
- N=200：目标测试文件中仅注释提及（`R3TruncationOrphan.r3.test.ts:363/430`），无 200 样本；`v4_freeze.json.out_of_scope=[200]`。**N=200 未测，确认。**

## 5. 测试语义与红先证

| 项 | 证据 | 判定 |
|---|---|---|
| 旧「产品上限=64」正断言已移除 | 无 `expect(MAX_SUBTREE_NODES).toBe(64)` 正断言；只有 `:71 not.toBe(64)` 与 `:73` 反事实 `toThrow()` | ✅ |
| 65 行用例保留契约（显式 `limit=64`） | `:88-115`（`:94` / `:110` 显式传 64） | ✅ |
| 新增覆盖 limit / time_budget / 续采 / 守恒 | `:363-431`；65/64/63 边界 `:88-143`；混合 fixture `:265-314`；红先证 `:321-361` | ✅ |
| 无恒真主判据 | 红先证 3 条 + 守恒反事实；Node 变异实测见 §6 | ✅ |

低信息断言（登记，不判缺陷）：`:206 calls.length<=5`、`:400 calls.length<=40` 只是上界，不是 oracle；核心判据仍是 `omitted/truncated/truncatedReason/seen`。

红先证（Node 变异，两跑一致，`mutants/` 仅一处语义差异）：

| 变异 | 观察 | 红是否成立 |
|---|---|---|
| M1 `DEFAULT=64`（旧行为） | 默认采集 160 树 → `collected=64`（预期 160） | ✅ 红 |
| M2 静默截断（`truncated=false` / `reason=null`） | 65 行 limit=64 → `omitted=1, collected=64, truncated=false, reason=null` | ✅ 红 |
| M3 忽略续采 `visited` | 160 行 limit=100 续采 → `merged=200, unique=100`（预期 160 唯一） | ✅ 红 |

变因对照的器械自检：`mutants/m0_pristine.ts` 与真实源 **仅** import specifier 不同（diff 1 行）；m1/m2/m3 与 m0 各仅 1 处语义差异（hash/diff 见 `instrument_selfcheck.json`）。

## 6. V4 r2 字段核对（逐项）

| 要求 | `v4_freeze.json` | 判定 |
|---|---|---|
| N 档去 200 | 顶层 `n_levels=[10,20,50,100,160]` | ✅ |
| `samples_per_level=21` | `21` | ✅ |
| `out_of_scope=[200]` | `[200]` | ✅ |
| FPS 帧时间口径 | `slo_fps_semantics`：p95 ≤16.7ms / p99 ≤33.3ms + long task/jank；`not_lock_60=true`、`do_not_penalize_above_60=true` | ✅ |
| `iso_max_nodes=160` 标 baseline 非上限 | `path_policy.iso_max_nodes=160` + `note="160 = baseline/压测阈值语义，不是产品上限；N>160 out_of_scope"` | ✅ |
| r1 备份存在、旧证据不删 | `v4_freeze_r1_backup.json` 存在（190 行，n_levels 含 200）；`v4_record.md` 旧段保留 + §8 append-only | ✅ |
| r2 标识 | `revision="r2"`、`supersedes="r1"` | ✅ |

**残片（必改项 A）**：

- `decision_scope` 仍含 `"n-levels-10-20-50-100-160-200"`（r1 文本）。
- `slo[]` 仍保留 `{"n":"200", fps_p50:30, fps_p95:25, ...}` 与全部 `fps_p50/fps_p95` 旧阈值；r2 新增的是顶层 `slo_fps_semantics`，不是对 `slo` 的替换。下游若读 `slo` 会同时看到「200 档 + FPS 阈值」，与 `n_levels`/`out_of_scope`/帧时间口径**自相矛盾**。
- `frozen_at` 仍是 r1 的 `2026-11-15T09:10:52Z`，r2 无自身时间戳（仅文件 mtime 23:07）。
- `v4_record.md` §1 第 2 项与 §4 表仍写 200 档 + FPS p50/p95；§8.1 声称 r2 已替换——文档内两处口径不一致（§8 append-only 可解释为历史，但需显式标注「§1/§4 = r1 历史」）。

## 7. 越界检查

| 面 | 观察 | 判定 |
|---|---|---|
| cherry 源 | N 修正窗口（23:05–23:15）内仅 2 个源文件：`useChildSessions.ts`、`R3TruncationOrphan.r3.test.ts` | ✅ 2 文件 |
| cherry 测试副产物 | `__tests__/__screenshots__/R3TruncationOrphan.r3.test.ts/` 下 2 个 PNG（测试运行产物，非源） | 登记 |
| 模块12 产品 | 今日 15:32–19:04 的改动均**早于** N 修正（23:07），N 窗口内无模块12 源改动 | ✅ 0 |
| `CodeToolsService.run()` | mtime `2026-08-04 00:01:21`（未动） | ✅ 0 |
| `current-note.md` | mtime `22:13:28`（早于 N 修正） | ✅ 0 |
| 根文件 | N 窗口内无根文件改动 | ✅ 0 |
| `.eureka` | 仅 `specs/F701-a/subs/F701-a-IS/{checklist,tasks}.md`（预期锚点） | ✅ |
| `public/`、`.anchors/` | **bash 权限对该路径 deny，无法 stat mtime/hash**；本复核不能宣称「已确认零改动」 | ⚠ 观测受限 |

## 8. 独立重跑（F40 唯一入口）

| 用例 | run_id | 状态 | 墙 | 证据 |
|---|---|---|---|---|
| Node 探针（10 层/160） | `20261115T152416Z_15564` | PASS | 2.10s 整轮 | `runs/adapter_node/` |
| Node 变异红先证 | 同上（第 2 case） | PASS | 同上 | 同上 |
| Node 探针（第二跑） | `20261115T152505Z_32680` | PASS（结果逐字一致） | 2.11s | `runs/adapter_node_r2/` |
| 浏览器 baseline 重跑 | — | **BLOCKED(resource_rss_high)** | 6.2s | `runs/adapter_baseline/` |
| 浏览器 baseline（1536 上限） | — | **BLOCKED(resource_rss_high)**（峰值 1516→继续升） | 9.9s | `runs/adapter_baseline_r2/` |
| 实现者自己的 runner 重跑 | — | **BLOCKED(resource_rss_high)** | 6.7s | `runs/adapter_impl_recheck/` |

- 适配器参数：`case=120s / whole=300s / step=30s / stall=30s`；whole=300 按适配器审批门带 `--approved-overrun --approval-ref`（PL brief）。
- 九件套在各 `runs/adapter_*/<case>/`（`result.json`/`time_wall.json`/`preflight.json`/`cmd.json`/`stdout.log`/`stderr.log`/`progress.txt`/`resources.json`/`orphans.json`）。
- 浏览器 BLOCKED 归因：**实现者自己的 `run_child_sessions_tests.py` 重跑同样 BLOCKED**，且 RSS 单调爬升（1021→1516+），avail 仍 ~9–10GB。判为**环境/器械侧**（D-T3/D-T4），**不得写成产品红/绿**。
- 与自报 24/24 对比：自报证据（`runs/20261115_nfix_r1/vitest.json`）为 24/24、九件套齐、run_id `20261115T150756Z_21836`；本会话**未能独立复现**该浏览器跑（BLOCKED），故 24/24 只能算「证据自洽 + 未独立复现」，不是独立绿证。

## 9. 逐条判定 / 必改项

| # | 项 | 判定 |
|---|---|---|
| 1 | 常量语义 | ✅ 采信 |
| 2 | BFS 有界性 | ✅ 采信（附 §2 caveat 1–3） |
| 3 | 显式性/守恒 | ✅ 采信 |
| 4 | N=160 / N=200 | ✅ 采信（160 独立深树实测；200 未测确认） |
| 5 | 测试语义 | ✅ 采信 |
| 6 | 红先证 | ✅ 采信（3 变异实际红 + 两跑一致） |
| 7 | V4 r2 | ⚠ 部分采信（字段残片，见必改 A） |
| 8 | 越界 | ✅ 采信（public/.anchors 观测受限，见 §7） |
| 9 | 独立重跑 | ⚠ 部分采信（Node 层独立 PASS；浏览器层 BLOCKED） |

**必改项**：

- **A（阻断性文档/契约一致性）**：V4 r2 清理残片——`decision_scope` 去 200；`slo[]` 去 200 行、把 `fps_p50/fps_p95` 标为 r1 历史或改帧时间字段；补 r2 时间戳；`v4_record.md` §1/§4 显式标「r1 历史」。
- **B（建议，非本轮阻断）**：`time_budget` 对单个 `list()` 生效（AbortSignal/超时，或 await 前后双检 deadline），使「不得无界循环」对悬挂查询也成立。
- **C（建议，低风险）**：`resumeParents` 去重 + 上限，避免外部调用面绕过 `limit`。
- **D（文档）**：更正 `useChildSessions.ts:30` 陈旧行号（`:34`、checklist §16.1）。
- **E（残余，非缺陷）**：UI「加载更多」未接（`nextParents` 已透出）；时间预算 2000ms 未 live 标定。

## 10. 边界声明

- **未起 live**（未起 dev / 共享核 / 桥 / 浏览器活测）。
- **未改产品 / 契约 / public**；本目录仅新增复核资产（报告/探针/变异副本/证据）。
- **F701-a 未闭合**；**R14 未跑**。
- 浏览器模式独立重跑 = `BLOCKED(resource_rss_high)`（四值语义：不判产品红/绿）。
