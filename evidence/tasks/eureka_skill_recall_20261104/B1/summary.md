# 召回簇 B1 — 叶汇总（M1 / M2 / M3）

> 本文件为叶内汇总；各 skill 的完整证据见各自子目录。

| skill | 基线 trig | 基线 not | 改 desc | 最终 trig | 最终 not | 失败例 | GN-004 | 结论 |
|---|---|---|---|---|---|---|---|---|
| M1-popper-sword | 16/16 | 15/15 | 否 | 16/16 | 15/15 | 无 | `ses_e4dc13396ffe4JpfInBFWoUj3P`（第2轮无HARD） | 31/31 |
| M2-popper-sword-coding | 16/16 | 13/15 | 是（cand_v2） | 16/16 | 15/15 | 无 | `ses_e4dbb9bdcffebT7kLm3b8BOED5`（无HARD） | 31/31 |
| M3-popper-sword-agent | 16/16 | 13/15 | 是（cand_v2） | 16/16 | 15/15 | 无 | `ses_e4dafb3fdffeYLE9FiFtb0GhUz`（无HARD） | 31/31 |

## description 指纹
- M1：`3348689464357a4c…` → 未改；body `723fabb2e18fa6aa…`
- M2：`6695f438dcd203fb…` → `758bfb7d5c182ffa…`（1086）；body `c9e42fa531f980a8…`（未变）
- M3：`1433088fe7a0ce1f…` → `1a084979a27017a0…`（1209）；body `f8a02a9aac5e227f…`（未变）

## GN-004 轮次
- M1：第1轮有 HARD（`ses_e4dc32cc3ffeuTJTSQ6uWJUIyM`）→ 修用例；第2轮完整重审无 HARD。
- M2、M3：一次审查即无 HARD（警示放行，SOFT 记录）。

## 协议
- 唯一入口 `test_reports/_harness/test_entry_adapter.py`；每阶段 `--workers 5 --runs 5 --max-seconds 240`；adapter whole ≤300s（`--approved-overrun --approval-ref eureka-skill-recall-20261104`）。
- 判读以各 `*_results.json.summary`：全部 aborted=None / outstanding=0 / unparsed=0。
- 未启动 dev、未 git、未打印 key；仅改 `.eureka/skills/{M2,M3}/SKILL.md` 的 frontmatter description 一行，body_sha256 已证不变。
- s0401：`.eureka/skills/**` 白名单 = 轻量 **ALLOWED**。
