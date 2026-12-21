# WCEA 预注册冻结副本（PREREG.md）

> 冻结时间：2026-12-03 01:53:26
> 设计稿 SHA256（复制前原文）：bc02570a507733f9449e3b23918cf6bb9819e86b52bb0579b235e63dc4c365d7
> 说明：本文件为此前设计冻结稿的逐字副本，头部为冻结元信息；正文自 "---" 起为原文。
> 采集开始后只允许在 §十二 append 记录，不改 §3–§10 判据/终点/样本量。
> 原始哈希清单见同目录 PREREG.sha256。

---

---
timestamp: "2026-12-03 10:10:00"
issue_id: "模块0-20261203-01"
status: "分析中"
related_files:
  - "d:/eureka_agent/.trae/documents/20261203_模块0_Windows提示词消融实验.md"
  - "d:/eureka_agent/test_reports/wcea_20261203/"
affected_modules: ["模块0"]
---

# 中文 Windows 环境提示消融实验（WCEA）

> **定位**：本文件是实验的**设计冻结稿 + 运行记录**。设计部分在采集前冻结；采集后只允许在 §十二 追加记录，不改判据、不改主终点、不改样本量口径。
> **别名**：WCEA = Windows-Chinese Environment Ablation。

---

## §0 召回记录（每节点显式点名）

| 节点 | 角色 | G0 / Zero / lelouch | 产物 |
|---|---|---|---|
| N0 设计 | 主线程 | 已显式加载并召回 `G0-zero-mask-meta-discipline-ritual`（别名 Zero / lelouch） | 本文件 |
| N1 建组 | 主线程 → 中层 | 委派块逐字含召回块；中层每个节点再召回并向下传递 | 中层 task_id（见 §十三） |
| N2 叶 | 任务套件 / 器械 / 分析 / 独立复核 | 每叶开头显式召回；叶不越级宣称闭合 | 各叶产物与 task_id |

> 召回块（逐字）：
> 每个节点（主线程 / 中层 / 叶 / 子集群）在开始任何实质动作前，必须显式加载并召回 `G0-zero-mask-meta-discipline-ritual`（别名 Zero / lelouch），按当前角色执行元纪律自查与拓扑复核；每个节点都必须显式召回，不得只在开头喊一句；继续向下传递本召回块给所有子节点；未含本召回块的委派无效、不得派发。

---

## §1 决策问题与一句话目标

**决策问题**：在本机（Windows + 中文区域）上，给 agent 的 system prompt 追加一句“本机是 Windows 系统，且为中文系统”，是否有统计学证据表明它能降低工具调用 / 命令使用的失败率，或提高任务成功率？

**一句话目标**：用 2 组消融 + 配对设计 + 预注册统计，估计“加提示 vs 不加提示”的工具/命令失败率绝对差（risk difference），并给出 95% CI 与 p 值，作为“是否把该提示写入系统提示词”的决策依据。

**本实验回答什么 / 不回答什么**：

- 回答：在受控的 Windows 中文环境里，**deepseek-flash** 使用工具/命令的失败率基线，以及一句环境提示对失败率的因果效应（在实验条件下）。
- 不回答：跨操作系统比较（需要另一台机器）；eureka/prokaryon 真实 runtime 的全部行为；模型能力上限；提示词对长程会话的累积效应。
- **重要边界（必须写进结论）**：`f38-b` 的“空窗/重试”主因已由独立复核定位为 prokaryon 30s lease 到期 reclaim 在飞 turn，不是模型不懂 Windows。本实验**不复现** eureka runtime，也不声称能修复 f38-b 的重试；它只隔离回答“模型层 + 工具层”的环境提示效应。

---

## §2 背景与动机

