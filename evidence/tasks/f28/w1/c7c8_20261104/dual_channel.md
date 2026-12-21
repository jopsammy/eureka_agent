# C8 双通道聚合（机制 → 桥 → 渲染 → 核）· 更新版（2026-11-04 第二轮）

> 聚合时间：2026-11-04（本叶只做**证据聚合/引用**，不重跑 dev、不碰共享核/桥）
> 口径：通道 A = 过饱和机械化测试（AGENTS §4.10）；通道 B = 机器活测 MDLT（§4.13，提示词注入驱动真实行为）。
> 新增来源：`wp1_mechanism/`（C2）、`wp5_idempotency/`（C6）、`w1/c45_20261104/`（C4/C5）、`w1/prod_8770_20261104/`（生产复跑）。

## 一、聚合表（四层）

| 层 | 通道 A（机械化） | 通道 B（机器活测 / 真实行为） | 本批证据路径 | 四值 |
|---|---|---|---|---|
| **机制**（能力语义 / 键派生 / 账本） | C2：`capability_semantics` 12/12 语义 + 幂等策略，`test_capability_semantics.py` **24 passed / 2 skipped**；模块3 全包 **377 passed / 4 skipped**；红先证 **2 failed**（AssertionError）。C6：账本 tombstone/存活校验单测（5 files **63 passed / 8 skipped / 67 subtests**；红先证 7 failed） | C6 私有桥 28770 ↔ 共享核 4096：账本 11 行（fork record 3 + tombstone 2，effective active=1 且 resource=最新 child） | `wp1_mechanism/pytest_green.txt`、`pytest_red_first.txt`；`wp5_idempotency/pytest_green.txt`、`pytest_red_first.txt`、`live_28770.json` | **C2 = 未闭合（机制侧达成；运行时 live 由 C6 新码承接，8770 部署面未生效）**。机制面测试绿 ≠ C2 闭合 |
| **桥**（路由 / 幂等 / 失效） | C6：`test_u0_http_bridge.py` **68 passed / 3 failed**（共享 submission 账本污染，非本叶）；排除 EC7 = **65 passed / 6 deselected**；路由覆盖 + per-handler 守卫（含 RED）。PROD：C3 compact 生产 200（**附带观测**，见 S4 口径） | C6 私有桥 28770：fork 同 key ×2 → 同 child；核直删/桥删 child 后同 key → 新 child（liveness/tombstone）；compact 同边界 ×2 → compaction 0→1（只 1 条）；revert 同 target ×2 → 同 `revert.messageID`。PROD 8770（**正式 MDLT v2 = `BLOCKED(resource)`**；compact 200 / fork 同 child 为**附带观测**）：compact 200 `{"data":true}`；fork 同 key ×2 → 同 child、账本 fork +1；清理 PASS | `wp5_idempotency/live_28770.json`、`live_stdout.txt`、`pytest_u0_http_bridge*.txt`；`prod_8770_20261104/c3_compact.json`、`c6_fork_same_key.json`、`cleanup.json`、`run_summary.json` | C6 本叶 **PASS**（机器 + 私有桥）；**部署面 8770 仍旧码**（启动 14:23:42 早于 C6 改动）→ C6 整体未闭合；C3 附带观测 200，**不构成正式 MDLT v2 绿** |
| **渲染**（UI / fork 头 / 状态投射 / reload） | C4 收窄口径 **GREEN 4/4** + RED 2；C5-1 项集合 **GREEN 4/4** + RED 2；C5-2 持久化单测 **40 passed** + RED 1（`expected 'revert' to be null`）；typecheck f28 零错误（基线 2 条） | C5-2 真机 reload：preflight 端口/API/eureka/路由/输入口 PASS，**资源 free 3468MB < 6144 硬门 → `BLOCKED(resource)`**，未执行 revert/reload/unrevert（不报假红/假绿）；C5-3 f29 只读对账 `useTopic.ts` SHA256 一致 | `c45_20261104/c4_narrowed.json`、`item_sets.json`、`pytest_or_vitest.txt`、`red_first.txt`、`mdlt_live.json`、`preflight.json`、`f29_reconcile.md` | C4 **PASS**；C5-1 **PASS**；C5-3 **PASS**；**C5-2 = BLOCKED(resource)**；C5 整体未闭合 |
| **核**（零改动 / 真回合） | `opencode/packages/**` 自 2026-11-01 **零文件修改**（8113 文件，newest 2026-10-24；弱闭合，无全树基线） | PROD（**正式 MDLT v2 = `BLOCKED(resource)`**）：专用会话注入 needle `F28PROD-20261104-5170`，assistant `OK …`，核侧 compaction `0→1`；fork child GET 200 —— **以上均为附带观测，不构成四值 PASS**。C6 私有桥 needle `F28WP5-20261104` 在核 user/assistant 可检索；revert 后 `revert.messageID` 存在、unrevert 恢复 null | `c7_no_baseline.json`（本叶复算）；`prod_8770_20261104/c3_compact.json`、`run_summary.json`；`wp5_idempotency/live_28770.json` | **PASS（零改动弱闭合）**；PROD 正式四值 = **`BLOCKED(resource)`** |

