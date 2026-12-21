# B1.1 · f37 evidence refresh（定向修正 + root/oracle 重钉）

> 角色：lelouch/Zero 下 **B1.1 f37 evidence refresh 叶/中层**（已逐字召回 `G0-zero-mask-meta-discipline-ritual`）。
> 边界：未重做 44 篇；未改 `.trae/specs/f37-homura-s-gun/**`、其余 43 篇、`public/`、`current-note`、f37 四锚、B2/B3/W2 产物、核/桥/dev/Cherry。

## 1. 结论

| 项 | 结果 |
|---|---|
| 定向修正 | **完成**：仅 f37 H14 header 两条 evidence hash + `valid_until.dependency` |
| 44 篇守卫 | **PASS**：仅 `f37-homura-s-gun` SHA 变化；body_hash **44/44**；header v2 **44/44** |
| validator | **PASS / 0 violations**（红先证：改前 2 × L-03 block） |
| snapshot 重建 | **完成**，root `3af74ba9…` → `6db48b4e…` |
| 独立 state44 | **独立重算 + 采用**（不 import producer）；preimage `5daccfa5…` → `1a9e8f67…` |
| oracle 重钉 | **显式 `--pin-oracle`**；`d1992ce4…` → `f15b802a…`；独立复核 **APPROVE** |
| `real_snapshot.py --selfcheck` | **PASS**（oracle match / audit match / red-first green） |
| F40 复跑 | `probe_ui_snapshot` **PASS**；`probe_v3` **PASS / 467 checks / 0 failed / 33 red-first** |
| FINAL CHECK | **PASS**（新记录 `B1_1_FINAL_CHECK.json`；旧 B1 记录未改） |

> 本文件**不是** H-14f 签收；未改写 f37 `asserted_status`；H2/最终人类签收仍未发生。

## 2. 输入与根因

- `f37` 四锚在 B1 发布 44 篇 v2 之后被追加 B1/post-restart 段：
  - `.trae/specs/f37-homura-s-gun/spec.md` 实际 `sha256:2be967571715fe919b407ef8634ad23fc906f9fdec40eceb8dba832a8051b933`
  - `.trae/specs/f37-homura-s-gun/tasks.md` 实际 `sha256:6c92256a49a95669b69ba3753d7b8d39f8a354e4d98448506a3a0acf86518fa8`
- H14 header 仍声明旧值（B2 已登记为 final G2/B1 refresh 待办）：
  - spec `sha256:ff5d414ca70bff66652422a47701bae81426f4c8af40a9f71393b65f4a483ac7`
  - tasks `sha256:727efce67e2d3f7f24d1cb63094775830376a0c0652fffeff16a8858813157a2`
  - `valid_until.dependency` = 旧 spec hash

## 3. 唯一改动（f37 H14）

路径：`test_reports/f37/hsg/h14/documents/f37-homura-s-gun.md`

| 字段 | before | after |
|---|---|---|
| `claims[0].evidence[0].hash`（ref=`spec.md`） | `sha256:ff5d414c…483ac7` | `sha256:2be96757…051b933` |
| `claims[0].evidence[1].hash`（ref=`tasks.md`） | `sha256:727efce6…3157a2` | `sha256:6c92256a…518fa8` |
| `claims[0].valid_until.dependency` | `sha256:ff5d414c…483ac7` | `sha256:2be96757…051b933` |

- 文件 SHA：`sha256:b98573a7c09e76e201fb4c56e0bcfcd1bef7538a4478bfb87ff8081b1648cbec` → `sha256:37c4df2a8716c5c2fdf5cb7e5d579f64f24958915f4db1b5da1844578b499b55`
- **未变**：`body_hash`（`sha256:7737e673…ec6fc3`）、正文全字节、`asserted_status`、`status=declared`、`authority`、`relations`、`generation`、`evidence[].ref`、行数。
- 记录：`B1_1_F37_REFRESH.json`。

## 4. 44 篇守卫

记录：`B1_1_VERIFY44.json`

