# E2 / G06 — LIVE 腿：BLOCKED(provider_key_absent)

## 判定
- **LIVE = `BLOCKED(provider_key_absent)`**（非产品红/绿）。
- 依据：执行环境 `DEEPSEEK_API_KEY` 缺失（`live/provider_check.json`，present=false）；模型固定 `deepseek-flash`；密钥只读注入，未打印、未落盘、未落地。
- 处置：**未启动隔离实例（核+专用桥+dev）**。理由——即使起隔离栈，模型 turn 亦会以 `model_credential_missing` 失败；在无真实 provider 的情况下起的实例只能得到 `BLOCKED`，徒增 2.6GB 占用与系统风险（AGENTS §4.16）。符合任务书「若 provider key 缺失 → BLOCKED(provider_key_absent)」。

## 可复算的机制代理（非 live UI 判定）
- `p1/p1_verify.json`：首 token → 首 durable 文本事件
  - legacy（单条形）: **553ms**（≈ end-of-stream）
  - delta_sink（生命周期）: **200ms**
  - 代理 < 424.5ms 阈值；但**这只是机制管道证据，不等同 live UI p50**。
- 写放大（10 短 + 1 长代表工作负载）: 事件 **+9.09%**、字节 **+6.95%**（≤ +10%）。
- 短回复：delta 事件 **0**、单条形（≈0 额外写）。
- fencing：**0**。

## 何时可解除
提供 `DEEPSEEK_API_KEY`（只读注入）后，按 `STARTUP.md` 起隔离实例（OFFSET_REGISTRY 领 offset，避开 1–10；端口 vite=5173+N / cdp=9333+N / api=23333+N；独立 userData；串行启动），经 `test_entry_adapter.py` 跑 n=5→21 的真实 turn，测真实「首 token→UI/投递可见」p50。enabled 开关 = `EUREKA_DELTA_SINK=1`（或 `ExecutionService(delta_sink=True)`）。
