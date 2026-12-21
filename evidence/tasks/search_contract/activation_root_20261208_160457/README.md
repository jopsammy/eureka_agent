# Activation Root — 根修正复跑（workspace_root = D:/eureka_agent）

> 角色：activation/verification 叶（根修正复跑）。证据类型：**通道B 真实产品链（桥 bridge→kernel）**；CDP 仅观测 DOM。ad-hoc activation（非注册 MDLT recipe）。**叶不自闭合**，交父线程/人类裁决。
> 证据目录：`test_reports/search_contract/activation_root_20261208_160457/`

## 〇、正面回答主线程核验

- **确认**：上一轮 `ses_yta5f5b5vrada4wpg2lyka2z.workspace_root = C:/Users/jopsa/AppData/Roaming/EurekaAgentDev/Data/Agents/t-default`，**不是** `D:/eureka_agent`。上一 PASS 只证明 WPD 在该沙箱 universe 内自洽，**不代表 12:09 事故场景（workspace_root=D:/eureka_agent）**。
- 本复跑把工具根**真设为 `D:/eureka_agent`**（新会话）并复测。
- **未重启/未停止共享栈**（23336/8770/5173/9333 前后同 PID）；未改代码；单轮均 ≤5min；真实 provider `deepseek/deepseek-flash`；密钥未打印。

## 一、根修正（任务项1）— PASS

经桥 `POST /api/session`（`location.directory=D:/eureka_agent`；桥转发 location→adapter create_session；**未改代码**）创建：
- 新会话 **`ses_sfdsl3haohqjgqk6d4vh7akv`**
- `session.created.data.workspace_root = "D:/eureka_agent"`，`info.metadata.workspace_root = "D:/eureka_agent"`，kernel `GET /session` metadata 同值 → **三证一致**。

## 二、真实入口活测（任务项2）

### 自然首轮（prompt `找下，115次会议的文件在哪里`）
| # | 工具 | 关键入参 | 结果 |
|---|---|---|---|
| 1 | bash | `powershell Get-ChildItem d:\eureka_agent -Recurse -Filter *115*` | encoding_suspect(mbcs) + 注入 BASH_RECURSIVE_HINT；**≈13.1s** |
| 2 | grep | `第\s*115\s*次\|...` path `.` max 50 | **state=FOUND** count=16, `truncated=true, truncate_reason=budget, scanned=20000, content_complete=false`；16 命中**全落 `.trae/documents/` 记录该事故的文档**（非目标文件本体） |
| 3 | bash | `powershell Get-ChildItem ... -File -like '*彗星*'` | 命中 `彗星计划第115次会议(marp验证).md  8373  2026/12/8 12:25:52` |

- 最终答复：**"文件在工程根目录：`d:\eureka_agent\彗星计划第115次会议(marp验证).md`（8,373 字节）"**（并诚实说明 grep 命中仅落文档、coverage budget）。
- **首工具 = bash**（模型先 powershell 递归再 grep，未用 glob/list）。总 25.11s。
- `absent_over_root = 0` → 无假 ABSENT。

### 强制结构搜索复跑（同一会话，prompt 要求**仅用 glob/list**）
| 工具 | 结果 |
|---|---|
| **glob `**/*115*`** | **state=FOUND** claim=match_found count=69，`universe.base="."`(=D:/eureka_agent)，`coverage{path_complete=false,content_complete=true,stale=true}`，**返回路径含根级 `彗星计划第115次会议(marp验证).md`** |
| **list `.`** | **state=FOUND** count=200 scanned=751 `stop_reason=max_results`，**返回含同一根级文件** |

- **`absent_over_root = 0`、`search_incomplete = 0`**。
- **结论：glob/list 结构搜索真正覆盖仓库根 `D:/eureka_agent`，并 FOUND 目标文件本体（非 bash 绝对路径）。无假 ABSENT。** glob `stale=true/path_complete=false` 但作为**正例见证**仍可用并返回目标——新的 stale-正例 / 不构造假 ABSENT 语义按预期工作。

