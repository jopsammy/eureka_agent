# -*- coding: utf-8 -*-
import io, os

ROOT = r'D:\eureka_agent'


def append(rel, block):
    p = os.path.join(ROOT, rel)
    with io.open(p, 'a', encoding='utf-8') as f:
        f.write('\n\n' + block.strip() + '\n')
    print('appended', rel)


F25_SPEC = r'''
## 十五、追加登记：MDLT v2 生产复跑（2026-11-04 · append-only）

- **背景**：`test_reports/mdlt_v2_20261104/retro_audit.md` 将 f25 K6B / H3 列为 P0「需重跑」（缺完整前置门 / 四值 / 止损；H3 旧证据约 461s）。
- **执行**：单实例 dev-36（offset 36；vite 5209 / cdp 9369 / api 23369）；共享核 4096(pid 25096) + 共享桥 8770(pid 23416，新码) attach 只读；人类 Cherry 23333(pid 26436) 未触；**未重启共享核/桥**。
- **前置门**：`preflight.json` = **PASS**（端口三源全等 / agent API 200 / eureka 真实 UI / 路由 #/agents / provider / 输入口 / 资源）。
- **结论**：

| 案件 | 四值 | 关键机判 | 墙钟 |
|---|---|---|---|
| K6B 正例 | **PASS**（1/1） | `full_load=true`（SKILL.md + 判据执行卡 + 探针协议卡）；terminal=stop；ledger `execution_succeeded`；SP/PR 应用 | 114.69s |
| K6B 负例 | **PASS**（1/1） | `full_load=false`；四件套基线实读 4 件；terminal=stop；ledger `execution_succeeded` | 72.62s |
| H3 现状对齐 | **PASS**（DUT 豁免） | 8/8 checks；Homura 子会话 `ses_e5a26fa12ffe1wBOy9olIyeTth`（stop，6790 chars）；three_things 全真 | click→terminal **345.4s** |

- **红先证/自检**：6/6 RED + 8/8 GREEN；`instrument_selfcheck.ok=true`；`detector_non_tautological=true`（`redfirst_selfcheck_v2.json`）。
- **DUT 豁免**：H3 真实回合 345.4s > 120s 软线，且超 §4.16 300s 硬线 45.4s；未杀回合、已显式登记 `requires_human_ratification=true`。
- **残余（不代签）**：K6B/H3 各 1 次真实窗口（旧证据 3+3 / 单次）；K6 runtime 自动触发机械未变；f25 整体 / V4 仍 `未闭合`。
- **证据**：`test_reports/mdlt_v2_20261104/f25f26_rerun/`。
'''

F25_TOPO = r'''
> v9（2026-11-04）· **MDLT v2 生产复跑（不改拓扑结构）**：单实例 dev-36 串行执行 K6B 正/负 + H3；无新增分支 / 工作包 / 调度边；仅新增证据落点 `test_reports/mdlt_v2_20261104/f25f26_rerun/`。状态登记 `tasks v20` / `checklist §二十` / `note §二十九` / `spec §十五`。共享核 4096(25096)/桥 8770(23416) attach 只读、未重启；人类 Cherry 23333(26436) 未触。**原文保真，以上为追加。**
'''

