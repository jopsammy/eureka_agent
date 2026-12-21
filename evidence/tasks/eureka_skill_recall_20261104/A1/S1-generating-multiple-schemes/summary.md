# Summary — S1-generating-multiple-schemes（A1 叶）

## 结论
- 基线（当前 description，sha `52b26f3f…`）：**trigger 15/16，not 15/15**（失败：s1g-t13）。
- 1 轮候选（cand_v1，追加「已定方向但需复审替代路线」正向句 + 执行/合并排除句）后写回，终跑：**trigger 16/16，not 15/15 = 31/31，failed=[]**。
- 是否改 description：**是**（cand_v1 写回）。仅改 frontmatter description 一行，body 未动。

## 指纹
| 项 | 改前 | 改后 |
|---|---|---|
| desc_len | 231 | 304 |
| desc_sha256 | `52b26f3fa192542dd5f585fcde4740f572a51050ad60a88d28dbceadd6e311d1` | `78bc7c1e7da5229f56cbda86e85fe07eb11d31ee2a867f05239fa6e8e720c1f7` |
| body_sha256 | `552625db3470aa84e452d5b381d4ffebede02536741015f89d0099eb2fe7fa97` | 同（**未变**） |

## 用例
- 31 例，16 trigger / 15 not；长度桶 trigger short4/medium10/long2，not short10/medium4/long1。
- 覆盖：路线对比、保守/平衡/激进、避免过早收敛（t03/t09）、post-S0（t06）、临近拍板单方案（t08）、两选一（t12）、已定方案复审（t13）、意图风暴（t10）。
- 词法可判性：`各∨几∨看看` ≈71%、R10 ≈52%（均 ≤80%）。
- GN-004：3 轮，HARD 2→1→0，最终 SOFT=3 警示放行。详见 `gn004_cluster.md`。

## 改动理由（cand_v1）
基线唯一失败 t13（已定方案、想再确认更稳妥替代）属 description「对不同路径做取舍与审查」语义，但描述未显式覆盖「已定方向复审替代」。候选追加该正向场景，并以「照已定方案执行、或多份方案合并定稿不调用」守住 n01/n03/n04 负例；31/31 且 not 保持 15/15。

## 证据
- `cases.json` / `cases.md` / `gn004_cluster.md`
- 基线：`baseline_desc.txt` / `baseline_results.json` / `baseline_fingerprint.json` / `adapter_baseline/`
- 候选：`cand_v1.txt` / `cand_v1_results.json` / `adapter_cand_v1/`
- 终跑：`final_desc.txt` / `final_results.json` / `final_fingerprint.json` / `adapter_final/`

## 残余/风险
- 第 3 轮 SOFT（长度代理信号 74.2%、`看看` 无同表面负例、集群升级语境未覆盖）未处理，不影响 31/31。
- SKILL 闭合信号「≥3 条」而 t12/t14 只要求两方向，属边界可辩护；若后续收紧「≥3」口径需复核这两条。
