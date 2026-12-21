# f38-b · W38-A/B · 降本标定 + 放量 —— **标定失败（结构性 TIMEOUT），未放量**

> 执行叶：f38-b W38-A/B（叶；G0 点名锚定 #1）。run 根：`test_reports/f38/f38b_w38_arms_20261126T120507Z/`。
> 真核 prokaryon + 真 provider deepseek-flash；私端口 24814/24815；产品默认 off/S0；producer sha `6b61d411…ab7df`（只读未改）。
> avail 门已解除（起栈前实测 13747MB≥7000，正常起 kernel+bridge）。

## 1. 一句话状态

**降本标定失败（结构性）**：把每 case turn 提到 10 / 7（`--turns` 改造驱动）后 **均 300s TIMEOUT**（3 次：s2k1 300.6s、s2k2 301.0s、s2c1 300.5s）⇒ **当前每 turn 延迟 ~40–50s，turn↑ 在 5min 墙内不可行**。**停止放量（红线）。0 有效新增**；S2 仍 40、S3 14、S2k3 22（未变）。**非资源门、非产品红**。

## 2. A 标定（实测）

| 试验 | 臂 | turns | 结果 | 墙 | 备注 |
|---|---|---:|---|---:|---|
| s2k1 | S2 dense | 10 | **TIMEOUT** | 300.6s | whole_deadline |
| s2k2 | S2 dense | 10 | **TIMEOUT** | 301.0s | case_deadline |
| s2c1 | S2 dense | 7 | **TIMEOUT** | 300.5s | whole_deadline |

- 证据：`adapter/s2k1/summary.json`、`adapter/s2k2/summary.json`、`adapter/s2c1/summary.json`（各 `counts.TIMEOUT=1`）。
- **结论**：turns=10、turns=7 均超 5min ⇒ **每 case 产出 V9-holdout 窗/case ≥4 的降本路径在当前 provider 延迟下不可行**；须回到既有 turns=5（~235–270s/case，holdout≈1.85/case）。

## 3. B 放量

**未放量**（标定失败即停，符合"超时/turns不可行 ⇒ 停"）；本波 **0 有效 case**，无 raw_replay/window_keys/new_split_assignment。

## 4. C 进度 + ETA（修订）

- 当前：**S2 V9-holdout=40（/150，+110）**；**S3=14（/30，+16）**；**S2k3=22（/30，+8）**。
- 实测（同驱动 turns=5 既有基准，本波 turn↑ 被证否）：per case ≈235–270s，S2 holdout≈1.85/case；S3 holdout 灾点≈2.1/case；S2k3≈2.0/case。
- **S2 40→150**：+110 窗 → **~60 case**；**串行 ~3.9h**；**并行≤2 ~2.1h**。**"每 case 增 turn"降本已被实测否决**（turns=7/10 TIMEOUT）。
- **S3 14→30**：~8 case ~31min；**S2k3 22→30**：~4 case ~16min。
- **合计**：~72 case；串行 ~4.6h；**可用降本仅剩：并行≤2（÷~1.8）+ 缩短每 turn 等待（若可，需改驱动以压低单 turn 墙）+ 多批分摊**。**⚠️ 单靠 turn↑ 不可行；串行 ≥3h**。

## 5. Provenance + 闸门 + 清理 + 剩余

- producer sha `6b61d41101dcff4ff86f26c9a44b926c57d10a6f5c170cc23792f7b7208ab7df`（只读未改）。
- 闸门：`test_entry_adapter --mdlt-gate hard --manifest …/f38b-trace-acq.md`；3 试验 **manifest ok=true，结果 TIMEOUT**（非 rc 结论、非产品红）。
- 清理：kernel 树(37496,10604,6860,18792)、bridge 树(9908,24880,35660,5452) 精确 kill；**24814/24815 FREE**；23333 pid32644 未动；默认 off/S0；avail 释放后 12684。
- **剩余**：A/B 全未推进；**建议**：回到 turns=5 基线 + 并行≤2 放量（每批 10 case、~40min/批），或先**改驱动压低单 turn 等待**（把每 turn 上限 12–50s 收紧到 ~15s）以便 turns=8-10 进入 5min（属驱动工艺、非产品契约）——需 group lead 裁决是否允许改采集驱动。

