# H-14 全量 44 锚点机械头规范化 · 叶报告（full44）

- 角色：H-14 44 锚点全量规范化叶（末级执行节点）
- 时间：2026-11-16T22:42:02+08:00（CST, +08:00）
- 范围：只改 `test_reports/f37/hsg/h14/documents/*.md` 的 `anchor-header` 机械头；不动正文、不动 `body_hash`、不写 notary 字段
- 未触及：`h14/e/sample`、`hsg_snapshot.js`、`module13/ui`、`public/`、`.eureka/.anchors/`、`.trae/specs/`、`current-note.md`；未跑 live/1e6

## 一、结论

- **44 篇：修改 41、跳过 3**（3 个已正确样本 `f37-homura-s-gun` / `f27-agent-cluster-tree` / `popper-sword` 未二次改）。
- validator：**before = FAIL block=10（10 处 L-03，9 文档）** → **after = PASS block=0 warn=0**。
- StateVector（真实链）：`V=unknown` 从 **41 篇** 降为 **0 篇**；`C` 44/44 complete。
- 全量 folder_state = `{"I": "intact", "V": "suspect(1)", "C": "complete", "S": "open(1)"}`。

## 二、口径（逐条落实）

- `asserted_status` 为机器 token：`status=closed→已闭合`、`declared→pending`、`unverified→unverified`；未出现第四种 status。
- `status` 保留原生命周期值；`claim_type` / `authority` / `family` 未改。
- `popper-sword` 保持 `closed/已闭合`（`claim_type=closure`，`authority=gn004`）；craft 仅为分类。
- 不改正文；44/44 复算 `body_hash` 与声明值一致（`body_hash_stable=true`）。
- 每次修正：`generation+1`、`supersedes`=自身 id、`asserted_at`=本轮时间。`content_hash` 不入 header。

## 三、修改内容

### 3.1 asserted_status → 机器 token（41 篇）

| 组 | 篇数 | status（保持） | asserted_status（统一为） | generation |
|---|---|---|---|---|
| closed | 32 | closed | `已闭合` | 2→3 |
| declared | 11 | declared | `pending` | 2→3 |
| unverified | 1 | unverified | `unverified` | 2→3 |

### 3.2 evidence hash 重算（9 篇 / 10 处）

| 文件 | evidence | 旧 hash（前 19 位） | 新 hash（当前真实 sha256） |
|---|---|---|---|
| `f25-eureka-planning-system.md` | `.trae/specs/f25-eureka-planning-system/spec.md` | `sha256:d88d142970fad671fe3…` | `sha256:babfee1609c06d437890be6b81f1a88e523e39a9ab1aa9534ccafc15afaa4b15` |
| `f26-mode-switch-system.md` | `.trae/specs/f26-mode-switch-system/spec.md` | `sha256:86a5be1f6f746e789c4…` | `sha256:6650f4bc1f90d7baf620eac4abd7a6515ba34ac6e3b6bb7ebe227067a8e081e7` |
| `f28-capability-fusion.md` | `.trae/specs/f28-capability-fusion/spec.md` | `sha256:a5cd4d0e2672b35da9d…` | `sha256:21fe216091d16baa3f00ee42c7f2aa20535f576852b997d58e8c11c9321f66fe` |
| `f29-runtime-config.md` | `.trae/specs/f29-runtime-config/spec.md` | `sha256:fcb76f72ffbb45f1b58…` | `sha256:648408b4c667181887194ec4dcde8231daa83026f08785e39bd60b8178eac8df` |
| `f31-architecture-audit.md` | `.trae/specs/f31-architecture-audit/note.md` | `sha256:cbef902bf483ea5ea9c…` | `sha256:4c58c8e56090c4bf45e3aed7e294d4ec87a3afb6f917d4633ed9558a6d7b930a` |
| `f34-subagent-hang-guard.md` | `.trae/specs/f34-subagent-hang-guard/checklist.md` | `sha256:6bc8f0caf5003d7af48…` | `sha256:5a3112048b6f7eab17f113b5d1d625e9837d7c63a4306405d8559238eb007b2b` |
| `f34-subagent-hang-guard.md` | `.trae/specs/f34-subagent-hang-guard/note.md` | `sha256:d59685ebf31faf7fae3…` | `sha256:cdd6ec6808f4c33d6e8e88c6a3f4c7d9104ee16056a4b05967ce4a4e820e8373` |
| `f35-ux-soundscape.md` | `.trae/specs/f35-ux-soundscape/note.md` | `sha256:283601c0634afe5baeb…` | `sha256:7ae3240828299679a20a2da04d1ecf243ff1e1ac68a7492b10a9ef5996d12b49` |
| `f37-b7-reconcile-overhaul.md` | `.trae/specs/f37-b7-reconcile-overhaul/spec.md` | `sha256:2ad739a8eacc2fbfcde…` | `sha256:e0c975f671cace20cdc55d0530abf1b50e48616d25322025d9764726fa4538ff` |
| `s5-finalization.md` | `.trae/specs/s5-finalization/spec.md` | `sha256:a33d71a41c24fa5cdd0…` | `sha256:6780a4839b72f3d0892fd16063bdc5af80dba80b1fdf64dbdb40f977741aa448` |

