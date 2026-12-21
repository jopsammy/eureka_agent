# F21 M1 批 · 启动与 STARTUP.md 审计报告

- 日期：2026-10-08（M1 批 subagent，F21 支线）
- 对照对象：`d:\eureka_agent\STARTUP.md`（175 行） vs 实际代码/运行事实
- 基准：`start_dev.py --help` 实读（2026-10-08 19:27）：
  `usage: start_dev.py [-h] [--no-kill] [--scope {instance,all}] [--self-iteration]`
- 判定图例：准确 / 部分准确 / 过时（含危险） / 缺失
- 纪律：**本报告不代改 STARTUP.md**，只给修正建议。

## 一、逐条对照

| # | STARTUP.md 位置 | 文档陈述 | 实际（file:line / 实证） | 判定 | 修正建议 |
|---|---|---|---|---|---|
| 1 | L24-29 | 一键 `python start_dev.py`；`--no-kill` = 不清场（端口被占报错退出） | `start_dev.py:535`、`:602-605`；实测 `--help` 一致 | 准确 | — |
| 2 | L31 | 桥守护：崩溃退避重启 + stderr 落 `test_reports/bridge_stderr.log` / 事件 `bridge_guardian_events.log` | `bridge_guardian.py:53-60`（env 优先）；**tag 实例落点在各实例目录**（`start_dev.py:474-478`）+ 守护落点 env 注入 | 部分准确 | 补一句：offset/自迭代实例的桥守护落点随实例目录（如 `test_reports/instances/dev-300/bridge_stderr.log`、`.eureka-self-iteration/.../bridge_stderr.log`） |
| 3 | L33-35 | 就绪口径双段（端口全链路 ~+25s；渲染层可交互 ~+32-36s） | `start_dev.py:715-725`、`wait_port_any:139-151`；dev-300 实测 +13.4s / +30.1s | 准确 | — |
| 4 | L37 | 启动后点 Cherry「Eureka Agent」核自动就绪 | `OpenCodeKernelManager.ensureReady`；多开实例=共享核 attach（已就绪） | 准确 | 可补：多开/SI 实例的核口/归属差异（共享 attach vs 独占） |
| 5 | L39 | 端口谱+多开+自迭代段：浅隔离「N 实例并存，共享核/桥」；SI = `--self-iteration`「或 env `EUREKA_SELF_ITERATION=1`；端口整体偏移 +20000 + 四 XDG 根 + flock 隔离」 | 浅隔离：共享核/桥语义准确（`start_dev.py:434-455`）；**但浅隔离 offset 的具体领用方式（env `EUREKA_SPECTRUM_OFFSET` + 端口算术 5173+N/9333+N/23333+N）全文无指引、无 OFFSET_REGISTRY.md 指针**；**env-only 形态在 start_dev 路径 ≠ flag**（M1 隔离审计 §e-1 活体实证：attach 8770/共享核 4096/XDG 不注入） | **部分准确 + 缺失（含条件性错误）** | ① 新增「浅隔离多开」小节：`$env:EUREKA_SPECTRUM_OFFSET='300'; python start_dev.py --no-kill`，端口=base+N，领用登记 `test_reports/instances/OFFSET_REGISTRY.md`；② 明确 SI 必须用 `--self-iteration` flag（start_dev 路径）；env-only 仅适用 packaged 进程内路径（`portSpectrum.ts ensureSelfIterationEnv`）；③ 补 `--scope` 选项说明（含 `all` 的风险） |
| 6 | L43-56 | 手工分步：dev（npm.cmd run dev）+ 桥（PYTHONPATH + `-m 模块0_核适配层.u0_http_bridge`） | `start_dev.py` 同构；PYTHONPATH 注记（L128-130）与实际一致 | 准确（基线） | 补多开端差异：桥口随模式（shared=8770 / SI=28770），手动桥须配 `EUREKA_BRIDGE_PORT` 等 env；SI/offset 场景不建议手工分步 |
| 7 | L60-63 | 启动自动三件事（openapi/主进程/渲染层） | 实测日志一致 | 准确 | — |
| 8 | L67-76 | agent 终端 `node.exe 拒绝访问` + python 代理两方案 | 与实测环境一致（本 M1 批亦经 python 代理） | 准确 | — |
| 9 | L80-85 | `PYTHONUTF8=1` 崩溃坑「已修复」；子进程文本解码须显式 encoding | `start_dev.py:88-96` 显式 `encoding='utf-8', errors='replace'` | 准确 | — |
| 10 | L87-106 | §三 重启：① 杀 5173 owner 树；② `Get-Process node,electron,opencode \| Stop-Process -Force`；③ 重启 | **与 `AGENTS.md` §4.15 N-A 冲突**：②为按进程名全局终止——会杀他路实例，并连带杀**共享核**（= agent 宿主 + 全部支线会话）；①`taskkill /T` 沿 5173 树会连带杀 dev-default 核子进程（实测：核 15064 的父 = dev-default electron 14540）；`start_dev.py:14-18` 防自杀红线明令「永不清场核口」 | **过时（危险）** | 改为：仅按**本实例端口 owner / 本实例 PID 树**清场（禁按名全局杀）；共享核/桥重启须先协同通告（`AGENTS.md` §4.15 + `cross-branch-coordination`）；核的重启仅人类手动/GUI |
| 11 | L108-110 | 「残留 node 锁 node.exe → 拒绝访问，先清进程」 | 在单实例语境准确；多开下会误导全局清场 | 部分准确 | 与 #10 合并修订 |
| 12 | L114-130 | 桥接（8770）：健康检查（checkpoint 端点）+ 正确启动方式 | 端点可用；但 `GET /api/governance/checkpoint?ref=health_check` **有写副作用**（写 `<root>/.anchors/health_check.json` + 落账；`.anchors/health_check.json` 实物存在）；无副作用体检应使用 `/healthz` | 部分准确 | 健康检查改用 `GET :8770/healthz`（无副作用）；checkpoint 探针标注「会产生锚点写入」 |
| 13 | L132-142 | 核（4096）手动控制命令 | 基线准确；多开/SI 下核口非 4096（SI=24096），文档未提参数化（`EUREKA_KERNEL_PORT` / base+offset） | 部分准确 | 补：多开/SI 核口随端口谱；手动核仅应急且需匹配目标实例 |
| 14 | L144-153 | 验证入口表（5173/23333/4096/8770/9333 + 日志/DB 路径） | 基线准确；offset/SI 实例这些值 +N 或 +20000，落点亦随实例目录（`runtime_ports_<tag>.json`）；表格未提 | 部分准确 | 补行：offset/SI 实例的端口与落点以 `test_reports/runtime_ports_<tag>.json` + 实例目录为准 |
| 15 | L153 | API Server 端口 E34 历史 + 端口谱补登 | 与 `apiServer/config.ts` 一致 | 准确 | — |
| 16 | L155-159 | 数据持久化边界（对话真相源 = 全局 opencode-dev.db） | 基线准确；**SI 实例真相源 DB 在实例目录**（`.eureka-self-iteration/.../opencode-data/opencode/opencode-dev.db`，M1 实证） | 部分准确 | 补一句 SI 模式的 DB 落点差异 |
| 17 | L161-175 | 修订记录 + dev 插桩噪声 + 模块8 资产纪律 | 与现状一致（9333、oom-guard、模块8 alias 纪律） | 准确 | — |