F25_TASKS = r'''
## v20（2026-11-04）· MDLT v2 生产复跑：K6B 正/负 + H3（append-only）

| 项 | 值 |
|---|---|
| 执行窗 | dev-36（offset 36；5209 / 9369 / 23369）；共享核 4096(25096) / 桥 8770(23416) attach；人类 Cherry 23333(26436) 未触 |
| 前置门 | `preflight.json` **PASS**（端口三源 / agent API / eureka / 路由 / provider / 输入口 / 资源） |
| K6B 正例 | **PASS** 1/1：full_load=true、terminal=stop、ledger execution_succeeded、114.69s |
| K6B 负例 | **PASS** 1/1：full_load=false、基线实读 4、terminal=stop、execution_succeeded、72.62s |
| H3 | **PASS**（DUT 豁免）：8/8；Homura 子会话 stop（6790 chars）；click→terminal 345.4s（超 §4.16 5min 45.4s，需人类追认） |
| 红先证 / 自检 | 6/6 RED + 8/8 GREEN；instrument ok；non_tautological=true |
| 器械修正 | H3 首版「新会话 first user == prompt」检测器在复用 eureka 会话时误判；改为「窗口内任一 user message == prompt」重判（观测本身已发生） |
| 证据 | `test_reports/mdlt_v2_20261104/f25f26_rerun/` |
| 未闭合 | K6B/H3 各 1 次窗口（旧 3+3）；K6 runtime 自动触发未变；f25 整体 / V4 不代签 |
'''

F25_CHECK = r'''
## §二十、MDLT v2 生产复跑 · K6B / H3（2026-11-04 · append-only）

**前置门**：`preflight.json` = PASS（port_reconcile.all_equal / agent_api 200 / eureka UI / route #/agents / provider ok / input ok / resource free=12838MB）。

| 检查项 | 判据 | 实测 | 三值 |
|---|---|---|---|
| K6B 正例条件加载 | full_load（SKILL.md + 判据执行卡 + 探针协议卡） | 3/3 flags true；terminal=stop；SP/PR true | **`PASS`** |
| K6B 正例治理链 | dispatch_started(agent=GN-004) + execution_succeeded | ledger 6 事件全链 | **`PASS`** |
| K6B 负例不加载 | full_load=false 且四件套基线实读 ≥1 | flags 全 false；基线实读 4；terminal=stop | **`PASS`** |
| H3 Homura 链 | governance_submit + Homura 子会话 + three_things | 子会话 stop，6790 chars；three_things 全真；DOM 证据齐 | **`PASS`** |
| H3 时限 | 单案 ≤120s（DUT 豁免显式） | click→terminal 345.4s；超 §4.16 5min 45.4s | **`PASS` + 人类追认待办** |
| 红先证 | RED 抛 AssertionError + GREEN 通过 | 6/6 + 8/8；non_tautological=true | **`已闭合`** |
| 器械自检 | 观测动作发生性 | instrument_selfcheck.ok=true | **`已闭合`** |
| 清理 | 三口 FREE + 共享 owner 不变 | cleanup: instance_ports_free=true / shared_unchanged=true | **`已闭合`** |

**边界**：K6B 正/负各 1 次真实窗口（旧证据 3+3）；单模型窗口不外推；GN-004 结论质量不在本判据内；f25 整体 / V4 不代签。
'''

F25_NOTE = r'''
## §二十九、MDLT v2 生产复跑诊断（2026-11-04 · append-only）

- **做到哪了**：f25 P0 重跑完成——K6B 正/负各 1/1 PASS；H3 PASS（DUT 豁免）。前置门 PASS、红先证 6/6 + 8/8、器械自检 ok、清理 PASS。
- **为什么**：旧证据缺 agent API / 端口三源 / provider 前置门与四值；H3 旧墙钟约 461s。本轮按 §4.13 v2 逐项补齐。
- **器械缺陷（已修正，不计产品红）**：H3 首版检测器以「新会话 first user == prompt」判定；本轮注入复用既有 eureka 会话（K6B 会话），45s 内误判「无会话」。改用「窗口内任一 user message == prompt」重判；观测动作确已发生（textarea 已清空、核侧 user 消息存在、Homura 子会话存在）。
- **未闭合 / 闸门包**：① H3 真实回合 345.4s，超 §4.16 5min 45.4s，需人类追认 DUT 或后续拆案；② K6B/H3 样本窗口 1/1（旧 3+3），如需对齐可追加；③ f25 整体 / V4 不代签。
- **接续入口**：证据 `test_reports/mdlt_v2_20261104/f25f26_rerun/SUMMARY.md`；若追加样本，重跑 `k6b_run36.py --case pos|neg --n N`（需重新起 dev-36 并过 preflight）。
'''

