# f46-system-env-hint · 证据面（checklist.md）

> **锚位**：四锚点之「证据面」（定形 = `spec.md` / 结构 = `topology.md` / 执行 = `tasks.md` / 证据 = 本文件）。
> **纪律**：判据无独立证据 = 未定义；勾选至多表示动作完成，**闭合须证据**。
> **状态**：**已闭合（最终）**；人类 [V] 已裁；GN-004 第三轮 `CAUTION`（无 HARD）+ 最终 GN-004 `ses_dc4811e5effeZPAyP16AWQ7qtw` = `CAUTION`（无 HARD）；Homura 已固定 **v5/gen5**；FC1–FC13 已回填三值与证据；人类 2026-12-03 授权收口闭合。

## 一、闭合判据 → 工作包 → 独立证据映射（双向覆盖）

| 判据 | 承载工作包 | 独立证据（可复算） | 复算命令 / 方式 |
|---|---|---|---|
| FC1 平台矩阵 | P1 | `test_reports/f46/channel_a/unit_system_env_hint.json`：Windows/mac/linux/unknown × 中文/非中文/unknown 逐格输出 | `python -m pytest modules/模块i_EurekaProkaryon/session/test_system_env_hint.py -q` |
| FC2 模板/回退 | P1 | 同一 JSON 的 `text` 字段逐字断言 + 快照 | 同上；逐字比较 §1.2 模板 |
| FC3 配置/override | P2 | `test_reports/f46/channel_a/unit_config.json`：env 矩阵/优先级/非法回退 | `pytest .../test_system_env_hint.py -q`（含 config 用例） |
| FC4 装配位置/次数 | P3 | `test_reports/f46/channel_a/prompt_assembly.json`：最后 block、恰好一次、f45 顺序 | `pytest .../test_prompt_assembly_system_hint.py -q` |
| FC5 缓存失效 | P3 | 同一 JSON：**env override**（`EUREKA_SYSTEM_HINT`/`_OS`/`_CHINESE`/`_TEXT`/`_SCOPE`）改变前后两次 `build_system_text` 输出 | 同上（两跑） |
| FC6 作用域 | P3 | 参数化：`eureka+subagents`（eureka + 所有非治理 agent，含 general/自定义/未知非治理）注入；`all` 加治理三族；`eureka` 仅 agent id=eureka；空 agent 不注入 | 同上 |
| FC7 不落 durable/投影 | P3 + P5 | 集成证据：fake model runner 捕获 system 仅存在于模型请求；events/`/message` 无提示 | `pytest .../test_execution_system_hint.py -q` + 事件检查 |
| FC8 启动日志 | P4 | `test_reports/f46/startup_log.txt`：一行 `system_hint: enabled=... os=... chinese=... text=...` | 启动隔离实例/单测捕获日志 |
| FC9 真实路径 capture | P5 | `test_reports/f46/channel_b/capture_*.json`：真实 prokaryon + 本地 capture provider，system message 含提示；off 不含 | 通道 B 脚本 + capture 断言 |
| FC10 回归 | P5 | `test_reports/f46/regression.txt`：f45 suffix/cache/execution 在 `EUREKA_SYSTEM_HINT=off` 下全绿；新测试 on 下全绿 | 正式经 `test_entry_adapter.py`；PowerShell 形式：`$env:EUREKA_SYSTEM_HINT='off'; python -m pytest modules/模块i_EurekaProkaryon/session/test_prompt_assembly_suffix.py modules/模块i_EurekaProkaryon/session/test_prompt_assembly_cache.py -q`；on 形式同理 |
| FC11 文档/动机 | P6 | `spec.md §1.1` 的 WCEA/20B/人类实践/动机；`note.md` 三段交接 | 人工/WC 检查 + GN-004 对照 |
| FC12 写面审计 | P6 | 文件清单/`git diff`/哈希清单只命中 §七白名单；未改 public/人设/f45 语义 | `git status` + `git diff --stat` + 白名单脚本 |
| FC13 检测一次 | P1 + P3 | 单测计数/桩：`detect_system_env()` 只调用一次；模型请求路径不触发 subprocess/网络 | `pytest .../test_system_env_hint.py -q` + 代码审查 |

**双向覆盖核对**：
- **判据 → 工作包**：FC1–FC2→P1；FC3→P2；FC4–FC7→P3；FC8→P4；FC9–FC10→P5；FC11–FC12→P6；FC13→P1+P3。**无漏**。
- **工作包 → 判据**：P1→FC1–FC2、FC13；P2→FC3；P3→FC4–FC7、FC13；P4→FC8；P5→FC9–FC10（并支撑 FC7）；P6→FC11–FC12。**无余**。
- **跨点判据**：FC7 横切 P3/P5；FC10 横切 P3/P5；FC12 横切 P1–P6；FC13 横切 P1/P3。已声明。

