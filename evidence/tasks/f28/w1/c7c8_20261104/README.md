# f28 C7/C8 叶交付（2026-11-04，第二轮：并行叶完成后复核）

> 角色：f28「全量补干净」批 **C7/C8 叶**（组级 lead 已立项；批次档 `.trae/documents/20261104_模块0_f28全量补干净.md`）。
> 人类裁决（2026-11-03）：**f28 不签收，全部补干净（无基线如实登记）**。
> 本轮输入：C2 `wp1_mechanism/`、C6 `wp5_idempotency/`、C45 `w1/c45_20261104/`、PROD `w1/prod_8770_20261104/`。
> 边界遵守：只写 `test_reports/f28/w1/c7c8_20261104/`；**未应用** i18n 补丁；未改代码（回退 drill 全程在沙箱）；未写 `public/` / cherry / `opencode/` / `modules/`；未 git；未起 dev；未碰共享核/桥；未调用 question。

## 一、三值结论（如实，不假闭合）

| 判据 | 三值 | 要点 |
|---|---|---|
| **C7** 输入可核 + 契约未被未授权改动 | **`当前不可判定（public 半项）`** | `public/` 46 文件聚合 = `CACF58…7830`，与 11-03 快照**逐文件一致（0 mismatch）**；但**无 pre-f28 历史基线**（git 无任何 commit，`public/` 未跟踪）→ **不能声称零未授权改动**。窗口内 11 个他车道 mtime 变动已登记。`opencode/packages/**` 自 11-01 零修改 = **弱闭合**。 |
| **C8-i18n** | **未闭合** | 复核重跑 `i18n:check` 仍 exit 1；唯一红点 = `message.subagent` 键序（3 locale 各 1 处），**f28 自身键序绿**。红点归属 f8 遗留 delegation UI（f25 note §9.4 d10）。补丁**未应用**。 |
| **C8-typecheck** | **未闭合（全局全绿字面未满足）** | `typecheck:web` 复核 = **2 条既有基线错误**（`R2C1DetailSafe.r2c1.test.tsx` 的 `clusterIso`，非 f28）；f28 本批 8+ 文件**零错误**。`typecheck:node` = **1 条基线错误**（`EurekaAgentService.R9BusContract.test.ts`，非 f28），清单不变。 |
| **C8-双通道** | **未闭合** | 机制→桥→渲染→核 四层已聚合 C2/C6/C45/PROD 证据；但 **C5-2 reload 真机 = `BLOCKED(resource)`**、**PROD 正式 MDLT v2 = `BLOCKED(resource)`**（200/同 child 仅为附带观测）、**C6 新修未部署 8770**（共享面未重启）→ 不能称「双通道全绿」。 |
| **C8-回退** | **沙箱最低口径达成（无 live 冒烟；待人类确认是否接受该最低口径）** | 各叶 `pre/` 字节恢复 **SHA256 全相等**；`py_compile` 通过；回退后**既有契约测试绿**（module0 17+1skip / 4 / 7+3skip；module3 10+1skip）；**红先证 AssertionError 成立**；新 C6 特征测试在 pre 上**真失败**（5 failed / 10 failed = 判据有区分力）；渲染层 pre 字节 **TS transpile 0 错误**。`criterion_met=true` 仅限 `criterion_scope="sandbox_minimum"`，`human_acceptance="待裁"`；**未做** renderer UI live smoke（live 禁止）。 |

**结论：C7 = 当前不可判定；C8 = 未闭合（i18n / typecheck / 双通道未闭合；回退仅沙箱最低口径达成、待人类确认）；f28 不可签收。**

## 二、C7 详情（本轮复核不变）

### 2.1 无历史基线（命令 + 输出）

见 `git_evidence.txt`，摘要：

```
$ git log --oneline -5 -- public
fatal: your current branch 'main' does not have any commits yet
$ git log --all --oneline        -> 0 行
$ git status --porcelain -- public
?? public/
$ git rev-parse --verify HEAD
fatal: Needed a single revision
```

→ 仓库**无任何 commit**，`public/` **未跟踪**；**无法从 git 取得 pre-f28 基线**。

### 2.2 当前聚合（本轮复算，仍一致）

- 口径：`public/**`，排除 `__pycache__`；行 = `sha256  relpath` 字典序；对行串取 SHA256。
- 结果：**count = 46**，**aggregate = `CACF582FC3508C7598FEF383C155484CA7C85C85355E37D5404695C2B6BF7830`**
- 对比 `public_fingerprint_snapshot_20261103.json`：**count_match=true / aggregate_match=true / mismatch=0 / only_current=[] / only_snapshot=[]**
- 逐文件明细：`public_aggregate.txt`；结构化结果：`c7_no_baseline.json`
- **限定**：这是「当前 vs 11-03 快照」一致，**不是**「f28 前后字节未变」——11-03 快照本身不是 pre-change 基线。

### 2.3 窗口冲突

