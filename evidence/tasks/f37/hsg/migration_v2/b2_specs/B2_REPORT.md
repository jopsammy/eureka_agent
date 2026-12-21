# B2 源侧锚点对账包（48/59 → 实测 62）

> 角色：lelouch/Zero 下的 **B2 源任务锚点对账叶/中层**。强制召回块：G0-zero-mask-meta-discipline-ritual 已加载（含 leaf ref）；本节点显式召回，并向任何下游续接传递本召回块。
> 任务授权：用户 2026-11-19「B2：48/59 task anchors」。只读源；不写 `.trae/specs/**`、H14、`public/`、`.eureka/.anchors/`、`current-note.md`。
> 唯一写面：`test_reports/f37/hsg/migration_v2/b2_specs/`。**本包是对账包（reconciliation package），不是迁移结果**；B2 不写 H14、不造 claim、不触发 Homura。

## 0. 三段交接

### 0.1 工程过程

1. 读入冻结清单来源 `test_reports/f37/hsg/full_authorization/03_anchor_migration_inventory.md`（§3 的 44 文档行 + §2.1 的 4 空目录行 = H-14a 48），以及 B1 已发布的 44 份 `h14/documents/*.md` v2 头。
2. `tools/b2_scan.py`：只读扫描 `.trae/specs/` 全部**直接子目录**，计算四锚 mask、每个源目录的目录树 SHA-256 与逐文件 SHA-256；解析 44 份 H-14 v2 头的 `id/subject/status/relations/evidence`；把 evidence 中指向 `.trae/specs/**` 的声明 hash 与当前源字节逐一比对。
3. `tools/b2_independent_check.py`：**独立实现**再算一遍（独立遍历/独立哈希路径/独立头解析；冻结 48 由**解析 inventory 表格**得出而非读取生成器常量），同批 diff。
4. `tools/b2_report_gen.py`：仅从上述 JSON 渲染本报告与残余清单，不引入新事实。
5. 全程未启动 dev/live/核/桥，未调用 Homura/GN-004，未写任何源文件。

墙与资源（代码级，实测）：单遍 ≤120s / 整轮 ≤300s / stall 30s / RSS ≤1GB / avail ≥6144MB。实测扫描 `{"avail_mb": 12175.0, "checks": 170, "elapsed_s": 0.366, "psutil": true, "rss_mb": 23.2}`。

### 0.2 交接状态

**`UNDECIDABLE`（对账包已产出；两项前提/证据事实待人类裁决，不得据此宣称 B2 已迁移）。**

阻断/未决登记：

- PREMISE-SCOPE-DRIFT: 用户 2026-11-19 前提为 59 目录 / 12 新增；实测 62 目录 / 15 个 48 外目录（其中 3 个未列名：`f38-rc-turn-axis`、`r16_6-dtotal-ddom-causal`、`r17-dtotal-under-300`）
- SOURCE-DRIFT: h14.task.f37-homura-s-gun 的 spec.md / tasks.md 在 B1 发布后被修改，claim 证据 hash 已陈旧

另有 1 项**前提内已声明**的缺失（非新增阻断）：冻结行 `f26-s-cluster-generalization` 在当前不存在（用户在前提中已明示「旧 f26-s-cluster-generalization 不在当前」）。该行只能标 `source_dir_absent`，无法核对其源，不得虚构。

存在 3 个未列名目录（`f38-rc-turn-axis`、`r16_6-dtotal-ddom-causal`、`r17-dtotal-under-300`），其目录 mtime 均晚于 inventory 写入时间；本次扫描窗口内目录集合 `source_set_stable=true`（delta=`[]`）。观测时刻 `2026-11-19T17:58:07+0800`。本任务期间**曾观测到目录集合变动**（上一遍扫描为 61 目录，本遍为 62，新增 `f38-rc-turn-axis`），故 `.trae/specs` 应视为**活跃变动源**：本包数字是「该观测时刻的快照」，任何续接必须先重跑 §1.4 命令核对集合，不得沿用摘要数字。

### 0.3 最终结果