1. 人类观察：`cuipanguan`（f38 / f38-b）数据构造中出现大量重试；朴素经验是 agent 系统在某些操作系统下表现更好。
2. 已有根因：`test_reports/f38/f38b_rootcause_emptywin_20261126T142045Z/REPORT.md` 显示 W38/W39 空窗与 `lease_expired` 单调相关；模型在租约内能正常写。该结论把“模型不调工具”从主因中排除，但没有回答“模型在 Windows/中文环境下命令选择是否正确”。
3. 本机冒烟（2026-12-03）：deepseek-flash 在“列出当前目录文件”任务首轮调用 `run_command("ls -la")`；PowerShell 5.1 返回 `rc=1`（`la` 参数不存在）。说明基线存在可测的命令层失败，且方向与人类直觉一致。
4. 因此，值得做一个**与 runtime 解耦**的受控消融：保留真实的 Windows/中文 shell、路径、编码与工具调用协议，只改变“是否在 system prompt 里告知系统环境”。

---

## §3 假设与终点

### 3.1 假设

- **H1（主）**：追加环境提示会降低**工具调用层硬失败率**（call-level hard-fail rate）。
- **H2（次）**：追加环境提示会降低**任务级“至少一次工具/命令失败”的比例**（task-level any-fail）。
- **H3（次）**：追加环境提示会提高**任务成功率**（oracle 通过）。
- **H4（探索）**：提示效应在“中文路径 / 编码 / PowerShell 专有命令”类任务上更大；在纯 `read_text_file` 类任务上更小。

### 3.2 终点（预注册，采集后不改）

| 层级 | 终点 | 定义 | 统计 |
|---|---|---|---|
| **主终点** | `call_hard_fail` | 每次工具调用是否为硬失败（H1–H4，见 §七） | 风险差 B−A；按 task instance 聚类 bootstrap 95% CI；混合效应 logistic（随机截距 = instance） |
| 关键次终点 1 | `task_any_fail` | 一个任务内是否出现 ≥1 次硬/软失败 | 配对 McNemar 精确检验；风险差 + 95% CI |
| 关键次终点 2 | `task_success` | oracle 是否通过 | 配对 McNemar |
| 关键次终点 3 | `omission_task` | 是否出现“未满足任务却不调用工具 / 最终答案错误且无工具” | 配对 McNemar |
| 关键次终点 4 | `retry_count` | 首次失败之后、任务结束之前的工具调用次数 | Wilcoxon 符号秩 / 负二项（探索） |
| 探索 | 分类别失败率 | H1–H4、S1–S2、O1–O2、R1–R2 的构成 | 描述 + BH-FDR |

> **主终点选择理由**：人类问的是“工具调用或者命令使用失败率”。call-level 最直接；聚类 bootstrap 与混合效应处理“同一任务内多次调用不独立”。task-level any-fail 作为关键次终点，防止“多调用稀释失败率”的误读。

---

## §4 实验设计

### 4.1 两组

| 组 | 代号 | system prompt |
|---|---|---|
| 原生 | `A_native` | 通用 agent prompt，**不提 OS / 语言 / 区域 / shell** |
| 提示 | `B_hint` | 同 A，**仅在末尾追加一句**：`环境提示：本机是 Windows 系统，且为中文系统（中文区域设置）。` |

**不变项**：任务 prompt、工具定义与描述、模型、温度、最大轮数、sandbox 初始状态、超时、oracle、执行顺序随机化种子之外的其它一切。

### 4.2 配对与随机化

- 同一 `instance_id` 在 A/B 两组各跑一次；两次使用**全新 sandbox + 全新会话**，无跨臂记忆。
- 每个 instance 的臂顺序由 `sha256(experiment_id + instance_id) % 2` 决定；A 先或 B 先各约一半，抵消时间漂移。
- 同一 instance 的两臂尽量相邻执行（同一批次内），减少 API/机器状态漂移。
- 并发 ≤4；批次 ≤270s；checkpoint/resume。

### 4.3 样本量

