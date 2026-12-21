# laneD 文档自述更正（append-only，不改原证据）

- 时间：2026-11-26
- 来源：GN-004 第三审（`ses_de7f2dde4ffeQuAy2e5f7y0275`）观察项 #7/#8。
- 原表述（保留原文）：`meta/process_state.md` 称「未写 `u0_kernel_adapter.py`」。
- **更正**：该表述仅适用于 laneD 的 **R-3-wiring / R-5** 两段；同 laneD 的 **R-12 子跑（`r12fix/`）确实修改了 `u0_kernel_adapter.py`**（`6E97BFEE… → C3792030…`，面-B leader 明确授权、T-adapter 在面-B 写面白名单内）。
  - 因此正确表述 = 「R-3/R-5 段未写 adapter；R-12 段按授权写了 adapter 一处 fail-closed 收口」。
  - 写面纪律结论不变：**合规**（无越写）。
- 另：laneC `meta/eas_observation.md` 将 EAS 变化归因「面-D」不成立；EAS `4AFEE5C1…` = **Lane A** 的 R-2/R-10/R-7 落点（laneA `p2_green/EurekaAgentService.post.ts` 同 hash）。以 `face-tasks.md §八 v18` 更正为准。
