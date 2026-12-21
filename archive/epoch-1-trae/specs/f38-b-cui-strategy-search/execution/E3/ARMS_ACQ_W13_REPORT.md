# f38-b · W13-BC · 读-only 硬化 + 规模批1（续接 W13-A）

> 执行叶：f38-b W13-BC（叶；G0 点名锚定 #1 上级指定角色）。run 根：`test_reports/f38/f38b_w13_arms_20261125T083048Z/`。
> 真核 prokaryon + 真 provider deepseek-flash；私端口 24814/24815；产品默认 off/S0。producer sha `6b61d411…ab7df`（W13-A 修复后，未改）。

## 1. 一句话状态

**本批 6 子 case 全部执行**；**每会话窗号连续 1..T（无 `{1,3,5}` 跳号）→ W13-A 修复在真实多回合+读-only 重试下成立**。**读-only 硬化：6/6 会话读-only turn 不可用（deepseek-flash 两次尝试仍写，reads=0）**，如实记；累积 **S2 14 窗/22 灾点、S3 10 窗/3 灾点、S0 5 窗**（远低于 &ge;20/&ge;60，见 §4）。

## 2. 读-only 硬化（B）

- prompt 硬化：`第2轮（读-only 硬化）：本条回复内只并行 6 个 read 读取下列文件；严禁任何 write/edit/bash/其他工具，不得创建/修改/写入任何文件`。
- 采集侧校验：该 turn `write_ok` delta==0 且 `bash` delta==0 且 reads>0 才算成功。
- 每 case 最多 2 次尝试（initial + 1 重试，≤2）。
- **结果（6 会话）**：成功 **0**｜需重试的 turn **6**（每个会话的读-only turn 都触发了重试）｜**不可用 6**（重试后仍写，标记该 turn 不可用于读-only 场景，未伪造）。
- 证据：各 case `arm_step_summary.json.read_only` + `turn_info`（R turn attempts=2, read_only_ok=false）。（如 `s2k1_a`：attempt1/2 均 `delta_writes=6, reads=0`。）

## 3. 累积表（C；臂×子case×窗×tools中位×成功写×灾点×窗号连续）

| 子case | 臂 | 窗(counter) | bounds/expected | 窗号连续 | tools中位(写窗) | 成功写/窗(max) | 灾点 | 读-only | 四值 |
|---|---|---:|---|---|---|---:|---:|---|---|
| s2k1_a | S2 k1 | 4 | 6/4 | ✅ | 12 | 12 | 12 | 不可用 | PASS |
| s2k1_b | S2 k1 | 5 | 5/5 | ✅ | 6 | 6 | 6 | 不可用 | PASS |
| s2k3_a | S2 k3 | 5 | 6/5 | ✅ | 18 | 12 | 4 | 不可用 | PASS |
| s3_a | S3 k3 | 5 | 7/5 | ✅ | 12 | 6 | 3 | 不可用 | PASS |
| s3_b | S3 k3 | 5 | 6/5 | ✅ | 6 | 6 | 0 | 不可用 | PASS |
| s0_a | S0 | 5 | 7/5 | ✅ | 18 | 6 | 0 | 不可用 | PASS |

聚合：**S2 14 窗/22 灾点/连续✅**｜**S3 10 窗/3 灾点/连续✅**｜**S0 5 窗/0 灾点/连续✅**。
bytes_logical（单次非累计）：单写 checkpoints ~1512–1599B（**略高于 1500 目标**，如实）；S2 k3 checkpoint ~4702–4725B（= 3 写合计，k=3 语义）；s3_b 无 step（写未产 checkpoint）。
> 窗号连续性判据：producer `turn_counter` == 回放推导"有 activity 的边界数"（`expected`），且 step 窗 &isin; 1..T。6/6 True。

## 4. 距目标差距

| 臂 | 本批窗 | 目标≥20 | 差 | 本批灾点 | 目标≥60 | 差 |
|---|---:|---:|---:|---:|---:|---:|
| S2(k1+k3) | 14 | 20 | −6 | 22 | 60 | −38 |
| S3(k3) | 10 | 20 | −10 | 3 | 60 | −57 |
| S0 | 5 | 20 | −15 | 0 | — | — |

## 5. 每臂每 d coverage（窗号连续⇒可算；跨窗 d_w，同 session）

| 臂 | d=1 | d=2 | d=5 | d=10 |
|---|---|---|---|---|
| S2 | 0.7727 | 0.7727 | 0.8636 | 0.8636 |
| S3 | 0.6667 | 0.6667 | 0.6667 | 0.6667 |
| S0 | — | — | — | — |

> 样本小（S2 n=22、S3 n=3），仅方向性，不作策略/九成结论。

## 6. Provenance + 闸门 + raw_replay

- 闸门（披露）：`test_entry_adapter.py --mdlt-gate hard --manifest .../f38b-trace-acq.md`（非 off）；6 子 case adapter 均 **PASS(exit0)**（s2k1_a 首次因 raw_replay 目录未建崩溃=器械问题，修后复跑 PASS）。
- producer sha `6b61d41101dcff4ff86f26c9a44b926c57d10a6f5c170cc23792f7b7208ab7df`（未改）。
- **raw_replay 落盘（供窗号另源核对）**：每 case `raw_replay/<case>.jsonl`，即
  `s2k1_a/raw_replay/s2k1_a.jsonl`、`s2k1_b/raw_replay/s2k1_b.jsonl`、`s2k3_a/raw_replay/s2k3_a.jsonl`、`s3_a/raw_replay/s3_a.jsonl`、`s3_b/raw_replay/s3_b.jsonl`、`s0_a/raw_replay/s0_a.jsonl`。
- 聚合：`aggregate.json`。
- **窗号跳号：本批 0 例**（6/6 连续）；故无需失败归因，W13-A 修复在现场复验通过（含读-only 重试产生的额外边界，counter 仍==expected，无二次推进）。
- 清理：kernel 树(29864,32356,8476,30052)、bridge 树(27944,12100,15716,33188) 精确 kill；24814/24815 FREE；23333 pid10524 未动；产品默认 off/S0 未改。

## 7. 关键发现（诚实）

1. **W13-A 修复现场成立**：真实多回合（含读-only 重试多边界）6/6 窗号连续，无跳号。
2. **读-only turn 在 deepseek-flash 上不可得**：硬化 prompt + 重试后仍写；**本批无成功读-only 窗（A=0 异构窗缺）**。需主线程裁决：或换更强约束/模型，或放弃"读-only"要求、改由多写窗提供异构。
3. **单写字节略超 1500**（~1512–1599），k=3 checkpoint ~4700（3 写合计）；如需严格 1200–1500/写 需调 content 尺寸。
4. **规模远未达**：S2 差 −6 窗/−38 灾点；S3 差 −10/−57；需再 1–2 批（每批 ≤6 case）。

## 8. 召回记录（逐节点三项点名）

- 启动/检测：M4=叶（不建代表/不裁定）｜TSL#detect+I-7｜lelouch#role=叶（上级指定 #1）。
- 读-only 硬化+采集：M4=叶交付不裁定｜TSL#I-7 只写 W13-BC 面｜lelouch#code-level、只自身 PID、单 case≤5min。
- 规模批/连续性判定：M4=叶｜TSL#I-7｜lelouch#自建结论交 group lead 独立复核（不自审）。
- 收尾/报告：M4=叶产物=本报告+证据｜TSL#unfreeze｜lelouch#不自闭合、返回闸门包。