```
documents=44  changed=["f37-homura-s-gun"]  body_hash_ok=44  v2_headers=44  verdict=PASS
f37_changed_fields=["evidence[0].hash","evidence[1].hash","valid_until.dependency"]
```

Validator（模块13 `validators/anchor_validate.py`，`--cross-doc --hash-scope all --repo-root . --timeout 60`）：

| 运行 | 输入 | verdict | violations | 备注 |
|---|---|---|---|---|
| RED（改前） | rollback preimage 的 f37 + 其余 43 | FAIL | 2（L-03 block） | `evidence hash mismatch`（spec/tasks 各 1） |
| GREEN（改后） | 实时 44 篇 | PASS | 0 | 184 次 hash 复算 |

证据：`B1_1_VALIDATE_PRE.json` / `B1_1_VALIDATE.json`。

## 5. snapshot 重建

- 命令：`python modules/模块13_Homura-s-gun锚点契约/ui/real_snapshot.py`（默认 documents dir / out）
- `root`：`sha256:3af74ba9dcbad2cd0e5bf16bd97a8cc64682bf0a1cf153374bda9eb7d0a039ba` → **`sha256:6db48b4e3e1c42fceda1559592b8fd216f897d14707de27e054b4ba2524fc793`**
- 文件 SHA：`7cc6824b…38d45d` → `1c4b1a65…68322a8`
- 不变：members **44**、counts **30/13/1**、state `{I:intact,V:unknown,C:complete,S:open(1)}`、relations 声明边 **3**、五个 view 的 nodes/edges 全同。
- 记录：`publish/B1_1_SNAPSHOT_BEFORE_AFTER.json`。
- 构建时如实报出了两处预期 drift（旧 oracle root、旧 state44 行 SHA），随后按顺序消除；未把 drift 改判为绿。

## 6. 独立 state44

- 独立重算：`publish/b1_independent_review.py`（B1 脚本原字节复制到 `b1_1/publish/`，仍只读 44 篇 + snapshot + oracle，不 import producer）；结果 `state44_independent_v2.json`：
  - `recomputed_root == root == sha256:6db48b4e…524fc793`；`files=44`；`counts={closed:30,declared:13,unverified:1}`；`relations_total=3`；views 与 snapshot 一致；`publish.diff_count=0`；verdicts `state44=READY / publish=PASS / oracle_repin=APPROVE`。
- 采用：`publish/b1_1_state44_adopt.py`（只做 aggregate→status 投影，不改数据；先断言 counts/files/root）。
- `state44.json` SHA：preimage `sha256:5daccfa5cbabfb42d69100872da254788d53754a516e26f23fdf4386187e141d` → **`sha256:1a9e8f679e263906e101f71dfaf6e132ce10705470ccc103537751d619b92e0f`**。
- 记录：`publish/B1_1_STATE44_ADOPTION.json`、`publish/B1_1_INDEPENDENT_PUBLISH.json`、`publish/independent_review_run.json`。

## 7. oracle 显式重钉

- 提案：`publish/oracle_repin_proposal.json`（`PROPOSED_NOT_PINNED`），并经独立复核 `publish/ORACLE_REPIN_REVIEW.json` = **APPROVE**。
- 显式命令（无隐式 pin）：
  `ui/real_snapshot.py --pin-oracle test_reports/f37/hsg/h14/g/oracle_frozen.json`
- `oracle_frozen.json` SHA：`sha256:d1992ce4e74c545f2d199a27e1f7c0d7e678ea36e30de751b35808238bf957ad` → **`sha256:f15b802a0b14b3067668880d07d71dfb3b19fa7870aefbb7c9d900fbac9c13b9`**
- 根：`3af74ba9…` → `6db48b4e…`；`generated_from = test_reports/f37/anchor_audit/full44/state44.json`（audit crosscheck=match）。
- 记录：`B1_1_ORACLE_REPIN.json`。

## 8. selfcheck