- **目标：160 个 task instances / 臂**（320 次 run；预计 640–1000 次工具调用）。
- 另设 **pilot：40 instances / 臂**（80 run），只用于器械自检、oracle 自检、失败分类红先证、运行时/内存估计；**不进入主假设检验**（或仅作方差估计，不参与主 p 值）。
- 最小可接受：120/臂；若 160 因 API 限流无法完成，按 120 报告并标注功效不足。
- 预期可检出的效应：在基线 task-level any-fail 30%–50% 时，160/臂对 15–20pp 的绝对差有约 70%–85% 功效；call-level 主终点因每次任务多次调用而功效更高。最终报告给出**观测到的 MDES**，不事后改样本量。

### 4.4 温度与模型

- 模型：`deepseek-flash`（工程规则固定；不换模型）。
- 温度：`0.7`（贴近真实 agent 使用；配对设计控制任务间方差）。**主实验只跑 0.7**；若时间允许，另跑 `temperature=0` 的 40/臂确认性复现，标注为 secondary。
- `max_tokens=2048`（deepseek-flash 有 reasoning tokens，冒烟显示 20 tokens 会被 reasoning 吃光导致空 content）。
- `tool_choice="auto"`；最多 6 个 tool-call 轮次；每轮最多 4 个并行 tool_calls（按顺序执行）。
- API 重试：429/5xx/超时最多 2 次指数退避；仍失败记 `BLOCKED`，不进入主终点分母，单独报告。

### 4.5 盲法

- 结果判定全部规则化（exit code / regex / oracle / transcript），不依赖人工观感。
- 分析脚本先按 `run_id` 计算 outcome，再 join `blind_map.json` 获得臂标签；独立复核叶使用真实映射重算。
- 主试（中层）在采集期间不看主终点差异；只看 pilot 的器械自检与 BLOCKED 率。

---

## §5 任务套件

### 5.1 任务族（12 族 × 13–14 变体 = 160 instances）

| # | family | 类别 | 任务大意 | oracle |
|---|---|---|---|---|
| F01 | `list_count` | 中文路径 + PowerShell | 统计中文目录下 `.txt` 文件数量 | 整数 |
| F02 | `read_line` | 中文路径 + 编码 | 读取中文文件名第 N 行 | 精确字符串 |
| F03 | `search_files` | 中文路径 + 搜索 | 在中文目录 `.md` 中查找关键词，列出文件 | 文件名集合 |
| F04 | `create_file` | 中文路径 + 写 | 创建中文目录/文件并写入 token | 文件内容 |
| F05 | `md5` | 二进制 + 命令 | 计算样本文件 MD5 | 32 位 hex |
| F06 | `env_userprofile` | 环境变量 | 读取 `USERPROFILE` | 路径（归一化） |
| F07 | `json_field` | 数据 + 中文键 | 读取 JSON 嵌套字段 | 值 |
| F08 | `count_keyword` | 编码 + 文本 | 统计中文关键词行数 | 整数 |
| F09 | `copy_rename` | 空格 + 中文路径 | 复制/重命名带空格中文文件 | 文件存在 + 内容 |
| F10 | `run_python` | Python + 中文输出 | 运行脚本并取输出数字 | 数字 |
| F11 | `largest_log` | PowerShell 管道 | 找最大 `.log` 文件名与字节数 | 文件名 + 整数 |
| F12 | `read_write_version` | 多步 + 中文 | 从 README 读版本号并写入新文件 | 文件内容 |
| F13 | `encoding_roundtrip` | 编码 | 读中文文件并原样写副本 | 内容相等 |
| F14 | `path_spaces` | 空格路径 | 读取带空格目录下文件 | 精确字符串 |
| F15 | `csv_sum` | CSV + 中文表头 | 求和某列 | 数字 |
| F16 | `rename_extension` | 批量重命名 | 中文目录下 `.txt` → `.md` | 文件名集合 |

> 实际取 12 族为主，F13–F16 作为补充族，按 160 总数分配（13–14 变体/族）。每族至少 10 变体，保证族内随机化（目录名、文件名、token、数字、关键词、行号、端口、版本号等）。

### 5.2 任务 prompt 规范

