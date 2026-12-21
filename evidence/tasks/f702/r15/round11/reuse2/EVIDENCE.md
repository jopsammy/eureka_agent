# round11/reuse2 · A-1 run 级复用 live 证据（三值：UNDECIDABLE，如实）

## 尝试与结论
- **harness tier 无「run2（terminal 后同 session 新 prompt → 新 run）」路径**：--tier chain = 同 child **重复 abort**（幂等性），非新 run；其余 tier 亦无 run2。⇒ **live run2 无法经现有 harness 构造**（不写新 probe = 不改 harness 资产）。
- **run_start_seq 实测**：查询 4 实例 strict6 的 event_run_terminal 表 → **48 行，distinct run_start_seq = {0}**（见 un_terminal_rows.json）。⇒ 每 run 的 un_start_seq **恒 0** ⇒ unId=rs<run_start_seq>=rs0 对所有 run 相同 ⇒ **run 身份不可区分**。
- **对齐表**：(sessionId, runId=rs0) 对每会话亦无区分力（runId 恒 rs0）。

## 三值
- **送达面**：truth.terminal present **24/24**（strict6）→ 已证。
- **run 级「旧 run 不封新 run」live**：**UNDECIDABLE** —— (a) harness 无 run2 tier（无法 live 构造第二 run）；(b) run_start_seq 恒 0（即便有两 run，runId 亦不区分）。**不假装通过**。
- **机制证据（非本批 live）**：核 run 级复活契约 E7（已闭合）+ EurekaAgentService.r15ConcurrentReuse.test.ts 11/11（unit；start→stop→start 顺序复用）。

## 残差（登记，不自行修）
- 需 harness/owner 提供「run2 新 prompt 后同 session 新 run」probe 路径 + 使 un_start_seq>0（核侧回写），方可将 A-1 run 级 live 由 UNDECIDABLE 转为可判。
