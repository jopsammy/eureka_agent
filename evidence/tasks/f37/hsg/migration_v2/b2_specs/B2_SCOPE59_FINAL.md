# B2 scope-59 收口（主线程裁决后）

> 角色：lelouch/Zero 下 B2 对账叶/中层。强制召回块：G0-zero-mask-meta-discipline-ritual 已加载（含 leaf ref）；本节点显式召回并向下传递。
> 依据：主线程按用户「48/59」口径裁决（2026-11-19）。**B2 授权范围 = 59**；实测 62 中 3 个 `NEW-unlisted` 为其他并行臂在 inventory 之后新建，**不进 B2、不建 claim、不计入 59**。
> 本文件是 scope 收口说明，**不是迁移结果**，也不改 H14 / 源 / 四锚。

## 0. 判定

**`B2_SCOPE59 = CONDITIONAL_PASS`**

- 结构完成：59/59 归属清楚，44/44 claim 复用且 id 唯一，48 冻结行 47 present + 1 absent 无伪造，3 个 out-of-scope 显式登记且未映射。
- 条件（残余，不阻塞 59 对账）：
  1. `h14.task.f37-homura-s-gun` 的 `spec.md`/`tasks.md` 源 hash 漂移 = 控制面自身更新，**本轮不修 H14**，登记为「final G2 / B1 refresh 待办」。
  2. 3 个 out-of-scope 目录的归属与 owner 待人类/并行臂确认（本包不认领）。
- **不得宣布** B2 迁移闭合、不得宣称任何 claim 语义为真、不得替代 H-14f / C-HSG-6 / C-HSG-12。

## 1. 59 的构成（以实际数据为准，非机械套用）

两套算法互相校验并一致：

| 算法 | 结果 |
|---|---|
| 62 当前目录 − 3 out-of-scope | **62 − 3 = 59** |
| 44 冻结文档行 + 12 列名新增 + 3 冻结空目录（present） | **44 + 12 + 3 = 59** |
| 实际行数（`B2_ROWS_SCOPE59.json`） | **59** |

> 注：冻结 48 中的 `f26-s-cluster-generalization` 当前不存在，**不计入 59**（59 是「当前 59 个目录」口径；该行在 48 对账里单列为 absent）。

## 2. 59 逐行归属

### 2.1 44 已映射（复用既有 v2 claim，B2 不新建）

