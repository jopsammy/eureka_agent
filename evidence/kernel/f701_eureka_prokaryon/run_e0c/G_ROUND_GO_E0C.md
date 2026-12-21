# G-ROUND-GO（E0c，补门后）：**false**（SEM 仍 partial）

```text
verdict(E0c).result        = met        （可认证；timing_gate primary_ok=true）
E0c-SEM                    = partial    → 条件② 不成立
AEP（secondary_aep，补夹后） = pass       → 条件③ 成立（AEP-1..5 + 4 子项全 PASS）

G-ROUND-GO(E0c) = false  → 不启动 F0；G-V3-a = PARTIAL（不伪造）
```

## SEM 唯一的缺项（机器可判）
- **A0 在纯文本 prompt 上发起未请求的工具调用**：prompt0（`Reply with exactly: OK`）与 prompt3（`Say the single word: ECHO`）——A0 调用 `f701_echo` 后仍输出正确文本；baseline 无该工具（登记差异）。
- 该行为**不在**既有 3 条登记偏离内（`baseline_no_durable_terminal` / `event_vocabulary_wrapper` / `tool_surface_*`），故 SEM owner 判 `partial`，**未静默并入**。
- 其余：3/4 prompt 文本严格相等、tool 样本真实触发（`f701_echo{"text":"ping"}→ok` → `DONE`）、honesty 两臂全 true、seq 无空洞。

## 若要转 pass，两条合法路径（需人类/契约裁决；本支线不自行裁）
1. **产品修复**：A0 在未提供工具意图时 `tool_choice="none"`（或按 prompt 判定），重跑 SEM；或
2. **登记为偏离**：把 `a0_unrequested_tool_calls_on_text_prompts` 加入登记表（需人类确认其可接受性）——**不得**由执行者自行登记以凑绿。

## 其它门与事实
- **AEP**（补夹后）：AEP-1/2/3/4/5 + `aep_scale_events`/`aep_migration`/`aep_oom`/`aep_split_brain` **全 PASS**（fixed 与 adaptive）；`secondary_aep` manifest 重派生 + 时序断言 true；**未触发回退 fixed**。
- **M4**：分母修正后 fixed **2/4 = 0.5** vs baseline 1.0 → met；`fail_closed`/`recovery_bounded` true。
- **N=50/100**：见 `N_SCALE.md`（N=50 BLOCKED；N=100 → OVERRUN_REQUEST，未跑）。
- 旧 E0/E0b verdict **未改**。
