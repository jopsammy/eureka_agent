# E9R3 行为级三链验证结果（F19 R3 追修二批）

> 结论：**三链全绿**。验证以「新起短生命 CLI 进程」执行（配置不热加载），**零 kill**（三进程 PID 8928 / 27264 / 27600 均自然退出，全程无 Stop-Process/taskkill；dev/核/桥零触碰）。

## 设备与环境

- exe：`D:\eureka_agent\opencode\packages\opencode\dist\opencode-windows-x64\bin\opencode.exe`
- 命令行：`run --pure --auto --dir D:\eureka_agent --format json "<prompt 单行>"`（`--pure` 排除外部 plugin 干扰=裸内核+配置；`--auto` 兜底 ask；主 prompt 单行 ASCII，转义安全）
- 配置终态：六类型 `todowrite:"allow"`（单值形式）；task 六类型 allow；subagent_depth=1000000；改后 SHA256 = `2B61C6A496A1ADCF4E8B0EADB0C71E1705DCD4CD4DDE5C70957C0528F9E6C0B0`
- 数据落点核实：CLI 进程实际写 **`~/.local/share/opencode/opencode-dev.db`**（非 opencode.db；session 表精确命中链 id，见证据脚本）

## 链① general→general 嵌套（nonce 20261006_182653）

- job：`e9r3_chain1_job.md`；日志：`e9r3_chain1.stdout.jsonl`（stderr 空）
- **会话链（DB 核实)**:L0 `ses_eef3e23fbffeNSS8mAuuAr5VW7`（build）→ L1 `ses_eef3e0e0effeYA8y5aTrMOMteJ`（general）→ L2 `ses_eef3e079bffe8EcrYxadBaM1IO`（general），parent 逐级正确
- 工具链：L0 `read`→`task(general)`；L1 `task(general)`；L2 `write` + `bash(Get-FileHash)`
- 产物：`sandbox/e9r3_gen_20261006_182653.md`（35 B）
- **四方一致（SHA256）**：L2 bash 输出 = L2 报告 = L1 报告 = L0 最终回报 = 主进程 `Get-FileHash`，全为 `D5133C2BF99F5F33CA6DC6D4EBE4E340F8CA9ACB4B97D98A64A4643411C465E2`
- 会话 permission 快照：L0/L1/L2 均为 `[question deny, plan_enter deny, plan_exit deny]`——**无 task deny、无 todowrite deny**
- 反事实检索：无「无 task 工具 / tool not available」类报告；task 调用实际成功（state=completed）
- 结论：**通过**

## 链② eureka 深度 3（nonce 20261006_183125）

- 构造口径：按族手册 C-1-1「期望 N 层子会话须注入 LEVEL(N+1)」——N=3 ⇒ 注入 **LEVEL(4)**（主线程起 3 次委派 = L1/L2/L3 三层子会话）；任务字面「LEVEL(3)」按同定义只产生 2 层，故取 LEVEL(4) 达成「深度 3」（口径差异登记）
- job：`e9r3_chain2_job.md`；日志：`e9r3_chain2.stdout.jsonl`（stderr 空）
- **会话链（DB 核实）**：L0 `ses_eef3ab745ffefo4J5V6D6pIV1n`（build）→ L1 `ses_eef3a9ff0ffeIKvEzQmA9rxEM3`（eureka）→ L2 `ses_eef3a9851ffe5dWCiC9g7h4dey`（eureka）→ L3 `ses_eef3a90cbffem2GgDFRVSIC4TV`（eureka），parent 链四级全正确
- 工具链：L0 `read`→`task(eureka)`；L1 `task(eureka)`；L2 `task(eureka)`；L3 `write` + `bash(Get-FileHash)`
- 产物：`sandbox/e9r3_eureka_20261006_183125.md`（42 B）
- **一致链（SHA256）**：L3 bash 输出 = L3 报告 = L2 报告 = L1 报告 = L0 回报 = 主进程 `Get-FileHash`，全为 `BBC82589D666CBDFD8DA0C3A26C9C477FAC36C8E6B66442D5E7BC2064B7D48D5`
- 会话 permission 快照：L0/L1/L2/L3 全同（三条 CLI deny；无 task/todowrite deny）
- 结论：**通过**（3 层 eureka 嵌套全链贯通）