| 项 | 实测 |
|---|---|
| 当前 `.trae/specs` 直接任务目录 | **62**（前提写 59） |
| 行覆盖（当前目录 + 缺失冻结行） | **63** 行（62 present + 1 absent） |
| 四锚 mask 分布（当前目录） | `{"0000": 5, "1000": 1, "1011": 26, "1111": 30, "MISSING": 1}`（`MISSING` = 冻结行源目录不存在） |
| 冻结 48 行 | 47 present / 1 absent；44 文档行**全部**复用既有 claim id |
| 44 claim 映射 | **44/44**，claim id 唯一（重复 `[]`） |
| claim status 分布 | `{"closed": 30, "declared": 13, "unverified": 1}`（30/13/1） |
| 真实 relation | **3**（均为 `s3a-power-control → s1-activation / s2-b-delegation / s2-continuity`，`depends_on`） |
| 12 新增（前提列名） | **12**，全部无 claim、待人类界定 |
| 未列名新增 | **3**：`f38-rc-turn-axis`、`r16_6-dtotal-ddom-causal`、`r17-dtotal-under-300` |
| mask=0000 目录 | **5**，均无 claim（不伪造） |
| 独立重算 diff | `[]`（`diff_empty=true`，器械自检 `true`） |
| 是否碰源 | **否**（只读；源目录与 H-14 文档零字节改动） |

## 1. 范围、方法与判据

### 1.1 范围定义

- **当前面**：`.trae/specs/` 下全部**直接子目录**（实测 62）。根级 3 个文件（`S阶段_spec模板.md`、`S阶段缝接表.md`、`工程目录拓扑.md`）不是任务目录，显式排除（见 §6）。
- **冻结面**：H-14a 48 行（44 文档 + 4 无文档目录）。该 48 行是唯一冻结口径；**不静默扩张、不静默丢弃**。
- **判据**：48 冻结行逐行「有映射 / 有显式排除」；44 claim id 不重复且一号一源；mask=0000 不造 claim；12 新增不自动并入 H14。

### 1.2 四锚 mask 口径

`spec,topology,tasks,checklist` 依次 4 bit（`1111` 四锚齐全；`1011` 缺 topology；`1000` 仅 spec；`0000` 四锚皆无）。mask 只描述**源目录形态**，不是审批、不是迁移状态、不是语义真值。

### 1.3 哈希口径（可复算）

- 文件：`sha256(hex)` over raw bytes（`hashlib.file_digest`）。
- 目录树：`sha256(hex)` over 按文件名排序拼接的 `"<repo-relpath>/<name>\0<file-sha256>\n"`；只含普通文件，子目录仅登记不递归。
- 逐目录/逐文件值见 `B2_HASHES.json`；算法字段内嵌其中。

### 1.4 复算命令

```powershell
python D:\eureka_agent\test_reports\f37\hsg\migration_v2\b2_specs\tools\b2_scan.py
python D:\eureka_agent\test_reports\f37\hsg\migration_v2\b2_specs\tools\b2_independent_check.py
python D:\eureka_agent\test_reports\f37\hsg\migration_v2\b2_specs\tools\b2_report_gen.py
```

### 1.5 失败回退

本包无源写，因此回退 = 删除/覆盖 `b2_specs/` 下本批 5 个产物 + 3 个脚本（或按 `B2_SCAN_PARTIAL.json` / `B2_INDEPENDENT_PARTIAL.json` 保留 partial 并重跑）。B1 的 44 份已发布 v2 与 H-14 目录**不受影响**。任何超墙→`STOP` 并保留 partial，不得以空/0 冒充「确认不存在」。

## 2. 判据结果

| 判据 | 结果 |
|---|---|
| 当前目录行覆盖 | 62/62 |
| 冻结 48 行逐行有映射或排除 | 47 有源、1 明示缺失；44 文档行全部映射，4 无文档行全部显式排除（其中 1 行源目录缺失） |
| 44 claim id 不重复 | ✅（重复集合为空；无一 subject 多 claim：`[]`） |
| 无 claim 落在四锚皆无目录上 | ✅（`[]`） |
| 12 新增有 owner/状态/待人类确认 | ✅ 12/12（owner 一律如实记为 `unrecorded_source_owner`，不虚构） |
| 12 新增未并入 H14 | ✅（无 claim；`pending_human_scope_decision=true`） |
| claim 头解析错误 | `[]` |
| 源 hash 漂移 | **1 个 claim**：`h14.task.f37-homura-s-gun` 的 `spec.md` / `tasks.md`（见 §7） |

## 3. 当前目录逐行表（62 present + 1 absent）