## 一-A、FC1–FC13 三值与独立证据（执行后回填，2026-12-03）

> 三值只认可复算证据；零填充 / 截断文件不算证据。独立复核见 `test_reports/f46/INDEPENDENT_VERIFY.md`（全新 run-scoped `test_reports/f46/indep_verify_20261203T092905Z/**`）。

| FC | 判据要点 | 三值 | 独立证据（主落点） |
|---|---|---|---|
| FC1 | 平台 × 语言检测矩阵 | `已闭合` | `channel_a/unit_system_env_hint.json`；`indep_verify_20261203T092905Z/run_matrix`（12 格逐字） |
| FC2 | 模板 / 单侧未知 / 两者未知 | `已闭合` | 同上（unknown+None → `null` 不注入）+ `test_system_env_hint.py` 逐字断言 |
| FC3 | 配置 / override / 非法回退 | `已闭合` | `indep_verify_.../run_matrix`（bool/scope/os/chinese/text matrix + data_false）+ `config.py` |
| FC4 | 注入为最后 block 且恰好一次 | `已闭合` | `channel_a/prompt_assembly.json`；`test_prompt_assembly_system_hint.py` |
| FC5 | env override 使缓存失效 | `已闭合` | `test_prompt_assembly_system_hint.py::test_cache_invalidates_on_hint_text_change`（TEXT A→B）；`_fingerprint` 含 enabled/scope/text |
| FC6 | 作用域三值 / 空 agent / 治理三族 | `已闭合` | `indep_verify_.../run_matrix`（default/all/eureka）+ `test_scope_matrix` |
| FC7 | 不落 durable / 不进 `/message` | `已闭合` | `test_execution_system_hint.py`（on：system 仅在模型请求；投影/事件无提示）+ `channel_a/integration_execution.json` |
| FC8 | 启动日志一行且字段齐 | `已闭合` | `test_reports/f46/startup_log.txt`；`indep_verify_.../run_live`；`http_fullstack/startup_log_{on,off}.txt` |
| FC9 | 真实路径 capture（on 含 / off 不含） | `已闭合` | `channel_b/capture_{on,off}.json` + `capture_summary.json`；`http_fullstack/http_fullstack_result.json`（真实 HTTP 全栈）；`indep_verify_.../run_capture` |
| FC10 | off 基线回归 + on 新测试全绿 | `已闭合` | `channel_a/run_reg_01`（29 passed）；`lead_accept_20261203T173557Z/run_reg_{off,on}`（29 / 88 passed）；`indep_verify_.../run_reg_{off,on}` |
| FC11 | 文档 / 动机 / 三段交接 | `已闭合` | `spec.md §1.1`（WCEA/20B/人类实践）+ `note.md` 三段 + 本轮回填 |
| FC12 | 写面审计只命中白名单 | `已闭合` | `baseline_hashes.json`（176 文件）对比：changed=`config.py`/`conftest.py`/`prompt_assembly.py`/`server.py`；added=5 个 f46 白名单文件；missing=0 |
| FC13 | 检测只做一次 / 无每请求 subprocess | `已闭合` | `indep_verify_.../run_matrix`（`detect_calls=1`、`maxsize=1`）+ 代码审查（`lru_cache(maxsize=1)`） |

## 二、逐工作包闭合信号（三值）

| 工作包 | 闭合信号（必须可机判或可复算） | 三值 | 证据路径 |
|---|---|---|---|
| **P1 检测器** | 平台/语言矩阵 + 模板逐字 + 红先证两跑全过；无 subprocess/网络 | `已闭合` | `channel_a/unit_system_env_hint.json`；`indep_verify_20261203T092905Z/run_matrix` |
| **P2 配置** | env 矩阵/优先级/非法回退全过；既有字段回归 | `已闭合` | `indep_verify_.../run_matrix`（FC3 矩阵）；`channel_a/unit_config` 等价覆盖 |
| **P3 装配** | 末尾/一次/on-off/unknown/scope/缓存 + f45 顺序全过 | `已闭合` | `channel_a/prompt_assembly.json`；`test_prompt_assembly_system_hint.py` |
| **P4 启动** | 启动日志一行且字段齐；不逐请求；敏感信息不出现 | `已闭合` | `startup_log.txt`；`indep_verify_.../run_live`；`http_fullstack/startup_log_{on,off}.txt` |
| **P5 证据** | 通道 A/B + 回归 + live + 独立复核；capture 可复算 | `已闭合` | `test_reports/f46/**`（channel_a / channel_b / http_fullstack / indep_verify）、`INDEPENDENT_VERIFY.md` |
| **G0 门** | GN-004 最终版无 HARD + 人类 [V] 记录 + Homura 固定指纹 | `已闭合` | `note.md §四` + `.eureka/.anchors/specs/f46-system-env-hint/FIXED.json`（v1，5 文件 sha256 MATCH） |
| **P6-post 收口** | 四锚回填 + 写面审计 + 交付前清单 | `已闭合` | 本目录 + `.trae/documents/20261203_模块0_系统环境提示.md` |

