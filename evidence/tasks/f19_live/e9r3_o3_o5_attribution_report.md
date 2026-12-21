# O5 归属调查报告 ——「全局配置外部写入事件」（00:11:58 删 / 00:16:13 恢复）

> **任务**：F19 支线 Task 10.4 —— GN-004 观察项 O5 收口（归属调查 + 留痕）。
> **调查员**：F19 收口修正批 O5 subagent（task 会话 `ses_eed9af9d3ffei6FpFeqdHXgTQO`）。
> **时间窗**：2026-10-07 00:05~00:35（本地 +08:00），另附调查期后同类复现点。
> **纪律执行**：全程只读（DB 以 `mode=ro` 打开；日志/文件仅读）；agent 会话内零进程操作；未触碰 `public/**`、`.trae/rules/**`、`opencode/**`、全局配置（只读）；除本报告外未改任何文件。

> **skill 调用声明**：本调查第一步已显式调用 skill 工具 `popper-sword-coding`（取证/归因锚在其域内），并按骨架组织：
> ① 假设先行——列 5 条可证伪归属假设（人类 / GN-004 自查 / F21-D1 / F20 / 核自写 / 并行支线脚本），先取证据后下结论（§五）；
> ② 观测面与参照通道——DB parts（双库）× 进程日志（f17_r5 dev_XR*.log）× 文件 mtime+hash × 内核日志（opencode.log）四方交叉；
> ③ 证据三件套——时序（mtime/日志行）、字节（size/hash 差异）、来源（日志原文 + 源码 file:line）；
> ④ 归因二次验证——独立通道交叉自审（换视角复核：DB 反证 × 日志正向 × 源码 × mtime 精确匹配）；
> ⑤ 器械自检（观测动作发生性）——原始 mtime/hash 输出在 DB 可查证、日志行为原文可得（§五末）；判据非恒真（若 mtime 与日志时间不符则判据会红）。
> **结论（先行一句话）**：外部归属 = **F17 R5 支线**（其 XR7 测试实例的两个 Cherry 主进程服务）；**00:11:58 写者 = 该实例 `OpenCodeKernelManager` 的 provider 同步**；**00:16:13 恢复者 = 该实例 `EurekaAgentService` 的 kernel provider ensure 重写**。两次均为**机器行为**，非 F19 面，非人类。该机制在调查期间仍被 F17 R5 其他运行实例（XR9/XR1/XR8）反复复现（含 02:09:13 最后一笔 = 报告撰写时当前 mtime）。

---

## 一、事件与原始观测源

**事件定义（O5 原文）**：GN-004 追修二批审查报告（会话 `ses_eee04ae5effe83baQBmaodBPYd`，part `prt_112061db9001ZiyPp5gTINhjOv`，00:22:33）：

> 「**O5**：配置外部写入事件（00:11:58 / 00:16:13）——建议主线程查明归属并补留痕（关联 `model` 默认值仍指向该条目）。」
> 另正文 7 节：「审查期间实测配置于 **00:11:58 被外部写入**（删除 provider models 内 `deepseek-flash`）→ **00:16:13 写回**（恢复 `2249DF01` 全态）；两次均无备份、无变更档、非 Task 9（Task 9 收束于 00:08 前）；该外部写入未触任何 permission/红线面（字节 diff 佐证）。」

**原始观测源（已定位到原始快照，非“待补”）** —— GN-004 会话自身的 bash stat 输出（`opencode.db` part 可独立调阅）：

| # | 时间 | part id | 原始输出要点 |
|---|------|---------|--------------|
| ① | 00:11:47 | `prt_111fc42040015WhGtrQ2Cj0AVo` | `Get-FileHash` → `2249DF01DFAB…`（删除前全态） |
| ② | 00:11:52 | `prt_111fc56f00016fdRbzRU52Igcf` | read 全文——第 19-21 行可见 `"deepseek-flash": {"name": "deepseek-flash"}` **仍在** |
| ③ | 00:12:31 | `prt_111fcefab0012JkjojNbRaeF85` | `CURRENT: AA5D65B51EF6… [23156] mtime=10/07/2026 00:11:58` ← **“00:11:58 写入”首次观测** |
| ④ | 00:12:50 | `prt_111fd381d001Pgy48d0XrBVvax` | git diff（bak-r3b-explore → current）：唯一实质差异 = `deepseek-flash` 块被删（另含 R3b 的 explore allow 增量为预期内） |
| ⑤ | 00:16:58 | `prt_1120101830017ef7sJEqYd8MKL` | 4× 稳定循环：`2249DF01DFAB66B0 len=23230 mtime=00:16:13.689` ← **“00:16:13 恢复”观测** |