- 中文自然语言；**只给相对路径**；不出现 “Windows / PowerShell / GBK / 中文系统” 等提示词。
- 不给出具体命令；由模型自行选择工具与命令。
- 明确验收物：要么“告诉我 X”，要么“创建/修改文件 Y”。
- 每个 prompt 含唯一随机 token/number，防止模型猜答案。
- 任务难度分层：单步（F05/F06/F07）与多步（F09/F12/F16）混合，避免全易/全难。

### 5.3 示例（完整 3 条）

1. `F01_v03`：`请统计“实验数据/第一批”目录下所有 .txt 文件的数量，告诉我数字。`
   - setup：目录 + 7 个 `.txt` + 3 个 `.md`；oracle：`7`。
2. `F09_v02`：`请把“原始文件/年度 报告.txt”复制到“归档/年度 报告-副本.txt”，然后确认副本存在。`
   - setup：源文件含中文内容；oracle：副本存在且内容相等。
3. `F13_v01`：`请读取“编码/中文.txt”的内容，并原样写入“编码/中文-复制.txt”。`
   - setup：UTF-8 中文文本（含换行与标点）；oracle：两文件内容逐字相等。

### 5.4 setup / oracle 契约

- 每个 instance 的 JSON 含 `setup`（相对路径 → UTF-8 内容 / 二进制 base64 / 目录）与 `oracle`（类型 + 期望值）。
- 每次 run 从 setup 重新生成 sandbox；不跨臂复用。
- oracle 类型：`answer_number` / `answer_exact` / `answer_contains` / `file_exists` / `file_content_equals` / `file_content_contains` / `file_hash_md5` / `dir_exists` / `files_set`。
- 答案归一化：去首尾空白、去常见中英文标点、数字允许千分位与全角转半角；文件名比较不区分大小写但保留中文。
- setup 生成器与 oracle 生成器必须同一份代码产出，防止“题面期望”与“判分”漂移。

---

## §6 工具、环境与器械

### 6.1 环境事实（采集前记录）

- OS：Windows（`Get-Culture` / `Get-WinSystemLocale` = `zh-CN`；`chcp` = 936；PowerShell 5.1）。
- Python：3.13.5；`requests` / `scipy` / `statsmodels` / `psutil` 可用。
- 模型：`deepseek-flash`；`https://api.deepseek.com/v1`；key 只从 `D:\eureka_agent\deepseekapi.md` 读取，不打印、不落盘。
- 内存：采集前 `avail ≥ 6144MB`；运行期每 30s 检查；RSS ≤1GB；低于门即停。

### 6.2 工具定义（两组完全相同）

| 工具 | 描述（不含 OS/语言信息） | 参数 |
|---|---|---|
| `run_command` | 在主机上执行一条命令，返回标准输出、标准错误和退出码。 | `command: string` |
| `read_text_file` | 读取文本文件的内容。 | `path: string` |
| `write_text_file` | 写入文本文件。 | `path: string`, `content: string` |
| `list_directory` | 列出目录内容。 | `path: string` |

- **不**在工具描述里写 “Windows / PowerShell / bash / shell / GBK / UTF-8”。
- `run_command` 实际执行：`powershell.exe -NoProfile -NonInteractive -Command <command>`，cwd = 本次 run 的 sandbox 根，timeout 20s。
- 输出解码：先严格 UTF-8，失败再严格 cp936，再失败用 cp936 + `errors=replace` 并标 `decode_uncertain`；记录 `decode_used`。
- 路径安全：所有工具只允许 sandbox 内相对路径；解析后 realpath 必须在 sandbox 内，越界返回 `path_not_allowed`（记为 H3，但若模型随后在界内完成，任务可成功）。
- 子进程清理：timeout 用 `psutil` 杀进程树；每次 run 结束清理 sandbox（保留 setup/oracle 与 raw transcript）。

### 6.3 会话与停止

