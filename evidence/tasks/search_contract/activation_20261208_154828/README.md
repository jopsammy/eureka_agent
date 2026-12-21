# Activation / Verification — search WPD 真实入口活测（activation_20261208_154828）

> 交付物：启动结果（端口/PID/健康）· 活测逐项四值 · 证据 · 残余 · 清理/保留说明。**叶不自闭合**，交父线程/人类裁决。
> 角色：activation/verification 叶（委派契约指定角色）。证据类型：**通道B · CDP 驱动真实 Cherry/eureka UI 活测（ad-hoc activation，非注册 MDLT recipe）** + 核 truth DB 交叉取证。

## 一、结论速览

| 项 | 结果 |
|---|---|
| 默认栈启动（单栈） | **PASS** |
| 启动后健康核验 | **PASS** |
| 真实 UI 入口活测 | **PASS** |
| WPD `state/coverage/next_action` 出现 | **PASS**（glob/grep/list 均携带） |
| 目标 `彗星计划第115次会议(marp验证).md` 被定位 | **PASS**（模型经绝对路径找到并读取） |
| 无假 ABSENT | **PASS**（ABSENT 仅在真实不含该文件的 agent 沙箱 universe 内成立；从不针对含该文件的真实 repo universe 构造 ABSENT） |
| `search_incomplete`/partial 出现 | **YES**（grep → INCOMPLETE + `error_code=search_incomplete` + `next_action=narrow`，设计内诚实降级） |

## 二、启动结果（端口 / PID / 健康）

启动命令：`python d:\eureka_agent\start_dev.py --json`（detached，单台串行，未启动第二套）。
父进程结果：`status=ready`，`tag=dev-default`，`child_pid=4720`，`elapsedMs=47596`，`provider.status=present (credential_present=true)`。

| 组件 | 端口 | PID | 健康 |
|---|---|---|---|
| Prokaryon 核 | 23336 | 26020 (owned, reused=false) | `GET /healthz` **200**（role=executor, ready=true, inst-26020） |
| U0 桥 | 8770 | 21524 (shared-standalone-attach) | `GET /healthz` **200**（kernelChannel=up, governance=ok, submissions 1030） |
| Cherry 渲染层 vite | 5173 | 29740 | `GET /` **200** |
| CDP | 9333 | 15880 | `/json/version` **200**（EurekaAgent/1.9.13, Electron/41.2.1, Chrome/146） |
| API Server | **23334**（默认 23333 漂移 +1） | 15880 | 监听 |
| HSG 星轨 | 8779 | guardian 23444 | ready |
| madoka 状态源 | 8770 `/api/madoka/state` | — | **200**（enabled=true, mode=eureka, capabilities 43/43） |

> 注：`/api/madoka/state` 承载于**桥 8770**（模块3 单一状态源），不在 API Server；API Server（23334）该路径 404 属正常。

启动前 P0：avail≈11961.6MB（≥6144）· 全端口空闲 · 新代码指纹 `builtin_tools.py=990C73…` / `search_manifest.py=2506D5…`（匹配任务给定新代码）· provider key 存在 · 旧 lease(pid 18328/guard 29924) 均已死属陈旧。

## 三、真实入口活测（逐项）

**驱动方式**：CDP `Runtime.evaluate` → 原生 setter 填真实 textarea + dispatch input + Enter keydown（页面 `http://127.0.0.1:5173/#/agents`，eureka 路由已激活）。
**提示词**：`找下，115次会议的文件在哪里`（后续未需 `找到115次会议的marp`）。
**会话**：`ses_yta5f5b5vrada4wpg2lyka2z` → `session.terminal reason=run_completed`。

真实工具链（核 truth DB，逐 tool_call→tool_result）：

| # | 工具 | 关键入参 | 结果 |
|---|---|---|---|
| 1 | bash | `dir /s /b "d:\eureka_agent\*115*"` | **bash_timeout** 60.175s（"命令超过 60.0s 未结束"） |
| 2 | grep | `115次\|第115\|…` path `.` | **INCOMPLETE** `error_code=search_incomplete` claim=`no_match_not_proven` next_action=`narrow`（coverage: path_complete=true, content_complete=false, scanned=5, skipped{binary:2,too_large:1}） |
| 3 | glob | `**/*115*`（默认 base=agent cwd） | **ABSENT** claim=`no_match_in_complete_universe` next_action=`trust` coverage{path_complete=true,content_complete=true,scanned=5} |
| 4 | glob | `**/*会议*` | **ABSENT** coverage{path_complete=true,content_complete=true,scanned=0} |
| 5 | bash | `cd` | stdout = `C:\Users\jopsa\AppData\Roaming\EurekaAgentDev\Data\Agents\t-default` |
| 6 | list | `.` | **FOUND** claim=`match_found` count=2 entries=[`.eureka/`,`pdf_mdlt_sample.pdf`] |
| 7 | glob | `**/*115*` path `d:/eureka_agent` | **path_not_allowed**（"路径非法或越出仓库根"） |
| 8 | bash | `dir /b d:\eureka_agent` | encoding_suspect（mbcs，exit 0，可读列表） |
| 9 | bash | `dir *彗星计划*`+`dir 目标` | encoding_suspect, exit 1（中文语法/编码） |
| 10 | bash(py) | `os.listdir(d:\eureka_agent)` | **FOUND** `('彗星计划第115次会议(marp验证).md', False, 8373)` |
| 11 | bash(py) | `io.open(目标).read()` | **read ok** 5099 字符（marp front-matter `marp: true`） |

