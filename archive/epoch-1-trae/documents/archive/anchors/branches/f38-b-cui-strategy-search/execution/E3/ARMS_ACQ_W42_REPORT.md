# ARMS_ACQ_W42_REPORT — W42-B（ext3：1 个 S3 case）

> run 根：`test_reports/f38/f38b_w42b_arms_20261126T161402Z/`。TTL env=300000（env-only，未改模块i）；W40-B 已修驱动；串行；真核+deepseek-flash+真写；产品默认 off/S0。
> **第 3 次豁免**：`EXEMPTION_ext3.txt`（scope=1 S3 case；wall≤480s；ref=human-2026-11-26-w39-cui-s3-s2k3-backfill-ext3；no_spillover）。

## 采集（1 case）

| 臂 | case | 窗 | 灾点 | step_wi | 连续 | V9-holdout | lease_expired | avail_min | 墙时 | 空窗率 | 四值 |
|---|---|---:|---:|---|---|---|---|---:|---:|---|---|
| S3 | e4a | — | — | — | — | 未计入 | False | ≥6144 | 471s(deadline) | — | **TIMEOUT** |

- e4a：turn5 `write_ok delta==0` 触发重试，叠加使 case_deadline(470s) 超时 → TIMEOUT；无 summary，**不计入**（不伪填、不写空、不压扁）。
- 器械自检：preflight PASS（avail 10864）；跑期 avail≥6144；per-turn lease_expired=False。

**S3 累积：维持 28（未达 30，差 −2）**。ext3 单例已用尽，无余槽。

## 边界

- 四值如实：TIMEOUT ≠ 产品红/绿；未产出窗口故 V9 归属无新增（冻结不重分）。
- 清理：kernel(16684)/guard(39176)/bridge(33752) 树精确 kill；24814/24815 FREE；23333 未动；默认 off/S0。
- **剩余**：S3 =28 差 −2；S3 k3 sparse 单例产出波动大（e3b PASS 314s / e3a·e4a TIMEOUT 470s）——**再补需新豁免窗口，并注意 turn5 重试叠加超时**（建议放宽单 case 墙或减 turns）。
