# ARMS_ACQ_W43_REPORT — W43-A（ext4：配置修正，1–2 S3 case）

> run 根：`test_reports/f38/f38b_w43_arms_20261126T163301Z/`。TTL env=300000（env-only，未改模块i）；**配置修正**：turns=4（PLAN X,W,W,W）+ **关 turn 级 0 写重试**（attempts<1）；settle 2s；3 写/turn；串行；真核+deepseek-flash+真写；默认 off/S0。
> **第 4 次豁免**：`EXEMPTION_ext4.txt`（1–2 S3 case；wall≤480s；ref=human-2026-11-26-w39-cui-s3-s2k3-backfill-ext4；**配置差异已登记**）。

## 采集（1 case；触 FAIL 即停，不强刷）

| 臂 | case | 窗 | 灾点 | step_wi | 连续 | V9-holdout | lease_expired | avail_min | 墙时 | 空窗率 | 四值 |
|---|---|---:|---:|---|---|---|---|---:|---:|---|---|
| S3 | f3a | 3 | 6 | [2,3,4] | ❌(4>3) | 未计入 | False | ≥6144 | 286s | 1/3 | **FAIL** |

- f3a：写入正常（turn2/3/4 各写 6/12/18，无 lease），但 **step_window_set=[2,3,4] 而 producer_turn_counter=3**（窗4>counter）→ 窗号不连续 → **FAIL，不计入**。
- **根因（映射边界，非产品不写）**：turns=4（X + 3 W）下 counter 只计 3 W turn，而 step 窗号按 turn 位置到 4 → 差一；与 c3d/s3i1/s2e4 同类。turns=5 时 counter=5、窗 2..5 对齐（e3b ✅）故不触发。
- 按指令「触门即停；不达标即停（不得强刷）」→ 未跑第 2 case。

**S3 累积：维持 28（<30，差 −2）**；本批无有效 holdout 增量。

## 结论与残留

- **S3 仍差 −2**；**turns=4 会触发 counter/窗号差一边界**（配置修正引入的新器械障碍）；**turns=5 + 关重试**才可能既降超时又与窗号对齐（e3b 先例 314s PASS）。
- 四值如实：FAIL≠产品红/绿；不伪填、不压扁。ext4 已用 1/2 case（余 1 未用，因触 FAIL 即停规矩未强刷）。
- 清理：kernel(16092)/guard(38348)/bridge(17372) 树精确 kill；24814/24815 FREE；23333 未动；默认 off/S0。

---

## §A2（W43-A2）：ext4 余 1 case（turns=5 + 关重试）

> run 根：`test_reports/f38/f38b_w43a2_arms_20261126T163931Z/`。配置：**turns=5（非 3-4；理由=修窗号连续性）+ 关 turn 级 0 写重试（attempts<1）**；TTL env=300000（env-only）；settle 2s；3 写/turn；串行；真核+deepseek-flash+真写；默认 off/S0。`EXEMPTION_ext4.txt` 已追加配置差异登记。

| 臂 | case | 窗 | 灾点 | step_wi | 连续 | V9-holdout | lease_expired | avail_min | 墙时 | 空窗率 | 四值 |
|---|---|---:|---:|---|---|---|---|---:|---:|---|---|
| S3 | g5a | 3 | 6 | [2,3] | ✅ | **0**（非空窗仅 2→floor(0.45×2)=0） | False | ≥6144 | 318s | 1/3 | **PASS** |

- 窗号连续修复确认：turns=5 下 counter=3 与 step_wi[2,3] 对齐（无 step_wi>counter），**turns=4 的差一边界被规避**；关重试后无 470s 叠加超时（318s）。
- V9 复算自证：新窗 3（empty 窗1 N1→holdout0；nonempty 窗2/3 N2→floor(0.45×2)=**0**）→ **holdout +0**。`window_keys.jsonl`(3)/`new_split_assignment.jsonl`(3) 已落，selfcheck 一致。

**S3 累积：维持 28（<30，差 −2）**。ext4 两例用尽（f3a FAIL + g5a PASS+0），无余槽。

## 结论

- **S3 = 28，未达 ≥30（差 −2）**。根因：S3 k3 sparse 每 case 非空窗少（本轮 2），floor(0.45×2)=0 无法产生 holdout 灾点；需**至少 1 个产 ≥2 非空窗且命中 holdout 的 case**（turns=5 关重试配方已证明可稳定 PASS ~318s，可复用）。
- 四值如实、不伪填、不压扁。清理：kernel(16192)/guard(32044)/bridge(32608) 树精确 kill；24814/24815 FREE；23333 未动；默认 off/S0。