| # | slug | cohort | mask | source | claim_id | claim status | rel | ev | src-drift | assertion |
|---|---|---|---|---|---|---|---|---:|---|---|
| 1 | `F701_eureka-prokaryon` | NEW-12 | `0000` | no-canonical-anchors | — | — | 0 | 0 | — | `unmapped_new_dir_pending_human` |
| 2 | `converge-s3a-runtime` | F48-doc | `1011` | no-topology | `h14.task.converge-s3a-runtime` | closed | 0 | 4 | — | `mapped_claim_reused` |
| 3 | `converge-s45-render-alignment` | F48-doc | `1011` | no-topology | `h14.task.converge-s45-render-alignment` | closed | 0 | 4 | — | `mapped_claim_reused` |
| 4 | `converge-s45-unified` | F48-doc | `1011` | no-topology | `h14.task.converge-s45-unified` | closed | 0 | 4 | — | `mapped_claim_reused` |
| 5 | `eureka-prokaryon` | NEW-12 | `0000` | no-canonical-anchors | — | — | 0 | 0 | — | `unmapped_new_dir_pending_human` |
| 6 | `f10-website-progress-tree` | F48-doc | `1000` | spec-only | `h14.task.f10-website-progress-tree` | closed | 0 | 4 | — | `mapped_claim_reused` |
| 7 | `f12-anchor-system` | F48-doc | `1011` | no-topology | `h14.task.f12-anchor-system` | closed | 0 | 5 | — | `mapped_claim_reused` |
| 8 | `f13-infra-sweep` | F48-doc | `1011` | no-topology | `h14.task.f13-infra-sweep` | closed | 0 | 4 | — | `mapped_claim_reused` |
| 9 | `f14-session-abstraction` | F48-doc | `1011` | no-topology | `h14.task.f14-session-abstraction` | closed | 0 | 5 | — | `mapped_claim_reused` |
| 10 | `f16-human-viewpoint-livetest` | F48-doc | `1011` | no-topology | `h14.task.f16-human-viewpoint-livetest` | closed | 0 | 4 | — | `mapped_claim_reused` |
| 11 | `f17-core-render-consistency` | F48-doc | `1011` | no-topology | `h14.task.f17-core-render-consistency` | closed | 0 | 4 | — | `mapped_claim_reused` |
| 12 | `f18-delegation-area-presentation` | F48-doc | `1011` | no-topology | `h14.task.f18-delegation-area-presentation` | closed | 0 | 4 | — | `mapped_claim_reused` |
| 13 | `f19-delegation-state-lifecycle` | F48-doc | `1011` | no-topology | `h14.task.f19-delegation-state-lifecycle` | closed | 0 | 4 | — | `mapped_claim_reused` |
| 14 | `f20-abort-and-subagent-tooling` | F48-doc | `1011` | no-topology | `h14.task.f20-abort-and-subagent-tooling` | closed | 0 | 4 | — | `mapped_claim_reused` |
| 15 | `f21-ide-workbench` | F48-doc | `1011` | no-topology | `h14.task.f21-ide-workbench` | closed | 0 | 4 | — | `mapped_claim_reused` |
| 16 | `f22-cross-branch-coordination` | F48-doc | `1011` | no-topology | `h14.task.f22-cross-branch-coordination` | closed | 0 | 4 | — | `mapped_claim_reused` |
| 17 | `f23-ac-paradigm-migration` | F48-doc | `1111` | full | `h14.task.f23-ac-paradigm-migration` | closed | 0 | 4 | — | `mapped_claim_reused` |
| 18 | `f23-rules-reconciliation` | F48-nodoc | `0000` | empty-dir | — | — | 0 | 0 | — | `frozen_excluded_no_document` |
| 19 | `f24-ac-skill-alignment` | F48-nodoc | `0000` | empty-dir | — | — | 0 | 0 | — | `frozen_excluded_no_document` |
| 20 | `f24-beta-final-freeze` | F48-doc | `1111` | full | `h14.task.f24-beta-final-freeze` | unverified | 0 | 4 | — | `mapped_claim_reused` |
| 21 | `f24-dual-channel-suite` | F48-doc | `1111` | full | `h14.task.f24-dual-channel-suite` | closed | 0 | 4 | — | `mapped_claim_reused` |
| 22 | `f24-golden-baseline` | NEW-12 | `1111` | full | — | — | 0 | 0 | — | `unmapped_new_dir_pending_human` |
| 23 | `f25-eureka-planning-system` | F48-doc | `1111` | full | `h14.task.f25-eureka-planning-system` | declared | 0 | 4 | — | `mapped_claim_reused` |
| 24 | `f25-prompt-methodology-unify` | F48-nodoc | `0000` | empty-dir | — | — | 0 | 0 | — | `frozen_excluded_no_document` |
| 25 | `f26-mode-switch-system` | F48-doc | `1111` | full | `h14.task.f26-mode-switch-system` | declared | 0 | 4 | — | `mapped_claim_reused` |
| 26 | `f27-agent-cluster-tree` | F48-doc | `1111` | full | `h14.task.f27-agent-cluster-tree` | declared | 0 | 4 | — | `mapped_claim_reused` |
| 27 | `f28-capability-fusion` | F48-doc | `1111` | full | `h14.task.f28-capability-fusion` | declared | 0 | 4 | — | `mapped_claim_reused` |
| 28 | `f29-runtime-config` | F48-doc | `1111` | full | `h14.task.f29-runtime-config` | declared | 0 | 4 | — | `mapped_claim_reused` |
| 29 | `f30-brand-presentation` | F48-doc | `1111` | full | `h14.task.f30-brand-presentation` | closed | 0 | 4 | — | `mapped_claim_reused` |
| 30 | `f31-architecture-audit` | F48-doc | `1111` | full | `h14.task.f31-architecture-audit` | closed | 0 | 4 | — | `mapped_claim_reused` |
| 31 | `f32-guidance-reconciliation` | F48-doc | `1111` | full | `h14.task.f32-guidance-reconciliation` | closed | 0 | 5 | — | `mapped_claim_reused` |
| 32 | `f33-cherry-skill-harvest` | F48-doc | `1011` | no-topology | `h14.task.f33-cherry-skill-harvest` | closed | 0 | 5 | — | `mapped_claim_reused` |
| 33 | `f34-subagent-hang-guard` | F48-doc | `1111` | full | `h14.task.f34-subagent-hang-guard` | declared | 0 | 5 | — | `mapped_claim_reused` |
| 34 | `f35-ux-soundscape` | F48-doc | `1111` | full | `h14.task.f35-ux-soundscape` | declared | 0 | 4 | — | `mapped_claim_reused` |
| 35 | `f36-kernel-independence` | F48-doc | `1111` | full | `h14.task.f36-kernel-independence` | declared | 0 | 5 | — | `mapped_claim_reused` |
| 36 | `f37-anchor-discovery` | NEW-12 | `1111` | full | — | — | 0 | 0 | — | `unmapped_new_dir_pending_human` |
| 37 | `f37-b7-reconcile-overhaul` | F48-doc | `1111` | full | `h14.task.f37-b7-reconcile-overhaul` | declared | 0 | 4 | — | `mapped_claim_reused` |
| 38 | `f37-drift-repair` | NEW-12 | `1111` | full | — | — | 0 | 0 | — | `unmapped_new_dir_pending_human` |
| 39 | `f37-homura-s-gun` | F48-doc | `1111` | full | `h14.task.f37-homura-s-gun` | declared | 0 | 5 | ⚠ 2 | `mapped_claim_source_hash_drift` |
| 40 | `f38-cui-panguan-system` | NEW-12 | `1111` | full | — | — | 0 | 0 | — | `unmapped_new_dir_pending_human` |
| 41 | `f38-rc-turn-axis` | NEW-unlisted | `1111` | full | — | — | 0 | 0 | — | `unmapped_new_dir_pending_human` |
| 42 | `f38-undo-turn-projection` | NEW-12 | `1111` | full | — | — | 0 | 0 | — | `unmapped_new_dir_pending_human` |
| 43 | `f39-unified-termination` | NEW-12 | `1111` | full | — | — | 0 | 0 | — | `unmapped_new_dir_pending_human` |
| 44 | `f40-test-entry-adapter` | NEW-12 | `1111` | full | — | — | 0 | 0 | — | `unmapped_new_dir_pending_human` |
| 45 | `f7-watcher-optimization` | F48-doc | `1011` | no-topology | `h14.task.f7-watcher-optimization` | closed | 0 | 4 | — | `mapped_claim_reused` |
| 46 | `f8-delegation-presentation` | F48-doc | `1011` | no-topology | `h14.task.f8-delegation-presentation` | closed | 0 | 5 | — | `mapped_claim_reused` |
| 47 | `f9-blackbox` | F48-doc | `1011` | no-topology | `h14.task.f9-blackbox` | closed | 0 | 4 | — | `mapped_claim_reused` |
| 48 | `popper-sword` | F48-doc | `1011` | no-topology | `h14.task.popper-sword` | declared | 0 | 4 | — | `mapped_claim_reused` |
| 49 | `r15-stop-scope-identity` | NEW-12 | `1111` | full | — | — | 0 | 0 | — | `unmapped_new_dir_pending_human` |
| 50 | `r16_5-termination-causal-gate` | NEW-12 | `1111` | full | — | — | 0 | 0 | — | `unmapped_new_dir_pending_human` |
| 51 | `r16_6-dtotal-ddom-causal` | NEW-unlisted | `1111` | full | — | — | 0 | 0 | — | `unmapped_new_dir_pending_human` |
| 52 | `r17-dtotal-under-300` | NEW-unlisted | `1111` | full | — | — | 0 | 0 | — | `unmapped_new_dir_pending_human` |
| 53 | `s0-preparation` | F48-doc | `1011` | no-topology | `h14.task.s0-preparation` | closed | 0 | 4 | — | `mapped_claim_reused` |
| 54 | `s1-activation` | F48-doc | `1011` | no-topology | `h14.task.s1-activation` | closed | 0 | 4 | — | `mapped_claim_reused` |
| 55 | `s2-b-delegation` | F48-doc | `1011` | no-topology | `h14.task.s2-b-delegation` | closed | 0 | 4 | — | `mapped_claim_reused` |
| 56 | `s2-continuity` | F48-doc | `1011` | no-topology | `h14.task.s2-continuity` | closed | 0 | 4 | — | `mapped_claim_reused` |
| 57 | `s3a-power-control` | F48-doc | `1011` | no-topology | `h14.task.s3a-power-control` | closed | 3 | 4 | — | `mapped_claim_reused` |
| 58 | `s3b-idempotency-branch` | F48-doc | `1011` | no-topology | `h14.task.s3b-idempotency-branch` | closed | 0 | 4 | — | `mapped_claim_reused` |
| 59 | `s3b-independent-review` | F48-doc | `1011` | no-topology | `h14.task.s3b-independent-review` | closed | 0 | 4 | — | `mapped_claim_reused` |
| 60 | `s5-finalization` | F48-doc | `1111` | full | `h14.task.s5-finalization` | declared | 0 | 4 | — | `mapped_claim_reused` |
| 61 | `unfreeze-tune-anchor-purification` | F48-doc | `1011` | no-topology | `h14.task.unfreeze-tune-anchor-purification` | declared | 0 | 4 | — | `mapped_claim_reused` |
| 62 | `ursl-undo-semantics` | NEW-12 | `1111` | full | — | — | 0 | 0 | — | `unmapped_new_dir_pending_human` |
| — | `f26-s-cluster-generalization` | F48-nodoc | — | dir-absent | — | — | 0 | 0 | — | `frozen_row_source_missing` |