| # | slug | mask | anchors | claim_id | status | rel | ev | src-drift |
|---|---|---|---|---|---|---:|---:|---|
| 1 | `converge-s3a-runtime` | `1011` | spec✓, topology✗, tasks✓, checklist✓ | `h14.task.converge-s3a-runtime` | closed | 0 | 4 | — |
| 2 | `converge-s45-render-alignment` | `1011` | spec✓, topology✗, tasks✓, checklist✓ | `h14.task.converge-s45-render-alignment` | closed | 0 | 4 | — |
| 3 | `converge-s45-unified` | `1011` | spec✓, topology✗, tasks✓, checklist✓ | `h14.task.converge-s45-unified` | closed | 0 | 4 | — |
| 4 | `f10-website-progress-tree` | `1000` | spec✓, topology✗, tasks✗, checklist✗ | `h14.task.f10-website-progress-tree` | closed | 0 | 4 | — |
| 5 | `f12-anchor-system` | `1011` | spec✓, topology✗, tasks✓, checklist✓ | `h14.task.f12-anchor-system` | closed | 0 | 5 | — |
| 6 | `f13-infra-sweep` | `1011` | spec✓, topology✗, tasks✓, checklist✓ | `h14.task.f13-infra-sweep` | closed | 0 | 4 | — |
| 7 | `f14-session-abstraction` | `1011` | spec✓, topology✗, tasks✓, checklist✓ | `h14.task.f14-session-abstraction` | closed | 0 | 5 | — |
| 8 | `f16-human-viewpoint-livetest` | `1011` | spec✓, topology✗, tasks✓, checklist✓ | `h14.task.f16-human-viewpoint-livetest` | closed | 0 | 4 | — |
| 9 | `f17-core-render-consistency` | `1011` | spec✓, topology✗, tasks✓, checklist✓ | `h14.task.f17-core-render-consistency` | closed | 0 | 4 | — |
| 10 | `f18-delegation-area-presentation` | `1011` | spec✓, topology✗, tasks✓, checklist✓ | `h14.task.f18-delegation-area-presentation` | closed | 0 | 4 | — |
| 11 | `f19-delegation-state-lifecycle` | `1011` | spec✓, topology✗, tasks✓, checklist✓ | `h14.task.f19-delegation-state-lifecycle` | closed | 0 | 4 | — |
| 12 | `f20-abort-and-subagent-tooling` | `1011` | spec✓, topology✗, tasks✓, checklist✓ | `h14.task.f20-abort-and-subagent-tooling` | closed | 0 | 4 | — |
| 13 | `f21-ide-workbench` | `1011` | spec✓, topology✗, tasks✓, checklist✓ | `h14.task.f21-ide-workbench` | closed | 0 | 4 | — |
| 14 | `f22-cross-branch-coordination` | `1011` | spec✓, topology✗, tasks✓, checklist✓ | `h14.task.f22-cross-branch-coordination` | closed | 0 | 4 | — |
| 15 | `f23-ac-paradigm-migration` | `1111` | spec✓, topology✓, tasks✓, checklist✓ | `h14.task.f23-ac-paradigm-migration` | closed | 0 | 4 | — |
| 16 | `f24-beta-final-freeze` | `1111` | spec✓, topology✓, tasks✓, checklist✓ | `h14.task.f24-beta-final-freeze` | unverified | 0 | 4 | — |
| 17 | `f24-dual-channel-suite` | `1111` | spec✓, topology✓, tasks✓, checklist✓ | `h14.task.f24-dual-channel-suite` | closed | 0 | 4 | — |
| 18 | `f25-eureka-planning-system` | `1111` | spec✓, topology✓, tasks✓, checklist✓ | `h14.task.f25-eureka-planning-system` | declared | 0 | 4 | — |
| 19 | `f26-mode-switch-system` | `1111` | spec✓, topology✓, tasks✓, checklist✓ | `h14.task.f26-mode-switch-system` | declared | 0 | 4 | — |
| 20 | `f27-agent-cluster-tree` | `1111` | spec✓, topology✓, tasks✓, checklist✓ | `h14.task.f27-agent-cluster-tree` | declared | 0 | 4 | — |
| 21 | `f28-capability-fusion` | `1111` | spec✓, topology✓, tasks✓, checklist✓ | `h14.task.f28-capability-fusion` | declared | 0 | 4 | — |
| 22 | `f29-runtime-config` | `1111` | spec✓, topology✓, tasks✓, checklist✓ | `h14.task.f29-runtime-config` | declared | 0 | 4 | — |
| 23 | `f30-brand-presentation` | `1111` | spec✓, topology✓, tasks✓, checklist✓ | `h14.task.f30-brand-presentation` | closed | 0 | 4 | — |
| 24 | `f31-architecture-audit` | `1111` | spec✓, topology✓, tasks✓, checklist✓ | `h14.task.f31-architecture-audit` | closed | 0 | 4 | — |
| 25 | `f32-guidance-reconciliation` | `1111` | spec✓, topology✓, tasks✓, checklist✓ | `h14.task.f32-guidance-reconciliation` | closed | 0 | 5 | — |
| 26 | `f33-cherry-skill-harvest` | `1011` | spec✓, topology✗, tasks✓, checklist✓ | `h14.task.f33-cherry-skill-harvest` | closed | 0 | 5 | — |
| 27 | `f34-subagent-hang-guard` | `1111` | spec✓, topology✓, tasks✓, checklist✓ | `h14.task.f34-subagent-hang-guard` | declared | 0 | 5 | — |
| 28 | `f35-ux-soundscape` | `1111` | spec✓, topology✓, tasks✓, checklist✓ | `h14.task.f35-ux-soundscape` | declared | 0 | 4 | — |
| 29 | `f36-kernel-independence` | `1111` | spec✓, topology✓, tasks✓, checklist✓ | `h14.task.f36-kernel-independence` | declared | 0 | 5 | — |
| 30 | `f37-b7-reconcile-overhaul` | `1111` | spec✓, topology✓, tasks✓, checklist✓ | `h14.task.f37-b7-reconcile-overhaul` | declared | 0 | 4 | — |
| 31 | `f37-homura-s-gun` | `1111` | spec✓, topology✓, tasks✓, checklist✓ | `h14.task.f37-homura-s-gun` | declared | 0 | 5 | ⚠f37 |
| 32 | `f7-watcher-optimization` | `1011` | spec✓, topology✗, tasks✓, checklist✓ | `h14.task.f7-watcher-optimization` | closed | 0 | 4 | — |
| 33 | `f8-delegation-presentation` | `1011` | spec✓, topology✗, tasks✓, checklist✓ | `h14.task.f8-delegation-presentation` | closed | 0 | 5 | — |
| 34 | `f9-blackbox` | `1011` | spec✓, topology✗, tasks✓, checklist✓ | `h14.task.f9-blackbox` | closed | 0 | 4 | — |
| 35 | `popper-sword` | `1011` | spec✓, topology✗, tasks✓, checklist✓ | `h14.task.popper-sword` | declared | 0 | 4 | — |
| 36 | `s0-preparation` | `1011` | spec✓, topology✗, tasks✓, checklist✓ | `h14.task.s0-preparation` | closed | 0 | 4 | — |
| 37 | `s1-activation` | `1011` | spec✓, topology✗, tasks✓, checklist✓ | `h14.task.s1-activation` | closed | 0 | 4 | — |
| 38 | `s2-b-delegation` | `1011` | spec✓, topology✗, tasks✓, checklist✓ | `h14.task.s2-b-delegation` | closed | 0 | 4 | — |
| 39 | `s2-continuity` | `1011` | spec✓, topology✗, tasks✓, checklist✓ | `h14.task.s2-continuity` | closed | 0 | 4 | — |
| 40 | `s3a-power-control` | `1011` | spec✓, topology✗, tasks✓, checklist✓ | `h14.task.s3a-power-control` | closed | 3 | 4 | — |
| 41 | `s3b-idempotency-branch` | `1011` | spec✓, topology✗, tasks✓, checklist✓ | `h14.task.s3b-idempotency-branch` | closed | 0 | 4 | — |
| 42 | `s3b-independent-review` | `1011` | spec✓, topology✗, tasks✓, checklist✓ | `h14.task.s3b-independent-review` | closed | 0 | 4 | — |
| 43 | `s5-finalization` | `1111` | spec✓, topology✓, tasks✓, checklist✓ | `h14.task.s5-finalization` | declared | 0 | 4 | — |
| 44 | `unfreeze-tune-anchor-purification` | `1011` | spec✓, topology✗, tasks✓, checklist✓ | `h14.task.unfreeze-tune-anchor-purification` | declared | 0 | 4 | — |

