# W8-D · 对齐 holdout 故障注入（真路径）报告

> product_conclusion=**NOT_RUN** · **BLOCKED**
> 请求 recipe `f38b_trace_acq` = **采集配方（非注入）**，且未注册于 `.opencode` manifests ⇒ 无可用注入 recipe/manifest。

| 类 | 对齐注入次数 | 器械证据 | 四值 | 原因 |
|---|---:|---|---|---|
| crash | 0 | — | **BLOCKED** | no_registered_injection_recipe |
| write_interrupt | 0 | — | **BLOCKED** | no_registered_injection_recipe |
| storage_window | 0 | — | **BLOCKED** | no_registered_injection_recipe |
| silent_corruption | 0 | — | **BLOCKED** | no_registered_injection_recipe |
| event_loss | 0 | — | **BLOCKED** | no_registered_injection_recipe |
| total_loss | 0 | — | **BLOCKED** | no_registered_injection_recipe |

> MDLT：未起真实私实例（注入 BLOCKED）；**未以 off 冒充 hard**；未伪造。
> record-level 确定性注入模型存在，但**非真实 file tearing**，不满足 real 要求，未替代。
