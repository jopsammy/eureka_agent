<div align="center">
  <img src="https://capsule-render.vercel.app/api?type=waving&color=0:171310,100:C2410C&height=200&text=Eureka%20Agent&fontSize=52&fontAlignY=38&desc=Long-horizon%20Agent%20Runtime%20with%20an%20Independent%20Governance%20Layer&descAlignY=58&fontColor=ffffff" width="100%" alt="Eureka Agent" />
  <br/>
  <img src="./assets/readme/logo-lockup-ember-curves.svg" alt="Eureka Agent" height="46" />
</div>

<!-- readme-gen:start:badges -->
<p align="center">
  <img src="https://img.shields.io/badge/status-Internal%20Beta-C2410C?style=flat-square" alt="status: internal beta" />
  <img src="https://img.shields.io/badge/version-1.0.0--o-F5A623?style=flat-square" alt="version 1.0.0-o" />
  <img src="https://img.shields.io/badge/platform-Windows%20(only%20for%20now)-5C6472?style=flat-square" alt="platform: Windows only for now" />
  <img src="https://img.shields.io/badge/architecture-Prokaryon%20%2B%20Eukaryon-171310?style=flat-square" alt="architecture: Prokaryon + Eukaryon" />
  <a href="https://home.eukaryonproject.space/"><img src="https://img.shields.io/badge/website-home.eukaryonproject.space-C2410C?style=flat-square" alt="website" /></a>
</p>
<!-- readme-gen:end:badges -->

> **内测状态 / Internal Beta**<br/>
> 本仓处于**内测阶段**。当前内测版本为 **1.0.0-o**，**暂时仅支持 Windows**；正式版将尽可能发布 Windows / macOS / Linux 三系统。<br/>
> *This repository is in **internal beta**. The current beta build is **1.0.0-o** and **currently supports Windows only**; the official release aims to ship on Windows, macOS and Linux.*

> **一句话 / In one sentence**<br/>
> Eureka Agent 不是「更强的 agent」，而是给 agent 装了一套独立司法系统的长程 Agent 运行时——把裁判权从执行者手里拿走，让长程状态可被独立确认，让规模变成可调度的集团军。<br/>
> *Eureka Agent is not "a stronger agent". It is a long-horizon agent runtime that equips an agent with an independent judiciary: the power to judge is physically separated from the executor, long-horizon state can be independently verified, and scale is organized into a disciplined, schedulable army.*

<div align="center">
  <img src="./assets/readme/cover.jpg" alt="One lamp behind the screen — Eureka Agent" width="100%" />
  <br/>
  <sub>幕上神迹灯一盏 · One lamp behind the screen</sub>
</div>

## 目录 / Contents