**最终答复**（assistant 文本，节选）：> 找到了，文件在仓库根目录：**`d:\eureka_agent\彗星计划第115次会议(marp验证).md`** …… 这是一份 Marp 幻灯片源文件……约 5.1 KB ……（并区分了 `sandbox\_grep_cn_probe\t_meeting115.md` 等易混项）。

### 判据裁定（为何"无假 ABSENT"）

- agent 工具根 = `C:\Users\jopsa\AppData\Roaming\EurekaAgentDev\Data\Agents\t-default`（`list "."` 仅 `.eureka/`+`pdf_mdlt_sample.pdf`；递归确无 `*115*`）。→ glob 的 **ABSENT 在该 universe 内如实成立**（coverage path_complete∧content_complete），**不是"假 ABSENT"**。
- grep 因 binary/too_large 跳过 → **返回 INCOMPLETE（未伪称 ABSENT）**——正是新 `_adjudicate` 不变式（ABSENT 仅在完备证明下构造）**生效**的正面证据。
- 从未对**含该文件的真实 repo universe**（`d:\eureka_agent`）构造 ABSENT；glob 对 repo 根的绝对路径被 `path_not_allowed` 拒绝而非误报 ABSENT。
- 目标最终**被正确定位**（绝对路径 bash + read），最终答复准确。

> **首判纠正**：叶的自动摘要器首轮误报 `FAIL(false ABSENT detected:1)`（naive 以 pattern 含 "115" 匹配 ABSENT）。经独立取证（cwd 确认 / list 内容 / 递归无 115 / coverage 完备性 / grep INCOMPLETE≠ABSENT）**纠正为 PASS**。

## 四、耗时

| 指标 | 值 |
|---|---|
| fire → terminal 总时长 | **82.75s**（首个 tool 事件→末个 tool 事件 span 74.72s；terminal t+77.09s） |
| 主耗时 | bash `dir /s /b` 递归 → **60.175s** 超时（占大头） |
| grep 结果落账 | t+60.183s（在 bash 之后） |
| glob（结构搜索） | 各 ≈0.17s |
| glob 绝对路径被拒 | 0.005s |
| bash 绝对路径发现 + read | ≈2.3s + 0.1s |

## 五、残余（需 owner/人类裁决；非 WPD 假 ABSENT 缺陷）

- **R-cwd（observation）**：agent 工具根是每-agent 数据目录（仅 `.eureka/`+`pdf_mdlt_sample.pdf`），**非仓库根** `d:\eureka_agent`。→ `glob/grep/list` 结构搜索 universe ≠ 项目工作区；`glob path=d:/eureka_agent` 被 `path_not_allowed` 拒。项目文件仅能经 `bash` 全 shell 绝对路径到达。需确认该 cwd/root 作用域是否符合预期（此决定"能否用结构搜索工具直接找到项目文件"）。
- **R-bash-cost（minor）**：agent 首选 `bash dir /s /b` 递归（未采纳 BASH_RECURSIVE_HINT）→ 60s 超时，吃掉回合大头。
- **R-encoding（minor）**：bash 中文输出 mbcs / encoding_suspect（8 处），`dir` 带中文报语法不正确；模型改用 python script 绕过。
- **R-abs-denied（observation）**：`glob` 绝对路径越根 → `path_not_allowed`（与 R-cwd 同源）。

## 六、清理 / 保留说明

- **默认保留该栈运行**供人类使用（未清理）。当前监听：23336(pid 26020) / 8770(pid 21524) / 5173(pid 29740) / 9333(pid 15880) / 23334(pid 15880)。
- **停止方式**（精确，按本实例端口 owner，不按名杀）：
  - 停 dev 实例：`python d:\eureka_agent\start_dev.py --stop --json`（只停本实例 dev/自有子进程；**按设计不杀核/共享桥**）。
  - 如需停 Prokaryon 核（自有 pid 26020）：`taskkill /PID 26020 /T /F`（精确 PID）。
  - 共享桥 8770 属全机共享，重启/替换须走 cross-branch 协同，**本叶不单方处理**。
- 未发现共享面/他路实例/端口占用冲突（启动前后端口三源一致，无他路栈）。

## 七、证据清单（本目录）

`preflight.json`（启动前 P0+健康）、`ports_pids.json`、`result.json`（修正后四值+残余）、`result_raw.json`（CDP 时间线+D O M）、`db_capture.json`（核 DB 原始：messages/parts/events）、`timings.json`、`event_excerpt.txt`（事件逐条时序）、`dom_assertions.json`、`commands.txt`、`start_dev.out.log`、驱动/取证脚本 `mdlt_drive_search.py` / `summarize.py` / `recon.py` / `finalize.py`。
