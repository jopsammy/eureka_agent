# F41 · G-A 组残余登记（RESIDUALS）

> owner：G-A lead（中层）。本文件只登记**未闭合 / 已处置但仍具读者风险**的事项；不替代四锚。
> 最后更新：2026-11-20（WP-2.1 波次）。关联：`GROUP_CONTRACT_WP01_WP02.md`、`test_reports/_harness/README.md` §9。

## 一、状态与归属

| # | 残余 | 状态 | 归属（谁消费） | 闭合时机 / 动作 |
|---|---|---|---|---|
| R1 | `_harness/README.md` 未登记 F41 字段/闸门 | **已闭合（本波次）** | F40 owner / 全部 MDLT 执行者 | 已在 README 补 §2 CLI、§3 证据与字段、§6.4、§7 S14–S21、§9 全节 |
| R2 | `topology.md §五`「结构上限 = 3」与全局 MIS 量纲差异 | **未闭合（非阻塞）** | 锚点 owner（主线程） | 在 `topology.md §五` 补一句「3 = 已实现批次/见证集口径，非冲突图 MIS 上界」；本组只裁定、不改 `.trae/**`。U8 脚本已标 `DIAGNOSTIC_ONLY` |
| R3 | `case_verdict = null` 的下游语义 | **未闭合（口径已文档化）** | WP-2.1 / WP-2.2 / 全部 MDLT 执行者 | 认绿须 `status==PASS 且 case_verdict in (PASS,null) 且 verdict_conflict==False`；**禁把 null 当 PASS**。已在 README §9.1 与组级契约 §三写明；下游判据落地时复核 |
| R4 | `BLOCKED(runtime)` 与 `FAIL` 退出码同为 1 | **未闭合（既有口径，按设计保留）** | 仅看 `rc` 的消费者（账本 / CI） | 区分在 `result.json.status`；README §3.5 已明示。若后续要按 rc 分流，须 F40 owner 改 `classify_exit` 并留变更档 |
| R5 | `phases.jsonl` 不属 U7 三类核心，写失败不改判定 | **未闭合（口径已登记）** | 依赖 FC1 结构判据的消费者 | 读 `result.phases`（内存同源）或 `result.phases_error`；若要升格为核心证据，须人类/主线程裁（会改变 U7 三件套口径） |
| R6 | `manifest_validation.json` 仅 per-case，无 run 级聚合文件 | **未闭合（低风险）** | WP-2.2 采纳账本 | 账本可从 `summary.manifest_validations` 读取；若需要 run 级文件，由 WP-2.2 owner 在自身写面新增，不改适配器 |
| R7 | 核心证据写失败仅有纯函数用例（S21），无磁盘故障端到端 | **未闭合（低风险）** | G-A / 独立复核 | 如需端到端，需在隔离目录做只读/满盘注入（受 §4.16 资源门约束）；未做前不得声称“已验证写失败路径” |
| R8 | gate 不校验 `evidence` 值形状（`{phase,purpose}`），只校验键集合与引用 | **已登记（有意的最小结构集）** | 契约 owner（G-B） | 契约 §一 要求 `{phase,purpose}`；本闸门按 WP-2.1 冻结校验项执行，不做超集校验（J1 只验结构最小集） |
| R9 | `hard` 闸门阻断与其他 preflight 阻断同为 exit 2 | **未闭合（低风险）** | 仅看 `rc` 的账本 / CI | 区分读 `result.json.reason`（`manifest_*` / `resource_*` / `approval_required`）；若需 rc 细分，须 F40 owner 改 `classify_exit` + 变更档 |
| R10 | gate 位于 `resolve_argv` 之前：manifest 失败会遮蔽 `script_not_found` | **已登记（有意顺序）** | 适配器消费者 | 闸门是入口条件，先于脚本解析；同案只报一个原因，属设计。若需要并列原因，须扩 `preflight.problems[]`（当前不扩） |
| R11 | `.yaml` / `.md` manifest 依赖 PyYAML | **已登记（环境耦合）** | 全部 MDLT 执行者 | 缺库 → `manifest_invalid:yaml_unavailable`；`.json` 不受影响。README §9.5 已写明 |
| R12 | 证据根复用可静默覆盖（HARD-4） | **已闭合（本波次）** | 全部 MDLT 执行者 / CI | 新增 `check_evidence_dir_policy`：非空目录 → `BLOCKED(evidence_dir_not_unique)`（exit 2、零写入、不 spawn）；`write_bytes(b"")` 改为非破坏性 touch；自测 S22/S23 |
| R13 | GN-004 R2：S16 缺独立红证 / 终字节红绿不同源 / README 口径数字不一致 | **已闭合（本波次）** | GN-004 / 主线程 | S16 独立红证 = RED_gate_final.log 的 R8（真实 adapter missing-P2 → rc=2，反事实 rc==0 抛错）；终字节两跑 = GREEN_gate_final.log（7/7）+RED_gate_final.log（8/8），meta.adapter_sha256=1b1afa4c…；README §9.6 统一口径 |
| R14 | `--allow-existing-evidence-dir` 逃生阀本身允许覆盖该目录内 `summary.json` | **已登记（有意，仅 self-test）** | 自测 harness / 人工排障 | 该阀不用于正式取证；若正式流程误用，证据仍可能被覆盖。门禁只保证默认路径不可复用 |
| R15 | 自测总墙受外部负载影响（CPU/avail 波动） | **已闭合（本波次含环境记录）** | G-A / 主线程 | 26-id 最终 = 18.298s（16:58）；同日 16:43 高负载下同一代码 46.87s。阻塞窗口采样见 RESOURCE_GATE_SAMPLES.json；55s 预算未放宽 |
| R16 | S22/S23 端到端自测 | **已闭合（本波次）** | GN-004 / 主线程 | 26-id 自测 S22/S23 全绿；独立 HARD-4 GREEN 8/8 / RED 5/5（GREEN_unique.log / RED_unique.log，同源最终自测目录） |
| R17 | `runbook_version` 硬编码常量与版本单点失真（S3） | **已闭合（本波次）** | 全部 MDLT 执行者 / 账本 | 运行期读 runbook 首行；`runbook_version_source=runbook_head`；读不到 → 回退常量 + `fallback_const` + stderr 告警（不静默）；S3 自测 26 id 全绿（18.103s） |
| R18 | `--self-test` help 仍写「S1–S13」，与 26-id 实际清单/README 不一致（S12） | **已闭合（本波次）** | GN-004 / 全部执行者 | help 改为 `S1-S23 (26 ids: S6a/b/c, S10a/b, S14-S17, S18-S21, S22/S23)`；README §2/§7 同步；自测 26 id 全绿（16.464s） |

## 二、本波次变更面（核对用）

- `test_reports/_harness/test_entry_adapter.py`：新增 `validate_mdlt_manifest` / `--mdlt-gate` / `--manifest` / S14–S17。
- `test_reports/_harness/README.md`：同步（本文件 R1）。
- `test_reports/f41/adapter/**`：本文件、红/绿 harness 与 run-scoped 证据。
- **未改**：`AGENTS.md`、`.opencode/rules/**`、`skills/**`、`public/**`、`.eureka/**`、`tasks.md`、`note.md`、`current-note.md`。