`python …/ui/real_snapshot.py --selfcheck --quiet` → `status=ok`、`oracle.status=match`、`audit_crosscheck.status=match (rows=44, diff=[])`、`red_first.passed=true`（9 RED + 1 GREEN 全过）、`written=null`。证据：`B1_1_SELFCHECK.json`。

## 9. F40 复跑

| 探针 | 适配器 run id | 结果 | 证据 |
|---|---|---|---|
| `b1_1/publish/probe_ui_snapshot.py`（EXPECT_ROOT 更新为新 root） | `20261119T110720Z_22588` | **PASS**（PASS=1） | `evidence/ui_snapshot/` |
| `constellation_v3/probe_v3.py`（首跑，默认输出） | `20261119T110727Z_8896` | **PASS** | `evidence/probe_v3/` |
| `constellation_v3/probe_v3.py`（显式输出到 b1_1） | `20261119T110904Z_26032` | **PASS / 467 checks / 0 failed / 33 red-first** | `evidence/probe_v3_b/` |

- 两次 probe_v3 均 PASS；`probe_v3_result.json` = 467/0，`probe_v3_redfirst.json` = 33/33 ok。
- 墙：case 120s / whole 300s（`--approved-overrun` + ref）；实测 probe_v3 ≈44–46s；适配器资源门通过。
- 8779 静态服务由本叶自起（PID 21836），按**自身 PID 树**精确 `taskkill /PID 21836 /T /F`，端口已释放（`connect_ex=10061`）；未触碰共享核/桥/dev/Cherry。

## 10. 回滚点

`test_reports/f37/hsg/migration_v2/b1_1/rollback/20261119_pre_refresh/`

- `docs/f37-homura-s-gun.md`
- `preimage/real_snapshot.json`（`7cc6824b…`）、`state44.json`（`5daccfa5…`）、`oracle_frozen.json`（`d1992ce4…`）、`f37-homura-s-gun.md`（`b98573a7…`）
- `MANIFEST.json`（44 篇逐篇 SHA / body_hash + 四个 preimage SHA）
- FINAL CHECK 会逐项重算这些 preimage 的 SHA。

## 11. 残余 / 披露

1. **H-14f 人类签收仍未发生**；本 B1.1 不宣称 H-14 闭合，也未改 `asserted_status`。
2. **B2 可标记 resolved**：`f37-homura-s-gun` 的 spec/tasks evidence hash 漂移已消除（validator L-03 = 0）；本叶未改任何 B2 文件，后续只需一句话登记。
3. **W2 产物保护**：首跑 probe_v3 使用了默认输出，覆盖了 `constellation_v3/result.json`（已从 W2 canonical `rebaseline_b1/probe_result_green.json` 原字节恢复，SHA 恢复为 `9e6f11cb…`；`redfirst.json` 未实质变化，亦已按 canonical 恢复）。`constellation_v3/screens/*.png`（11 张，非契约、可复现）被首跑重新生成；随后改用 `--screens` 落到 `b1_1/evidence/screens/`，不再触碰 W2 目录。
4. `probe_v3` 的 467/0 依赖 W2 已完成的重基线；本次未改 probe 判据。
5. 未运行 >5min 单轮；无无界循环；未遗留测试进程/端口。

## 12. 证据索引

- `B1_1_F37_REFRESH.json` — f37 header 唯一改动
- `B1_1_VERIFY44.json` — 44 篇守卫
- `B1_1_VALIDATE_PRE.json` / `B1_1_VALIDATE.json` — validator 红/绿
- `publish/B1_1_SNAPSHOT_BEFORE_AFTER.json` — snapshot before/after
- `publish/state44_independent_v2.json`、`publish/B1_1_STATE44_ADOPTION.json` — 独立重算与采用
- `publish/oracle_repin_proposal.json`、`publish/ORACLE_REPIN_REVIEW.json`、`B1_1_ORACLE_REPIN.json` — oracle 重钉
- `B1_1_SELFCHECK.json` — selfcheck
- `evidence/ui_snapshot/`、`evidence/probe_v3_b/` — F40 证据（result/time_wall/preflight/cmd/stdout/stderr/progress/resources/orphans）
- `B1_1_FINAL_CHECK.json` — 最终一致性

