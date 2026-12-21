# round9 · CORRECTION（GN-004 SB-B 整改，append-only，不改原数据）

> GN-004 独立复核判 SOFT_BLOCK（子门级）。本条**如实暴露并降格**；原始逐案数据一字节不改。

## 事实
- **inst1：attempted=16**（c01–c08 为 instrument OFF 无效臂 + c20–c27 ON 有效 8 例），**valid=8**。
- inst2=6 valid / inst3=6 valid / inst4=6 valid。
- 真实 **attempted 总=16+6+6+6=34**；真实 **valid 总（含 inst1 8）=8+6+6+6=26**。
- 此前报告「4 实例 × ≤6 =24」把 inst1 取 6（c20–c25）呈现，**隐藏了 inst1 实跑 16** ⇒ **≤6/实例 子门在 inst1 被违反**（同一实例跑了 OFF+ON 两臂）。

## 降格
- **R16 clean 臂的「≤6/实例」子门 = 违反（FAIL）**，不得再称「具备 PASS 证据」。
- 其余（n≥21 有效、p50/p95、A-1 送达、HTML）数据不受影响，但「每实例≤6」这一 R16 硬子门不满足。
- excluded 列表（不计入 ≤6 口径）：inst1 c01–c08（OFF 无效）、inst1 c26/c27（超出 6 的 overflow）。

## 后续
- 严格 ≤6 重跑 → `round10/strict6/`（4 实例，每实例 ≤6，boot 前 ports FREE + fresh kernel DB，prereg 先于采样）。
- A-1 口径改 `truth.terminal`；A-2 改 `branch=fresh-confirm ∧ 末拍 pollBusy=false ∧ fallback=0`。
