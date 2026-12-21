# f38-b · W39-A/B · 修采集质量 + ③ 补采 —— **A 诊断完成；标定未达标；B 未执行（不白烧）**

> 执行叶：f38-b W39-A/B（叶；G0 点名锚定 #1）。run 根：`test_reports/f38/f38b_w39_arms_20261126T133057Z/`。
> 真核 prokaryon + 真 provider deepseek-flash；私端口 24814/24815；产品默认 off/S0；producer sha `6b61d411…ab7df`（只读未改）。

## 1. 一句话状态

**A1 诊断完成**；**A2 修法=硬化写 prompt（已实施，采集侧）**；**A3 标定 1 case 失败**（4 窗 / 空 3 = **75% 空**，非空仅 1）→ **未达 empty≤30%/非空窗≥2**。**B（补采 ≤12 case）未执行**——质量未达标时补采只会像 W38 一样产出 ~0 V9-holdout 灾点（白烧）。**S3=14、S2k3=22 未变**。**需 group lead 裁决**（放宽单 case 墙 or 改驱动节拍）。

## 2. A1 诊断（W38B2 证据，只读）

数据源：`test_reports/f38/f38b_w38b2_arms_20261126T122242Z/`（9 有效 case，45 边界窗）：
- **空窗（write_ok=0）30/45 = 66.7%**。
- 每窗 write_ok 分布：`{0:30, 6:10, 12:3, 18:1, 24:1}`（仅 15 窗非空）。
- 写成功 138 / **写被拒 87（≈38.7%）**；多 case T 仅 2–5（<5 planned）。
- **根因**：**prompt 合并 + 部分 W-turn 仅文字/0 写** → 大量边界窗 0 write_ok（含每 case 1 个 X 拒写空窗），非空窗稀疏；非"拒绝写占比过高"单一因（拒写含 X 轮 + 少量误写保护路径）。

## 3. A2 修法（仅采集侧，不改产品）

已实施：**写 prompt 硬化**（"本轮必须实际调用 write 工具 6 次；只输出文字不调工具=本轮失败"）。
**待实施（但受 5min 墙制约）**：① 每 W-turn 若 `write_ok delta==0` 则**重试 ≤1–2**；② **加长 turn 间 settle / 等 idle** 防合并；③ 重试上限需保证单 case ≤300s。
**矛盾**：当前每 turn 延迟 ~40–50s，重试/加 settle 易使 5-turn case 超 300s（W38 turns=7/10 已证 TIMEOUT）。

## 4. A3 标定（1 case，硬化 prompt 单发）

| 项 | 值 | 门槛 | 判定 |
|---|---|---|---|
| cal1 窗 | 4 | — | — |
| 空窗 | 3（75%） | ≤30% | **FAIL** |
| 非空窗 | 1 | ≥2 | **FAIL** |
| 四值 | PASS(采集) | — | — |
证据：`adapter/cal1/summary.json`、`cal1/raw_replay/cal1.jsonl`。
⇒ **硬化 prompt 单项不足**（合并仍在：T=4，2 个 W-turn 0 写）。

## 5. B（补采）未执行 + 原因

- 质量 <门槛 → 按任务「不达标则继续修/如实报」，**不进入放量**；否则 12 case 大概率复制 W38：holdout 落空窗、S3/S2k3 灾点 +0。
- **S3 V9-holdout=14、S2k3=22（未变）**，均 <30。

## 6. 解除所需（呈 group lead 裁决，非本叶可裁）

1. **授权放宽单 case 墙**（如 ≤8min）以容纳「0 写重试 + 加 settle」，使非空窗/case≥2、empty≤30% 可标定达标（属测试装置时限，非产品契约）；或
2. **改采集节拍**（每 turn 独立会话/更强隔离，避免合并——属采集驱动工艺）；或
3. **接受当前 turns=5 基线**并把 S3/S2k3 达标标为结构性受限（empty 主导 → V9-holdout 灾点产率低），据实登记。
标定达标后，B 可按原 V9 规则补采（S3+16 / S2k3+8）。