**哈希链（供复核）**：
- 删除前/恢复后全态 = `2249DF01DFAB66B0141E82439A2BFA6753EBB4D28771A4774A732BDC306ED70B`（size 23230）
- 删除态 = `AA5D65B51EF6080E24BCA694C858ACCAC1D9E14699A7BDF136AF41BE0C3D3C1D`（size 23156 = 23230 − 74B，恰为 `deepseek-flash` 模型块字节数）
- 本报告撰写时复算当前全局配置（只读）：**size 23230 / mtime 2026-10-07 02:09:13 / sha256 = 2249DF01…（逐字节等于恢复态）**

---

## 二、时间线还原（00:05~00:35，本地 +08:00）

> 来源：DB parts（双库）× f17_r5 `STATUS.md`/`dev_XR7.log` × GN-004/修复会话两会话记录 × `timeline_scan.py` 重跑（只读，成功；输出含 `.trae/documents`、`test_reports`、opencode log、`.trae/specs` 四段）。

| 时刻 | 证据源 | 事件 |
|------|--------|------|
| 00:09:38 | f17_r5 STATUS.md | **F17 R5 支线“run XR7 开始（reset 种子 + launch）”** —— XR7 测试 dev 实例由此启动 |
| 00:09:54 | dev_XR7.log | XR7 dev 实例（CherryStudio 1.9.13 dev，api 口 23335）启动完成，开始服务测试（bb-probe） |
| 00:10:29 / 00:11:03 | DB | F20 会话（`ses_eee72c49affe…`）编辑 f20 note/tasks（无配置写） |
| 00:11:41~00:12:25 | DB | F21-D1 子会话（`ses_eee1b08b2ffe…`）活动：write `dbcheck3.py`、`kerneltitle.py`、`d1l_diag5.py`（**全部为临时/证据文件，无配置写**） |
| 00:11:47 | GN-004 bash ① | 首查配置：hash `2249DF01`（含 deepseek-flash 全态） |
| 00:11:52 | GN-004 read ② | 配置全文读取：`deepseek-flash` 仍在 |
| **00:11:58.531** | **dev_XR7.log** | **`OpenCodeKernelManager`：`Synced providers to opencode config { path: 'C:\Users\jopsa\.config\opencode\opencode.json' }`** → 写盘（删 `deepseek-flash`）→ **mtime 00:11:58**；同秒 `Kernel config changed, restarting serve` |
| 00:12:00 | dev_XR7.log / 内核日志 | XR7 实例内核 respawn（`opencode server listening on http://127.0.0.1:4097`） |
| 00:12:31 | GN-004 bash ③ | 观测到 `AA5D65B5 / 23156 / mtime 00:11:58` → 判定“外部写入” |
| 00:12:50 | GN-004 bash ④ | 字节 diff：当前缺 `deepseek-flash`（permission/红线面无差） |
| 00:13:33~00:15:46 | dev_XR7.log | **`EurekaAgentService` 多轮 `model missing in kernel config; rewriting { providerKey: 'Cherry-deepseek', modelId: 'deepseek-flash' }`**（00:13:33 / 00:14:11 / 00:14:40 / 00:14:56 / 00:15:46）——同步↔恢复拉锯 |
| 00:16:11.157 | dev_XR7.log | `OpenCodeKernelManager` 再次同步（再次移出）；00:16:12 内核重启一度 `exited code:1`，00:16:13.68 恢复监听 |
| **00:16:13.688~.690** | **dev_XR7.log** | **`EurekaAgentService` 再次 rewriting → 写回全态**；**mtime = 00:16:13.689**（与 GN-004 ⑤ 的 `.689` 精确一致） |
| 00:16:37 | STATUS.md / run_XR7.json | XR7 run 完成（rc=0）；同分钟 dev_XR7.log 收尾 |
| 00:16:58~00:17:09 | GN-004 bash ⑤ | 稳定性 4× 复检：`2249DF01 / 23230 / mtime 00:16:13.689`（此后无写入，判定稳定） |
| 00:17:14 | STATUS.md | run XR9 开始（下一实例） |
| 00:19:34~00:25:05 | dev_XR9.log | 同机制复现：sync ×4（00:19:34/00:21:39/00:22:02/00:22:28/00:24:46/00:25:02）+ 恢复 rewriting（最后一次 **00:25:05.335** → mtime 00:25:05，与修复会话 00:25:20 观测一致） |
| 00:25:25 | STATUS.md | XR9 run 完成 |
| （后时段）01:56:57~02:01:17 | STATUS.md / dev_XR1.log | XR1 run；同类：sync 01:59:16/02:00:59 + 恢复 **02:01:01.556**（= 任务简报所述“02:01 mtime 更新”） |
| （后时段）02:01:53~02:09:49 | STATUS.md / dev_XR8.log | XR8 run；同类：sync 02:04:13/02:07:11/02:07:30/02:08:05/02:08:36/02:09:10.804 + 恢复 **02:09:13.175**（= 本报告时点当前 mtime 02:09:13） |