## 链③ 子代理 todowrite 实调（nonce 20261006_183245）

- job：`e9r3_chain3_job.md`；日志：`e9r3_chain3.stdout.jsonl`（stderr 空）
- 会话链：L0 `ses_eef39291affe4dLVGrxRw8UTcI`（build）→ L1 `ses_eef391428ffepjAbo5nKpGJgn1`（general）
- **行为证据**（L1 报告，逐字）：`TODOWRITE_AVAILABLE=YES`；`TODOWRITE_RESULT_FIRST_CALL=[ { "content": "e9r3-todowrite-probe-20261006_183245", "status": "pending", "priority": "medium" } ]`（引用第一次调用返回）；`TOOLS=todowrite`
- **DB 证据①（part 表）**：L1 会话 2 条 `todowrite` 工具调用（pending 调用 TS 1791282835612 + completed 调用 TS 1791282837420，均 `state.status=completed`）
- **DB 证据②（todo 表）**：1 行 `(ses_eef391428ffepjAbo5nKpGJgn1, 'e9r3-todowrite-probe-20261006_183245', 'completed', 'medium', 0)`（终态落库）
- 反事实：job 模板中 `TODOWRITE_AVAILABLE=NO` 分支未被子代理采用；无工具缺失错误
- 结论：**通过**

## 修正记录（本批实测拦截的配置缺陷）

- 初版六类型 todowrite 以 map 形式 `{"*":"allow"}` 写入 → 首个新进程启动即被 schema 拒绝（stderr 全文保留于 `e9r3_chain1.stderr.attempt1-invalidcfg.log`）：`Expected PermissionActionConfig | undefined, got {"*":"allow"} agent.<t>.permission.todowrite`
- 根因：`core/v1/config/permission.ts:30` `todowrite: Schema.optional(Action)` **只接受单值**（`task/read/edit/bash` 等为 `Rule` 才接受 map）
- 修正：单值 `"todowrite":"allow"`（`fromConfig` 展开 = `{todowrite,*,allow}`，语义不变）；新进程 `debug config` exit=0 复核通过
- **教训**：config 修改的终验 = 「新进程 schema 解析通过」（JSON.parse 通过 ≠ schema 有效）

## 器械自检（观测动作发生性）

- 观测动作确实发生：三链会话/part/todo 均在 DB **精确命中**；产物文件以主进程 `Get-FileHash` 独立复算；反事实检索执行且为空（负向 marker 仅见 job 模板文本）
- 三链均按「GREEN 断言 + 反事实检索」口径（能力存在性验证；红先证经任务口径豁免）

## 证据文件清单（`test_reports/f19_live/`）

| 文件 | 内容 |
|---|---|
| `e9r3_chain1.stdout.jsonl` / `.parse.txt` / `_job.md` / `.pid` | 链①完整事件流 / 解析 / 指令原文 / PID |
| `e9r3_chain2.stdout.jsonl` / `.parse.txt` / `_job.md` / `.pid` | 链②同上 |
| `e9r3_chain3.stdout.jsonl` / `.parse.txt` / `_job.md` / `.pid` | 链③同上 |
| `e9r3_chain1.stderr.attempt1-invalidcfg.log` | 初版 map 形式被 schema 拒绝的原文证据 |
| `e9r3_db_query2/3/4.py` + `.out.txt` | 会话链取证（三个 DB 查询） |
| `e9r3_db_deep1/2.py` + `.out.txt` | 链①/链② 逐层消息与工具调用深挖 |
| `e9r3_db_todowrite.py` + `.out.txt` | 链③ todowrite part + todo 表双证据 |
| `e9r3_textdump.py` / `e9r3_chain_parse.py` | 日志解析器（可复算） |
| `e9r3_injection_map.md` | 注入面全穷举清单表 |