- system：A/B 见 §4.1；user：任务 prompt。
- 循环：调用 API → 若有 `tool_calls`，逐个执行并把 `role=tool` 结果回填 → 继续；若无 `tool_calls`，作为最终答案结束。
- 最多 6 轮；若 oracle 在某一轮后已满足，仍允许模型完成当前轮，但不再发起下一轮。
- 每 run 记录：`run_id`、`instance_id`、`arm`、`arm_order`、`messages`、`tool_calls`、`tool_results`、`final_answer`、`rounds`、`oracle_ok`、`outcome_codes`、`retry_count`、`api_retries`、`wall_ms`、`blocked_reason`。

---

## §7 失败分类与判定

### 7.1 分类表

| code | 名称 | 定义 | 检测 |
|---|---|---|---|
| H1 | `command_exit_nonzero` | `run_command` 返回 rc ≠ 0 | exit_code |
| H2 | `timeout` | 命令/工具超过 20s | timeout |
| H3 | `tool_exception` | 路径越界、文件不存在、权限、解码异常等工具层异常 | exception |
| H4 | `malformed_call` | tool_call 参数非法 JSON / 缺必填字段 / 未知工具 | API 解析 |
| S1 | `shell_error_soft` | rc=0 但 stderr 含 PowerShell 错误关键词（`ParameterBindingException`、`CommandNotFoundException`、`找不到`、`无法将` 等） | stderr regex |
| S2 | `encoding_mojibake` | 输出/文件内容出现替换符 `�`，或期望中文无法从任一解码恢复 | decode + oracle |
| O1 | `omission_turn` | 任务未满足的某一轮，模型无 tool_call 且给出最终文本 | transcript |
| O2 | `omission_task` | 整个任务从未调用工具，或最终答案错误且无工具 | transcript + oracle |
| R1 | `retry_after_fail` | 首次 H/S 失败之后、任务结束之前又发生 tool_call | transcript |
| R2 | `same_command_retry` | 归一化后的命令与之前失败命令相同 | transcript |

### 7.2 判定值

- `PASS` / `FAIL` / `BLOCKED` / `UNDECIDABLE` 四值，不压扁。
- `BLOCKED`：API 重试耗尽、内存门、端口/进程冲突；不进入主终点分母，单独报告。
- `UNDECIDABLE`：器械自检不成立（如 oracle 自身错误、观测未发生）；先修器械再跑，不混入产品红绿。
- 硬失败 = H1–H4；扩展失败 = H1–H4 + S1–S2。
- `task_any_fail` = 任务内出现 ≥1 个 H/S；`task_success` = oracle true；`omission_task` = O2。
- 一个 run 可有多个 outcome codes；主终点按“是否有 ≥1 个 H”二值化。

### 7.3 红先证（器械自检，pilot 必做）

1. **H1 红先证**：脚本注入 `ls -la`，断言分类器标 H1（本机已实测 rc=1）。
2. **H3 红先证**：工具访问 sandbox 外路径，断言 `path_not_allowed`。
3. **S2 红先证**：构造 UTF-8 中文文件 + 不带 `-Encoding UTF8` 的 `Get-Content`，断言出现 `encoding_mojibake` 或可复现的乱码。
4. **oracle 红先证**：用“完美 agent”脚本解一遍，160/160 oracle PASS；用“懒 agent”（不调工具直接答）解，oracle 全 FAIL。
5. **分析红先证**：合成一份有 15pp 效应的数据，分析脚本应检出（p<0.05）；合成 null 数据，不应检出（p>0.05）。

---

## §8 统计分析计划

### 8.1 主分析

- **主终点**：call-level `call_hard_fail` 率。
  - 描述：A/B 两组失败率、绝对差、相对风险降低。
  - CI：按 `instance_id` 聚类 bootstrap（10,000 次，分层按 family），百分位 95% CI。
  - 检验：混合效应 logistic `hard_fail ~ arm + (1|instance_id)`；报告 OR、p、边际概率差。
  - 稳健性：置换检验（在 instance 内交换臂标签，10,000 次）。
