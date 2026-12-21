# S2k3 口径裁决（CALIBER DECISION）

- 版本：v1（冻结）
- 冻结时间：2026-11-26（UTC，随 W41）
- 裁决者：f38-b 执行叶 W41-B（依人类 W41 指令 "先冻结裁决规则"，非自裁阈值/契约）

## 1. 唯一权威口径（冻结）

> **S2k3 的唯一权威口径 = V9 冻结划分（salt `SPLIT_V9_SALT_f38b_20261126`）+ 完整 S2k3 语料（含 W13/W14/W25/W28/W38b2/W40-B/C3 全部有效 S2k3 窗，单次池化）+ 规则 `per (arm=S2, empty_class) 层内按 h=sha256(SALT|"|"|window_key) 升序取前 floor(0.45N) 为 holdout`。**

- **window_key** = `S2|<sid>|<wi>`；empty_class = 该窗 0 条 step record 为 empty，否则 nonempty。
- **有效性**：verdict=PASS 且 window_contiguous 为真且 sid 存在；否则剔除（记录于 `s2k3_rebuild_v9.json.skipped`）。
- **其他口径**（W30 pooled n=54、各波 V9 增量累加、子集重建）**仅作诊断，不作权威**。

## 2. 重建自证（含全部 S2k3 窗）

产物：`test_reports/f38/f38b_w41_arms_20261126T154422Z/{s2k3_rebuild_v9.json, s2k3_window_keys_all.jsonl, s2k3_holdout_assignment.jsonl}`（脚本 `driver/s2k3_rebuild_v9.py`，可复算）。

| 项 | 值 |
|---|---|
| 语料 case 数 | 17 有效 |
| 窗总数 | 74（empty 36 / nonempty 38） |
| holdout floor | empty: floor(0.45×36)=16；nonempty: floor(0.45×38)=17 |
| **权威 holdout 窗数** | **33** |
| **权威 holdout 灾点（trials）** | **36** |
| 全语料灾点 | 84 |
| **是否 ≥30** | **是（36 ≥ 30）** |
| 剔除（skipped） | 3：s2k1_b(no_sid)、s2k3_a(w14, verdict=None)、s2k3(no_sid) |

- 复算自证：脚本对全窗逐条重算 h 与 floor 分层，输出与 `s2k3_holdout_assignment.jsonl` 一致（100% 可复现；salt 固定不重分）。

## 3. real vs fake(v6.11) S2k3 |Δ| —— 当前不可判定（UNDECIDABLE）

- **real 侧**：权威 holdout = 33 窗 / 36 灾点（上表），已坐实。
- **fake(v6.11) 侧**：需在**同画布 + 同故障密度 + 同 §4.1 规则**下跑 bench fake S2k3 臂并取 holdout 灾率；**本叶写面禁 `bench/**`，且 fake 采集需另起核/栈执行（本轮 ext2 仅授权 2 个 S3 case，不含 fake）** ⇒ fake holdout 灾率**未采集**。
- 故 **|Δ| = UNDECIDABLE**（非 PASS、非 FAIL；不压扁、不臆填）。**不据此宣称 G3/策略/九成**。

### 若 group lead 需 |Δ| 落定，两选项
- **选项①（推荐）**：**以 S3 单臂为准**（S3 已有实采，S2k3 fake 臂对比延后），S2k3 仅作 real 权威 holdout 参考（36≥30）。
- **选项②**：**授权一趟 bench fake S2k3 采集**（需人类批 bench 执行窗口 + 真实栈），同画布/密度跑 fake 臂 → 回填 |Δ| 再判 ≤0.10。

## 4. 边界声明

- 本裁决**只冻结 "S2k3 用哪个划分/哪些窗作权威"**，**不改** SALT、不改 floor(0.45)、不改窗连续性判据、不改 J/阈值、不碰 `SPLIT_V9_PREREG`（只读）。
- 冻结规则与真实值以本节为准；任何后续口径须**开新版本**并留时间戳，不改写本 v1。
