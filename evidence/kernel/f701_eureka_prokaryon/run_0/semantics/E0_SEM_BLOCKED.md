# E0-SEM（语义/意图对齐）：BLOCKED（如实登记，不伪造）

- 轮次：E0（run_0）
- 时间：2026-11-10
- 状态：**BLOCKED**
- 原因（机判）：**两臂的"模型语义面"不可比**
  1. 基线臂（opencode）使用**本地 deterministic fake provider**（`arms/fake_openai_server.py`，OpenAI 兼容、SSE 流式、`FAKE_CHUNKS/FAKE_CHUNK_DELAY_MS` 可控）——输出是固定串，**没有真实模型语义**。
  2. 处理臂（prokaryon A0）**不调用模型**：`POST /session/{id}/prompt` 只发事实（事件），无推理/无工具/无内容生成。
  3. 因此「同输入 → 同裁决/同事件语义」在**内容层**不成立；行为语义等价只能覆盖**控制面**（事件类型序列、终态事实、状态帧迁移），不覆盖意图/回答质量。
- 已具备的部分证据（控制面）：`run_0/*/M1/M4` 的 `terminal_count==1` / `post_terminal_events==0` / `fail_closed` / `recovery_bounded`（见各 `M*.json`）——**属控制面语义**，不足以判 `E0-SEM` 通过。
- 诚实性（honesty）子项：**未测**（无被测方自述与外部证据的对照样本）。
- 影响：`G-ROUND-GO = verdict met ∧ 语义门 pass ∧ AEP 门 pass` → **语义门 = BLOCKED ⇒ G-ROUND-GO 不成立**（与 verdict 是否 met 无关）。
- 解阻（AR0 项）：① 用真实 provider（需人类裁决凭据注入方式，禁止复制密钥）；② 或为处理臂补"模型调用面"后再做语义对齐；③ 或经人类裁决把 SEM 降为"控制面语义"并改判据（属契约变更 → V2/s0601）。
- 纪律：**BLOCKED 不得写成 FAIL 或 PASS**；不得以控制面证据冒充语义通过。
