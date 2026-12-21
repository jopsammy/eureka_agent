# f46-system-env-hint · 证据面（checklist.md）

> **锚位**：四锚点之「证据面」（定形 = `spec.md` / 结构 = `topology.md` / 执行 = `tasks.md` / 证据 = 本文件）。
> **纪律**：判据无独立证据 = 未定义；勾选至多表示动作完成，**闭合须证据**。
> **状态**：L2 规划草案；人类 [V] 已裁；**未过 GN-004 最终版、未经 Homura 固定前，不得进入执行**。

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

## 二、逐工作包闭合信号（三值）

| 工作包 | 闭合信号（必须可机判或可复算） | 三值 | 证据路径 |
|---|---|---|---|
| **P1 检测器** | 平台/语言矩阵 + 模板逐字 + 红先证两跑全过；无 subprocess/网络 | `未闭合` | `test_reports/f46/channel_a/unit_system_env_hint.json` |
| **P2 配置** | env 矩阵/优先级/非法回退全过；既有字段回归 | `未闭合` | `test_reports/f46/channel_a/unit_config.json` |
| **P3 装配** | 末尾/一次/on-off/unknown/scope/缓存 + f45 顺序全过 | `未闭合` | `test_reports/f46/channel_a/prompt_assembly.json` |
| **P4 启动** | 启动日志一行且字段齐；不逐请求；敏感信息不出现 | `未闭合` | `test_reports/f46/startup_log.txt` |
| **P5 证据** | 通道 A/B + 回归 + live + 独立复核；capture 可复算 | `未闭合` | `test_reports/f46/**`、`INDEPENDENT_VERIFY.md` |
| **G0 门** | GN-004 最终版无 HARD + 人类 [V] 记录 + Homura 固定指纹 | `未闭合` | `note.md §四` + `.eureka/.anchors/specs/f46-system-env-hint/` |
| **P6-post 收口** | 四锚回填 + 写面审计 + 交付前清单 | `未闭合` | 本目录 + `.trae/documents/20261203_模块0_系统环境提示.md` |

> 任一点证据缺失或器械自检不成立 → 该点判 **`当前不可判定`**（不得降级为“默认完成”）。
> 同一检查点连续 2 次仍不可判定 → **必须升级请示**，不得静默搁置。

## 三、检查点（三值）

| 检查点 | 判据 | 状态 |
|---|---|---|
| **CP0** 规划产物齐备 + GN-004 无 HARD | 四锚 + note + topology 表 + 自检视图 + GN-004 无 HARD | `未闭合` |
| **CP0b** 人类 [V] + Homura 固定 | V1–V5 已裁（2026-12-03）；Homura 固定未做；`.eureka/.anchors/specs/f46-system-env-hint/` 未生成 | `未闭合` |
| **CP1** 实现收口 | P1–P4 通道 A 全绿；f45 回归全绿；红先证两跑 | `未闭合` |
| **CP2** 证据收口 | P5 通道 B + live + 独立复核全过；FC9–FC10 满足 | `未闭合` |
| **CP3** 交付 | FC1–FC13 全满足；写面审计通过；变更档最终结果已填 | `未闭合` |

> **GN-004 记录**：第一轮 `HARD_BLOCK`（门序 + MIS）；第二轮 `HARD_BLOCK`（门序残留 + 图例四叶并行）；第三轮（task `ses_dc6d8e7d6ffe07DYD4q7QPschi`）`CAUTION（无 HARD）`：H1/H2 已真正修好，S1 conftest 单写者残留 / S2 `.eureka/documents` 路径残留 / S3 组级 owner 与执行者归属混用已修。可进入人类 [V] 记录与 Homura 固定。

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

- [ ] `spec.md`（定形面）
- [ ] `topology.md`（结构面）
- [ ] `tasks.md`（执行面）
- [ ] `checklist.md`（证据面，本文件）
- [ ] 点级矩阵（`topology.md §三`）
- [ ] 冲突图 + 最大独立集（`topology.md §四/§五`）
- [ ] 调度设计（`topology.md §六`）
- [ ] 逐次委派台账（`tasks.md §四`）
- [ ] 双通道测试计划（`tasks.md §六`）
- [ ] 假设清单（`topology.md §十二`）
- [ ] 回退点清单（`spec.md §十一`、`topology.md §十`）
- [ ] 逐点委派就绪 brief（`topology.md §八`）
- [ ] `note.md`（三段交接）
- [ ] 预实验证据：`.trae/documents/20261203_模块0_Windows提示词消融实验.md`、`test_reports/wcea_20261203/analysis/INDEPENDENT_VERIFY.md`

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

- [ ] FC1–FC13 全部满足，证据路径可复算
- [ ] 判据↔工作包双向覆盖无漏无余
- [ ] `note.md` 三段交接完整、终态处理已标注
- [ ] 变更档已填最终结果
- [ ] `[V]` V1–V5 记录在案（GN-004 + 人类裁决）
- [ ] GN-004 无 HARD（SOFT 已分级处置）
- [ ] Homura 固定完成（`.eureka/.anchors/specs/f46-system-env-hint/` 指纹）
- [ ] 写面审计：只命中 §七白名单；未改 `public/`/人设/f45 语义
- [ ] 20B 动机/预实验/人类实践在 `spec.md §1.1` 完整
- [ ] 回退开关 `EUREKA_SYSTEM_HINT=off` 实测可回退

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

- **(1) 工程过程**：已完成规划刺探（`prompt_assembly.py`/`execution.py`/`config.py`/`server.py`/f45 tests）、定档 L2、P0–P6 拆点、MIS/调度/双通道/证据映射；已写四锚；GN-004 返回 HARD_BLOCK，已修 H1/H2 + S1–S5/O1–O4。
- **(2) 交接状态**：CP0 未闭合；四锚 = `未闭合`；P1–P6 = `未开始`；V1–V5 = `已裁（2026-12-03）`；GN-004 = `第三轮 CAUTION（无 HARD）；S1–S3 已修`；Homura = `待固定`。
- **(3) 最终结果**：证据面草案（v1.2）；未闭合项 = GN-004 最终版、Homura 固定、mac-linux live；接续入口 = `tasks.md §一` A0 → GN-004 最终版重审。