## 6. 召回记录（逐节点三项点名）

- 启动/检测：M4=叶（不建代表/不裁定）｜TSL#detect+I-7｜lelouch#role=叶（上级指定 #1）。
- 标定（turns↑）：M4=叶｜TSL#I-7｜lelouch#code-level、单 case≤5min 墙硬。
- TIMEOUT 判定/停量：M4=叶｜TSL#I-7｜lelouch#超时不写空、不压扁四值、立即停不自欺。
- 收尾/报告：M4=叶产物=本报告+证据｜TSL#（呈报）｜lelouch#不自闭合、返回闸门包（需裁决：改采集驱动压低 turn 等待 vs 回 turns=5+并行）。

---

## 6. §B2 追加（回退 turns=5 + 并行≤2 放量；2026-11-26）

> run 根：`test_reports/f38/f38b_w38b2_arms_20261126T122242Z/`。producer sha `6b61d411…`（只读未改）；真核+真 provider；私端口 24814/24815。**并行≤2 资源安全**（avail 12.5–17.6GB；pair wall 217–259s ≈ 单 case，≈2× 吞吐）。

**10 子 case（6 S2 dense + 2 S3 + 2 S2k3）；9 有效；s3i1 FAIL（step_wi[2,4]>counter3，同 s2e4 类）排除。**

| 臂 | case | 窗 | 灾点 | step≤counter | 连续 | 四值 |
|---|---|---:|---:|---|---|---|
| S2 | s2i1 | 4 | 24 | ✅ | ✅ | PASS |
| S2 | s2i2 | 5 | 18 | ✅ | ✅ | PASS |
| S2 | s2i3 | 2 | 6 | ✅ | ✅ | PASS |
| S2 | s2i4 | 2 | 6 | ✅ | ✅ | PASS |
| S2 | s2i5 | 2 | 6 | ✅ | ✅ | PASS |
| S2 | s2i6 | 3 | 12 | ✅ | ✅ | PASS |
| S3 | s3i1 | 3 | 8 | ❌ | ❌ | **FAIL（排除）** |
| S3 | s3i2 | 5 | 5 | ✅ | ✅ | PASS |
| S2k3 | s2k3i1 | 1 | 0 | ✅ | ✅ | PASS |
| S2k3 | s2k3i2 | 5 | 2 | ✅ | ✅ | PASS |

**V9 新窗归属（自证 selfcheck_equal=true）**：新窗 29（S2 empty8/nonempty10；S3 empty3/nonempty2；S2k3 empty5/nonempty1）。
- **S2 holdout 窗 +7 ⇒ 40 → 47**。
- **S3 V9-holdout 灾点 +0 ⇒ 14（未变）**：新 S3 有效仅 s3i2，V9 在该层 holdout 落在**空窗**（无灾点）。
- **S2k3 +0 ⇒ 22（未变）**：同理，holdout 落在空窗。

## 7. 结果与 ETA（诚实）

- **进度**：S2 40→**47**（+7，≈1.2 holdout 窗/case）；**S3=14 / S2k3=22 未推进**。
- **关键问题（质量层）**：1) **并行/紧凑驱动致 prompt 合并** → 窗/case 低（2–5）、空窗占比高；2) V9 层内 `floor(0.45N)` 在**非空层样本小**时 give 0，且 holdout 选中多为空窗 ⇒ **S3/S2k3 灾点产率≈0**。
- **ETA（S2）**：余 150−47=103 窗，@≈1.2/case ⇒ ~86 case；并行 pair ~250s ⇒ ~43 对 ≈ **3.1h**（>3h，且受质量 w 影响可能更差）。
- **建议**：① 先修采集质量（串行或放宽 per-prompt 等待，避免合并；确保每写 turn 产 checkpoint → 非空窗↑）**再**放量，否则 S3/S2k3 灾点与 S2 holdout 产率都低；② 若要 S3/S2k3 ≥30，需**定向**保证非空窗进 holdout（现 V9 规则不改，只能提高非空窗绝对数）。
- provenance：raw_replay 各 case、window_keys.jsonl、new_split_assignment.jsonl、aggregate.json；清理 kernel 树(28932,…)/bridge 树(7404,35520,…) 精确 kill；24814/24815 FREE；23333 pid32644 未动；默认 off/S0。
