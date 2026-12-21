# G-ROUND-GO（E0 / run_0）：**false**（F0 不启动）

> 判定时间：2026-11-10 · 依据：`run_0/verdict.json` + `run_0/semantics/E0_SEM_BLOCKED.md` + `run_0/threshold_manifest.secondary_aep.MISSING.md`

```text
G-ROUND-GO = (verdict.result == "met") ∧ (E0-SEM == "pass") ∧ (AEP gate == "pass")

verdict.result      = not_met      → 条件① 不成立（M2 未达标）
E0-SEM              = BLOCKED      → 条件② 不成立（fake provider；语义不可比）
AEP gate (FC-26 实验轴) = MISSING   → 条件③ 不成立（secondary_aep 无法派生）

G-ROUND-GO = false
```

## 后果（按 spec §3.4 / §十八）
- **不启动 F0**（不得先归因后补判；不得以「已知道原因」为由跳过 gate）。
- 走 **修复重跑** 路径：`A0-REWORK`（A owner）→ 新 `exp_id`（E0b）→ 重跑 E0；连续 2 次不过 → 停迭代 + L3 请示。
- **本轮的 A0 高价值发现仍有效**（M1 大幅超越、M3 在噪声阈内不劣化、M4 fail-closed），作为 A0-REWORK 的输入事实。

## 三条不成立的精确理由（不合并、不模糊）
1. **M2 口径**：稳态事件吞吐 = 「事件更多 = 更高」；A0 单次 run 后静默（1.58 eps）vs opencode 持续 churn（12.04 eps）→ 0.131 < 1.692。
   这是**口径语义**问题（不是实现缺陷）：A0 的事件面"更省"反而被判低。**需人类裁决**：改 M2 口径（→ 契约 V2/s0601）或补"模型/流式面"后再比。
2. **SEM**：两臂模型语义面不可比（基线 fake provider；处理臂无模型）→ 需真实 provider 或改判据。
3. **AEP 实验轴**：`probe_aep` 未接入 run_case → `secondary_aep` 无法派生（AEP-1..5 仅有**单元级**跨进程测试，不替代实验轴）。

## 本轮**不**做的动作（纪律）
- 不改阈值/不重判/不把 BLOCKED 写成 PASS
- 不启动 F0（gate 未过）
- 不宣称 A0 闭合、不宣称新核可替代旧核