> 任一点证据缺失或器械自检不成立 → 该点判 **`当前不可判定`**（不得降级为“默认完成”）。
> 同一检查点连续 2 次仍不可判定 → **必须升级请示**，不得静默搁置。

## 三、检查点（三值）

| 检查点 | 判据 | 状态 |
|---|---|---|
| **CP0** 规划产物齐备 + GN-004 无 HARD | 四锚 + note + topology 表 + 自检视图 + GN-004 无 HARD | `已闭合`（第三轮 CAUTION，无 HARD） |
| **CP0b** 人类 [V] + Homura 固定 | V1–V5 已裁（2026-12-03）；Homura 固定 `FIXED.json` **v5/gen5**（5 文件 sha256 MATCH；v1–v4 归档） | `已闭合` |
| **CP1** 实现收口 | P1–P4 通道 A 全绿；f45 回归全绿；红先证两跑 | `已闭合`（`run_new_03` / `run_reg_01` / `run_red_01` + `run_green_01`；lead `run_reg_off/on` 29/88 passed） |
| **CP2** 证据收口 | P5 通道 B + live + 独立复核全过；FC9–FC10 满足 | `已闭合`（in-process capture + HTTP 全栈 + Windows live + 独立叶 5/5 PASS） |
| **CP3** 交付 | FC1–FC13 全满足；写面审计通过；变更档最终结果已填 | `已闭合（最终）`；人类 2026-12-03 授权收口 |

> **GN-004 记录**：第一轮 `HARD_BLOCK`（门序 + MIS）；第二轮 `HARD_BLOCK`（门序残留 + 图例四叶并行）；第三轮（task `ses_dc6d8e7d6ffe07DYD4q7QPschi`）`CAUTION（无 HARD）`；最终（task `ses_dc4811e5effeZPAyP16AWQ7qtw`）`CAUTION（无 HARD）`：FC1–FC13/HTTP 全栈/独立 5/5/写面 172/4/0/public 0 变化均成立；人类 2026-12-03 授权收口闭合。

## 四、重开条件

| 触发 | 动作 |
|---|---|
| `prompt_assembly` 被其他支线重写 / f45 语义变更 | 重评 P3 接口、缓存、回归；必要时重写 P3 |
| prokaryon 默认后端切换 / legacy opencode 成为主路径 | 重评 choke point；本规格只覆盖 prokaryon，另开后端批 |
| 治理三族 owner 要求 `scope=all` 或反对默认 `eureka+subagents` | 重评 V1；按 owner 意见调整 scope 并重跑 P3/P5 |
| 真实 Windows 检测 API 不可用 / 误判 | P1 回退 env/locale；重跑矩阵；必要时 V3 改回退 |
| 真实 runtime capture 不显示提示 | 重评 P3/P4 装配点与缓存；阻断交付 |
| 公开面/契约需要变更 | 停止执行，按 s0601/接口评审重开 |
| mac/linux 真实机器不可用 | V5 接受残余；登记 `当前不可判定`，不得用 mock 冒充 live |

## 五、对照物清单（独立审查必备输入）

- [x] `spec.md`（定形面）
- [x] `topology.md`（结构面）
- [x] `tasks.md`（执行面）
- [x] `checklist.md`（证据面，本文件）
- [x] 点级矩阵（`topology.md §三`）
- [x] 冲突图 + 最大独立集（`topology.md §四/§五`）
- [x] 调度设计（`topology.md §六`）
- [x] 逐次委派台账（`tasks.md §四`）
- [x] 双通道测试计划（`tasks.md §六`）
- [x] 假设清单（`topology.md §十二`）
- [x] 回退点清单（`spec.md §十一`、`topology.md §十`）
- [x] 逐点委派就绪 brief（`topology.md §八`）
- [x] `note.md`（三段交接）
- [x] 预实验证据：`.trae/documents/20261203_模块0_Windows提示词消融实验.md`、`test_reports/wcea_20261203/analysis/INDEPENDENT_VERIFY.md`

> 缺任一 → 审查不可进行，判 `当前不可判定`（组织不可评定）。

## 六、双通道测试要点

- **通道 A（过饱和机械化）**：
  - P1：mock `sys.platform`/`os.name`/env/ctypes，跑 Windows/mac/linux/unknown × zh/en/unknown 矩阵；逐字模板；红先证两跑。
  - P2：env 矩阵（on/off/非法/override/scope）；默认值；既有字段回归。
  - P3：`build_system_text` 顺序/末尾/一次/on-off/unknown/scope/缓存；f45 suffix/cache 回归。
  - P4：`log_startup_hint` 单测；一行/字段/不逐请求。
  - P5：全量 session 回归（`EUREKA_SYSTEM_HINT=off`）+ 新测试（on）。