## 二、缺失项汇总（STARTUP.md 未覆盖）

| # | 缺失内容 | 重要性 | 建议落点 |
|---|---|---|---|
| B-1 | **浅隔离多开 offset 领用方式**（`EUREKA_SPECTRUM_OFFSET` env 用法 + 端口算术 + `--no-kill`） | 高（本次 M1 交付即按此路径拉起 dev-300，文档无指引） | §二 新增「浅隔离多开」小节 |
| B-2 | `OFFSET_REGISTRY.md` 登记指针（`test_reports/instances/`） | 高（§4.15 要求；防撞号） | 同上小节引用 |
| B-3 | SI 形态入口澄清：`--self-iteration` flag 与 env-only 的区别（env-only 走 start_dev = 半隔离；env-only 仅适用 packaged） | 高（防复现混合态实例） | L39 段落改写 |
| B-4 | `--scope` 选项（`instance`/`all`）说明及 `all` 禁用警示 | 中 | L24-29 命令块注释 |
| B-5 | 多开场景重启纪律（禁按名清场；共享核/桥重启需协同通告） | 高（§三 现存危险指引） | §三 重写 |
| B-6 | tag 实例日志/落点命名（`start_dev_<tag>.log`、`runtime_ports_<tag>.json`、实例目录结构） | 中 | §二/§五 |
| B-7 | 桥健康检查无副作用替代（`/healthz`）；checkpoint 探针的写副作用标注 | 中低 | §四 桥接 |
| B-8 | SI 模式下核 DB/userData/XDG 落点差异 | 中低 | §五/§六 |

## 三、与 AGENTS.md §4.4 一致性

- §4.4「`opencode serve` 是唯一核启动方式；U0 经其 HTTP API 接入」：STARTUP §一（GUI 按钮 → KernelManager.ensureReady）与 §四（`opencode serve --port 4096` 应急）一致，未使用被禁 CLI spawn 路径。**一致**。
- STARTUP §二 强调桥接为必备环节（GetHistory 经 8770）：与 §4.4 端点清单（经 U0 桥接）一致。**一致**。
- 冲突点仅 §三 重启纪律 vs `AGENTS.md` §4.15 N-A（见 #10/#B-5）——属**文档滞后于 v29 规则**。

## 四、判定

- **B 检查判定：存在 1 处危险过时（§三 重启，B-5）与 1 处高重要缺失（浅隔离 offset 领用，B-1）+ SI 入口表述问题（B-3）**；其余为部分准确/低优先补全。
- 均属**文档面**问题，不构成 M1 交付（dev-300 浅隔离实例）的阻断——dev-300 拉起路径（§一中 B-1 建议的用法）本批已实测可用。
- 修正建议已逐条给出，**本批未代改 STARTUP.md**。
