# A-1 机测 · 隔离栈执行计划（O-B；本轮未执行，如实 BLOCKED）

> 人类本轮指定走 O-B（隔离栈，不碰共享面/他路 opencode）。本件 = 可直接执行的计划；**本轮未起任何栈**（时间/预算；半个栈会留 orphan）。
> 与上轮 `runtime_verify.md`（共享面 DOWN 的核实）互补；共享面不需动（O-B 隔离）。

## 目标

核发 `session.terminal` ↔ live SSE 送达的端到端证据：验证「durable 有（DB 落账）/ live 未送达」是否在 E7（run 级复活 + 原生 terminal 泵）+ E10（桥原生泵/cursor）代码下已消除。
- 两回合复用：run1 终止（terminal 落 DB + live 送达）→ run2 同 child 新 run `running`（旧 409 不复现）。
- 断言：真值 DB 出现该 `(sessionId, terminal)`；live SSE 在 stop 窗口内收到同 terminal（不再“durable 有 / live 无”）。

## 隔离栈（复用 E14 已验证口径，端口隔离）

| 项 | 值 |
|---|---|
| offset | 领用新槽（避 f17 保留 1–10 与已用 64/67/76/77）；登记 `OFFSET_REGISTRY.md` |
| 测试核 | 独立端口（如 2333x，隔离 data/DB/log）；`kernel_launcher_e14.py` 同型；核 `E7` code 已在 `modules/模块i_EurekaProkaryon/session/**`（tasks §三 W1-E7 已闭合） |
| 专用桥 | 独立端口（如 877x，隔离）；`python -m 模块0_核适配层.u0_bridge_standalone`（cwd=`modules`） |
| dev 实例 | `launch_dev64_e14.py` 同型（独立 userData）；CDP 本实例口 |
| 模型 | `deepseek:deepseek-flash` + `EUREKA_MODEL_REF=Cherry-deepseek/deepseek-v4-flash` |
| 共享面 | 23333/4096/23336/8770 **不碰**；opencode.exe 他路 **不碰** |
| DB | 测试核**独立 DB**（非 opencode-dev.db）；terminal 基线在**本栈新 DB** 上建立（注：非共享核旧 246 基线，但“live 未送达是否消除”可独立判） |

## 步骤（逐轮 ≤300s；超则拆轮）

1. **P0 preflight**：`avail≥8192`；起测试核→起桥→起 dev（**串行**，各 ~80s）；登记 owner/PID；F40 入口。
2. **回合1**：注入 prompt（deepseek-flash）→ 产生 child run → 中途 stop → 捕获 live SSE（等 terminal frame，≤stop 窗口）→ 查测试核 DB（terminal 行）。
   - 判据：DB 有 terminal ∧ live SSE 收到同 terminal/compat idle（携带载荷）⇒ 「durable 有/live 送达」成立；live 无 ⇒ 未消除（红）。
3. **回合2（同 child 新 run）**：对同 child 再 start → 断言新 run `running`（无旧 409）；再 stop → terminal 再次送达。
4. **收口**：全分量/时序落盘；finally 按自起 PID 树精确清理（`--stop`），报 orphans=[]。

## 判据（三值/四值）

- `PASS`：DB terminal 存在 ∧ live SSE 送达（两回合）；
- `FAIL`：DB 有但 live 窗口内未送达（“durable 有/live 无”仍在）；
- `BLOCKED`：栈起不来 / avail<8192 / 窗口不足；
- `UNDECIDABLE`：观测动作未发生（器械自检不成立）。

## 本轮状态

- **`BLOCKED(not_executed_this_turn)`**：本轮把预算投入 ①②③-P1（N1/F4/数据分解，均已交付）；隔离栈起停 + 两回合 live + 采证属多轮 live，未起栈（避免半栈/orphan）。资源现足（avail≈19GB），无共享面依赖，下一窗可直接执行本计划。
