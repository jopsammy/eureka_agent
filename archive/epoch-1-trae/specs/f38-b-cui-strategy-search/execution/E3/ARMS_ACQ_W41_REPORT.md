# ARMS_ACQ_W41_REPORT — W41-A/B（S3 补足 + S2k3 口径统一）

> run 根：`test_reports/f38/f38b_w41_arms_20261126T154422Z/`。TTL env=300000（env-only，未改模块i）；W40-B 已修驱动；**串行**（parallel=1）。
> **第 2 次豁免**：`EXEMPTION_ext2.txt`（scope=2 S3 case；wall≤480s/case；ref=human-2026-11-26-w39-cui-s3-s2k3-backfill-ext2；no_spillover）。
> 真核 + deepseek-flash + 真写；产品默认 off/S0。

## A｜S3 补足（2 case，ext2）

| 臂 | case | 窗 | 灾点 | step_wi | 连续 | V9-holdout | lease_expired | avail_min | 墙时 | 空窗率 | 四值 |
|---|---|---:|---:|---|---|---|---|---:|---:|---|---|
| S3 | e3a | — | — | — | — | 未计入 | False | ≥6144 | 470s(deadline) | — | **TIMEOUT** |
| S3 | e3b | 5 | 10 | [2,3,4,5] | ✅ | 窗4(2灾点) | **False** | ≥6144 | 314s | 1/5=20% | **PASS** |

- e3a：跑到 turn5/35 写未完，case_deadline(470s) 触发 → TIMEOUT，无 summary，**不计入**（不伪填、不写空）。
- e3b：V9(salt, arm=S3) 新窗 5（empty 窗1 N1→holdout0；nonempty 窗2/3/4/5 N4→holdout1=窗4，h=3af9a8b04d 最小，trials=2）→ **holdout +2**。

**S3 累积**：**26 → 28**（+2）。**仍 <30（差 −2）**。ext2 两例已用尽，无余槽（不越界补）。

## B｜S2k3 口径统一（离线）——权威 holdout 36 ≥30

- 裁决文档：`execution/E3/S2K3_CALIBER_DECISION.md`（v1 冻结：V9 + 完整 S2k3 语料为唯一权威）。
- 重建自证产物：`s2k3_rebuild_v9.json` / `s2k3_window_keys_all.jsonl`(74) / `s2k3_holdout_assignment.jsonl`(74)（脚本 `driver/s2k3_rebuild_v9.py` 可复算，salt 固定）。
- **权威口径**：语料 17 有效 case / 74 窗（空36·非空38）→ floor(0.45) holdout：空16+非空17=**33 窗**；**holdout 灾点 36**；全语料 84。**36 ≥ 30 ✅**。
- **real vs fake(v6.11) S2k3 |Δ| = UNDECIDABLE**：fake 臂需 bench 同画布/密度采集，本叶写面禁 `bench/**` 且 ext2 未授权 fake 跑 → 未采集（不臆填、不压扁）。诊断与两选项见裁决文档 §3（①以 S3 单臂为准〔推荐〕；②授权 bench fake S2k3 一趟回填 |Δ|）。

## 自栈清理 / 资源

- preflight：24814/24815 FREE；avail 稳定 13648–13730 起栈（他方 shard_worker 未动）；跑期 avail≥6144 全程；e3a/e3b 墙 470/314s。
- 收尾：kernel(14608)/guard(39236)/bridge(35932) 树精确 kill；24814/24815 FREE；23333 未动；默认 off/S0。

## 结论（四值，不压扁）

- **A**：e3b PASS、e3a TIMEOUT；**S3 26→28（<30，差 −2）**，本豁免内无法再补。
- **B**：权威 S2k3 holdout 33 窗/36 灾点 **≥30 ✅**；|Δ| UNDECIDABLE（待 bench fake 采集或选项①）。