- **通道 B（提示词注入 → 端到端逐环机判）**：
  - 真实 prokaryon 路径 + 本地 capture provider（记录模型请求，返回 canned response）；`POST /api/session/:id/prompt` 注入；断言捕获的 system message 含提示；`off` 时不含。
  - Windows live：启动隔离实例，读 `kernel.log` startup 行；确认 `os=windows/chinese=true`（本机）；不依赖真实模型回答。
  - 可选行为检查：真实 DeepSeek provider 注入“本机是什么系统/是否中文” prompt，观察回答；**仅作 sanity，不作唯一证据**（模型可能从工具描述推断）。
- **器械自检**：capture 文件必须含实际 system message；日志必须含 startup 行；测试必须真跑（非 mock 通过冒充 live）。
- **红先证（两跑制）**：RED = 移除提示/移除日志/强制 off 时断言失败；GREEN = 恢复后通过；两跑都成立。
- **时间墙/资源**：单案 ≤120s、整轮 ≤300s、并发 ≤4、`avail ≥6144MB`、RSS ≤1GB；真实实例隔离 offset，结束按自身 PID 树清理。

## 七、交付前校验清单

- [x] FC1–FC13 全部满足，证据路径可复算（见 §一-A）
- [x] 判据↔工作包双向覆盖无漏无余（§一 原文保留）
- [x] `note.md` 三段交接完整、终态处理已标注
- [x] 变更档已填最终结果（`.trae/documents/20261203_模块0_系统环境提示.md`）
- [x] `[V]` V1–V5 记录在案（人类裁决 2026-12-03；`FIXED.json.authorization.human_v`）
- [x] GN-004 无 HARD（第三轮 CAUTION；S1–S3 已修）
- [x] Homura 固定完成（`.eureka/.anchors/specs/f46-system-env-hint/FIXED.json` v1，5 文件 sha256 MATCH）
- [x] 写面审计：只命中 §七白名单；未改 `public/`/人设/f45 语义（baseline 176 对比）
- [x] 20B 动机/预实验/人类实践在 `spec.md §1.1` 完整
- [x] 回退开关 `EUREKA_SYSTEM_HINT=off` 实测可回退（reg_off 29 passed；off 捕获无提示）

## 八、证据落点

| 判据 / 工作包 | 主落点（证据文件） | 第二落点（台账 / note） |
|---|---|---|
| FC1–FC3 | `test_reports/f46/channel_a/unit_*.json` | `note.md §四` |
| FC4–FC7 | `test_reports/f46/channel_a/prompt_assembly.json`、`test_reports/f46/channel_a/integration_*.json` | `tasks.md §四` |
| FC8 | `test_reports/f46/startup_log.txt` | `note.md §三` |
| FC9–FC10 | `test_reports/f46/channel_b/capture_*.json`、`test_reports/f46/regression.txt`、`INDEPENDENT_VERIFY.md` | `checklist.md §二` |
| FC11–FC12 | `.eureka/specs/f46-system-env-hint/**`、`.trae/documents/20261203_模块0_系统环境提示.md` | `note.md §三` |
| FC13 | `test_reports/f46/channel_a/unit_system_env_hint.json`（检测计数）+ `prompt_assembly.json`（请求路径不触发检测） | `note.md §四` |

## 九、交接（三段，强制）

- **(1) 工程过程**：规划 → G0（GN-004 第三轮 CAUTION / 人类 [V] / Homura 固定 v1）→ P1–P4 实现 → P5a/P5b 通道 A + 集成 → P5c in-process capture → P5c-httpfull 真实 HTTP 全栈 → P5d Windows live → P5e 独立叶 5 脚本复核 → P6a/P6-post 回填与写面审计。
- **(2) 交接状态**：CP0/CP0b/CP1/CP2/CP3 = `已闭合（最终）`；四锚 = `已闭合（最终）`；P1–P6 = `已完成`；V1–V5 = `已裁`；GN-004 = `最终 CAUTION（无 HARD）`；Homura = `已固定 v5/gen5`；独立复核 = `5/5 PASS`；人类 2026-12-03 授权收口。
- **(3) 最终结果**：FC1–FC13 全部回填三值（见 §一-A）；证据主落点 = `channel_a/**`、`channel_b/**`、`http_fullstack/**`、`indep_verify_20261203T092905Z/**`、`INDEPENDENT_VERIFY.md`；可接受残余 = macOS/Linux 真机、真实 DeepSeek 行为、上一轮实现叶 `task_id` 未记录；f46 已闭合（最终）。
