# BLK-9 关闭证据（当前代码 B-HOM F40 + f38 单一全绿）

- 日期：2026-11-16
- 背景：LAND-VERIFY 发现 **BLK-9**——WP-08 B-HOM F40 曾 9 PASS/1 FAIL（`test_a_rto` RTO p50，D-T4），无单一「最终全绿批次」。
- 性质：**重跑证据**（不改产品/tests）；不判产品 PASS/FAIL、不宣称整体闭合。
- 证据：`impl/wp08/p0/rerun/**`（重跑叶）、`impl/wp08/p0/rerun_verify/**`（独立）

## 1. 当前指纹（重跑前后一致）

| 文件 | sha256 | 备注 |
|---|---|---|
| `cui/core/runtime.py` | `3cc29712bce38df9efdaa7c4e20ec967e8e04bca5498bcdd6972deecf7a8af07` | mtime 2026-11-16T16:58:52 |
| `cui/compat.py` | `80efc429a6cf0d4ef8f49c86d32512ac0bd8a8584b7dcb6788694fcfc43eb6a0` | mtime 2026-11-16T16:59:52 |

- 重跑叶与独立核验叶自算一致；运行前后未变。

## 2. B-HOM 三态（1e4；重跑 / 独立均 PASS）

| 场景 | gate | checkpoint | `.anchors`/pending |
|---|---|---|---|
| Homura down | `PENDING_ARBITRATION / homura_not_fresh / closure_relevant=true` | `CUI-E-403` | `.anchors` 零写 |
| pending | `REJECTED / pending_candidates / pending_count=1`（provider 抛错→`pending_unavailable` fail-closed） | `CUI-E-403` | pending 前后逐字相等 |
| allowed | `ALLOWED / ok / closure_relevant=false` | 成功 `seq=1`（stop→阻断；resume→`seq=2`） | — |

## 3. f38：单一全绿批次（关键）

| 运行 | 结果 | test_a_rto | RTO full p50/min/max (ms) |
|---|---|---|---|
| 重跑叶（主） | **103 passed / 37 subtests**，18.43s | **PASS** | 463.7 / — / 554.2 |
| 重跑叶（独立交叉 `independent_wiring reg_f38`） | **103/37**，17.07s | PASS | 403.0 / — / 484.6 |
| 独立核验叶（自跑） | **103/37**，19.28s | **PASS** | 456.82 / 392.06 / 575.00 |

- **单一全绿批次存在**：两次独立执行（重跑 + 独立）均为 103/37、`test_a_rto` PASS；无 9P/1F。
- F40：重跑 `PASS=4 + 交叉 1`；独立 `PASS=4`；`FAIL/BLOCKED/UNDECIDABLE/STALL/TIMEOUT=0`；`orphans=[]`；重活锁均已释放。

## 4. D-T4 记录（RTO 负载敏感；不放宽）

- `test_a_rto` 的 full-section **p50 门=500ms**：本轮 p50 **456.8–463.7ms**（通过，但余量 36–43ms，薄）；`max` 偶发 **554.2/575.0ms**（>500，但门是 p50，非 max）。
- 结论：**D-T4（负载/页缓存敏感）** 仍登记为残差；本轮未触发 FAIL，**未改 tests、未放宽断言**。若需消除不确定性 → 安静窗隔离多跑（需人类授权）。
- `rto.json` 为单写覆盖（本轮盘上为最后一次运行）；建议后续按 run 归档以保可复算（登记）。

## 5. 独立核验

- 独立叶自算指纹、自跑三态 + `reg_f38`，与重跑叶**逐项一致，无实质矛盾**。
- 唯一差异：独立叶首次批次因 `avail<6144MB` 得 `BLOCKED(resource_avail_low)`；avail 回升后复跑全 PASS（**环境门，非产品红绿**，已存档 `evidence_f40_attempt1_blocked/`）。

## 6. BLK-9 判定（组级）

**BLK-9 可关闭（重跑证据层面）**：当前代码存在**单一全绿 f38 批次（103/37）**（重跑 + 独立各一次），B-HOM 三态动态观测 PASS，指纹一致；`test_a_rto` 的 **D-T4 薄余量**作为已知负载敏感残差保留（非 FAIL）。
- 最终产品红/绿与整体闭合仍归主张者 / GN-004 / 人类。

## 7. 叶 task_id（逐字）

| 叶 | subagent_type | actual_agent_id | 状态 |
|---|---|---|---|
| 重跑叶（Leaf-R） | general | `ses_e1c25f471ffeFTxAqxpdo6C5NO` | 已完成（f38 103/37 全绿） |
| 独立核验叶（Leaf-V） | general | `ses_e1c1f58f1ffe2QpgW4d8k02YjP` | 已完成（103/37 全绿） |