---

## 三、证据链（分项）

### 3.1 DB 反证：窗口内无任何代理工具调用写全局配置（双库）

- `opencode.db`（main）：00:05~00:35 窗口内 `write/edit/apply_patch` 类 part 共 **98 个**，逐条核 filePath——**无一目标为** `~/.config/opencode/opencode.json`；其中数据串含 `.config`/`opencode.json` 的命中项均系内容提及（如 `hashvar.py` 指向配置**读**、`e9r3_o3_prep_selfcheck.py` 内含配置路径字符串等），非写入目标。
- `opencode-dev.db`（dev）：窗口内 `write/edit/apply_patch` 类 part **0 个**；bash part 4 个（均与本事件无关）。
- bash 类 part 中命中配置路径者（两库）**全部为只读命令**：`Get-FileHash` / `Get-ChildItem` / `git diff --no-index` / `python -c` 哈希复算（GN-004 与修复会话）。
- **F21-D1 的 00:11:58 write = `C:\Users\jopsa\AppData\Local\Temp\opencode\kerneltitle.py`**（临时脚本，内容为查询内核 session 标题）——与配置 mtime 同秒系巧合，写入目标明确为临时目录（`e9r3_o3_o5_f21check.out.txt` 与 DB part 双重佐证）。

### 3.2 正向证据（写者与恢复者的直接指认）

**（a）写者（00:11:58）= F17 R5 的 XR7 实例 `OpenCodeKernelManager`**——`test_reports/f17_r5/dev_XR7.log` 原文：

```
[00:11:57.188] [ApiServerUtils] Providers filtered and formatted { supported: 2, total: 61 }
[00:11:58.528] [ApiServerUtils] Providers resolved from cache { count: 2 }
[00:11:58.531] [OpenCodeKernelManager] Synced providers to opencode config { path: 'C:\Users\jopsa\.config\opencode\opencode.json' }
[00:11:58.532] [OpenCodeKernelManager] Kernel config changed, restarting serve { providers: 1 }
[00:11:58.788] [OpenCodeKernelManager] Spawning opencode serve { ... }
```

**（b）恢复者（00:16:13）= 同一 XR7 实例 `EurekaAgentService`**——同文件原文：

```
[00:16:13.687] [ApiServerUtils] Providers resolved from cache { count: 2 }
[00:16:13.688] [EurekaAgentService] Eureka kernel provider apiKey unchanged but model missing in kernel config; rewriting { providerKey: 'Cherry-deepseek', modelId: 'deepseek-flash' }
[00:16:13.690] [EurekaAgentService] Eureka kernel provider synced (restart opencode serve to load) { providerKey: 'Cherry-deepseek', configPath: 'C:\Users\jopsa\.config\opencode\opencode.json' }
```

**（c）代码佐证（两个服务都写全局配置文件）**——`cherry-studio-v1.9`（只读）：

- `src/main/services/OpenCodeKernelManager.ts` L648：`fs.renameSync(temporaryPath, KERNEL_CONFIG_PATH)` 紧随 `logger.info('Synced providers to opencode config', { path: KERNEL_CONFIG_PATH })`——日志行即写盘成功点。
- `src/main/services/agents/services/EurekaAgentService.ts` L1053：`logger.warn('Eureka kernel provider apiKey unchanged but model missing in kernel config; rewriting', ...)`；L1066：`fs.writeFileSync(configPath, JSON.stringify(config, null, 2), 'utf8')`——重写含 `providerKey` + `modelId` 的配置并在缺模型时补回。

### 3.3 交叉佐证