## 4. 冻结 48 行对账（48 行）

| # | frozen slug | present | mask | claim_id | mapped | assertion |
|---|---|---|---|---|---|---|
| 1 | `converge-s3a-runtime` | yes | 1011 | `h14.task.converge-s3a-runtime` | yes | `mapped_claim_reused` |
| 2 | `converge-s45-render-alignment` | yes | 1011 | `h14.task.converge-s45-render-alignment` | yes | `mapped_claim_reused` |
| 3 | `converge-s45-unified` | yes | 1011 | `h14.task.converge-s45-unified` | yes | `mapped_claim_reused` |
| 4 | `f10-website-progress-tree` | yes | 1000 | `h14.task.f10-website-progress-tree` | yes | `mapped_claim_reused` |
| 5 | `f12-anchor-system` | yes | 1011 | `h14.task.f12-anchor-system` | yes | `mapped_claim_reused` |
| 6 | `f13-infra-sweep` | yes | 1011 | `h14.task.f13-infra-sweep` | yes | `mapped_claim_reused` |
| 7 | `f14-session-abstraction` | yes | 1011 | `h14.task.f14-session-abstraction` | yes | `mapped_claim_reused` |
| 8 | `f16-human-viewpoint-livetest` | yes | 1011 | `h14.task.f16-human-viewpoint-livetest` | yes | `mapped_claim_reused` |
| 9 | `f17-core-render-consistency` | yes | 1011 | `h14.task.f17-core-render-consistency` | yes | `mapped_claim_reused` |
| 10 | `f18-delegation-area-presentation` | yes | 1011 | `h14.task.f18-delegation-area-presentation` | yes | `mapped_claim_reused` |
| 11 | `f19-delegation-state-lifecycle` | yes | 1011 | `h14.task.f19-delegation-state-lifecycle` | yes | `mapped_claim_reused` |
| 12 | `f20-abort-and-subagent-tooling` | yes | 1011 | `h14.task.f20-abort-and-subagent-tooling` | yes | `mapped_claim_reused` |
| 13 | `f21-ide-workbench` | yes | 1011 | `h14.task.f21-ide-workbench` | yes | `mapped_claim_reused` |
| 14 | `f22-cross-branch-coordination` | yes | 1011 | `h14.task.f22-cross-branch-coordination` | yes | `mapped_claim_reused` |
| 15 | `f23-ac-paradigm-migration` | yes | 1111 | `h14.task.f23-ac-paradigm-migration` | yes | `mapped_claim_reused` |
| 16 | `f23-rules-reconciliation` | yes | 0000 | — | no | `frozen_excluded_no_document` |
| 17 | `f24-ac-skill-alignment` | yes | 0000 | — | no | `frozen_excluded_no_document` |
| 18 | `f24-beta-final-freeze` | yes | 1111 | `h14.task.f24-beta-final-freeze` | yes | `mapped_claim_reused` |
| 19 | `f24-dual-channel-suite` | yes | 1111 | `h14.task.f24-dual-channel-suite` | yes | `mapped_claim_reused` |
| 20 | `f25-eureka-planning-system` | yes | 1111 | `h14.task.f25-eureka-planning-system` | yes | `mapped_claim_reused` |
| 21 | `f25-prompt-methodology-unify` | yes | 0000 | — | no | `frozen_excluded_no_document` |
| 22 | `f26-mode-switch-system` | yes | 1111 | `h14.task.f26-mode-switch-system` | yes | `mapped_claim_reused` |
| 23 | `f26-s-cluster-generalization` | no | MISSING | — | no | `frozen_row_source_missing` |
| 24 | `f27-agent-cluster-tree` | yes | 1111 | `h14.task.f27-agent-cluster-tree` | yes | `mapped_claim_reused` |
| 25 | `f28-capability-fusion` | yes | 1111 | `h14.task.f28-capability-fusion` | yes | `mapped_claim_reused` |
| 26 | `f29-runtime-config` | yes | 1111 | `h14.task.f29-runtime-config` | yes | `mapped_claim_reused` |
| 27 | `f30-brand-presentation` | yes | 1111 | `h14.task.f30-brand-presentation` | yes | `mapped_claim_reused` |
| 28 | `f31-architecture-audit` | yes | 1111 | `h14.task.f31-architecture-audit` | yes | `mapped_claim_reused` |
| 29 | `f32-guidance-reconciliation` | yes | 1111 | `h14.task.f32-guidance-reconciliation` | yes | `mapped_claim_reused` |
| 30 | `f33-cherry-skill-harvest` | yes | 1011 | `h14.task.f33-cherry-skill-harvest` | yes | `mapped_claim_reused` |
| 31 | `f34-subagent-hang-guard` | yes | 1111 | `h14.task.f34-subagent-hang-guard` | yes | `mapped_claim_reused` |
| 32 | `f35-ux-soundscape` | yes | 1111 | `h14.task.f35-ux-soundscape` | yes | `mapped_claim_reused` |
| 33 | `f36-kernel-independence` | yes | 1111 | `h14.task.f36-kernel-independence` | yes | `mapped_claim_reused` |
| 34 | `f37-b7-reconcile-overhaul` | yes | 1111 | `h14.task.f37-b7-reconcile-overhaul` | yes | `mapped_claim_reused` |
| 35 | `f37-homura-s-gun` | yes | 1111 | `h14.task.f37-homura-s-gun` | yes | `mapped_claim_source_hash_drift` |
| 36 | `f7-watcher-optimization` | yes | 1011 | `h14.task.f7-watcher-optimization` | yes | `mapped_claim_reused` |
| 37 | `f8-delegation-presentation` | yes | 1011 | `h14.task.f8-delegation-presentation` | yes | `mapped_claim_reused` |
| 38 | `f9-blackbox` | yes | 1011 | `h14.task.f9-blackbox` | yes | `mapped_claim_reused` |
| 39 | `popper-sword` | yes | 1011 | `h14.task.popper-sword` | yes | `mapped_claim_reused` |
| 40 | `s0-preparation` | yes | 1011 | `h14.task.s0-preparation` | yes | `mapped_claim_reused` |
| 41 | `s1-activation` | yes | 1011 | `h14.task.s1-activation` | yes | `mapped_claim_reused` |
| 42 | `s2-b-delegation` | yes | 1011 | `h14.task.s2-b-delegation` | yes | `mapped_claim_reused` |
| 43 | `s2-continuity` | yes | 1011 | `h14.task.s2-continuity` | yes | `mapped_claim_reused` |
| 44 | `s3a-power-control` | yes | 1011 | `h14.task.s3a-power-control` | yes | `mapped_claim_reused` |
| 45 | `s3b-idempotency-branch` | yes | 1011 | `h14.task.s3b-idempotency-branch` | yes | `mapped_claim_reused` |
| 46 | `s3b-independent-review` | yes | 1011 | `h14.task.s3b-independent-review` | yes | `mapped_claim_reused` |
| 47 | `s5-finalization` | yes | 1111 | `h14.task.s5-finalization` | yes | `mapped_claim_reused` |
| 48 | `unfreeze-tune-anchor-purification` | yes | 1011 | `h14.task.unfreeze-tune-anchor-purification` | yes | `mapped_claim_reused` |