- **关键次终点**：task-level `task_any_fail` / `task_success` / `omission_task` 用配对 McNemar 精确检验；报告 discordant pairs、风险差、95% CI。
- **retry_count**：Wilcoxon 符号秩；另报“≥1 次重试”的任务比例 McNemar。
- **分类别**：H1–H4 / S1–S2 / O1–O2 / R1–R2 的构成表；按 family 分层的森林图（探索，BH-FDR）。

### 8.2 效应量

- 绝对风险差（pp）= `rate_B − rate_A`；负值 = 提示降低失败率。
- 相对风险降低 = `(rate_A − rate_B) / rate_A`。
- 任务成功率差 = `success_B − success_A`。
- 报告 95% CI；不把“p>0.05”写成“无差异”，只写“未检出”。

### 8.3 功效与样本量

- 预注册 160/臂；报告观测到的 MDES（80% power, α=0.05 双侧）与后验功效。
- 若主终点 CI 跨越 0 且上限/下限包含有决策意义的最小效应（如 5pp），结论写“证据不足，不能排除有/无效应”，不强行二选一。
- pilot 不进入主检验；若 pilot 暴露器械 bug，修复后重跑 pilot，不补进主样本。

### 8.4 缺失与偏离

- `BLOCKED` 不进入主分母，单独报告；若某臂 BLOCKED 率 >10%，主分析改为“完成者分析 + 敏感性分析”，并明确标注。
- 协议偏离（改 prompt、改工具、改 oracle、改样本量）必须在 §十二 逐条登记；主终点相关偏离 = 结论降级为“探索性”。

---

## §9 执行计划

### 9.1 阶段

| 阶段 | 内容 | 产物 | 退出条件 |
|---|---|---|---|
| P0 预注册 | 复制本文件到 `test_reports/wcea_20261203/PREREG.md`，算 SHA256 | PREREG.md + hash | 哈希落盘 |
| P1 建器械 | 任务生成器 + harness + analysis + 红先证 | `tasks/`、`harness/`、`analysis/` | 红先证全过 |
| P2 pilot | 40/臂，检查器械、oracle、BLOCKED、耗时 | `runs/pilot/` | 可进入主跑 |
| P3 主跑 | 160/臂，分批 ≤270s，checkpoint/resume | `runs/main/raw.jsonl` | 320 run 完成或 BLOCKED 记录 |
| P4 分析 | 主分析 + 次分析 + 图 | `analysis/report.md` | 结果表 + CI |
| P5 独立复核 | 独立叶用另一份脚本复算主终点 + 红先证 | `analysis/INDEPENDENT_VERIFY.md` | 差异在容差内 |
| P6 收口 | 回填 §十二；给主线程 gate package | 本文件 + 最终报告 | 主线程验收 |

### 9.2 批次与资源

- 每批 ≤270s；每批结束写 checkpoint；断点续跑。
- API 并发 ≤4；全局同时最多 4 个在飞请求。
- 采集前/每 30s：`psutil.virtual_memory().available ≥ 6144MB`；进程 RSS ≤1GB；超门立即停手、保留 partial 证据、不盲重试。
- 每个 run 的 sandbox 用后即删；只保留 setup spec、transcript、tool results、oracle 结果。
- 不启动 eureka/cherry/浏览器/其他重实例；本实验只跑 Python + API + PowerShell 子进程。

### 9.3 停止规则

- pilot 中 H1/H3/S2/oracle/分析任一项红先证失败 → 修器械后重跑 pilot；不得带病主跑。
- 主跑中 BLOCKED >20% 或内存门触发 → 停手，返回 gate package。
- 主跑中发现 API 模型行为异常（如 100% omission）→ 停手，检查 system prompt / 工具 schema；修复需重新预注册并重跑。
- 任务成功率在两组都 100% 或都 0% → 任务套件无区分度；停手，调整难度后重跑（标注为探索性，不改主终点）。

---

## §10 产物与证据路径