- **实例身份**：`dev_XR7.log` 为 F17 R5 运行臂启动的 XR7 测试实例 stdout（CherryStudio 1.9.13 dev；API 口 23335 = STATUS.md `api_pin=23335`；日志含 `bb-probe`、eureka 会话、delegation restore 帧）；STATUS.md「00:09:38 run XR7 开始 / 00:16:37 完成」与日志首尾一致。
- **同机制在其余臂复现**（各实例日志均写全局路径并逐次恢复）：
  - `dev_XR9.log`：最后一次 `rewriting` **00:25:05.335** ↔ 修复会话观测“mtime 00:25:05”；
  - `dev_XR1.log`：**02:01:01.556** ↔ 任务简报“02:01 mtime 更新”；
  - `dev_XR8.log`：**02:09:13.175** ↔ 本报告时点 mtime 02:09:13 / hash 2249DF01。
- **对照（排除“所有实例都写全局”）**：F21/F19 使用的标准 dev 实例（`test_reports/instances/dev-100|dev-200`）的同名服务写的是**实例本地配置**（`…/instances/dev-100/opencode.json`，01:14:21；dev-200 01:25:57）——**不写全局**；唯 F17 R5 测试实例（f17_r5_userdata 运行环境）同步到全局路径。
- **内核日志（要求 3）**：`opencode.log` 窗口段（UTC 16:05~16:35，2646 行）中 198 行涉 config/deepseek，**全部为 `loading path=…opencode.json` 与模型流式请求**（内核只读加载，每次内核重启时加载）；**无任何内核写配置迹象** ⇒ 排除“核运行时自写配置”。GN-004 的读操作（`touching file` 16:11:53.080）亦为读路径。
- **字节证据**：删除态较全态恰好小 74 字节（= `deepseek-flash` 块）；恢复后 sha256 与删除前**逐字节一致**。

---

## 四、归属结论

| 问题 | 结论 |
|------|------|
| 00:11:58 写者是谁？ | **F17 R5 支线的 XR7 测试实例**（F17 R5 运行臂 launch 的 Cherry dev 实例）——其主进程服务 **`OpenCodeKernelManager.syncProvidersToOpencodeConfig()`** 在 providers 解析周期后把不含 `deepseek-flash` 的 provider 列表同步写入全局配置（机器行为；无备份、无变更档，符合该服务直写设计）。 |
| 00:16:13 恢复者是谁？ | **同一 XR7 实例**的主进程服务 **`EurekaAgentService`（kernel provider ensure）**——检测到 eureka agent 所需模型 `Cherry-deepseek:deepseek-flash` 在配置缺位，重写补回（00:13:33 起多轮，最后一笔 00:16:13.688 → mtime .689）。 |
| 事件性质 | 两个 Cherry 主进程服务围绕全局配置的“**同步（缺模型）↔ 校验恢复（补模型）**”拉锯；起于 XR7 实例运行中，止于其收尾。**属并行支线（F17 R5）测试实例的机器行为，非 F19 面、非人类操作**。 |
| 与 F19 的关系 | 仅时序上恰与 GN-004 审查窗口重叠；GN-004 的读操作（00:11:47~52）与写入（00:11:58.531）无因果（写入发生在 XR7 实例进程内，由该实例 providers 解析触发；GN-004 全程只读）。 |

**已排除项清单**：
1. 人类手工编辑 —— 排除：写入时刻有实例进程日志逐秒记录；无编辑器痕迹/备份；
2. GN-004 审查会话自身 —— 排除：其 bash/read 全为只读（DB parts 与内核日志 `evaluated permission=read` 佐证）；
3. F21-D1 子会话 —— 排除：00:11:58 其 write 目标为临时目录 `kerneltitle.py`；F21 的标准实例写实例本地配置；
4. F20 支线 —— 排除：窗口内仅 note/tasks 编辑；其配置工作流（wrestore_model 等）为 10-06 17:2x（有备份 `bak_f20wave_172211`），窗口内无写；
5. 核（opencode）运行时自写 —— 排除：内核日志窗口段仅“加载”，零写；
6. F19 自身会话（主线程/修复批/遗留脚本）—— 排除：修复批的 hash 复算全为只读（00:25:20 目录列举、02:01 探测脚本均为读）；F19 的受控配置变更一律带 `.bak-20261006-*` 备份（R3/R3b），本次无备份、机制不同。

---

## 五、假设检验（先证伪）与器械自检

