# F701-a-IS · N 修正浏览器验证叶（无 live）报告 — 2026-11-16

> 叶：N 修正浏览器验证叶（无 live）→ 向 F701-a-PL 汇报。
> 召回：G0-zero-mask-meta-discipline-ritual / popper-sword / popper-sword-coding（每节点显式召回，向下传递）。
> 写面 = `test_reports/f701a/is/n_fix/browser_20261115/**`；唯一入口 = `test_reports/_harness/test_entry_adapter.py`。
> 硬约束：未起 dev；未碰共享 4096/8770/23333；未写产品代码；未重试超墙；未改判据；RSS 上限保持 1536MB。

## 0. 结论

- **浏览器全量（目标文件）** = **`BLOCKED(resource_rss_high)`**（1536MB 上限下峰值 child RSS **1673.59MB**，avail_min **9068.1MB**，触发点 t≈8.5s；未重试、未降墙、未提上限）。
- **`U-23` = `仍 BLOCKED`**（不写成产品红/绿）。
- 静态 N 事实 5 条**全部成立**（逐条 file:line 见 §3）。
- 自造红先证 3 条：**RED×3 / GREEN×3 全部实际成立**（经适配器，小 case PASS；真实产品源 verbatim，仅 import specifier 1 行改动）。

## 1. 环境探针（只读）

| 项 | 值 |
|---|---|
| node | `v24.18.0` |
| pnpm | `10.27.0` |
| vitest | `3.2.4 win32-x64 node-v24.18.0`（`--version` / `--help` 只读可用） |
| renderer-browser project | `cherry-studio-v1.9/vitest.config.ts:149-157`（`name:'renderer-browser'` / `browser.instances:[{browser:'chromium'}]` / `setupFiles:['tests/renderer.browser.setup.ts']`） |
| avail（adapter preflight） | `10646.9MB`（≥6144） |
| 共享端口 | `127.0.0.1:4096 / 8770 / 23333` 由他方 PID 监听（13844/13364/27940），**本叶未触碰** |
| 本叶 dev 实例 | 未起（0） |

> renderer-browser 实际可启动已由本轮运行证明：子进程进入 Chromium 启动并 RSS 单调爬升直至资源门拦截。

## 2. 浏览器运行（F40 唯一入口；RSS 上限保持 1536MB）

命令（经适配器）：

```
python test_reports/_harness/test_entry_adapter.py \
  --script test_reports/f701a/is/n_fix/browser_20261115/run_browser_r3file_20261116.py \
  --script-arg --out --script-arg .../browser_20261115/runs/browser \
  --case-id n_browser_r3file \
  --case-timeout-s 120 --whole-timeout-s 300 --step-timeout-s 30 --stall-s 30 \
  --approved-overrun --approval-ref "AGENTS-4.13-reloader-1536;PL-brief-20261116" \
  --evidence-dir .../browser_20261115/runs/adapter_browser \
  --rss-limit-mb 1536
```

目标 = 真实 `cherry-studio-v1.9/src/renderer/src/services/subagent/__tests__/R3TruncationOrphan.r3.test.ts`（含 N 修正 `R3-3 / N 口径` 用例 + B/C 复核用例；renderer-browser 原生 cherry 配置，不注入 alias/include）。

| 项 | 值 |
|---|---|
| run_id | `20261115T161935Z_28700` |
| 六值状态 | **`BLOCKED`**（reason=`resource_rss_high`） |
| wall | case 9.38s / 整片 total 9.652s（limit case=120 / whole=300；`wall_trigger=resource`） |
| 峰值 RSS | child tree **1673.59MB**；adapter 27.312MB（合计 ≈1700.9MB > 1536） |
| avail | before 10646.8MB / min 9068.1MB（≥6144） |
| 清理 | orphans=[]；taskkill 仅本 PID 树 |
| 九件套 | `runs/adapter_browser/n_browser_r3file/{result,time_wall,preflight,cmd,stdout,stderr,progress,resources,orphans}.json|log` |

**归因**：RSS 单调爬升（t=0.5s 108MB → t=7.5s 1392MB → t=8.5s 1673.6MB）后在资源门被拦；Chromium browser-mode 启动开销本身即超出 1536MB 审批上限，判为**环境/器械侧（D-T3/D-T4）**，**不得写成产品红/绿**。与 r1 的 1536 跑一致（当轮峰值 1516MB→续升），本轮当前测试文件更重。

> 合规：**不重试、不降墙、不提上限（>1536）**；未以 Node 证据替代浏览器绿。

## 3. 静态 N 事实复核（只读；逐条 file:line）