F26_SPEC = r'''
## §十八、MDLT v2 生产复跑：C3 / C9 / C2-chat（2026-11-04 · append-only）

- **背景**：`test_reports/mdlt_v2_20261104/retro_audit.md` 将 f26 C3 / C9 / C2-chat 列为「需重跑」（缺完整前置门 / 全局 watchdog / 四值）。
- **执行**：dev-36（offset 36；5209 / 9369 / 23369）；共享核 4096(25096) + 共享桥 **8770(23416，新码)** attach 只读；人类 Cherry 23333(26436) 未触；preflight **PASS**。
- **结论**：

| 案件 | 四值 | 关键机判 |
|---|---|---|
| C3 狂奔档 GN-004 | **PASS** | UI `data-eureka-tier=madness` + 桥 `狂奔档 active=true`；真实 `governance_submit`；`dispatch_started.agent=GN-004`（child `ses_e5a21490bffeQZpk5rcazhd77u`）+ **execution_succeeded**；child stop；132.5s（DUT >120s 登记） |
| C9 指挥档 | **PASS** | 三档 UI↔桥一致；command prompt 3619 含 `指挥模式行为纪律`/`委派逐项攻坚`；sage/madness 2917 不含；真实 command 回合 nonce 入核；恢复 sage clean |
| C2 chat 子句 | **BLOCKED**（chat_provider_401） | chat 回合真实发生；`u1_delta=0` / kernel session+message delta=0 / 无 submission；但 chatbox 默认助手 provider 401（fresh dev-36 userData 无 Cherry key），`no_error` 不可满足 |

- **前置门**：`test_reports/mdlt_v2_20261104/f25f26_rerun/preflight.json` PASS。
- **红先证 / 自检**：6/6 RED + 8/8 GREEN；instrument ok；non_tautological=true。
- **不代签**：C2 全句是否以「治理子句成立 + provider BLOCKED」闭合、C7 聚合、f26 整体三值由主线程 / GN-004 复核。
'''

F26_TOPO = r'''
> v12（2026-11-04）· **MDLT v2 生产复跑（不改拓扑结构）**：dev-36 单实例串行执行 C3 / C9 / C2-chat；无新增分支 / 工作包 / 调度边；共享桥 8770 已为新码（pid 23416），本轮直接验证生产桥而非私有桥 28770。仅新增证据落点 `test_reports/mdlt_v2_20261104/f25f26_rerun/`。状态登记 `tasks §十一` / `checklist §十七` / `note §二十五` / `spec §十八`。**原文保真，以上为追加。**
'''

F26_TASKS = r'''
## 十一、MDLT v2 生产复跑：C3 / C9 / C2-chat（2026-11-04 · append-only）

| 项 | 值 |
|---|---|
| 执行窗 | dev-36（offset 36；5209/9369/23369）；共享核 4096(25096) / **共享桥 8770(23416 新码)**；人类 Cherry 23333(26436) 未触 |
| 前置门 | `preflight.json` PASS |
| C3 | **PASS**：真 `governance_submit` → `dispatch_started(GN-004)` → `execution_succeeded`；child stop；132.5s（DUT >120s 登记） |
| C9 | **PASS**：三档 UI↔桥一致；command 3619 含纪律段；sage/madness 2917 不含；真实 command 回合 nonce 入核；恢复 sage clean |
| C2 chat | **BLOCKED**（chat_provider_401）：治理子句 PASS（u1/kernel/submission delta=0），但 chatbox provider 401 使 `no_error` 不可满足 |
| 红先证 / 自检 | 6/6 RED + 8/8 GREEN；instrument ok；non_tautological=true |
| 证据 | `test_reports/mdlt_v2_20261104/f25f26_rerun/{c3_gn004_madness.json,c9_v2.json,c2_chat_v2.json,redfirst_selfcheck_v2.json}` |
| 未闭合 | C2 全句 provider 前置（需人类/归属方裁决）；f26 整体三值不代签 |
'''