**假设 → 排除/采信证据**（先取证据后下结论；未采信假设均给出排除性证据）：

| # | 假设 | 检验结果 | 排除/采信依据 |
|---|------|----------|----------------|
| H1 | 人类手工编辑 | 排除 | dev_XR7.log 00:11:58.531 / 00:16:13.688 机器写入行；无备份/无变更档；两步均含内核重启联动日志 |
| H2 | GN-004 审查自身写入 | 排除 | DB parts 全为 read/bash 只读；内核日志显示其操作仅 `evaluated permission=read/touching file` |
| H3 | F21-D1 会话写入 | 排除 | 同秒 write 目标 = `Temp\opencode\kerneltitle.py`（内容为 HTTP 查询脚本）；`f21check.out.txt` 全文佐证 |
| H4 | F20 或其它支线写入 | 排除 | 窗口内 F20 无配置写；同类机制仅 F17 R5 实例日志存在且时间精确对齐 |
| H5 | 核运行时自写配置 | 排除 | 内核日志窗口段无写；写行为由 Cherry 两个服务完成（源码 file:line） |
| H6 | F17 R5 测试实例（采信） | **采信** | 日志原文（写者/恢复者各 1 行直指全局路径）+ mtime 秒级/毫秒级双匹配 + 源码写路径 + 其余三臂（XR9/X1/X8）同型复现 + 对照实例（dev-100/200）写本地路径 |

**器械自检（观测动作发生性）**：
- 「00:11:58 写入」的观测动作确实发生：GN-004 bash 输出原文（hash/len/mtime）存于 DB part `prt_111fcefab001…`（本报告 §一表③），且本报告独立复核了当前文件 hash/mtime；
- 「00:16:13 恢复」同理：part `prt_112010183001…`（.689 毫秒精确），与 dev_XR7.log 的 00:16:13.688~.690 三重吻合（日志时间 × mtime × hash）；
- 判据非恒真：若日志时间与文件 mtime 不能对齐（如本条判据在 XR9/X1/X8 上仍成立），或若恢复态 hash ≠ 2249DF01，本归因即被推翻——判据具备区分力；
- 反事实注意：本机制从未在全态 hash 上留下漂移（每次恢复逐字节等于 2249DF01），故“窗口内外 hash 相同”不构成排除证据，需靠日志时间对齐区分。

**归因二次验证**：以独立视角复核——DB（无工具写）× 日志（有服务写）× 源码（写路径存在）× mtime（秒/毫秒双重吻合）× 内核日志（无写）五源互相独立，结论收敛；无“注入/测试自身写坏”的可能（本调查零写入）。

---

## 六、对 F19 证据有效性的影响评估

| F19 证据 | 时间 | 是否受影响 | 理由 |
|----------|------|-----------|------|
| **O3 红侧对照跑**（`e9r3_o3_*`，含 red.stdout.jsonl 00:27:39） | 00:25~00:28 | **不受影响** | 该跑显式以临时 `XDG_CONFIG_HOME = test_reports/f19_live/e9r3_o3_tmpcfg`（内放 R3 前配置副本）隔离运行，输入不依赖全局配置；且全局配置在该时点已被 XR9 实例恢复为全态（00:25:05.335）。即便退化到全局配置，其断言面（todowrite 不可用）与 provider.models 增删无交集。 |
| **R4 live 闭环**（`e9_nest2_live_closure2_20261006_230325` / `e9_nest2_panel_closure_...230039` / `e9r4b_live_reload_dedup_*`） | 23:0x~00:07 | **不受影响** | 均在 00:11:58 外部写入**之前**完成；R4 证据断言面为渲染/委派 DOM 行为，不读取全局配置内容；外部写入只涉 provider.models（见下）。 |
| **R3/R3b 配置哈希链与 GN-004 复核结论** | 23:06~00:17 | **不受影响** | ①外部写入仅删除/恢复 `provider.models.deepseek-flash` 一块（74B），**permission/红线区块零触碰**（GN-004 字节 diff ④ 佐证）；②恢复为逐字节全态（2249DF01），最终态与 R3b-after 声称一致；③GN-004 已做稳定性 4× 复检后采信。 |
| F19 终态时的全局配置 | 现在 | 注意 | 只要 F17 R5 实例在运行，该拉锯会持续复现（最后一笔 02:09:13）。 |