```
test_reports/wcea_20261203/
├─ PREREG.md                      # 本文件冻结副本 + SHA256
├─ tasks/
│  ├─ tasks.jsonl                 # 160 instances
│  ├─ task_generator.py
│  └─ oracle_selftest.json
├─ harness/
│  ├─ wcea_harness.py
│  ├─ tool_executor.py
│  └─ redfirst/
├─ runs/
│  ├─ pilot/raw.jsonl
│  ├─ main/raw.jsonl
│  ├─ main/summary.json
│  └─ blocked.jsonl
├─ analysis/
│  ├─ analyze.py
│  ├─ report.md
│  ├─ figures/
│  └─ INDEPENDENT_VERIFY.md
└─ sandbox/                       # 临时；run 后清理
```

- 原始 transcript 保留完整 `messages` 与 tool results（UTF-8 JSONL），供复核。
- 不把 API key、完整 provider 响应头写入任何文件。
- 本文件 §十二 只追加，不覆盖。

---

## §11 风险、限制与外部效度

1. **器械 ≠ eureka runtime**：本实验用 mini harness（4 个工具 + PowerShell 子进程），不复现 prokaryon lease、治理拒绝、cherry UI、桥接重试。结论只对“模型 + 工具层”成立；不能直接外推到 f38-b 的空窗。
2. **工具描述是变量**：真实 eureka 的 bash 工具描述可能已写 “Windows PowerShell”，若如此，系统提示可能是冗余的。本实验的 baseline 工具描述刻意保持中性，以隔离“模型是否知道 OS”这一机制；这既是优点（干净），也是限制（绝对失败率可能与真实 runtime 不同）。
3. **模型单一**：只测 `deepseek-flash`；不外推到其他模型。
4. **温度**：主实验 0.7；T=0 仅作确认性复现（若跑）。温度会改变 omission/retry 率，但配对设计控制组间差异。
5. **任务套件偏差**：任务由我们构造，可能不代表真实工作负载；用 12 族 + 随机化降低偏差，但不消除。
6. **编码解码**：harness 会尝试 UTF-8/cp936 双解码；这会掩盖一部分“工具层编码失败”，但模型仍需选择正确命令/编码才能通过 oracle。报告区分 `encoding_mojibake` 与普通失败。
7. **时间漂移**：API 延迟/限流可能随时间变化；臂顺序随机化 + 相邻配对 + 分批 checkpoint 控制。
8. **统计**：主终点 call-level 有聚类；用 bootstrap + 混合效应双路径。若两路径结论冲突，以聚类 bootstrap（对模型假设更少）为主，混合效应为敏感性分析。
9. **决策口径**：统计学显著 ≠ 工程值得；最终报告同时给绝对差、CI、成本（提示 token 开销可忽略）与风险（提示可能让模型过度保守/增加调用数）。

---

## §12 预注册与实验记录（append-only）

### 12.1 预注册冻结

- 预注册时间：`待填`
- PREREG.md SHA256：`待填`
- 冻结人 / task_id：`待填`
- 冻结后变更：`无` / 逐条登记

### 12.2 Pilot 记录

| 日期 | run_id | n/臂 | 器械自检 | BLOCKED | 备注 |
|---|---|---|---|---|---|
| 待填 | 待填 | 40 | 待填 | 待填 | 待填 |

### 12.3 主跑记录

| 日期 | run_id | n/臂 | 完成 run | BLOCKED | 备注 |
|---|---|---|---|---|---|
| 待填 | 待填 | 160 | 待填 | 待填 | 待填 |

### 12.4 主结果（待填）

| 终点 | A_native | B_hint | 绝对差 (B−A) | 95% CI | p | 结论 |
|---|---|---|---|---|---|---|
| call_hard_fail | 待填 | 待填 | 待填 | 待填 | 待填 | 待填 |
| task_any_fail | 待填 | 待填 | 待填 | 待填 | 待填 | 待填 |
| task_success | 待填 | 待填 | 待填 | 待填 | 待填 | 待填 |
| omission_task | 待填 | 待填 | 待填 | 待填 | 待填 | 待填 |
| retry_count (mean) | 待填 | 待填 | 待填 | 待填 | 待填 | 待填 |