### 逐项 PASS/FAIL/BLOCKED/UNDECIDABLE
| 项 | 结果 | 依据 |
|---|---|---|
| 1 会话 root=D:/eureka_agent | **PASS** | 三证一致 |
| 2a glob/list/grep 工具根=仓库根 | **PASS** | universe.base="."；list 列出根级目录 |
| 2b 目标由 glob/list 结构搜索 FOUND（非 bash） | **PASS**（强制复跑证成）| glob/list 均返回精确根级目标；**caveat**：自然首轮模型自选 bash+grep 未用 glob/list |
| 2c WPD state/coverage/next_action | **PASS** | glob/list/grep 均携带 |
| 2d search_incomplete/partial | **PARTIAL_SEEN（无 INCOMPLETE-ok=false）** | grep truncated=budget/content_complete=false（partial）；本轮无 search_incomplete 事件 |
| 2e 无假 ABSENT | **PASS** | absent_over_root=0（两轮）|
| 3 UI 显示 INCOMPLETE receipt（补 V2 R-5/BLOCKED-8）| **UNDECIDABLE/BLOCKED** | 根会话经桥创建不在 Cherry agents.db→UI 不显示；本轮无 ok=false INCOMPLETE；`#/agents` DOM `data-search-receipt*` 锚点 n=0 |

## 三、对照与产品 UX 结论（任务项4）

| 入口 | workspace_root | 结构搜索能否覆盖项目仓 | 目标如何被找到 |
|---|---|---|---|
| **默认 `#/agents` → `t-default` agent**（上轮/常规用户入口）| `C:/Users/jopsa/AppData/Roaming/EurekaAgentDev/Data/Agents/t-default`（仅 `.eureka/`+`pdf_mdlt_sample.pdf`）| **否**（universe=agent 数据目录）| 仅靠 bash 绝对路径（上一轮）|
| **本复跑（显式 root=D:/eureka_agent）** | `D:/eureka_agent`（项目根）| **是**（glob/list/grep universe=项目根）| **glob/list 结构搜索 FOUND**；自然轮 bash+grep |

**结论 / UX 缺口**：默认 `t-default` agent 的 workspace_root 绑定的是 **agent 数据目录**而非项目根。用户在 `#/agents` 问"找 115 会议文件"时，结构搜索工具被 scope 到数据目录 → **看不到项目仓**，只能靠 bash（完整 shell）绝对路径兜底——这正是 12:09 事故与上轮依赖 bash 的根因。**做真实项目检索/工作应选/建 `workspace_root=D:/eureka_agent` 的会话**；当前 UI 无可见工作区选择器（composer 的 `@ 选择路径` 是附件路径，非工作区根）。建议产品侧：入口可选项目根工作区，或 dev 默认 agent 的 workspace_root 指向项目根，或显式展示/切换 workspace_root。

## 四、残余
- **UX-default-workspace（product-gap）**：默认入口不绑项目根，结构搜索看不到仓（见三）。
- **model-bash-first（observation）**：自然轮模型先 bash(powershell 递归)→grep→bash；产品已注入 BASH_RECURSIVE_HINT 但晚于决策。结构搜索能力已由强制复跑证成。
- **grep-budget-partial（observation）**：大仓 `grep path='.'` 命中 max_files=20000 预算（scanned=20000, content_complete=false, truncated=budget）；本次 16 命中系 `.trae` 文档引用而非目标本体。诚实标注 truncation（非旧静默假否定），但大仓内容检索覆盖不足以必命中根级目标本体。
- **ui-receipt-unverified（verification-gap）**：根会话桥建不在 UI + 本轮无 INCOMPLETE + DOM 无 receipt 锚点(n=0) → V2 R-5/BLOCKED-8 未证实。

## 五、清理 / 保留
**未重启/未停止共享栈**（仅创建 1 个桥会话并发 2 次 prompt）。当前：23336(26020)/8770(21524)/5173(29740)/9333(15880)/23334(15880) 均 LISTEN，PID 与启动时一致。停止方式（如需，按本实例精确清理，勿按名杀）：`python d:\eureka_agent\start_dev.py --stop --json`；停核 `taskkill /PID 26020 /T /F`；共享桥 8770 重启须走跨线协同，本叶不单方处理。

## 六、证据清单
`result_root.json`（合并逐项结论）、`result.json`/`result_raw.json`（自然轮）、`result_glob.json`/`db_capture_glob.json`（强制 glob/list 复跑）、`db_capture.json`（自然轮原始 DB）、`preflight.json`、脚本 `create_probe.py`/`mdlt_drive_root.py`/`followup_glob.py`/`confirm_glob.py`/`extract_grep_msg.py`。