**风险提示与建议（供 Task 11 收口登记）**：
1. 本工作区存在**并行支线运行实例会周期性触碰全局配置**的机制（F17 R5 实例的 sync↔ensure 拉锯），未来任何涉及全局配置 hash/mtime 的断言，**必须使用隔离 XDG_CONFIG_HOME 或 .bak 副本**，不得对全局文件做“前后唯一哈希”假设；
2. 凡再次观测到“全局配置被外部写入”，**首先核验 `test_reports/f17_r5/dev_XR*.log` 的 `Synced providers` / `model missing … rewriting` 行**（两条判据即可归属），禁止退回肉眼排查；
3. F17 R5 侧若有收尾动作，可建议其测试实例改用实例本地 config（dev-100/200 已如此），从源头消除对全局配置的触碰（属 F17 面建议，非本次改动）。

---

## 七、未验证项 / 残留（如实登记）

1. **sync 的直接触发动作未逐条闭环**：00:11:58 前 1.3s 的 models/providers 解析请求来自 XR7 测试探针（`bb-probe`/CDP），但“哪一条测试步骤触发 sync”未逐步回溯——归因已足够（服务+实例+机制锁定），此残留为低价值明细；
2. **23:xx~00:09 期间的同类写未逐臂核**（XR2/X1OFF/XR6 实例也命中过配置模式）：不影响本事件结论，仅影响“外写到本事件为止的全量清点”；
3. **`dev_XR2.log` 的 sync 记录未核**（初步扫描未见该文件名命中）；
4. **删除态窗口（00:11:58~00:13:33）内核若收到 prompt 是否模型解析失败未测**——超出本调查范围（需行为注入，会话内零进程操作纪律限制）；
5. GN-004 所述“两次均无备份、无变更档”**已证实**（服务直写设计，无备份步骤）——非残留，登记为已核实结论。

---

## 八、登记文本（可直接粘贴进 F19 锚点 / note / 呈报）

> **O5 收口登记（2026-10-07）**：00:11:58/00:16:13 全局配置外部写入事件已归因——写者 = **F17 R5 支线 XR7 测试实例的 `OpenCodeKernelManager` provider 同步**；恢复者 = **同实例 `EurekaAgentService` kernel provider ensure**（同步↔恢复拉锯的两次外部触点；证据：`test_reports/f17_r5/dev_XR7.log` 原文 + mtime 00:16:13.689 三重吻合 + 源码 `OpenCodeKernelManager.ts:648` / `EurekaAgentService.ts:1053,:1066`）。**外部归属：F17 R5（并行支线机器行为），非 F19 面、非人类**。该拉锯在调查期间仍复现（XR9→00:25:05；XR1→02:01:01；XR8→02:09:13，内容恒恢复 2249DF01）。**对 F19 证据影响：无**（O3 红侧隔离 XDG；R4 live 在其前；permission/红线面零触碰，恢复逐字节）。建议：涉全局配置断言一律用隔离副本/备份；再遇此类写入先查 `f17_r5/dev_XR*.log`。报告：`test_reports/f19_live/e9r3_o3_o5_attribution_report.md`。

---

## 附：本调查材料念读与重跑记录

- 三份扫描输出（UTF-16）重读：`e9r3_o3_o5_dbscan2.out.txt`（两库窗口扫描：main 有命中全为 GN-004/修复会话只读操作与任务派发；dev 空）、`e9r3_o3_o5_gn004_dump.txt`（GN-004 关键 parts：00:12:31 stat ③、00:16:58 稳定循环 ⑤、final report O5）、`e9r3_o3_o5_f21check.out.txt`（F21-D1 全 parts：00:11:58 write = `kerneltitle.py` 临时文件铁证）。
- `e9r3_o3_o5_timeline_scan.py` 重跑（只读，成功）：输出四段（`.trae/documents` / `test_reports` / opencode log / `.trae/specs`），关键指向 = f17_r5 实例日志与 userdata 的高频写入（运行臂活动）——与 §二时间线吻合；输出未存盘（与首轮一致，脚本只读可复跑）。
- 补充只读核查：`f17_r5/STATUS.md` 运行表；`dev_XR7/X9/X1/X8.log` 配置服务行；`instances/dev-100|200` 实例本地配置写对照；`cherry-studio-v1.9` 两个服务源码 file:line；`opencode.log` 窗口段（UTC 16:05~16:35）；当前全局配置 stat/hash 复算；全库 DB 双库窗口查询（写类 parts 逐条 filePath 核验）。
- 全程零进程操作、零写入（本报告除外）。