`c7_window_conflicts.md`：11 文件，全部 `changed_vs_snapshot=false`（mtime 在 11-01~11-03，内容相对快照未变）。车道归属按 mtime 簇 + clean2 README §五推断（**非 owner ack**）：f26（`config_template/*` + `U7_*`）、f25/f37（`schema/anchor/*` + `governance_event_log` + `CHANGELOG`）。

### 2.4 触核（弱闭合）

- `opencode/packages/**`：**8113 文件**（含 `dist` 1613；非 dist 6500），newest `2026-10-24 12:07:24`，**自 2026-11-01 修改数 = 0**。
- 与 clean2 记录 6123 文件存在计数差异（口径未文档化）；两者一致结论 = 11-01 后零修改。
- **弱闭合**：无 pre-f28 全树哈希基线；只能证明「newest mtime 早于 11-01」，不能证明「零未授权改动」。

## 三、C8 详情

### 3.1 i18n（复核）

- `i18n_check_rerun.txt`：`python run_pnpm.py run i18n:check` → **exit 1**，报「主模板 zh-cn.json 未按字典序排序」。
- `i18n_analysis.json`（重跑）：3 locale **各仅 1 个**乱序对象 = `message.subagent`；f28 键 `messageMenubar.eureka`、`chat.topics.eureka` 均 `found=true / parent_sorted=true`。
- 归属/补丁：`i18n_attribution.md`；`message_subagent_sort.patch` **未应用**（`git apply --check` exit 0；零值变更 3/3；应用后等价模拟 3/3）。
- 闸门包：**A** 授权 f28 机械排序 / **B** 转 f8·W1-β / **C** 登记残余。

### 3.2 typecheck 基线清单（复核不变）

`typecheck_web_rerun.txt`（exit 2）：

| 文件 | 行:列 | 错误 | 归属 |
|---|---|---|---|
| `src/renderer/src/pages/agents/components/__tests__/R2C1DetailSafe.r2c1.test.tsx` | 17:10 | TS2305 `clusterIso` 无导出成员 `ISO_DEPTH_FACTOR` | 既有基线（非 f28） |
| 同上 | 17:28 | TS2305 `clusterIso` 无导出成员 `ISO_SLOT_FACTOR` | 既有基线（非 f28） |

`typecheck_node_rerun.txt`（exit 2）：

| 文件 | 行:列 | 错误 | 归属 |
|---|---|---|---|
| `src/main/services/agents/services/__tests__/EurekaAgentService.R9BusContract.test.ts` | 140:26 | TS18046 `service.invoke` 类型为 `unknown` | 既有基线（非 f28） |

→ f28 本批 8+ 文件（含 C45 的 `useTopicState.ts` / `useMessageOperations.ts`）**不在任何错误行中**；全局「全绿」字面**未满足**。

### 3.3 双通道

`dual_channel.md`（更新版）：机制 / 桥（C6 私有桥 + PROD 附带观测）/ 渲染（C4/C5，C5-2 `BLOCKED(resource)`）/ 核（零改动 + needle）四层聚合；四值逐项登记。

- **S2**：C2 统一写 **未闭合（机制侧达成；运行时 live 由 C6 新码承接，8770 部署面未生效）**。
- **S4**：PROD **正式 MDLT v2 = `BLOCKED(resource)`**；compact 200 / fork 同 child / needle 命中均为**附带观测**。

### 3.4 回退（本轮重跑，沙箱最低口径）

- 更新清单：`rollback_manifest.md` —— 模块0（3 生产 + 2 测试）、模块3（2 新增 → 删除）、渲染 H 组 7（6 clean2 + `useTopicState.ts`；另 `useTopic.ts` 零改动保护行）、i18n 3；既有 clean2 清单保留。
- 重跑结果：`rollback_drill_20261104.json` / `rollback_status.json`
  - **SHA restore**：全部 `pre/` 字节 **byte_identical=true**（含 C6 3 文件、C45 8 文件、i18n 3 文件）。
  - **py_compile**：沙箱 模块0+模块3 全部 `.py` **rc=0**。
  - **既有契约测试（回退后应绿）**：`test_u0_session_capability_bridge` 17 passed/1 skip（35 subtests）、`test_u0_bridge_f26_f28_routes` 4 passed、`test_f28_route_coverage` 7 passed/3 skip（32 subtests）、模块3 `test_capability_keys` 10 passed/1 skip。
  - **红先证（反事实）**：断言「pre 代码存在 `invalidate_session`」→ **AssertionError 成立**（`red_counterfactual.py`）。
  - **特征测试在 pre 上真失败**：`test_f28_capability_ledger` **5 failed / 12 passed**（AttributeError）、`test_f28_cross_layer_idempotency` **10 failed / 8 passed**（TypeError/缺方法）→ 证明回退确实移除了本批新能力，判据有区分力。
  - **渲染层**：pre 字节 8 文件 TS `transpileModule` **0 语法错误**。
  - **`c8_rollback_criterion_met = true`**，但 **`criterion_scope="sandbox_minimum"`、`human_acceptance="待裁"`**：仅表示沙箱最低口径（字节回退 + 编译 + 契约测试 + 红先证）达成；**未证明** renderer UI live 冒烟（live 禁止）→ **不得表述为无条件「回退判据达成」**。
