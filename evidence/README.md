# evidence 分层与取舍（W3c 二次瘦身）

本目录只保留最小证据性资料；体积较大的 raw 运行数据、日志、样本、快照、缓存与依赖目录已外置。

- 外置根：`D:\eureka_agent_archive_20261222\external\evidence-raw-extra\`（保持相对 `evidence/` 的路径）。
- 移动清单：`D:\eureka_agent_archive_20261222\manifests\W3c_evidence_raw_extra_manifest.jsonl`。
- 汇总：`D:\eureka_agent_archive_20261222\manifests\W3c_evidence_raw_extra_summary.json`。
- 本次移动：217,811 文件 / 约 2653.8 MB；`evidence/` 瘦身后约 356.2 MB、26,855 文件（含本 README，2026-12-22）。
- 保留：`.md`（单文件 ≤5MB）、`.html`（<3MB）、`.csv`、`.svg`、`.yaml/.yml`；`README*`/`REPORT*`/`SUMMARY*`/`GATE*`/`verdict*`/`DECISION*`/`*_SUMMARY.json`/`final_verify/**`（<2MB）；任务根及一级子目录下的小脚本 `.py`（<500KB）。
- 外置：`node_modules`/`userdata*`/`cache*`/`logs`/`baselines`/`snapshots`/`runs`/`frames*`/`shots`/`raw*` 等 raw 大目录；`.png/.jpg/.db/.db-wal/.log` 等重型扩展；逐 run 的小 `.json/.jsonl/.txt` 与深层 `.py`；单文件 >5MB。
- 原样保留（未动）：`reports/`、`incidents/`、`ops/`、`mdlt/`、`T75/`、`T9N/`、`research/`、`performance/perf_resp_20261130`（及 `perf_resp_20261201`/`prewarm_opt`/`longrun_soak`）、`kernel/f701_eureka_prokaryon/archive/E2B_20261111`。
- 说明：若严格保留所有 <1MB 的小 `.json/.jsonl/.txt` 与 <500KB 的深层 `.py`，`evidence/` 仍在 1.4GB 量级；为接近约 350MB 目标，二次瘦身优先保留报告/汇总/判据/浅层脚本与小样本，逐 run 数据外置。