## 5. 12 新增逐项（+3 未列名）

| # | slug | group | mask | files | claim | source status | owner | 待人类确认 |
|---|---|---|---|---:|---|---|---|---|
| 1 | `F701_eureka-prokaryon` | declared-12 | `0000` | 9 | none | no-canonical-anchors | `unrecorded_source_owner` | yes |
| 2 | `eureka-prokaryon` | declared-12 | `0000` | 3 | none | no-canonical-anchors | `unrecorded_source_owner` | yes |
| 3 | `f24-golden-baseline` | declared-12 | `1111` | 6 | none | full | `unrecorded_source_owner` | yes |
| 4 | `f37-anchor-discovery` | declared-12 | `1111` | 12 | none | full | `unrecorded_source_owner` | yes |
| 5 | `f37-drift-repair` | declared-12 | `1111` | 5 | none | full | `unrecorded_source_owner` | yes |
| 6 | `f38-cui-panguan-system` | declared-12 | `1111` | 33 | none | full | `unrecorded_source_owner` | yes |
| 7 | `f38-undo-turn-projection` | declared-12 | `1111` | 5 | none | full | `unrecorded_source_owner` | yes |
| 8 | `f39-unified-termination` | declared-12 | `1111` | 5 | none | full | `unrecorded_source_owner` | yes |
| 9 | `f40-test-entry-adapter` | declared-12 | `1111` | 5 | none | full | `unrecorded_source_owner` | yes |
| 10 | `r15-stop-scope-identity` | declared-12 | `1111` | 5 | none | full | `unrecorded_source_owner` | yes |
| 11 | `r16_5-termination-causal-gate` | declared-12 | `1111` | 5 | none | full | `unrecorded_source_owner` | yes |
| 12 | `ursl-undo-semantics` | declared-12 | `1111` | 5 | none | full | `unrecorded_source_owner` | yes |
| 13 | `f38-rc-turn-axis` | unlisted | `1111` | 5 | none | full | `unrecorded_source_owner` | yes |
| 14 | `r16_6-dtotal-ddom-causal` | unlisted | `1111` | 5 | none | full | `unrecorded_source_owner` | yes |
| 15 | `r17-dtotal-under-300` | unlisted | `1111` | 5 | none | full | `unrecorded_source_owner` | yes |