### 3.3 valid_until.dependency 同步（9 篇）

- 9 篇的 `dependency` 原本等于**本 claim 自己 evidence 的旧 hash**，语义确定 → 已同步到重算后的当前值。
- 其余 33 篇 `dependency` 已等于当前 evidence hash，未动。
- 跳过样本 `f27-agent-cluster-tree` / `f37-homura-s-gun` 的 `dependency` 不属于本 claim evidence 哈希（样本既有状态），未二次改，登记为残余观察项。

## 四、validator before / after

```json
{
  "before": {
    "verdict": "FAIL",
    "summary": {
      "files": 44,
      "claims": 44,
      "violations": 10,
      "block": 10,
      "warn": 0,
      "by_rule": {
        "L-03": 10
      },
      "by_severity": {
        "block": 10
      },
      "hash_recomputations": 184,
      "deadline_s": 60.0,
      "policy": "warn",
      "carrier": "auto",
      "ah_primary": {},
      "ah_info": {},
      "ah_carrier": {
        "header": 44
      }
    }
  },
  "after": {
    "verdict": "PASS",
    "summary": {
      "files": 44,
      "claims": 44,
      "violations": 0,
      "block": 0,
      "warn": 0,
      "by_rule": {},
      "by_severity": {},
      "hash_recomputations": 184,
      "deadline_s": 60.0,
      "policy": "warn",
      "carrier": "auto",
      "ah_primary": {},
      "ah_info": {},
      "ah_carrier": {
        "header": 44
      }
    }
  }
}
```

before 的 10 个 block 全为 `L-03 evidence hash mismatch`，分布于 9 文档：`f25` / `f26` / `f28` / `f29` / `f31` / `f34`（2 处） / `f35` / `f37-b7` / `s5-finalization`。after 全部清零。

## 五、StateVector（真实链复算）

链：`extract_declared` → `AnchorLeaf(content_hash=sha256(完整文档字节))` → `StateVectorFolder.from_leaves`。

### 5.1 counts

```json
{
  "closed": 32,
  "unverified": 1,
  "declared": 11
}
```

### 5.2 state_counts（逐篇向量分布）

```json
{
  "I": {
    "intact": 43,
    "unknown": 1
  },
  "V": {
    "valid": 32,
    "suspect(1)": 12
  },
  "C": {
    "complete": 44
  },
  "S": {
    "settled": 32,
    "unknown": 1,
    "open(1)": 11
  }
}
```

### 5.3 全量聚合

- folder_state：`{"I": "intact", "V": "suspect(1)", "C": "complete", "S": "open(1)"}`
- 期望分组：closed 32 → `valid/settled`；declared 11 → `suspect(1)/open(1)`；unverified 1 → `suspect(1)/unknown`（I=unknown）；C 全 `complete`。
- checks：`{"all_body_hash_stable": true, "counts_match": true, "folder_state_match": true, "closed_each_match": true, "declared_each_match": true, "c_all_complete": true, "no_unknown_valid": true, "all_position_ok": true}`

### 5.4 逐篇表（44）

