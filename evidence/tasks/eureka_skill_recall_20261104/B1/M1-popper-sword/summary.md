# M1-popper-sword — 召回评测结论

## 结论
- 基线：trigger **16/16**，not **15/15** → **31/31**
- 是否改 description：**否**（基线全过，按 SPEC §1 记录「无需改 description」并保留原文）
- 最终（确认复跑）：trigger **16/16**，not **15/15**，失败例 id：无
- 改前 desc_sha256：`3348689464357a4cf49b5a81bbc1be8606c176d0bf11ce123605fcdb8b4e383c`（desc_len 533）
- 改后 desc_sha256：同上（未改）
- body_sha256：`723fabb2e18fa6aa973d75a13b9cc3bb6fb8357a8ab7fcf4de068c7360f7ad6d`（未变）

## 用例
- 31 = 16 trigger + 15 not；领域键 25；长度 short 14 / medium 14 / long 3
- GN-004：第 1 轮有 HARD（`ses_e4dc32cc3ffeuTJTSQ6uWJUIyM`）→ 修用例；第 2 轮完整重审 **无 HARD / 警示放行**（`ses_e4dc13396ffe4JpfInBFWoUj3P`）
- 详见 `cases.json` / `cases.md` / `gn004_cluster.md`

## 评测协议
- 唯一入口：`test_reports/_harness/test_entry_adapter.py`
- `eval_trigger.py --workers 5 --runs 5 --max-seconds 240`
- 基线 adapter：`adapter_baseline/`（wall 85.3s，PASS，rc=0）
- 终跑 adapter：`adapter_final/`（wall 85.8s，PASS，rc=0）
- 判读以 `baseline_results.json.summary` / `final_results.json.summary` 为准：aborted=None、outstanding=0、unparsed=0

## 残余 / 风险
- GN-004 SOFT（放行）：S1 not 侧缺同词汇硬负例；S6 fail-open / 显式失败关闭无专例；S7 M1↔M2/M3 分工边界零用例；S2/S3/S4/S5/S8 为质量改进项。
- 因此 31/31 主要由语义判别通过，但词法残余可能使结论偏乐观；未放宽判据。
- 未启动 dev、未 git、未改 body。

## s0401 判定
- 写面 = .eureka/skills/<skill>/SKILL.md 的 frontmatter description 一行；命中 AGENTS §4.1.1 白名单（.eureka/skills/** 中 M1/M2/M3 由 owner 维护）= s0401 轻量判定 **ALLOWED**；未写 public/.trae/.opencode 其他 skill/rules/源码。
- 已加载 s0401-safe-file-writing（rules-0 §9）。