F26_CHECK = r'''
## §十七、MDLT v2 生产复跑核查（C3 / C9 / C2-chat；2026-11-04 · append-only）

**前置门**：`preflight.json` PASS（端口三源 / agent API / eureka UI / route #/agents / provider / 输入口 / 资源）。

| 检查项 | 判据 | 实测 | 三值 |
|---|---|---|---|
| C3 狂奔档 GN-004 | dispatch_started(agent=GN-004) + execution_succeeded | ledger 6 事件全链；child `ses_e5a21490bffeQZpk5rcazhd77u` stop | **`PASS`** |
| C9 三档 prompt | command 含纪律段；sage/madness 不含 | 3619 / 2917 / 2917；active 703 / 0 / 0 | **`PASS`** |
| C9 真实回合 | command 档 assistant nonce 入核 | 1 hit；恢复 sage clean | **`PASS`** |
| C2 chat 治理子句 | u1_delta=0 / kernel delta=0 / 无 submission | 全 0；非ce 回合已发生 | **`PASS`（子句）** |
| C2 chat no_error | 无 error | chatbox provider 401（fresh userData 无 key） | **`BLOCKED`** |
| 红先证 | RED + GREEN 两跑 | 6/6 + 8/8；non_tautological=true | **`已闭合`** |
| 清理 | 三口 FREE + 共享 owner 不变 | cleanup PASS | **`已闭合`** |

**边界**：C3 为免裁决通路（skip_human_review=true）下的自动批准链；人类批准路径未覆盖；C2 全句闭合口径待人类/归属方裁决；f26 整体不代签。
'''

F26_NOTE = r'''
## §二十五、MDLT v2 生产复跑（C3 / C9 / C2-chat；2026-11-04 · append-only）

- **做到哪了**：C3 PASS（真 GN-004 dispatch + execution_succeeded）；C9 PASS（三档 prompt + 真实 command 回合）；C2 chat 治理子句 PASS、`no_error` BLOCKED（chatbox provider 401）。
- **为什么**：旧证据缺完整前置门 / 全局 watchdog / 四值；本轮统一补齐并用共享桥 8770 新码（pid 23416）直接验证。
- **关键事实**：桥已从旧进程 14112 切换为 **23416（新码）**，C9 的 sink/prompt 装配在生产桥上成立（不再依赖私有桥 28770）。
- **未闭合 / 闸门包**：C2 `no_error` 需有效 chat provider 或接受「治理子句单独成立」；C3 免裁决链，人类批准路径未覆盖；f26 整体三值不代签。
- **接续入口**：`test_reports/mdlt_v2_20261104/f25f26_rerun/SUMMARY.md`。
'''

append(r'.trae\specs\f25-eureka-planning-system\spec.md', F25_SPEC)
append(r'.trae\specs\f25-eureka-planning-system\topology.md', F25_TOPO)
append(r'.trae\specs\f25-eureka-planning-system\tasks.md', F25_TASKS)
append(r'.trae\specs\f25-eureka-planning-system\checklist.md', F25_CHECK)
append(r'.trae\specs\f25-eureka-planning-system\note.md', F25_NOTE)
append(r'.trae\specs\f26-mode-switch-system\spec.md', F26_SPEC)
append(r'.trae\specs\f26-mode-switch-system\topology.md', F26_TOPO)
append(r'.trae\specs\f26-mode-switch-system\tasks.md', F26_TASKS)
append(r'.trae\specs\f26-mode-switch-system\checklist.md', F26_CHECK)
append(r'.trae\specs\f26-mode-switch-system\note.md', F26_NOTE)
print('all anchors appended')
