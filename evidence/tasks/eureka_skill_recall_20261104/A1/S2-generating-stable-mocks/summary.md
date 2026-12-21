# Summary — S2-generating-stable-mocks（A1 叶）

## 结论
- 基线（当前 description，sha `a81b0276…`）：**trigger 16/16，not 15/15 = 31/31，failed=[]**。
- **无需改 description，保留原文**（SPEC §1 基线全过路径）。终跑复跑仍 **16/16 + 15/15**。
- 是否改 description：**否**（body 与 description 均未动）。

## 指纹（改前 = 改后，未改）
| 项 | 值 |
|---|---|
| desc_len | 153 |
| desc_sha256 | `a81b0276762a7124b446ada6211d113511ddb166fc0b41af5adb9cfa552f4efb` |
| body_sha256 | `fb599523361680d213e9afe6d846b0a62c6ba2884eabf3c897981b47a46c47ca` |

## 用例
- 31 例，16 trigger / 15 not；长度桶 trigger short5/medium9/long2，not short8/medium6/long1。
- 决策点多样：D1 未就绪并行（t01/t02/t15）、D2 避免漂移（t03/t16）、D3 预生成（t04）、D4 稳定可替换支点（t05）、D5 桩/仿真（t06/t07/t14）、D6 陈述式困境（t08/t09）、D7 切换边界（t10）、D8 契约测试固定响应（t11/t12）、D10 共享消费方（t13）。
- 词法：trigger 仅 t04 含「Mock」；替身/假数据/桩/仿真/固定返回/纯描述分散；not 有 8 例带关键词（含组合词面 n07/n11/n15）。
- GN-004：第 1 轮 HARD=2 → 重构 → 第 2 轮 HARD=0/SOFT=3 警示放行。详见 `gn004_cluster.md`。

## 证据
- `cases.json` / `cases.md` / `gn004_cluster.md`
- 基线：`baseline_desc.txt` / `baseline_results.json` / `baseline_fingerprint.json` / `adapter_baseline/`
- 终跑（同描述复跑）：`final_desc.txt`（=baseline）/ `final_results.json` / `final_fingerprint.json`（=baseline）/ `adapter_final/`

## 残余/风险
- 第 2 轮 SOFT（近重复 t07/t14 等、t15 词法残留、无 decision_point 字段）未处理，不影响本轮 31/31。
- temp=0 下仍有轻微边界抖动；本轮基线与终跑两次均 31/31。