- 上一轮「模块当前哈希偏离 clean2 drill」问题在 drill 时已消解（preflight 与各叶 `post_manifest` 一致）；**drill 后 `u0_capability_ledger.py` / `test_f28_capability_ledger.py` 又被并行叶修改**（15:53），已在 `rollback_status.json.current_drift_after_drill` 如实登记——不影响 pre 字节回退证明，但清单声明的 post 对这两个文件已过期。

## 四、交付物路径（`test_reports/f28/w1/c7c8_20261104/`）

| 文件 | 用途 |
|---|---|
| `README.md` | 本文件（三值 + 三段交接） |
| `c7_no_baseline.json` / `public_aggregate.txt` | C7 结构化结论 + git/opencode 证据 + 46 文件哈希 |
| `c7_window_conflicts.md` / `git_evidence.txt` | 窗口冲突 + git 原始输出 |
| `i18n_check.txt` / `i18n_check_rerun.txt` / `i18n_analysis.json` / `i18n_attribution.md` | i18n 原始输出 / 复核 / 定位 / 归属与闸门包 |
| `message_subagent_sort.patch` / `i18n_after_patch_simulation.json` | 待应用补丁（**未应用**）+ 等价模拟 |
| `typecheck_web.txt` / `typecheck_web_rerun.txt` / `typecheck_node.txt` / `typecheck_node_rerun.txt` | typecheck 原始输出 |
| `dual_channel.md` | 机制→桥→渲染→核 聚合（C2/C6/C45/PROD 四值） |
| `rollback_manifest.md` | 本批补全后的回退清单 |
| `rollback_drill_20261104.json` / `rollback_status.json` | 沙箱 drill 明细 / 汇总与判据 |
| `rollback_drill_20261104/`（sandbox） | 沙箱副本（pre 字节恢复 + 测试）；非生产 |
| 复算脚本 | `compute_c7.py` / `add_git_evidence.py` / `analyze_i18n.py` / `gen_patch.py` / `simulate_i18n_after_patch.py` / `run_rollback_drill.py` / `consolidate_rollback.py` / `run_script.py` / `show_drill.py` |

## 五、三段交接（rules-5 §二）

- **(1) 工程过程**：读 C2/C6/C45/PROD 证据与 pre 备份 → 尝试两轮沙箱 drill（首轮暴露沙箱缺 `prompt_segments` 子包与 `public/` 合约、node 模块解析问题 → 修正为拷贝子包 + `public/` + `NODE_PATH`）→ 最终 drill 全项通过 → public/opencode 复算 → i18n 复核 + 重定位 → typecheck web/node 复核 → 更新 manifest/双通道/README。
- **(2) 交接状态**：**未闭合 / 不可签收**。C7 = `当前不可判定（public 半项）`；C8 = 未闭合（i18n / typecheck / 双通道）；**C8-回退 = 沙箱最低口径达成（待人类确认）**。
- **(3) 最终结果**：回退 drill `criterion_met=true`（`criterion_scope="sandbox_minimum"`，字节 + 编译 + 契约测试 + 红先证 + TS 语法；无 live 冒烟）；双通道四层已聚合但 C5-2 BLOCKED、PROD 正式 MDLT v2 BLOCKED、C6 未部署 8770；i18n 唯一红仍属 f8；typecheck 仅既有基线错误；C7 仍无历史基线。

## 六、残余与闸门包

1. **C7**：需人类/流程侧决定是否补建 public pre-change 基线（本叶不能伪造）；在此之前维持「当前不可判定」。
2. **i18n**：闸门包 A/B/C（授权 f28 机械排序 / 转 f8·W1-β / 登记残余）。
3. **C5-2**：`BLOCKED(resource)`（free < 6144MB）——资源窗恢复后由 C45 归属方复跑真机 reload；本叶不代跑。
4. **C6 / C2 部署面**：8770 仍旧码；C2 运行时 live / C6 新 tombstone + compact 边界键需下一次受控重启才生效（共享面，需协同）；C2 维持「未闭合（机制侧达成）」。
5. **回退**：**沙箱最低口径达成，待人类确认是否接受该最低口径**（`human_acceptance="待裁"`）；若要求 **renderer UI live 冒烟**，需人类授权 live 后补验（当前边界禁止）。
6. **typecheck**：2 web + 1 node 既有基线错误归属原车道，f28 不认领、不代修。
7. **drift**：`rollback_status.json.current_drift_after_drill` 记录 drill 后并行叶对 `u0_capability_ledger.py` / `test_f28_capability_ledger.py` 的再次修改（15:53）；清单 post 声明对这两文件过期，pre 字节回退证明仍有效。

## 七、子叶 task_id

无。本叶未拉起任何子叶/子代理，故无 `task_id` 可登记（不自报自身 ID）。