## 二、四值登记（本批各叶）

| 叶 / 判据 | 四值 | 依据 |
|---|---|---|
| C2 机制侧 | **未闭合（机制侧达成；运行时 live 由 C6 新码承接，8770 部署面未生效）** | `wp1_mechanism/README.md`：语义 12/12 + 幂等策略；运行时归 C6；8770 启动早于 C6 改动，新码未部署；语义口径待组级 T3/人类确认 |
| C6 缺陷1（账本失效边） | **PASS（机器 + 私有桥）** | `wp5_idempotency/README.md` |
| C6 缺陷2（跨层重复触发） | **PASS（revert/compact/fork；compact 顺序重复已收敛）** | 同上 |
| C6 整体 | **未闭合**（部署面 8770 仍旧码；跨进程 in-flight 残余） | 同上 §七/§八 |
| C3 compact（生产 8770） | **附带观测 = 200 / `{"data":true}`**（**正式 MDLT v2 = `BLOCKED(resource)`**） | `prod_8770_20261104/c3_compact.json` |
| C6 fork 同键（生产 8770） | **附带观测 = 同 child / 账本 +1**（**正式 MDLT v2 = `BLOCKED(resource)`**；且为既有行为，非本批新修生效） | `prod_8770_20261104/c6_fork_same_key.json` |
| PROD 前置门 | **`BLOCKED(resource)`**（S4 组级口径：正式 MDLT v2 按严格 6144 硬门；PROD 叶 README 原判 `PASS_WITH_NOTE` 并自注「lead 可改判 BLOCKED」） | `prod_8770_20261104/preflight.json`、`run_summary.json` |
| C4（收窄） | **PASS** | `c45_20261104/c4_narrowed.json` |
| C5-1（项集合↔矩阵） | **PASS** | `c45_20261104/item_sets.json` |
| C5-2（reload 持久化） | **BLOCKED(resource)** | `c45_20261104/mdlt_live.json`（真机未执行） |
| C5-3（f29 对账） | **PASS** | `c45_20261104/f29_reconcile.md` |
| C5 整体 | **未闭合** | 2/3 子项达成，C5-2 BLOCKED |

## 三、双通道结论

- **S2 口径（C2 三值，组级最终）**：**C2 = 未闭合（机制侧达成；运行时 live 由 C6 新码承接，8770 部署面未生效）**。本文不写「C2 已闭合」，也不写「机制侧未闭合」——机制面绿只代表机制侧达成。
- **S4 口径（PROD）**：**正式 MDLT v2 = `BLOCKED(resource)`**（avail 5347.5MB < 6144 硬门）；PROD 叶的 compact 200 / fork 同 child / needle 命中 / 账本 +1 **全部为附带观测**，不得作为四值 PASS 或「生产复跑通过」的证据。
- 本批新增证据使**机制 / 桥 / 渲染（C4+C5-1/C5-3）/ 核**四层均有机器 + 真机（或 HTTP-only 观测）记录，且红先证、器械自检、清理均在案。
- **仍未全绿的三点**：① C5-2 真机 reload **`BLOCKED(resource)`**（资源门，非产品红）；② PROD 正式 MDLT v2 **`BLOCKED(resource)`**；③ C6 新修**未部署到 8770**（共享面未重启，符合边界）。
- 因此 C8「双通道」三值 = **未闭合（四层已聚合；C5-2 BLOCKED + PROD 正式 BLOCKED + C6 部署面未生效）**；不得把 clean2/C6/C45 的局部绿或 PROD 附带观测写成全局全绿。