> `NEW-unlisted` 行不在用户 2026-11-19 前提的 12 项之中，且均创建于 `03_anchor_migration_inventory.md`（09:36）之后。**不并入 H14，不并入 12，单列待裁决。** 存在 3 个未列名目录（`f38-rc-turn-axis`、`r16_6-dtotal-ddom-causal`、`r17-dtotal-under-300`），其目录 mtime 均晚于 inventory 写入时间；本次扫描窗口内目录集合 `source_set_stable=true`（delta=`[]`）。

## 6. 空目录与无文档排除

| slug | cohort | files | claim | disposition |
|---|---|---:|---|---|
| `F701_eureka-prokaryon` | NEW-12 | 9 | none | 排除·非四锚显式任务目录/待人类界定 |
| `eureka-prokaryon` | NEW-12 | 3 | none | 排除·非四锚显式任务目录/待人类界定 |
| `f23-rules-reconciliation` | F48-nodoc | 0 | none | 排除·不造 claim |
| `f24-ac-skill-alignment` | F48-nodoc | 0 | none | 排除·不造 claim |
| `f25-prompt-methodology-unify` | F48-nodoc | 0 | none | 排除·不造 claim |

- `f23-rules-reconciliation`、`f24-ac-skill-alignment`、`f25-prompt-methodology-unify` 为真·空目录（0 文件）；`f26-s-cluster-generalization` 目录不存在。
- `F701_eureka-prokaryon`（9 个 md）与 `eureka-prokaryon`（3 个 md）**不是空目录**，但无四锚文件（mask=0000）。`F701_eureka-prokaryon` 对应产品侧 `.eureka/.anchors/F701_eureka-prokaryon`（inventory §2 列明）；`eureka-prokaryon` 的锚点形态**在源侧无记录**。二者都不属四锚任务目录口径，故不得造 claim。
- 根级 3 个文件（`S阶段_spec模板.md` / `S阶段缝接表.md` / `工程目录拓扑.md`）为结构性锚点，不是任务目录，排除。

