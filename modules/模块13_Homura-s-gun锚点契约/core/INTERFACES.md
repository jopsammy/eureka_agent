# W3 core interface contract（GL-0 owned）

> 适用范围：H-07a / H-07b。GL-0 拥有本文件与 `core/api.py`；两叶不得修改。
> 目的：冻结共享类型/协议与文件归属，防双写；实现只允许落在各自文件。

## 文件归属

| 文件/目录 | owner | 内容 |
|---|---|---|
| `core/api.py` | GL-0 | 唯一接口契约：dataclass / enum / Protocol；无实现 |
| `core/INTERFACES.md` | GL-0 | 本文件 |
| `core/__init__.py` | GL-0 | 包说明；不导出实现 |
| `core/commitment.py` | H-07a | 承诺 build/verify |
| `core/merkle.py` | H-07a | Merkle DAG：add/root/prove/verify |
| `core/scope_order.py` | H-07a | 范围偏序 is_within/join/meet |
| `core/state_vector.py` | H-07a | I/V/C/S join/fold/from_leaves；I6 唯一性 |
| `core/snapshot.py` | H-07a | 稳定快照 + seq 水位 |
| `core/tokens.py` | H-07b | 能力令牌 issue/delegate/revoke/check/quorum |
| `core/rollback.py` | H-07b | 回滚纪元：受影响 claim → UNKNOWN；新 generation+supersedes |
| `core/valid_until.py` | H-07b | seq/time/dependency 求值器 |
| `core/fold*` | H-08（未启动） | 星座折叠；W3 禁写 |
| `core/scopes.yaml` | H-04（已完成） | scope 注册表；W3 禁写 |

## 共享类型（`core/api.py`）

- `AnchorLeaf`：内容寻址叶子；`identity_key()=(anchor_id,generation)`；`active_key()=(scope,subject_kind,subject_id,claim_type)`。
- `StateVector(intact, valid, complete, settled)`：取值见 `I_VALUES/V_VALUES/C_VALUES/S_VALUES`；join 必须结合/交换/幂等。
- `Snapshot(seq, as_of, root, leaves, state)`：稳定快照；`seq` 为水位。
- `CapabilityToken`：含 `delegable/revocable/quorum/expiry`。
- `RollbackEpoch`：`epoch/target/anchor/generation/reason/created_at`。
- `ValidUntilResult(valid, reason, evaluated_at)`。

## 协议（必须实现的方法）

- `CommitmentBuilder.build/verify`
- `MerkleDAG.add_leaf/root/prove/verify_proof`
- `ScopeOrder.is_within/join/meet`
- `StateVectorFolder.join/from_leaves/fold`
- `SnapshotStore.write_snapshot/load_snapshot/watermark`
- `CapabilityEvaluator.issue/delegate/revoke/check/check_with_evidence/quorum_ok`
  - `check_with_evidence` 为 W4 P2-6 契约补声明（GL-0 于 2026-10-30 授权编辑 `core/api.py`；H-07b `TokenAuthority` 已实现）。
- `RollbackEvaluator.apply_epoch/affected`
- `ValidUntilEvaluator.evaluate`

## 验收边界（两叶共同）

- 不写 `.anchors`/`public`/共享核桥/b7；不跑 live；不接 API/UI。
- 坏输入 fail-closed；无自指；I6 唯一性；终止/时限护栏。
- 差分 fold==replay ≥50 组（H-07a 主责，H-07b 提供回滚/时效输入）。
- 能力令牌委托/撤销/quorum 用例（H-07b 主责）。
- 证据落 `test_reports/f37/hsg/h07/a/**`（H-07a）/ `h07/b/**`（H-07b）；不得互写。

## W4 addendum（GL-0 定口径，2026-10-30）

- **P2-6 Merkle root（单一来源）**：`anchor root` 按 spec §5.2 = 叶子 `(content_hash, generation, scope, status)` 的 Merkle 根。H-08/H-09 必须复用 H-07a `core.merkle.MerkleDAG` 的规范化/排序/root 算法，**不得另立根算法**；对外展示只保留该根（若需快照排序，须先由 GL-0 裁决，不在 H-08 自改）。
- **P2-7 `from_leaves` 输入**：H-07a `StateVectorFolder.from_leaves` 接收**活跃叶子集**（每个 anchor 当前世代；旧世代标 superseded/archived），并仅在 `S` 应用 I6 唯一性；H-08/H-09 传叶子集，不传已折叠状态；不得把全量 DAG 历史叶集直接传入。
- **P2-4 signal 权限求值**：H-09 `check` 必须调用 `TokenAuthority.check_with_evidence`（求值 `evidence_requirement`）；`quorum_ok` 必须绑定 capability/scope 域——先按 `(capability, scope)` 过滤有效令牌再调用 `quorum_ok`，或提供 `quorum_ok_for(tokens, capability, scope, required)` 包装；不得保留“忽略 evidence / 无域绑定”的开放边界。若需改 H-07b 接口，返回 H-07b 同 `task_id` 续接，不在 H-09 私改 core。