| # | 文件 | status | asserted_status | gen | 改动 | I | V | C | S |
|---|---|---|---|---|---|---|---|---|---|
| 1 | `converge-s3a-runtime.md` | closed | 已闭合 | 3 | 是 | intact | valid | complete | settled |
| 2 | `converge-s45-render-alignment.md` | closed | 已闭合 | 3 | 是 | intact | valid | complete | settled |
| 3 | `converge-s45-unified.md` | closed | 已闭合 | 3 | 是 | intact | valid | complete | settled |
| 4 | `f10-website-progress-tree.md` | closed | 已闭合 | 3 | 是 | intact | valid | complete | settled |
| 5 | `f12-anchor-system.md` | closed | 已闭合 | 3 | 是 | intact | valid | complete | settled |
| 6 | `f13-infra-sweep.md` | closed | 已闭合 | 3 | 是 | intact | valid | complete | settled |
| 7 | `f14-session-abstraction.md` | closed | 已闭合 | 3 | 是 | intact | valid | complete | settled |
| 8 | `f16-human-viewpoint-livetest.md` | closed | 已闭合 | 3 | 是 | intact | valid | complete | settled |
| 9 | `f17-core-render-consistency.md` | closed | 已闭合 | 3 | 是 | intact | valid | complete | settled |
| 10 | `f18-delegation-area-presentation.md` | closed | 已闭合 | 3 | 是 | intact | valid | complete | settled |
| 11 | `f19-delegation-state-lifecycle.md` | closed | 已闭合 | 3 | 是 | intact | valid | complete | settled |
| 12 | `f20-abort-and-subagent-tooling.md` | closed | 已闭合 | 3 | 是 | intact | valid | complete | settled |
| 13 | `f21-ide-workbench.md` | closed | 已闭合 | 3 | 是 | intact | valid | complete | settled |
| 14 | `f22-cross-branch-coordination.md` | closed | 已闭合 | 3 | 是 | intact | valid | complete | settled |
| 15 | `f23-ac-paradigm-migration.md` | closed | 已闭合 | 3 | 是 | intact | valid | complete | settled |
| 16 | `f24-beta-final-freeze.md` | unverified | unverified | 3 | 是 | unknown | suspect(1) | complete | unknown |
| 17 | `f24-dual-channel-suite.md` | closed | 已闭合 | 3 | 是 | intact | valid | complete | settled |
| 18 | `f25-eureka-planning-system.md` | declared | pending | 3 | 是 | intact | suspect(1) | complete | open(1) |
| 19 | `f26-mode-switch-system.md` | declared | pending | 3 | 是 | intact | suspect(1) | complete | open(1) |
| 20 | `f27-agent-cluster-tree.md` | declared | pending | 4 | 否(已正确) | intact | suspect(1) | complete | open(1) |
| 21 | `f28-capability-fusion.md` | declared | pending | 3 | 是 | intact | suspect(1) | complete | open(1) |
| 22 | `f29-runtime-config.md` | declared | pending | 3 | 是 | intact | suspect(1) | complete | open(1) |
| 23 | `f30-brand-presentation.md` | closed | 已闭合 | 3 | 是 | intact | valid | complete | settled |
| 24 | `f31-architecture-audit.md` | closed | 已闭合 | 3 | 是 | intact | valid | complete | settled |
| 25 | `f32-guidance-reconciliation.md` | closed | 已闭合 | 3 | 是 | intact | valid | complete | settled |
| 26 | `f33-cherry-skill-harvest.md` | closed | 已闭合 | 3 | 是 | intact | valid | complete | settled |
| 27 | `f34-subagent-hang-guard.md` | declared | pending | 3 | 是 | intact | suspect(1) | complete | open(1) |
| 28 | `f35-ux-soundscape.md` | declared | pending | 3 | 是 | intact | suspect(1) | complete | open(1) |
| 29 | `f36-kernel-independence.md` | declared | pending | 3 | 是 | intact | suspect(1) | complete | open(1) |
| 30 | `f37-b7-reconcile-overhaul.md` | declared | pending | 3 | 是 | intact | suspect(1) | complete | open(1) |
| 31 | `f37-homura-s-gun.md` | closed | 已闭合 | 4 | 否(已正确) | intact | valid | complete | settled |
| 32 | `f7-watcher-optimization.md` | closed | 已闭合 | 3 | 是 | intact | valid | complete | settled |
| 33 | `f8-delegation-presentation.md` | closed | 已闭合 | 3 | 是 | intact | valid | complete | settled |
| 34 | `f9-blackbox.md` | closed | 已闭合 | 3 | 是 | intact | valid | complete | settled |
| 35 | `popper-sword.md` | closed | 已闭合 | 3 | 否(已正确) | intact | valid | complete | settled |
| 36 | `s0-preparation.md` | closed | 已闭合 | 3 | 是 | intact | valid | complete | settled |
| 37 | `s1-activation.md` | closed | 已闭合 | 3 | 是 | intact | valid | complete | settled |
| 38 | `s2-b-delegation.md` | closed | 已闭合 | 3 | 是 | intact | valid | complete | settled |
| 39 | `s2-continuity.md` | closed | 已闭合 | 3 | 是 | intact | valid | complete | settled |
| 40 | `s3a-power-control.md` | closed | 已闭合 | 3 | 是 | intact | valid | complete | settled |
| 41 | `s3b-idempotency-branch.md` | closed | 已闭合 | 3 | 是 | intact | valid | complete | settled |
| 42 | `s3b-independent-review.md` | closed | 已闭合 | 3 | 是 | intact | valid | complete | settled |
| 43 | `s5-finalization.md` | declared | pending | 3 | 是 | intact | suspect(1) | complete | open(1) |
| 44 | `unfreeze-tune-anchor-purification.md` | declared | pending | 3 | 是 | intact | suspect(1) | complete | open(1) |