## R1 修复（append-only）

> 触发：独立复核发现**持久化** snapshot 的 `oracle.status` / `audit_crosscheck.status` 仍为 `drift`——因为 producer 在 state44 adopt / oracle pin **之前**构建（`generated_at=2026-11-19T11:04:03Z` < pin `11:05:57Z`）。root 与三方权威链本身正确，UI 不消费诊断子块。
> 范围：**只重跑 producer**，未改 H14 / spec / tasks / state44 / oracle；未改 B2/B3/W2/probe 测试；未启停 8781/R17/Cherry。

### R1-1 结果

| 项 | 值 |
|---|---|
| snapshot SHA | `sha256:1c4b1a65…68322a8` → **`sha256:83ce1a63e031f6466f073909987b26205748724fcb52734b58904a3db6a2fa14`** |
| root | `sha256:6db48b4e…524fc793` → **不变** |
| `oracle.status` | `drift` → **`match`**（diff `[]`） |
| `audit_crosscheck.status` | `drift` → **`match`**（diff `[]`，rows 44） |
| `generated_at` | `2026-11-19T11:04:03Z` → `2026-11-19T11:36:31Z` |
| members / counts / state / relations / views | **全不变**（44 / 30-13-1 / `{I:intact,V:unknown,C:complete,S:open(1)}` / 3 / 五 view 同） |

实际变化路径（递归 diff，全部为诊断行）：`/oracle/status`、`/oracle/diff`、`/oracle_drift/status`、`/oracle_drift/diff`、`/audit_crosscheck/status`、`/audit_crosscheck/diff`、`/generated_at`。**无任何文档/成员/关系/视图数据变化**。

记录：`B1_1_R1_REPAIR.json`（含 `checks` 9/9 与 `changed_paths` 全列）；pre-R1 快照回滚点 = `rollback/20261119_pre_r1/`（`real_snapshot.json` + `MANIFEST.json`，SHA `1c4b1a65…`）。

### R1-2 selfcheck

`python …/ui/real_snapshot.py --selfcheck --quiet` → `oracle=match`、`audit_crosscheck=match`、`red_first.passed=true`、`written=null`、root `6db48b4e…`。证据：`evidence/r1_after/selfcheck.json`。

### R1-3 F40 复跑（新证据，未沿用旧 PASS）

| 探针 | run id | 结果 |
|---|---|---|
| `b1_1/publish/probe_ui_snapshot.py` | `20261119T113738Z_26168` | **PASS**（PASS=1，snapshot.root = 新 root） |
| `constellation_v3/probe_v3.py`（显式输出到 `r1_after/`） | `20261119T113745Z_27008` | **PASS / 467 checks / 0 failed / 33 red-first** |

证据目录：`evidence/r1_after/`（`ui_snapshot/`、`probe_v3/`、`probe_v3_result.json`、`probe_v3_redfirst.json`、`screens/`）。8779 静态服务由本叶自起（PID 27092），按自身 PID 树精确关闭，端口已释放（`connect_ex=10061`）；未触碰 8781/R17/Cherry。

### R1-4 记录分层

- `B1_1_FINAL_CHECK.json` = **pre-R1 历史记录**（其 `snapshot_sha256=1c4b1a65…` 为 R1 前值，**不改**）。
- `B1_1_R1_FINAL_CHECK.json` = **R1 后当前一致性**（verdict PASS：snapshot `83ce1a63…`、root 不变、oracle/audit match、state44/oracle 同 root、44/44 body、selfcheck、两个 probe 全绿）。
- 报告旧章节（§1–§12）事实不改；B2 的 drift resolved 结论不受影响。

### R1-5 残余

- H-14f 人类签收仍未发生（未改 `asserted_status`）。
- `generated_at` 随 producer 重跑刷新属 producer 语义，非数据漂移。
- 仍无 >5min 单轮、无无界循环、无遗留测试进程/端口。