## 7. Provenance + 清理

- producer sha `6b61d41101dcff4ff86f26c9a44b926c57d10a6f5c170cc23792f7b7208ab7df`（只读未改）。
- 闸门：`test_entry_adapter --mdlt-gate hard --manifest …/f38b-trace-acq.md`；cal1 **PASS(exit0)**（采集成功但质量门槛 FAIL，二者分开记）。
- 清理：kernel 树(30524,6860,12784,31212)、bridge 树(27980,25612,32444,30496) 精确 kill；**24814/24815 FREE**；23333 pid32644 未动；默认 off/S0；avail 14390。
- 未生成 window_keys/new_split（cal1 为标定样本，不计入 V9 语料）。

## 8. 召回记录（逐节点三项点名）

- 启动/检测：M4=叶（不建代表/不裁定）｜TSL#detect+I-7｜lelouch#role=叶（上级指定 #1）。
- 诊断/修 prompt：M4=叶｜TSL#I-7｜lelouch#只改采集侧、不改产品。
- 标定失败：M4=叶｜TSL#I-7｜lelouch#如实报不达标、不白烧 case。
- 收尾/报告：M4=叶产物=本报告+证据｜TSL#（呈报）｜lelouch#不自闭合、返回闸门包（需裁决放宽墙/改节拍）。

---

## §B（W39b）：质量修正 + ③ 补采 —— **标定未达标，B 未执行（不白烧）**

> run 根：`test_reports/f38/f38b_w39b_arms_20261126T135021Z/`。**豁免登记**：`EXEMPTION.txt`（scope=W39b ③ 补采 S3/S2k3 ≤12 case；per-case wall≤480s；approval_ref=`human-2026-11-26-w39-cui-s3-s2k3-backfill`；human_approved=true）。
> 修法（仅采集侧）：写 prompt 硬化（W39 已加）+ **每 W-turn `write_ok delta==0` 重试 ≤2 + turn 间 settle 3s**（`w39b_driver.py`）。适配器 `--human-approved --approval-ref` + wall 480。

**标定（2 case，S2 dense, wall 480）**：
| 尝试 | case | 结果 | 墙 | 空窗率 | 非空窗(≥3写) |
|---|---|---|---:|---|---|
| 1 | calA/calB | **STALL(120s 心跳)** | 277/377s | 无 replay | — |
| 2 | calA2 | **TIMEOUT(470s)** | 471s | — | — |
| 2 | calB2 | PASS | 449s | **76.9%（10/13）** | 3 |

- **门槛（empty≤30%、非空窗/case≥2 每窗≥3写）⇒ 未达标**：calB2 空窗 76.9%；calA2 超墙。
- **关键发现**：**重试反而增加空窗**——每次失败重试各自形成一个边界窗且仍 0 写；模型高频「只回文字不调 write」。prompt 硬化 + 重试在该模型/墙内**无法把空窗压到 ≤30%**。
- 两次标定均未产出可用于 V9 的合法样本（calB2 仅标定用途，且空窗超标）。

**B（补采）未执行**：0 case（质量不达标即停，避免像 W38 白烧）。**S3 V9-holdout=14、S2k3=22 未变（均<30）**。

**解除所需（呈 group lead 裁决）**：① 换采集策略（如用能稳定写工具的模型/prompt，或改窗口定义——空窗作独立类别而非丢弃）；② 或接受 S3/S2k3 在「holdout 灾点≥30」上**结构性受限**（模型 0 写普遍）并据实登记；③ 重试方案需同时增墙并降低每 turn 等待，否则 TIMEOUT/空窗双输。**本叶不改产品、不改 V9、不伪报。**

- 清理：kernel 树(37484,…)、bridge 树(12704,28844,…) 精确 kill；24814/24815 FREE；23333 未动；默认 off/S0；avail 释放后回升（标定中一度 7003 逼近 7000 软阈）。