## 六、剩余 block / warn

- block：**0**；warn：**0**。
- 仅存在 44 条 **informational note（L-06）**：`supersedes` 目标不在同一校验集内，不判（单文件/同批次校验的已知边界，与 sample3 一致）。

## 七、证据文件

| 证据 | 路径 |
|---|---|
| validator after（最终） | `test_reports/f37/anchor_audit/full44/validate44.json` |
| validator before / after（原始） | `validate44_before.json` / `validate44_after.json` |
| validator 稳定性复核（同结果） | `validate44_recheck.json` |
| StateVector 44（逐篇 + counts） | `test_reports/f37/anchor_audit/full44/state44.json` |
| 新旧字段与双证汇总 | `test_reports/f37/anchor_audit/full44/before_after.json` |
| 逐篇改动计划（写后） | `test_reports/f37/anchor_audit/full44/change_plan_after.json` |
| 本报告 | `test_reports/f37/anchor_audit/full44/REPORT.md` |

## 八、实际写过路径

1. `test_reports/f37/hsg/h14/documents/*.md` 中 41 篇（仅 `anchor-header` 块）
2. `test_reports/f37/anchor_audit/full44/validate44_before.json`
3. `test_reports/f37/anchor_audit/full44/validate44_after.json`
4. `test_reports/f37/anchor_audit/full44/validate44_recheck.json`
5. `test_reports/f37/anchor_audit/full44/validate44.json`
6. `test_reports/f37/anchor_audit/full44/state44.json`
7. `test_reports/f37/anchor_audit/full44/before_after.json`
8. `test_reports/f37/anchor_audit/full44/change_plan_after.json`
9. `test_reports/f37/anchor_audit/full44/REPORT.md`
10. `.trae/documents/20261116_模块13_锚点全量规范化.md`

未写：`.eureka/.anchors/**`、`public/**`、`.trae/specs/**`、`current-note.md`、`h14/e/sample`、`hsg_snapshot.js`、`module13/ui`、产品代码。

## 九、残余（不隐瞒）

| id | 残余 | 状态 |
|---|---|---|
| R1 | 跳过样本 `f27-agent-cluster-tree` / `f37-homura-s-gun` 的 `valid_until.dependency` 不等于本 claim 任一 evidence hash | 保留未改（样本已确认，不二次改），登记观察 |
| R2 | 9 篇正文 §证据清单仍显示旧哈希（只改头，`body_hash` 未变） | 按指令保留 |
| R3 | 未运行 UI producer / live / 1e6 | 超出本叶范围；机械面已可复跑 |

## 十、task_id / 子叶

- 本叶未拉起下级子代理；**`task_id`：无**（不适用）。

## 十一、可否让 UI producer 复跑

- **可以**：44/44 header 合法（`anchor-header/v1`、carrier=header、position_ok=true）、evidence hash 与当前仓库一致、`body_hash` 稳定，UI producer 可直接只读消费；`StateVector` 可由真实链逐篇复算（见 `state44.json`）。
- 本叶未运行 UI/live，避免越过本叶范围。
