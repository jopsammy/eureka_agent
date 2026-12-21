# G-ROUND-GO（E0c，v2 · A0 工具意图修复后）：**true**

```text
E0c-VERDICT (M1–M4) = met         （可认证；timing_gate primary_ok=true；未改）
E0c-SEM             = pass        （v3：A0 不再在 p0/p3 调工具；p2 真实触发；honesty 全 true；偏离已登记）
AEP                 = pass        （AEP-1..5 + scale/migration/oom/split_brain 全 PASS，fixed/adaptive）

G-ROUND-GO(E0c) = true  → 启动 F0；进入 G-V3-a
```

> v1（`G_ROUND_GO_E0C.md`）为 false（SEM partial）；**本文件为 v2，追加不覆盖**。v1→v2 的唯一变化 = A0 工具意图硬门修复（`tool_intent`）+ SEM 重跑。

## 前置事实（不变）
- 模型纪律：real 仅 `deepseek-flash`（baseline log 20 行 / A0 assistant 120/120、post 123/123；`deepseek-v4-pro` 在 `run_e0c` 命中 0）
- N=20 实测；N=50 BLOCKED、N=100 OVERRUN_REQUEST（未跑、未降 N）
- 旧 E0（not_met）/E0b（met）verdict 未改
- V2 五候选 schema 已备，未写 `public/`、未提交

## 本轮不做
- 不宣称「新核可替代旧核」（V6 未到）；不宣称 8GB/100；不改 M2 口径（仍提案）。
