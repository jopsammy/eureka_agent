# T6 Smoke（三谓词）证据档 —— F22 批 2

> 时间：2026-10-07（opencode 侧执行）｜主体：主线程（非 subagent）｜判据形态见 checklist 批2「三、Smoke（三谓词）」。
> 被测对象：`.opencode/skills/cross-branch-coordination/`（SKILL.md + skill-canvas.md + references/01~05）。

## 谓词① 可被 Skill 工具调起 = PASS（经新进程通道）

- **命令**（python subprocess，cwd=`D:\eureka_agent`）：
  `opencode run --format json "Call the Skill tool with name cross-branch-coordination ..."`
- **结果**：rc=0，4.9s；最终文本 = `SKILL-OK:# Skill: cross-branch-coordination`。
  - **谓词① 实际会话（OB-1 修正后）** = `ses_eed36970dffecMQBOxx8ObAyyV`——DB 机械复核：`tool=skill, input={"name":"cross-branch-coordination"}, status=completed, output=<skill_content name="cross-branch-coordination">…` + 终文本 `SKILL-OK:# Skill: cross-branch-coordination`。
  - （沿革：本档初版误引 `ses_eed36c199ffegITNBW3B15rRZW`——该会话实为 PIPE-OK 管线探针（rc=0，输出 `PIPE-OK`）；GN-004 G-2 观察项 **OB-1** 指出后已修正。）
- **环境事实（登记）**：当前**常驻 server**（本编排会话所在，版本 1.18.34）的 skill 注册表为**实例级启动快照**（源码：`opencode/packages/opencode/src/skill/index.ts` 以 `InstanceState.make` 一次性扫描/缓存）。因此本 server 内新建的 skill 在**既有实例的会话内不可见**。
  - 机械证据（in-server）：会话 `ses_eed387c56ffeNQswtP88uVH95Y` 的 `part` 表含 `tool=skill, input={"name":"cross-branch-coordination"}, status=error`，报错 = `Skill "cross-branch-coordination" not found. Available skills: …（29 项，不含本 skill）`。
  - **非 skill 缺陷**：新进程会完整重扫（谓词①即其证据）。
- **环境适应口径（批次级登记）**：T8/T9/T10 的全部夹具实例统一以**新进程通道**启动（`opencode run --format json`，必要时 `-s <session>` 续接；`eureka` 场景用 `--agent eureka`）。该通道**更接近「独立实例」隔离语义**；设计稿 §6.2「真实子代理实例」意图保持（新进程中 task 树/嵌套能力完整）。**不构成设计分叉**。

## 谓词② references 路径全可达 = PASS

> 行数口径说明（OB-3）：下行为 **python `\n+1` 口径**（结尾若带换行则 +1）；`splitlines`/PowerShell `Get-Content` 口径少 1（如 SKILL.md = 243）。两口径均 ≤500，无碍。

| # | 文件 | 行数（python \n+1） | SHA256 前 16 | 字节 |
|---|---|---|---|---|
| 1 | `SKILL.md` | 244（≤500 ✓） | `30C4DA1FAC967489` | 24,912 |
| 2 | `skill-canvas.md` | 28 | `CC1BB0E4417BF1C6` | 4,758 |
| 3 | `references/01_protocol.md` | 184 | `65D59ACAC73C0422` | 18,193 |
| 4 | `references/02_cluster-playbook.md` | 71 | `B422369DF8C27797` | 5,550 |
| 5 | `references/03_anchor-template.md` | 72 | `9615FDF77057EC1A` | 3,938 |
| 6 | `references/04_stress-test.md` | 106 | `29B6D1D068E90AD7` | 9,502 |
| 7 | `references/05_case-replay-F20F19.md` | 77 | `82F89ADC62B2377E` | 10,189 |

- SKILL.md 内索引/指针审计：`references/01_protocol.md`（L235）· `02`（L90/L236）· `03`（L53/L237）· `04`（L238）· `05`（L239）——**全部命中实存文件**（0 断链）。

## 谓词③ 无占位/断链 = PASS

- 全 7 文件扫描（pattern：`TODO|TBD|FIXME|XXX|待补|待定|待填|占位|placeholder|{{|}}|...行尾`）：
  - 唯一命中 = `references/05_case-replay-F20F19.md:40` 的「待定稿项（Q1/Q3/Q4）」——**案例描述原文**（金标准实例中的真实用语），非占位符。
  - 无 `TODO/TBD/占位`；SKILL.md 无「见指针」式空段（每节实质内容在位）。

## ⚑M1 调用痕迹（DB 级机械核验）

> 核验命令：`python C:\Users\jopsa\AppData\Local\Temp\opencode\f22_db_check.py`（查询 `~/.local/share/opencode/opencode.db` 的 `part` 表；2026-10-07 实跑）。

| 执行者 | 会话 id | 机械证据 |
|---|---|---|
| T4（E1） | `ses_eed425124ffefq4mz8XYbZDdIG` | `tool=skill, input={"name":"acp-skill-creator-6-1"}, status=completed` |
| T5（E2） | `ses_eed423e72ffewgdEvdWp4QQzWh` | `tool=skill, input={"name":"acp-skill-creator-6-1"}, status=completed` |

## 附：四谓词外的冒烟自检（供 G-2 参考）

- SKILL.md 红线词扫描（schema/引擎/自动/状态机/保证/校验/判定式）：T4 自查零命中；T5 报告 references/02、05 有设计原文语境命中（「自动」「状态机」出现在否定/描述语境）——**交由 G-2 裁定**（可见 T4/T5 trace 与各文件）。
- T4 trace / T5 trace：`test_reports/skill_cross_branch/traces/{T4_trace.md,T5_trace.md}`。
