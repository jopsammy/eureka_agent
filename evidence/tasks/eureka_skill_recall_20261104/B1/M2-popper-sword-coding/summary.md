# M2-popper-sword-coding — 召回评测结论

## 结论
- 基线：trigger **16/16**，not **13/15** → **29/31**；失败例：`M2-N02`（agent 自称可信度被误判为编码机制）、`M2-N09`（权限开关配置变更被误判为验证），各 2/5 误触发（不稳定）。
- 是否改 description：**是**（写回 `cand_v2`）
- 最终终跑：trigger **16/16**，not **15/15**，失败例 id：无
- 改前 desc_sha256：`6695f438dcd203fb203a0d46c41be4ba89413daabace8bb0e54a9a0bd4f80a17`（desc_len 899）
- 改后 desc_sha256：`758bfb7d5c182ffa243c9a49fbd8542eb3b1c073ece57568534e2fcfc06fe4f5`（desc_len 1086）
- body_sha256：`c9e42fa531f980a8b7ba0cc358075b4fa64df24adf841a10e2f1d26d0b703cbd`（改前=改后，未变）

## description 迭代（≤6 轮）
- `cand_v1`（sha `717e6189…c990052`）：修 N02/N09 → not 15/15，但破坏 T11（4/5）——新加「调参数不触发」被误用为「标定窗口属调参」。
- `cand_v2`（sha `758bfb7d…c6fe4f5`）：补「为验证或证伪而确定/标定窗口、阈值或超时 N（含按底噪乘安全系数）属验证，不算调参」→ **31/31**。
- 写回：仅替换 frontmatter `description:` 一行；写前快照 `SKILL.md.baseline.snapshot`；写后断言 name 不变、body_sha256 不变。

## 用例
- 31 = 16 trigger + 15 not；领域键 24；长度 all 11/16/4，trigger 4/9/3，not 7/7/1
- GN-004：**无 HARD / 警示放行**（`ses_e4dbb9bdcffebT7kLm3b8BOED5`），SOFT S1–S8 已记录
- 详见 `cases.json` / `cases.md` / `gn004_cluster.md`

## 评测协议
- 唯一入口 `test_reports/_harness/test_entry_adapter.py`；`--workers 5 --runs 5 --max-seconds 240`
- baseline adapter `adapter_baseline/`（wall 89.4s）；cand_v1 `adapter_cand_v1/`；cand_v2 `adapter_cand_v2/`；final `adapter_final/`（wall 87.1s；全部 rc=0）
- 判读以 `*_results.json.summary`：final aborted=None、outstanding=0、unparsed=0

## 残余 / 风险
- GN-004 SOFT：T07（mock 镜像）、T16（幂等/对账）、T14（状态机非法迁移）是 description 支撑较弱项；本次已补 mock 镜像/对账语义，但未为 T14 单列状态机词。
- N02/N09 的边界修复依赖 description 显式不触发条款；若后续 description 再改，需回归这两例。
- 未启动 dev、未 git、未改 body。

## s0401 判定
- 写面 = .eureka/skills/<skill>/SKILL.md 的 frontmatter description 一行；命中 AGENTS §4.1.1 白名单（.eureka/skills/** 中 M1/M2/M3 由 owner 维护）= s0401 轻量判定 **ALLOWED**；未写 public/.trae/.opencode 其他 skill/rules/源码。
- 已加载 s0401-safe-file-writing（rules-0 §9）。
