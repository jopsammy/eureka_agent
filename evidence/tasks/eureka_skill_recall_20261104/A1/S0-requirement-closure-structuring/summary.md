# Summary — S0-requirement-closure-structuring（A1 叶）

## 结论
- 基线（当前 description，sha `203a4202…`）：**trigger 16/16，not 9/15**（失败：s0-n04、n05、n07、n08、n09、n10）。未达 31/31。
- 1 轮候选（cand_v1，追加边界排除句）后写回，终跑：**trigger 16/16，not 15/15 = 31/31，failed=[]**。
- 是否改 description：**是**（cand_v1 写回）。仅改 frontmatter description 一行，body 未动。

## 指纹
| 项 | 改前 | 改后 |
|---|---|---|
| desc_len | 232 | 407 |
| desc_sha256 | `203a4202a44603c354bdd2acda02434e60cc9741a172b84cf6705217e7b6ab09` | `46fb1293ba5b7d99669a6b5986c30ae77ef2a7c3455a183cf0567814018bd322` |
| body_sha256 | `dd91b3b6231e7b1bde045a1432d9d90b5e107912260e1ff9d34c4e31df0e4606` | 同（**未变**） |

## 用例
- 31 例，16 trigger / 15 not；长度桶 trigger short2/medium12/long2，not short8/medium5/long2；含 3 条隐式推进 trigger 与集群升级层（入口闭合门/跨簇漂移）。
- GN-004：第 1 轮 HARD=2 → 修改 → 第 2 轮 HARD=0/ SOFT=5 警示放行。详见 `gn004_cluster.md`。

## 改动理由（cand_v1）
追加边界排除：需求已明确/完整/可直接执行不调用；格式排版、把已清晰需求写成摘要表、单点核对不在范围；多方案生成/方案融合、稳定 Mock、契约下游适配、已闭合需求的模块拆分/DAG 编排、AGENTS.md 规则生成各自走对应 Skill。直接命中基线 over-trigger 的 n04/n05/n07/n08/n09/n10，且不覆盖任何 trigger 场景。

## 证据
- `cases.json` / `cases.md`
- `gn004_cluster.md`
- 基线：`baseline_desc.txt` / `baseline_results.json` / `baseline_fingerprint.json` / `adapter_baseline/`
- 候选：`cand_v1.txt` / `cand_v1_results.json` / `adapter_cand_v1/`
- 终跑：`final_desc.txt` / `final_results.json` / `final_fingerprint.json` / `adapter_final/`

## 残余/风险
- 第 2 轮 SOFT 未全部处理（t15 jargon、implicit 组句法、n05 reason 口径等），不影响本轮 31/31。
- temp=0 下模型仍有轻微边界抖动可能；本轮终跑 31/31 为一次全绿证据。
