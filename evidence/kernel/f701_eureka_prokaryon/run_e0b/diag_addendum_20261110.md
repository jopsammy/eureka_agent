
> **2026-11-10 追加（E0b closed-loop 实证）**：E0-M2-DIAG 的「暂定 = 实验语义缺陷」现获 **closed-loop 直接证据**，结论**维持并升级为已证实**：
> - real N=20：baseline **0.3 cps** vs A0 **17.2 cps**（57×）；fake N=20：0.2 vs 39.5（198×）；fake N=100：baseline **0**（BLOCKED）vs A0 **44.8**。
> - 同一批证据下 E0b verdict = **met（可认证，timing_gate=true）**；E0 verdict 保持 `not_met` 不变（不重判）。
> - **结论**：12.9× 由「窗口位置（尾流）+ 事件口径（events/s 奖励 churn）」造成，**不是架构缺陷**；A0 的持续负载容量不低（N=100 fake 44.8 cps）；但 **N=100 real 未测**（费用/时窗），故「A0 在 N=100 real 的容量」仍 **`[UNMEASURED]`**。
> - 未闭合：E0b-SEM 内容层（PARTIAL/BLOCKED）、AEP 轴（MISSING）→ **E0b 的 G-ROUND-GO 仍为 false**（见 `run_e0b/G_ROUND_GO_E0B.md`）。