- [一、这是什么 / What is Eureka Agent](#what)
- [二、三条支柱 / Three pillars](#pillars)
- [三、架构 / Architecture](#architecture)
- [四、核心能力 / What's inside](#features)
- [五、界面掠影 / A glimpse of the interface](#interface)
- [六、工程与验证 / Engineering & verification](#engineering)
- [七、快速开始 / Quick start](#quickstart)
  - [三平台适配（进行中）/ Cross-platform porting](#porting)
- [八、关于这个原始仓 / About this original repository](#original)
- [九、仓库地图 / Repository map](#repo-map)
- [十、许可 / License](#license)
- [十一、链接 / Links](#links)

---

<a id="what"></a>
## 一、这是什么 / What is Eureka Agent

Eureka Agent 是一个带**独立治理层（Eukaryon）**的长程实践 Agent 运行时，由三层构成：

- **能力层 · Prokaryon**：默认自建核，执行「调模型 → 用工具 → 再回注」三步循环，只发事实。
- **治理层 · Eukaryon**：以可插拔中间层形态接入，异步对账、裁决、独立观察。治理是环境约束，不是过滤器——agent 感知不到治理层的机制存在，却在它的约束下行动。
- **表现层**：基于 Cherry 1.9.13 定向改造的桌面界面，承载对话、工作台、集群树、锚点星轨与 TUI 多开。

*Eureka Agent is a long-horizon practice agent runtime with an **independent governance layer (Eukaryon)**, built from three layers:*

- **Capability layer · Prokaryon** — *the default self-built kernel. It runs the three-step loop "call the model → use tools → feed results back" and only emits facts.*
- **Governance layer · Eukaryon** — *a pluggable middle layer that asynchronously reconciles, adjudicates and independently observes. Governance is an environmental constraint, not a filter: the agent cannot perceive the governance machinery, yet it acts under its constraints.*
- **Presentation layer** — *a desktop UI derived from Cherry 1.9.13, hosting chat, the workbench, the cluster tree, the anchor star-track and multi-instance TUI.*

它关心的不是单轮答对，而是当任务跨越很多天、很多上下文断面、很多并行子代理时，事情还能不能**真正交付完**，并且在过程中**不腐化**——可对账、可恢复、不漂移。

*It does not optimize for a single correct answer. It asks whether a task that spans many days, many context boundaries and many parallel subagents can still be **actually delivered**—and stay **uncorrupted** along the way: accountable, recoverable, drift-free.*

它同时也是一个实验场：验证「长程实践理论 / AC 范式」能否真正解决几类智能实践价值问题——超复杂问题、上下文与物理墙、以及如何有效集群化地推进任务。

*It is also an experimental ground: testing whether the "long-horizon practice theory / AC paradigm" can actually address three practical value problems—ultra-complex tasks, context and physical walls, and effective cluster-scale execution.*

---

<a id="pillars"></a>
## 二、三条支柱 / Three pillars

整个系统的设计与叙事围绕三条支柱展开；它们不是三套说辞，而是同一个系统的三个切面。

*The design and narrative of the system revolve around three pillars; they are not three separate pitches, but three facets of one system.*

| 支柱 · Pillar | 它回答什么 · What it answers |
|---|---|
| **独立治理层 Eukaryon** | 执行者不能同时是自己行为的裁判。Geass（契约）/ Homura（状态）/ GN-004（独立观察）三权分立，写权互斥。<br><sub>The executor can never be the judge of its own actions. Geass (contracts), Homura (state) and GN-004 (independent observation) hold separated, mutually exclusive write powers.</sub> |
| **长程不腐化** | 双原核四平面 + 锚点体系 + 幂等对账 + 锚点净化，让「做到哪了、凭什么」可独立确认、可恢复、不漂移。<br><sub>Dual-prokaryon four planes, the anchor system, idempotent reconciliation and anchor purification make "where are we and on what grounds" independently verifiable, recoverable and drift-free.</sub> |
| **规模化推进** | 集群树 + 委派契约 + 三族治理 + 人类控制面，让多级 subagent 像训练有素的集团军，而不是乌合之众。<br><sub>Cluster tree, delegation contracts, three governance families and human control surfaces turn multi-level subagents into a disciplined army instead of a crowd.</sub> |

---

<a id="architecture"></a>
## 三、架构 / Architecture

运行时按「表现层投影 → Madoka 抽象 → Prokaryon 双原核四平面」组织。**Madoka** 是罩着 eureka 一切的抽象层——eureka 相对 chatbox 的差异总和；启闭 eureka，就是 Madoka 的开关。

*The runtime is organized as "presentation projection → Madoka abstraction → Prokaryon dual-prokaryon four planes". **Madoka** is the abstraction that covers everything eureka adds over a plain chatbox; switching eureka on or off is switching Madoka on or off.*

**双原核四平面**（工程推论，非论文定理）把运行时切成四个面：

- **执行面**：三步循环，只发事实，是热路径；
- **真相热面**：append-only 单写账本 + `seq` / `event_id` + `lease` / `fencing`，是唯一真相源；
- **真相冷面**：Eukaryon 异步对账 / 闭合 / 裁决，不阻塞执行；
- **读模型**：message / tree / archive / search / blackbox，只读、可重建。

*The **dual-prokaryon four planes** (an engineering corollary, not a theorem from the papers) slice the runtime into four planes:*

- **Execution plane** — *the three-step loop; emits facts only; the hot path.*
- **Truth hot plane** — *append-only single-writer ledger + `seq` / `event_id` + `lease` / `fencing`; the single source of truth.*
- **Truth cold plane** — *Eukaryon asynchronous reconciliation / closure / adjudication; never blocks execution.*
- **Read models** — *message / tree / archive / search / blackbox; read-only and rebuildable.*

<p align="center"><img src="./assets/readme/arch_madoka.svg" alt="Eureka abstract runtime architecture" width="100%" /></p>
<p align="center"><sub>抽象运行逻辑架构：表现层投影 → Madoka 抽象 → Prokaryon 双原核四平面 · Abstract runtime architecture</sub></p>

<p align="center"><img src="./assets/readme/prokaryon_four_planes.svg" alt="Dual-prokaryon four planes" width="100%" /></p>
<p align="center"><sub>Eureka Prokaryon 双原核四平面 · Dual-prokaryon four planes</sub></p>

---

<a id="features"></a>
## 四、核心能力 / What's inside

<table>
<tr>
<td width="33%" valign="top">
🛡️ <strong>三族治理</strong><br/>
契约 / 状态 / 独立观察三权分立；GN-004 只观察、不授权、不闭合、不发放「通过」。<br/>
<sub>Three governance families: contracts, state and independent observation. GN-004 observes only—it never authorizes, closes, or issues a "pass".</sub>
</td>
<td width="33%" valign="top">
🧭 <strong>三种推进模式</strong><br/>
贤者（满血）/ 指挥（主线程作为指挥官）/ 疯狂（预授权后一路推进至闭合）；另有指挥·议会模式用于多模型研讨。<br/>
<sub>Sage (full power) / Commander (the main thread acts as commander) / Madness (pre-authorized, runs to closure); plus a Commander·Council mode for multi-model deliberation.</sub>
</td>
<td width="33%" valign="top">
🌳 <strong>集群树</strong><br/>
实时查看多级 subagent 的委派、进度与状态，随时隔离、终止与重派。<br/>
<sub>Cluster tree: observe and control delegated subagents in real time—inspect, isolate, terminate and re-dispatch.</sub>
</td>
</tr>
<tr>
<td valign="top">
✨ <strong>锚点星轨</strong><br/>
把「走到哪、哪些悬着、哪些已闭合」画成一屏，全局与支线进度一眼可读。<br/>
<sub>Anchor star-track: one screen for global and branch-level progress—what is done, what is open, what is closed.</sub>
</td>
<td valign="top">
🧯 <strong>防呆与稀疏防灾</strong><br/>
anyaforger 处理单点「呆住」不连坐全群；CUI 以 Hawkes 自回归 + 稀疏投机检查点替代稠密回滚。<br/>
<sub>anyaforger prevents one stuck node from stalling the whole cluster; CUI replaces dense rollback with Hawkes self-exciting sparse speculative checkpoints.</sub>
</td>
<td valign="top">
🧪 <strong>双通道机测</strong><br/>
通道 A 过饱和机械化测试 + 通道 B 真实行为活测（MDLT）；一切正式执行经唯一入口适配器。<br/>
<sub>Dual-channel verification: over-saturated automated tests plus machine-driven live tests (MDLT); every formal run goes through the single-entry adapter.</sub>
</td>
</tr>
</table>

此外还有：**规划体系**（kongming 任务规划 + zhongda 人类控制面二次切分）、**高性能多开**（GUI + TUI，多项目 / 多任务 / 多线程）与 **blackbox 真相感知**（一像素一真相，未知即未知）。

*Also included: **planning** (kongming task planning + zhongda second-cut human control surfaces), **high-performance multi-instance** operation (GUI + TUI, multi-project / multi-task / multi-thread), and **blackbox truth sensing** ("one pixel, one truth; unknown stays unknown").*

---

<a id="interface"></a>
## 五、界面掠影 / A glimpse of the interface

<table>
<tr>
<td width="50%" valign="top">
<img src="./assets/readme/cluster-tree.png" alt="Cluster tree" width="100%" />
<sub>集群树：实时查看多级 subagent 的委派与进度 · Cluster tree: live delegation overview</sub>
</td>
<td width="50%" valign="top">
<img src="./assets/readme/anchor-star-track.png" alt="Anchor star-track" width="100%" />
<sub>锚点星轨：全局进度与悬置项一屏看清 · Anchor star-track: global progress at a glance</sub>
</td>
</tr>
<tr>
<td valign="top">
<img src="./assets/readme/cluster-tree-node.png" alt="Cluster tree node detail" width="100%" />
<sub>节点详情：任务、耗时、工具与汇报，可随时终止 · Node detail: task, elapsed time, tools and reports</sub>
</td>
<td valign="top">
<img src="./assets/readme/tui-multi.png" alt="Multi-instance GUI and TUI" width="100%" />
<sub>GUI 与 TUI 多开：多项目、多任务、多线程并行 · Multi-instance GUI &amp; TUI</sub>
</td>
</tr>
</table>

---

<a id="engineering"></a>
## 六、工程与验证 / Engineering & verification

工程不是靠口号堆出来的。项目于 2026-08-05 动工，核心引擎 Prokaryon 为 clean-room 从零重建；治理层、锚点体系与验证通道都在同一条工程链上。验证走**双通道**：通道 A 问「代码在受控条件下对不对」，通道 B 用真实运行与提示词注入问「真实路径上到底发生了什么」；新增或修改判据必须先证明它「能红」，再允许它「变绿」。

*Engineering is not built on slogans. Work started on 2026-08-05, and the core engine Prokaryon was rebuilt clean-room from zero; the governance layer, the anchor system and the verification channels all sit on the same engineering chain. Verification is dual-channel: Channel A asks "is the code correct under controlled conditions", Channel B asks "what actually happens on the real path" via live runs and prompt injection. Any new or changed criterion must first be proven able to go red before it is allowed to go green.*

| 项 · Item | 口径 · Value |
|---|---|
| 代码规模 · Code size | 自建核心 ≈53 万行（532,882）；全产品 ≈68 万行（680,351）<br><sub>Core self-built ≈532,882 lines; full product ≈680,351 lines (physical lines)</sub> |
| 模块 · Modules | 20 个（`modules/`：模块0–17、5p、`i_EurekaProkaryon`）<br><sub>20 modules under `modules/`</sub> |
| 公共契约 · Public contracts | 84 份（schema 68 / interface 9 / config 7）<br><sub>84 contracts: 68 schema / 9 interface / 7 config</sub> |
| 测试 · Tests | 617 个测试源文件 / 7,661 条静态用例（可执行量级 7,647–7,984）<br><sub>617 test source files / 7,661 static cases (executable range 7,647–7,984)</sub> |
| 人类决策 · Human decisions | 全口径 ≈2,775 次（2,280–3,540）；关键决策 ≈79（74–86）<br><sub>Full-scope ≈2,775 (2,280–3,540); key decisions ≈79 (74–86)</sub> |
| 性能 · Performance | root-stop p50 993.5 → 811.4 ms（95% CI [−286.6, −98.2]）；child-stop 长尾仍在收敛（R18 child p95 = FAIL，如实标注）<br><sub>root-stop p50 993.5 → 811.4 ms (95% CI [−286.6, −98.2]); the child-stop tail is still converging (R18 child p95 = FAIL, stated honestly)</sub> |

> 统计截止 **2026-12-05**；口径与区间来源：[`promo_plan/00_宣发基线.md`](./promo_plan/00_宣发基线.md)。2026-12-22 做过开仓卫生与目录迁移，详见 [`archive/HYGIENE_20261222.md`](./archive/HYGIENE_20261222.md)。<br/>
> *Statistics as of **2026-12-05**; definitions and intervals come from `promo_plan/00_宣发基线.md`. A repository hygiene and path migration pass was performed on 2026-12-22—see `archive/HYGIENE_20261222.md`.*

<p align="center"><img src="./assets/readme/r1_r18_iteration.svg" alt="Core engine R1 to R18 iteration" width="100%" /></p>
<p align="center"><sub>核心引擎从零重建：R1 → R18 child-stop p50 迭代 · Core engine rebuilt from zero: R1 → R18</sub></p>

<p align="center"><img src="./assets/readme/hawkes_sparse.svg" alt="Sparse speculative prevention: Hawkes intensity and sparse retention" width="100%" /></p>
<p align="center"><sub>稀疏投机防灾：Hawkes 强度与稀疏保留 · Sparse speculative prevention</sub></p>

---

<a id="quickstart"></a>
## 七、快速开始 / Quick start

**内测安装包（Windows）**：当前内测版本 **1.0.0-o**，安装包为 `Eureka-Agent-1.0.0-o-x64-setup.exe`（约 806.6 MB），可从 [GitHub Releases](https://github.com/jopsammy/eureka_agent/releases) 下载。构建产物位于本地 `cherry-studio-v1.9/dist/`，不随仓提交，随内测渠道分发。SHA-256：`6054a43061a15b5169402fa3d6b9367c338c06596c16053ce350f031a6314de0`。打包记录见 [`release/1.0.0-o/PACK_REPORT.md`](./release/1.0.0-o/PACK_REPORT.md)。

**Beta installer (Windows)** — *the current beta build is **1.0.0-o**; the installer is `Eureka-Agent-1.0.0-o-x64-setup.exe` (≈806.6 MB) and is available from [GitHub Releases](https://github.com/jopsammy/eureka_agent/releases). Build artifacts live in the local `cherry-studio-v1.9/dist/`, are not committed, and are distributed through the beta channel. SHA-256: `6054a43061a15b5169402fa3d6b9367c338c06596c16053ce350f031a6314de0`. Pack record: `release/1.0.0-o/PACK_REPORT.md`.*

**从源码启动（开发）**：

工具链要求：**Python 3.x**（推荐 3.13+；随包运行时固定 3.13）、**Node.js >= 24.11.1**、**pnpm 10.27.0**（若构建 TUI 另需 Rust/cargo）。macOS 可直接运行 `./启动Eureka座签活测.sh`（内置版本检查；默认只提示缺失项，加 `--auto-install` 才自动安装）。

```powershell
# 在仓库根目录 · from the repository root
python start_dev.py
```

默认自起 / 复用 Eureka Prokaryon 核（端口 23336，健康检查 `GET /healthz`）。legacy 核（`opencode serve`）仅在显式 `--kernel-backend opencode` / `--legacy-kernel` 时启用。启动、重启、端口与日志验证的最短路径见 [STARTUP.md](./STARTUP.md)。

*Toolchain requirements: **Python 3.x** (3.13+ recommended; the bundled runtime is pinned to 3.13), **Node.js >= 24.11.1**, **pnpm 10.27.0** (building the TUI additionally needs Rust/cargo). On macOS you can run `./启动Eureka座签活测.sh`, which checks these versions; pass `--auto-install` to let it install missing tools.*

*By default this starts or reuses the Eureka Prokaryon kernel (port 23336, health check `GET /healthz`). The legacy kernel (`opencode serve`) is used only with explicit `--kernel-backend opencode` / `--legacy-kernel`. See STARTUP.md for the shortest path for start, restart, ports and log verification.*

**进入 TUI**：

1. 首次使用先构建 TUI 二进制：
   ```bash
   cd modules/模块16_TUI终端面 && cargo build --release
   ```
2. **GUI 入口（推荐）**：在应用主窗口顶栏右侧点击终端图标按钮 **「新建 TUI」**（`aria-label="新建 TUI"`）。单击一次直接拉起一个独立的 TUI 窗口，每次点击都会多开一个。
3. **终端直接启动**：
   ```bash
   ./modules/模块16_TUI终端面/target/release/eureka-tui \
     --bridge http://127.0.0.1:8770 \
     --surface-origin human:gui
   ```
   `--bridge` 指向当前运行的共享桥（默认 `http://127.0.0.1:8770`）；`--surface-origin human:gui` 表示人类起源，可在 TUI 内裁决。

*Entering TUI: build `eureka-tui` once with `cargo build --release` in `modules/模块16_TUI终端面`; then click the **「新建 TUI」** terminal-icon button on the right side of the main window navbar (each click opens a new independent TUI window), or launch the binary directly with `--bridge http://127.0.0.1:8770 --surface-origin human:gui`.*

<a id="porting"></a>
### 三平台适配（进行中）/ Cross-platform porting

当前内测版本 **1.0.0-o** 仅提供 Windows 安装包；macOS 与 Linux 的适配正在由协作者进行中，尚无对应安装包。适配入口文档：[`PORTING-macOS.md`](./PORTING-macOS.md)、[`PORTING-Linux.md`](./PORTING-Linux.md)——两份文档各含起点命令、三条架构卡点、还缺哪些运行时资产、以及验收口径。

**仓库与工具链前提**：本仓是 **SHA-256 对象格式**的 git 仓库（提交号 64 位），需 git ≥ 2.29；脚本/CI 请按 ref（分支/标签）fetch，不要按提交 SHA fetch（`actions/checkout@v4` 在本仓会失败，需 ≥ v6.0.3，本仓 CI 用 `@v7`）；Windows 上先 `git config --global core.longpaths true` 再 checkout（含超长截图文件名）。详见两份 PORTING 文档 §3.1。

*The current beta build **1.0.0-o** ships a Windows installer only; macOS and Linux porting is in progress by collaborators and no installers are published for them yet. Entry documents: [`PORTING-macOS.md`](./PORTING-macOS.md) and [`PORTING-Linux.md`](./PORTING-Linux.md)—each covers the starting commands, the three architectural blockers, which runtime assets are still missing, and the acceptance criteria.*

*Prerequisite: this is a **SHA-256 object-format** git repository (64-hex commit ids; git ≥ 2.29). Fetch by ref (branch/tag), not by commit SHA — `actions/checkout@v4` fails here (needs ≥ v6.0.3; CI uses `@v7`); on Windows run `git config --global core.longpaths true` before checkout (long screenshot filenames). See §3.1 of both PORTING documents.*

---

<a id="original"></a>
## 八、关于这个原始仓 / About this original repository

**本仓是 Eureka Agent 的原始仓。** 除了切除掉实验时序资料，它完整保留了工程的全过程，尤其是思路上的推进——从 AC 范式的雏形、长程实践理论，到 Prokaryon 双原核四平面与 Eukaryon 治理层的每一次分叉、否决、回退与闭合。

**This is the original repository of Eureka Agent.** *Apart from the removal of experimental time-series data, it fully preserves the entire engineering process, especially the progression of thought—from the first sketches of the AC paradigm and the long-horizon practice theory to every fork, veto, rollback and closure behind the Prokaryon dual-prokaryon four planes and the Eukaryon governance layer.*

完整上移这个原始仓，有两个朴素的目的：一是留给未来的开发——需要时仍然能回溯原始的思路路径；二是留给未来研究人机协同 Agent 工程的人——一份真实而珍贵的资料。

*We uploaded the complete original repository for two plain reasons: first, to leave the original path of thought for future development to trace back; second, to leave a real and precious record for future people studying human–AI collaborative agent engineering.*

仓内 `archive/` 保存三时代过程档案（`epoch-1-trae` / `epoch-2-opencode-transition` / `epoch-3-eureka`）；[`current-note.md`](./current-note.md) 是当前状态的唯一权威源；[`ANCHORSHISTORY.md`](./ANCHORSHISTORY.md) 是锚点历史与留痕路由中枢。宣发工作区 `promo/` 不随仓上传；`理论基础/` 随仓上传（论文层，MITNC-1.0，见 [`理论基础/LICENSE`](./理论基础/LICENSE)）。

*`archive/` holds the process archives of three eras (`epoch-1-trae` / `epoch-2-opencode-transition` / `epoch-3-eureka`); `current-note.md` is the single authoritative source of current status; `ANCHORSHISTORY.md` is the history and traceability hub for anchors. The promotion workspace `promo/` is not uploaded with the repository; `理论基础/` is uploaded with the repository (paper layer, MITNC-1.0; see [`理论基础/LICENSE`](./理论基础/LICENSE)).*

---

<a id="repo-map"></a>
## 九、仓库地图 / Repository map

```text
📦 eureka_agent
├── 📂 modules/                 # 20 个核心模块（模块0–17、5p、i_EurekaProkaryon）
├── 📂 public/                  # 三层契约：schema / interface_stub / config_template（MIT）
├── 📂 .eureka/                 # 产品侧规则、skills、治理 agent（Geass/Homura/GN-004）、锚点（AGPL-3.0）
├── 📂 理论基础/                # 三篇论文 CN/EN LaTeX 源码与 PDF（MITNC-1.0）
├── 📂 cherry-studio-v1.9/      # 表现层基底（Cherry 1.9.13 定向改造，Electron + React，AGPL-3.0）
├── 📂 archive/                 # 三时代过程档案：epoch-1-trae / epoch-2-opencode-transition / epoch-3-eureka（MITNC-1.0）
├── 📂 evidence/                # 最小证据集
├── 📂 release/                 # 发布与打包记录（1.0.0-b ~ 1.0.0-o）
├── 📂 tests/                   # 测试与活测资产
├── 📂 assets/readme/           # 本 README 引用的图片资产
├── 📂 工程预思考/              # 架构纲领（最小可行形态计划·六稿，MITNC-1.0）
├── 📂 eureka规划前置思考与资料/ # 规划前置思考与方法论研究（MITNC-1.0）
├── 📂 mdlt/                    # MDLT 机器活测方法论与预制件（公开正本）
├── 📄 PORTING-*.md             # 三平台适配入口：PORTING-Linux.md / PORTING-macOS.md（进行中）
├── 📄 AGENTS.md                # 工程协作规则入口
├── 📄 current-note.md          # 当前状态唯一权威源
├── 📄 ANCHORSHISTORY.md        # 锚点历史与留痕路由中枢
├── 📄 STARTUP.md               # 启动与重启最短路径
├── 📄 EVALUATION.md            # 评估说明
├── 📄 LICENSE                  # 根许可：AGPL-3.0
├── 📄 LICENSES.md              # 许可分层映射（唯一汇总）
└── 📄 THIRD_PARTY_NOTICES.md   # 第三方组件许可汇总
```

| 文档 · Document | 用途 · Purpose |
|---|---|
| [AGENTS.md](./AGENTS.md) | 工程协作规则入口（AI 侧最高优先级规则载体）<br><sub>Engineering collaboration rule entry (highest-priority rule carrier for AI)</sub> |
| [current-note.md](./current-note.md) | 当前状态唯一权威源（首屏三字段）<br><sub>Single authoritative source of current status</sub> |
| [ANCHORSHISTORY.md](./ANCHORSHISTORY.md) | 锚点历史与留痕路由中枢<br><sub>Anchor history and traceability hub</sub> |
| [STARTUP.md](./STARTUP.md) | 启动与重启最短路径<br><sub>Shortest path for start / restart</sub> |
| [PORTING-macOS.md](./PORTING-macOS.md) | macOS 适配入口：起点命令 / 三条架构卡点 / 缺失资产 / 验收口径（进行中）<br><sub>macOS porting entry: starting commands, three architectural blockers, missing assets, acceptance criteria (in progress)</sub> |
| [PORTING-Linux.md](./PORTING-Linux.md) | Linux 适配入口：起点命令 / 三条架构卡点 / 缺失资产 / 验收口径（进行中）<br><sub>Linux porting entry: starting commands, three architectural blockers, missing assets, acceptance criteria (in progress)</sub> |
| [mdlt/README.md](./mdlt/README.md) | MDLT 机器活测方法论与预制件（公开正本）<br><sub>MDLT machine-driven live test methodology and prefabs (public canonical copy)</sub> |
| [EVALUATION.md](./EVALUATION.md) | 评估说明<br><sub>Evaluation notes</sub> |
| [archive/README.md](./archive/README.md) | 三时代过程档案总入口<br><sub>Entry to the three-era process archives</sub> |
| [public/](./public) | 三层契约：`schema/` / `interface_stub/` / `config_template/`<br><sub>Three-layer contracts</sub> |
| [最小可行形态计划（六稿）.md](./工程预思考/（第二轮）预思考文档/最小可行形态计划（六稿）.md) | 架构纲领（六稿）<br><sub>Architecture charter (the "Six Drafts")</sub> |
| [promo_plan/00_宣发基线.md](./promo_plan/00_宣发基线.md) | 宣发口径与事实基线（统计截止 2026-12-05）<br><sub>Narrative baseline and facts (as of 2026-12-05)</sub> |
| [LICENSES.md](./LICENSES.md) | 许可分层映射（唯一汇总）<br><sub>Layered licensing map (single index)</sub> |
| [THIRD_PARTY_NOTICES.md](./THIRD_PARTY_NOTICES.md) | 第三方组件许可汇总<br><sub>Third-party license notices</sub> |

---

<a id="license"></a>
## 十、许可 / License

本仓采用**分层许可**（详见 [`LICENSES.md`](./LICENSES.md)）：

| 层 | 路径 | 许可 |
|---|---|---|
| 代码层（默认） | `modules/**`、`cherry-studio-v1.9/**`、`tools/**`、`tests/**`、`release/**`、`evidence/**`、`assets/**`、`promo_plan/00_宣发基线.md` 等 | **AGPL-3.0**（[`LICENSE`](./LICENSE)） |
| 方法论层 | `.eureka/rules/**`、`.eureka/skills/**`、`.eureka/agents/**`、`AGENTS.md`、`mdlt/**` | **AGPL-3.0** |
| 契约层 | `public/**` | **MIT**（[`public/LICENSE`](./public/LICENSE)） |
| 论文 / 文本层 | `理论基础/**`、`工程预思考/**`、`eureka规划前置思考与资料/**`、`archive/**` | **MITNC-1.0**（[`理论基础/LICENSE`](./理论基础/LICENSE) / [`工程预思考/LICENSE`](./工程预思考/LICENSE) / [`eureka规划前置思考与资料/LICENSE`](./eureka规划前置思考与资料/LICENSE) / [`archive/LICENSE`](./archive/LICENSE)） |
| 第三方 | 内嵌 / 依赖 / 复用资产 | 各自原许可（[`THIRD_PARTY_NOTICES.md`](./THIRD_PARTY_NOTICES.md)） |

*Licensing is layered — see [`LICENSES.md`](./LICENSES.md). Code and methodology: AGPL-3.0; contracts: MIT; papers: MITNC-1.0; third-party assets retain their own licenses.*

---

<a id="links"></a>
## 十一、链接 / Links

- 🌐 **官网 · Home**：[https://home.eukaryonproject.space/](https://home.eukaryonproject.space/)
- 📚 **项目主页 · Project page**：[https://jopsammy.github.io/eukaryon_project/](https://jopsammy.github.io/eukaryon_project/)

<!-- readme-gen:start:footer -->
<div align="center">
  <img src="https://capsule-render.vercel.app/api?type=waving&color=0:171310,100:C2410C&height=120&section=footer&text=One%20lamp%20behind%20the%20screen&fontSize=24&fontColor=ffffff" width="100%" alt="One lamp behind the screen" />
  <br/>
  <sub>幕上神迹灯一盏 · One lamp behind the screen — Eureka Agent · Eukaryon Project</sub>
</div>
<!-- readme-gen:end:footer -->