## 7. 未决 / 残余

详见 `B2_RESIDUAL.md`。摘要：

1. **前提漂移（BLOCKED for scope）**：59→62、12→15；未列名新目录需人类界定是否纳入。
2. **源 hash 漂移（UNDECIDABLE for that claim's freshness）**：`f37-homura-s-gun` 的 `spec.md`/`tasks.md` 在 B1 发布（16:25）后于本日 17:20/17:21 被修改，B1 claim 证据 hash 陈旧；B2 只登记，不重写。
3. **冻结行命名简写**：inventory §2.1 写 `f23-rules`，磁盘实际为 `f23-rules-reconciliation`（唯一前缀候选，已按别名解析并记录）。
4. **inventory 计数自洽性**：其「27 full / 26 missing / 1 spec-only / 5 empty = 59」与自身 §2.1（`f35-ux-soundscape` = `1010`）不自洽；实测为 `{"0000": 5, "1000": 1, "1011": 26, "1111": 30, "MISSING": 1}`。这不改变 48 冻结行，只是元数据口径需复核。
5. `f26-s-cluster-generalization` 缺失（前提已声明）：该冻结行只能排除，不能迁移。
6. `f35-ux-soundscape` 在 inventory 之后新增 `topology.md`（`1010`→`1111`）：形态变化，须在 B2 结论中如实反映（本包已反映），不构成 claim 语义变化。