### 2.2 12 列名新增（无 claim，待人类界定）

| # | slug | mask | files | claim | 状态 | 待人类确认 |
|---|---|---|---:|---|---|---|
| 1 | `F701_eureka-prokaryon` | `0000` | 9 | none | no-canonical-anchors | yes |
| 2 | `eureka-prokaryon` | `0000` | 3 | none | no-canonical-anchors | yes |
| 3 | `f24-golden-baseline` | `1111` | 6 | none | full | yes |
| 4 | `f37-anchor-discovery` | `1111` | 12 | none | full | yes |
| 5 | `f37-drift-repair` | `1111` | 5 | none | full | yes |
| 6 | `f38-cui-panguan-system` | `1111` | 33 | none | full | yes |
| 7 | `f38-undo-turn-projection` | `1111` | 5 | none | full | yes |
| 8 | `f39-unified-termination` | `1111` | 5 | none | full | yes |
| 9 | `f40-test-entry-adapter` | `1111` | 5 | none | full | yes |
| 10 | `r15-stop-scope-identity` | `1111` | 5 | none | full | yes |
| 11 | `r16_5-termination-causal-gate` | `1111` | 5 | none | full | yes |
| 12 | `ursl-undo-semantics` | `1111` | 5 | none | full | yes |

### 2.3 3 冻结空目录（显式排除，不造假）