| # | 事实 | 证据（file:line） | 判定 |
|---|---|---|---|
| 1 | **N=160 可达**（默认界 256） | `.../__tests__/R3TruncationOrphan.r3.test.ts:366-377`（默认界真实采集 160：`:370` length 160 / `:371` omitted 0 / `:372` truncated false / `:374` seen 160）；产品默认界 `.../hooks/agents/useChildSessions.ts:39`（`DEFAULT_SUBTREE_COLLECT_LIMIT=256`）+ `:139`（collector 默认 `resolveSubtreeCollectLimit()`） | ✅ |
| 2 | **N=200 `out_of_scope`** | 测试注释 `R3TruncationOrphan.r3.test.ts:430`；`test_reports/f701a/is/v4/v4_freeze.json:95-96`（`out_of_scope:[200]`）+ `:218`（`n_200:"out_of_scope"`）+ `:87-93`（`n_levels` 无 200） | ✅ |
| 3 | **`DEFAULT_SUBTREE_COLLECT_LIMIT=256` 是采集安全界、非产品上限** | `useChildSessions.ts:30-38`（注释「采集安全界（不是产品硬上限）」）+ `:39` 定义 + `:129` 注释「不是产品硬上限，只限制单次返回的节点数量」 | ✅ |
| 4 | **`MAX_SUBTREE_NODES` `@deprecated` 且不再作截断依据** | `useChildSessions.ts:58-62`（`:59` `@deprecated`；`:62` `= DEFAULT_SUBTREE_COLLECT_LIMIT`）；全仓引用仅 `useChildSessions.ts:33/35/62` + 测试 `:22/71/73`；collector 用 `resolveSubtreeCollectLimit()`（`:139/:142`），**无任何截断读取 `MAX_SUBTREE_NODES`** | ✅ |
| 5 | **旧 `expect(MAX_SUBTREE_NODES).toBe(64)` 已移除** | `R3TruncationOrphan.r3.test.ts:71`（仅 `not.toBe(64)`）+ `:73`（反事实 `() => expect(...).toBe(64)` 必须 throw）；全仓无正向 `toBe(64)` 产品上限断言 | ✅ |

**与 note §19 一致性**：与 `.eureka/specs/F701-a/note.md §19.3`（:811-819）逐条一致，无冲突。

## 4. 自造红先证（实际跑；小 case 经适配器）

被测实现 = 真实产品源 `useChildSessions.ts` verbatim（sha256 `d272ae8d…`，425 行），仅第 5 行 `'./useAgentClient'` → stub alias；provenance 记录 diff_lines=[5]、`under_test_sha256=f235d8d0…`。

| # | 红先证 | RED（反事实错误断言必抛） | GREEN（正确断言） | 实际输出 |
|---|---|---|---|---|
| ① | 「默认界=64」必红 | `eq(DEFAULT_SUBTREE_COLLECT_LIMIT, 64)` → **抛** | `=== 256` 通过 | RED=true / GREEN=true（实际 256） |
| ② | 「200 被纳入测试/判据」必红 | `eq(n_levels.includes(200), true)` → **抛** | `out_of_scope` 含 200 且 `n_levels` 不含 200 | RED=true / GREEN=true（n_levels=[10,20,50,100,160] / out_of_scope=[200]） |
| ③ | 「截断静默 truncated=false」必红 | `eq(r.truncated, false)`（limit=64、65 行）→ **抛** | `truncated===true && reason==='limit' && omitted===1 && collected===64` | RED=true / GREEN=true（collected 64 / omitted 1 / truncated true / reason limit） |

| 项 | 值 |
|---|---|
| run_id | `20261115T161929Z_20556` |
| 状态 | **`PASS`**（1 case） |
| wall | 1.072s（case）/ child RSS max 160.93MB / avail_min 10426.6MB |
| 九件套 | `runs/adapter_redgreen/nfact_redgreen/` |
| 结果细节 | `runs/redgreen/node_probe.json` + `runs/redgreen/provenance.json` |

## 5. 边界声明

- **未起 live**；**未改产品 / 契约 / public**；**未改判据**；**未重试超墙**；**RSS 上限未 >1536**。
- **F701-a 未闭合**；**R14 未跑**；IS 子支线 **`未闭合`**。
- **BLOCKED 不得写 PASS**；不以 Node/静态证据替代浏览器绿。

## 6. task_id 链

- 本叶自身 `task_id`：**当前不可判定**（由拉起方 F701-a-PL 从 task 工具结果逐字捕获并登记；本叶不可见）。
- 本叶未再向下拉起子代理 ⇒ 无下级链。