## 8. 本包不主张什么

- 不主张 B2 已迁移；不主张任何 claim 语义为真；不主张 48 以外任务已迁。
- 不主张人类签收。`B2_INDEPENDENT_CHECK.json` 的 `STRUCTURALLY_CONSISTENT` 仅指两份独立重算在结构层面一致，不是治理结论、不是 H-14f、不是 C-HSG-6/12。

## 8. 主线程裁决后的 59 收口（append-only）

> 本节由主线程 2026-11-19 裁决后追加；**前文 §0–§8 为裁决前 62 观测口径，原样保留不改写**（前文 §8 为「本包不主张什么」，与本节编号并存，以此处为准）。
> 裁决：B2 授权范围 = **59**；实测 62 中 3 个 `NEW-unlisted` 为其他并行臂在 inventory 之后新建，**不并入、不建 claim、不计入 59**。

**判定：`B2_SCOPE59 = CONDITIONAL_PASS`**（详见 `B2_SCOPE59_FINAL.md`）

| 项 | 收口值 |
|---|---|
| 授权 scope | **59** |
| 59 行归属 | 44 mapped + 12 列名新增 + 3 空目录 |
| 实测当前目录 | 62 |
| out-of-scope | 3（`f38-rc-turn-axis` / `r16_6-dtotal-ddom-causal` / `r17-dtotal-under-300`），登记不映射 |
| 冻结 48 | 47 present + 1 absent（`f26-s-cluster-generalization`，不伪造） |
| 44 claim | 44/44 复用、id 唯一、status 30/13/1、relations 3 |
| 残余 | ① `h14.task.f37-homura-s-gun` 源 hash 漂移 → 「final G2 / B1 refresh 待办」，本轮不修 H14；② 3 个 out-of-scope 归属待确认 |
| 口径变更 | 原 `UNDECIDABLE`（59 前提 vs 62 实测）→ 现为「59 对账完成 + 3 行显式 out-of-scope」，**scope drift 不再记为 BLOCKED** |
| 新产物 | `B2_ROWS_SCOPE59.json` / `B2_OUT_OF_SCOPE.json` / `B2_SCOPE59_CHECK.json` / `B2_SCOPE59_FINAL.md` |

不得据此宣布 B2 迁移闭合；不主张 claim 语义真值；不改源 / H14 / public / current-note / f37 四锚。