| # | slug | files | claim | note |
|---|---|---:|---|---|
| 1 | `f23-rules-reconciliation` | 0 | none | 冻结 48 内空目录·排除不造假 |
| 2 | `f24-ac-skill-alignment` | 0 | none | 冻结 48 内空目录·排除不造假 |
| 3 | `f25-prompt-methodology-unify` | 0 | none | 冻结 48 内空目录·排除不造假 |

## 3. 62 − 3 out-of-scope（登记但不映射）

| # | slug | mask | files | 理由 | 处置 |
|---|---|---|---:|---|---|
| 1 | `f38-rc-turn-axis` | `1111` | 5 | inventory 后由并行臂新建 | 登记不映射·不计入 59 |
| 2 | `r16_6-dtotal-ddom-causal` | `1111` | 5 | inventory 后由并行臂新建 | 登记不映射·不计入 59 |
| 3 | `r17-dtotal-under-300` | `1111` | 5 | inventory 后由并行臂新建 | 登记不映射·不计入 59 |

- 三行均 `mapped=false`、`claim_id=null`、`in_scope59=false`；详见 `B2_OUT_OF_SCOPE.json`。
- 它们**不出现在** `B2_ROWS_SCOPE59.json`；任何「B2 覆盖 62」表述都属越界。

## 4. 48 冻结行对账（不变）

| 项 | 值 |
|---|---|
| 冻结行总数 | **48** |
| 有当前源 | **47**（44 文档 + 3 空目录 present） |
| 无当前源（明示缺失） | `f26-s-cluster-generalization` |
| 有源行映射 | 44/44（全部复用 `h14.task.<slug>`） |
| 无文档行 | 4（3 present 空目录 + 1 absent），**全部不造 claim** |

## 5. 计数与唯一性

| 判据 | 结果 |
|---|---|
| 59 行 | 59/59 ✅ |
| 44 映射 | 44/44 ✅ |
| claim id 唯一 | true（44 个不同 id） |
| claim status | `{"closed": 30, "unverified": 1, "declared": 13}`（30/13/1） |
| 真实 relation | **3**（s3a → s1 / s2-b / s2-continuity，`depends_on`） |
| 12 列名新增 | 12/12，均无 claim、`pending_human_scope_decision=true` |
| 空目录 | 3（present）+ 1（absent），均无 claim |
| 未归属行 | `[]` |
| 源 hash 漂移 | `['f37-homura-s-gun']`（仅 f37 控制面自身） |

## 6. 与裁决前包的关系

- 裁决前 `B2_REPORT.md` 的 62 观测**原样保留**（append-only），其 `UNDECIDABLE` 是针对「59 前提 vs 62 实测」的口径冲突；本裁决明确 scope=59 后，该冲突转为「3 行 out-of-scope 登记」，**不再写成 BLOCKED**。
- 本包新增：`B2_ROWS_SCOPE59.json` / `B2_OUT_OF_SCOPE.json` / `B2_SCOPE59_CHECK.json` / 本文件。
- `B2_RESIDUAL.md` 保持原样不改写，其 **R1（scope drift / BLOCKED-for-scope）按本裁决降级**为「3 行 out-of-scope 登记」；**R2（f37 源 hash 漂移）保留**为「final G2 / B1 refresh 待办」。R3–R8 仍然有效。
- 裁决前的 62 观测与逐行数据仍可查：`B2_ROWS.json` / `B2_HASHES.json` / `B2_SCAN_COUNTS.json`。
- 源、H14、public、current-note、f37 四锚：**零改动**。

## 7. 本包不主张什么

- 不主张 B2 迁移闭合、不主张 claim 语义真值、不主张 3 个 out-of-scope 目录已处理。
- `B2_SCOPE59_CHECK.json` 的 `STRUCTURALLY_CONSISTENT` 仅指结构一致，不是人类签收。
