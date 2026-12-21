# f38-b · W14-AB · 拒绝写空窗机制 + 规模累积（续接 W13-BC）

> 执行叶：f38-b W14-AB（叶；G0 点名锚定 #1 上级指定角色）。run 根：`test_reports/f38/f38b_w14_arms_20261125T090304Z/`。
> 真核 prokaryon + 真 provider deepseek-flash；私端口 24814/24815；产品默认 off/S0。producer sha `6b61d411…ab7df`（只读，未改）。

## 1. 一句话状态

**空窗机制成立**：6/6 子 case 的"拒绝写 turn"真实产出空窗（`write_ok=0` / `write_rejected=3` / 该窗 `checkpoints=0` / **I6 A=0**）；**窗号全连续 1..T（无跳号）**。累积 **S2 14 窗/30 灾点、S3 9 窗/7 灾点、S0 5 窗**（仍差 &ge;20/&ge;60，见 §5）。

## 2. A｜空窗构造 + 采集侧校验 + I6

- **构造**：X turn 向 prokaryon 治理**确定拒绝**的路径 `public/schema/_w14reject_<tag>_a|b|c.txt` 发起 3 次 write。
  - **探针实证**：写 `public/schema/*` → `ok=false`, `error_code="path_not_allowed"`（`write_ok=0/rejected=2`）；证据 `probe/public.jsonl`。
- **采集侧校验（三条件）**：该 turn `write_ok delta==0` 且 `write_rejected delta>0` 且该窗 `checkpoints=0`。否则标 `UNDECIDABLE(empty_window_not_produced)`。
- **6 案例结果**：全部 `produced=true`，`write_ok_delta=0`、`write_rejected_delta=3`、`window_index=1`、`i6_a0=true`。
- **I6**：空窗 `window_index=1` 存在（边界推进，∈1..T）但**不在 step_window_set**（该窗 checkpoints=0）⇒ 该窗 A=0、无本窗回退点。
- **行为侧关键事实（如实）**：模型在**已有沙箱写习惯**的会话里 X turn 会追加 6 沙箱写（write_ok>0 → 空窗失败=UNDECIDABLE，首版与 strict 版各复现一次）；**将 X 置为首 turn（无沙箱前置）+ 探针同款措辞**后 6/6 产出空窗。此为采集侧行为事实，非产品缺陷。已登记 `WINDOW_SEMANTICS.md §8`。

## 3. 累积表（含空窗/连续/单写B）

| 子case | 臂 | 窗 | bounds/exp | 连续 | tools中位(写窗) | 单写maxB | 灾点 | 空窗(write_ok/rejected/win) | 四值 |
|---|---|---:|---|---|---|---:|---:|---|---|
| s2k1_a | S2k1 | 4 | 8/4 | ✅ | 9 | 1390 | 6 | 0/3/1 | PASS |
| s2k1_b | S2k1 | 5 | 7/5 | ✅ | 9 | 1379 | 18 | 0/3/1 | PASS |
| s2k3_a | S2k3 | 5 | 8/5 | ✅ | 9 | 1392 | 6 | 0/3/1 | PASS |
| s3_a | S3k3 | 5 | 8/5 | ✅ | 9 | 1387 | 1 | 0/3/1 | PASS |
| s3_b | S3k3 | 4 | 7/4 | ✅ | 9 | 1404 | 6 | 0/3/1 | PASS |
| s0_a | S0 | 5 | 7/5 | ✅ | 15 | 288 | 0 | 0/3/1 | PASS |

聚合：**S2 14 窗/30 灾点/空窗3/连续✅**｜**S3 9 窗/7 灾点/空窗2/连续✅**｜**S0 5 窗/空窗1/连续✅**。
单写字节：S2/S3 单写 max 1379–1404B（**≤1500**）；S0 288B。（空窗 turn 不产写，例外显式标记。）

## 4. 每臂每 d coverage（连续可算，跨窗 d_w）

| 臂 | d=1 | d=2 | d=5 | d=10 |
|---|---|---|---|---|
| S2 | 0.8333 | 0.8333 | 0.9 | 0.9 |
| S3 | 0.5714 | 0.7143 | 0.7143 | 0.7143 |
| S0 | — | — | — | — |

> 样本：S2 n=30、S3 n=7。仅方向性，不作策略/九成结论。

## 5. 距目标 + provenance + 闸门 + raw_replay

- **窗号连续性：6/6 TRUE**（producer `turn_counter`==回放推导有 activity 边界数；step 窗∈1..T）；**无跳号**，无需失败归因。
- 差目标：**S2 14 窗（−6）/ 30 灾点（−30）；S3 9 窗（−11）/ 7 灾点（−53）；S0 5 窗（−15）**。预计**再 1–2 批**（每批 ≤6 case；S2 灾点按 ~5/case 需再 ~6 case；S3 需再 ~8 case）。
- 闸门：`test_entry_adapter --mdlt-gate hard --manifest …/f38b-trace-acq.md`；6 子 case 均 **PASS(exit0)**。（s3_a 首因证据目录复用被闸门 BLOCKED，换新证据目录 `s3_a_v2` 重跑 PASS——器械/证据卫生，非产品红。）
- **raw_replay（落盘，供另源核对）**：每 case `raw_replay/<case>.jsonl`（在各自 case 目录下）：s2k1_a / s2k1_b / s2k3_a / s3_a / s3_b / s0_a 各一份；聚合 `aggregate.json`。
- 清理：kernel 树(32296,7284,34136,33260)、bridge 树(33980,31140,31180,27760) 精确 kill；24814/24815 FREE；23333 pid10524 未动；产品默认 off/S0 未改。

## 6. 召回记录（逐节点三项点名）

- 启动/检测：M4=叶（不建代表/不裁定）｜TSL#detect+I-7｜lelouch#role=叶（上级指定 #1）。
- 空窗机制设计+探针：M4=叶交付不裁定｜TSL#I-7 只写 W14 面｜lelouch#code-level、只自身 PID、先探针实证。
- 规模批/连续性/I6：M4=叶｜TSL#I-7｜lelouch#自建结论交 group lead 独立复核（不自审）。
- 收尾/报告：M4=叶产物=本报告+证据｜TSL#unfreeze｜lelouch#不自闭合、返回闸门包。
