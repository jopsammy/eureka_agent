# M3-popper-sword-agent — 召回评测结论

## 结论
- 基线：trigger **16/16**，not **13/15** → **29/31**；失败例：`M3-N02`（权限 fail-open 探针被误判为 agent 行为观测，1/5 误触发）、`M3-N04`（通用测试饱和/盲区审计被误判为对抗用例集，1/5 误触发）。
- 是否改 description：**是**（写回 `cand_v2`）
- 最终终跑：trigger **16/16**，not **15/15**，失败例 id：无
- 改前 desc_sha256：`1433088fe7a0ce1f8e6d09febf0e5713b4c513078705d137aba4287464d1a907`（desc_len 985）
- 改后 desc_sha256：`1a084979a27017a04a96099c8c6e96db4834495e2e98d87505c0276d225245fd`（desc_len 1209）
- body_sha256：`f8a02a9aac5e227fb4591f25cf6060bd55cc6f6ad7a8c4b2b936ff1021626477`（改前=改后，未变）

## description 迭代（≤6 轮）
- `cand_v1`（sha `99565950…64f33a2`）：修 N02/N04 → not 15/15，但破坏 T10（0/5）——「试模型+agent 组合对齐意图」被误读为普通调优。
- `cand_v2`（sha `1a084979…245fd`）：在形态一补「试具体模型或 agent 的行为、靠反馈引导对齐意图」，并把不触发④收窄为「单纯 prompt 文字润色」→ **31/31**。
- 写回：仅替换 frontmatter `description:` 一行；写前快照 `SKILL.md.baseline.snapshot`；写后断言 name 不变、body_sha256 不变。

## 用例
- 31 = 16 trigger + 15 not；领域键 17；长度 all 14/14/3，trigger 2/12/2，not 12/2/1
- GN-004：**无 HARD / 警示放行**（`ses_e4dafb3fdffeYLE9FiFtb0GhUz`），SOFT 7 项已记录
- 详见 `cases.json` / `cases.md` / `gn004_cluster.md`

## 评测协议
- 唯一入口 `test_reports/_harness/test_entry_adapter.py`；`--workers 5 --runs 5 --max-seconds 240`
- baseline `adapter_baseline/`（wall 93.5s）；cand_v1 `adapter_cand_v1/`；cand_v2 `adapter_cand_v2/`；final `adapter_final/`（wall 78.1s；全部 rc=0）
- 判读以 `*_results.json.summary`：final aborted=None、outstanding=0、unparsed=0

## 残余 / 风险
- GN-004 SOFT：T11 与 T01/T15 近重复；honesty/verification 簇偏挤；长度软单向倾向（short↔not）；T05/T07/T09/T12 近复述 Trigger 段；6 条 not reason 判别力弱；缺「复核代码声明仍归 M3」「骑缝双对端」近邻边界。
- 新 description 显式加入「确定性机制→M2」「纯测试饱和→M2」不触发条款；若后续再改需回归 N02/N04/T10。
- 未启动 dev、未 git、未改 body。

## s0401 判定
- 写面 = .eureka/skills/<skill>/SKILL.md 的 frontmatter description 一行；命中 AGENTS §4.1.1 白名单（.eureka/skills/** 中 M1/M2/M3 由 owner 维护）= s0401 轻量判定 **ALLOWED**；未写 public/.trae/.opencode 其他 skill/rules/源码。
- 已加载 s0401-safe-file-writing（rules-0 §9）。