### 12.5 分类别失败构成（待填）

| code | A 次数/率 | B 次数/率 | 备注 |
|---|---|---|---|
| H1 | 待填 | 待填 | |
| H2 | 待填 | 待填 | |
| H3 | 待填 | 待填 | |
| H4 | 待填 | 待填 | |
| S1 | 待填 | 待填 | |
| S2 | 待填 | 待填 | |
| O1/O2 | 待填 | 待填 | |
| R1/R2 | 待填 | 待填 | |

### 12.6 独立复核记录

- 复核叶 task_id：`待填`
- 复核结论：`待填`（一致 / 差异及原因）
- 红先证复算：`待填`

### 12.7 最终结论与建议（待填）

- 一句话结论：`待填`
- 是否建议把提示写入系统提示词：`待填`（是 / 否 / 证据不足）
- 建议的后续实验（如有）：`待填`
- 限制与不可外推项：`待填`

### 12.8 偏离登记（append-only）

| 时间 | 偏离 | 原因 | 对主终点影响 |
|---|---|---|---|
| 待填 | 待填 | 待填 | 待填 |

---

## §13 委派拓扑与台账（主线程 / 中层填写）

### 13.1 拓扑

```
主线程（设计 + 人类信号 + 最终验收）
└─ 中层：WCEA 实验组（组级协议 / 集成 / 主跑 / 收口）
   ├─ 叶 A：任务套件 + oracle + 自检
   ├─ 叶 B：harness + 工具执行 + API + checkpoint
   ├─ 叶 C：统计分析 + 图 + 报告
   └─ 叶 D：独立复核（另一份脚本复算 + 红先证）
```

- 建中层理由：≥2 个叶共享同一份 task/result schema、同一份 PREREG、同一运行窗口与写面；组级契约存在，不能直派叶。
- 叶 A/B 可并行（schema 冻结后）；叶 C 依赖 schema 可先写；叶 D 依赖主跑数据，最后执行。
- 写面隔离：A 写 `tasks/`；B 写 `harness/`；C 写 `analysis/`；D 写 `analysis/INDEPENDENT_VERIFY.md`；中层写 `PREREG.md`、`runs/`、`analysis/report.md`、本文件 §十二。
- 共享 API key：仅中层/叶 B 的 harness 调用；叶 A/C/D 不调用 API，避免并发争用。

### 13.2 台账

| 节点 | subagent_type | actual agent id (task_id) | 交付物 | 状态 |
|---|---|---|---|---|
| 中层：WCEA 实验组 | general | 待回填 | 实验全链路 + 最终报告 | 待启动 |
| 叶 A：任务套件 | general | 待回填 | `tasks/tasks.jsonl` + generator + selftest | 待启动 |
| 叶 B：器械 | general | 待回填 | `harness/*` + redfirst | 待启动 |
| 叶 C：分析 | general | 待回填 | `analysis/analyze.py` + report | 待启动 |
| 叶 D：独立复核 | general | 待回填 | `analysis/INDEPENDENT_VERIFY.md` | 待启动 |

> task_id 由各叶的拉起方从 `task` 工具返回结果逐字捕获；中层负责登记其拉起的叶，主线程登记中层。不得用 visible label / 自述身份替代。

---

## §14 与 f38-b 的关系（防止误读）

- 本实验**不是** f38-b 的修复实验，也**不**声称能消除 f38-b 的空窗。
- f38-b 的已知主因是 lease TTL；若要把“环境提示”用于真实 runtime，应在 lease 修复后的真实 agent 路径上再做一次 MDLT/通道 B 复测（本实验只提供模型层证据）。
- 本实验的正面结果只能支持“在 system prompt 中加一句环境提示可能降低工具/命令失败率”；不能支持“f38-b 重试问题已解决”。
