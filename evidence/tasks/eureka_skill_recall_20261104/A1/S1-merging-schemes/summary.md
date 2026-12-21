# Summary — S1-merging-schemes（A1 叶）

## 结论
- 基线（当前 description，sha `96b53cd9…`）：**trigger 16/16，not 15/15 = 31/31，failed=[]**。
- **无需改 description，保留原文**（SPEC §1 基线全过路径）。终跑复跑仍 **16/16 + 15/15**。
- 是否改 description：**否**（body 与 description 均未动）。

## 指纹（改前 = 改后，未改）
| 项 | 值 |
|---|---|
| desc_len | 210 |
| desc_sha256 | `96b53cd93f55bef255ee8d6242c30b2b57ef5f79a44040d60b4012178403a37c` |
| body_sha256 | `a3f814e3f5a312a1a950590927208a83f6607f688256c7bc0d0f3f8b42c22299` |

## 用例
- 31 例，16 trigger / 15 not；长度桶 trigger short3/medium11/long2，not short6/medium8/long1。
- 覆盖：最终定稿、逐条取舍、共识分析、冲突裁决/硬阻断（t09/t03/t16 跨长度）、冲突清单、集群/TSL（t11）、执行编排+质量不足（t15）、部分合并（t12）；not 覆盖生成(S1-gen)/S0/单方案执行/单方案审查/纯对比不拍板/写 ADR/关键词陷阱（文档合并/格式化/合同合并）等。
- GN-004：第 1 轮 HARD=2 → 修改 → 第 2 轮 HARD=0/SOFT=9 警示放行。详见 `gn004_cluster.md`。

## 证据
- `cases.json` / `cases.md` / `gn004_cluster.md`
- 基线：`baseline_desc.txt` / `baseline_results.json` / `baseline_fingerprint.json` / `adapter_baseline/`
- 终跑（同描述复跑）：`final_desc.txt`（=baseline）/ `final_results.json` / `final_fingerprint.json`（=baseline）/ `adapter_final/`

## 残余/风险
- 第 2 轮 SOFT 9 条未处理（t14 复述、not 缺下游词单方案例、t05/t10 同模板等），不影响本轮 31/31。
- temp=0 下仍有轻微边界抖动可能；本轮基线与终跑两次均 31/31。
