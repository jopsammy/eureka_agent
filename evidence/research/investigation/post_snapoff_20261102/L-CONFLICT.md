# L-CONFLICT —— 冲突面与并行可行性（纯只读研究）

> 叶：L-CONFLICT（隶属 GL-TRIG）。窗口：2026-11-02 04:46 ~ 05:0x（本地，UTC+8 ≈ 2026-11-01T20:46~21:0xZ）。
> 性质：**只读**。未改配置、未启停 dev/核/桥、未 kill、未删文件、未写 `public/`、`.trae/rules/`、`AGENTS.md`、`opencode/`、`.eureka/`、`.opencode/`、他支线文件。
> 本轮唯一写入 = 本文件。
> 证据等级：**[实证]** 直接观测/查询原始数字；**[源码]** 源码读取；**[推断]** 由证据推理，未直接观测。
> **本文件是研究结论，不是闭合声明。**

---

## ① 结论摘要（判断 + 证据等级）

| # | 结论 | 证据等级 |
|---|---|---|
| 1 | **冲突面不是"一个"，是三类强冲突 + 四类弱冲突**。强冲突：① 共享核 4096 / 桥 8770 的单窗口；② `opencode/` 基线改动（§4.2 零改动红线，"O(Δ)/三族时机点"的真正实现都落在这里）；③ 项目级配置热改 + 实例缓存（`.opencode/opencode.json` 已改，但旧实例仍在跑快照，见 #4）。弱冲突：cherry 受控写面、`current-note.md`、端口 offset、证据域。 | 实证 + 源码 |
| 2 | **在飞盘面 7 条支线全部与本方案存在"弱冲突"，其中 3 条（f34 / f36 / f27）与"共享核桥测试窗口"构成强冲突；1 条（f28）与"关快照"存在语义冲突（回滚能力建立在快照之上）**。f37 当前活跃但走离线（file:// + headless），写面只到 `test_reports/f37/**` + `.trae/documents/**`。 | 实证（四锚/mtime/证据目录） |
| 3 | **可以独立并行，但只有"只读分析 + 自管/独立实例 + 临时被测仓"这一形态**；**不能并行的是"改共享配置 / 改 `opencode/` 基线 / 停启共享核桥 / 按名清场"**。附可执行隔离清单见 §④。 | 实证 + 源码 + 推断 |
| 4 | **"关快照"已经发生且只对新实例生效**：`.opencode/opencode.json`（116B，04:39:43 写入）含 `"snapshot": false`；**旧实例（run=`d7059e1e`，推断 PID 17444）自 20:44:12Z 起仍在 tracking，直到 20:51:56Z**；新 run `f1583656` 严格 tracking = **0**。⇒ 要让本 worktree 全局止血，必须**重启旧实例**（它无监听端口，不能用 `/config/reload`）。 | 实证（本叶复核 + L-VERIFY 独立复算一致） |
| 5 | **最大冲突点 = 共享核 4096 / 桥 8770 的"单窗口"**。f27（R9/CP-V）、f34（T2/T3 真机）、f36（W6 杀核/杀桥）、f37（B7 稳定门 0/5）四方都在等同一类窗口；本方案若做 live 验证（三族时机点 / O(Δ) 实测），必然再占同一窗口。 | 实证（四锚原文）+ 源码 |
| 6 | **`snapshot:false` 不是纯"本支线开关"**：它按 worktree 生效，覆盖 cwd=D:\eureka_agent 的**所有支线会话**；语义上削掉的是"文件级回滚/撤销"。f28 正在做的产品能力清单里 `revert`/`unrevert` 就在其中（U0 能力桥已定义、HTTP handler 未接线），⇒ **"产品默认关快照"不能仅凭本工程证据直接搬**。 | 实证（表 + 源码） |
| 7 | **三族 prompt 存在双源漂移**：`.opencode/agents/{Geass,Homura}/prompt.md` 与 `modules/模块{3,2}/agent_config/*_prompt.md` 内容不等（Geass 5,294B vs 5,638B；Homura 10,925B vs 14,614B；GN-004 两者一致）。按配置合并顺序 **[推断] 运行时以 `.opencode/agents` 为准**；任何"三族时机点"若改 prompt 必须同时确认活源，否则改了不生效。 | 实证（hash/bytes）+ 源码 + 推断（运行期未观测） |
| 8 | **工程态与产品态差异足以推翻本工程的多条量化结论**：本仓 `tracked=0`（无 commit）、未跟踪 72,427（`modules/` 占 66,310）、影子 index 0B 陈旧锁 15 天、双实例共 worktree；产品仓有 git 历史（`seed()` 可生效）、单实例、仓库基数通常小 1~2 个量级。 | 实证 |

**一句话**：本方案"关快照"这一步已经能并行（已完成，且只对新实例生效）；"三族时机点 + O(Δ)"这两步**不能与在飞工程并行推进**，因为它们必须改 `opencode/` 基线并占用共享核/桥窗口。要并行，只能做"独立 cwd 的隔离实验 + 只读论证"。

---

## ② 在飞工程盘面（当前状态 / 写面 / 装置窗口 / 测试方式）

| 支线 | 当前状态（本叶读到的） | 写面（要点） | 装置窗口 | 测试方式 |
|---|---|---|---|---|
| **f37-homura-s-gun**（含 B7 前身冻结） | **活跃**（今日 04:44 仍在写 H-14e；H-14d 机械面已闭合、语义面待裁；B7 未闭合；R9 L2-LIVE 暂停） | `modules/模块13/**`、`modules/模块2/3/5/agent_config/**`（W3 已落 10-30）、`test_reports/f37/**`、`.trae/documents/**`；**不写** `public/`、`.anchors`、核基线、cherry | **离线**（file:// + headless DOM）；B7 稳定门需共享 8770 单窗口（当前 0/5） | 44 文档机械校验 + 独立重算 + fold/replay；B7 = 共享面真实回合 |
| **f28-capability-fusion** | **活跃**（今日 04:24 产出 WP1/2/5/6/7 证据；WP3/4 阻于写面授权；C3/C8 未闭合） | `modules/模块3/capability_keys.py`、`modules/模块0/u0_session_capability_bridge.py`、计划 cherry 渲染（未授权） | 无（本轮不启 dev）；未来通道 B 需 dev | 通道 A（pytest + 红先证）；桥层形状适配，核零改动（`kernel_decision.json`：`touched=false`） |
| **f34-subagent-hang-guard** | **等真机窗口**（B2 已实现；T2/T3 旧口径通过、V10.3 未过；root-auto 当前不可判定；C-f34-3 未达） | `modules/模块0/f34_*_guard.py`、主进程/桥侧；**定向改核已获人类授权（2026-10-19）** | **必须** offset 实例 + 共享核 4096 / 桥 8770（`LIVE_PREREQ.md` §1~§3） | 真机 T2/T3（真实 eureka + task 子代理 + CDP 9333+N） |
| **f36-kernel-independence** | **等 W6 窗口**（B0 v7 设计完成、T3 待人类；实现未开始） | `modules/模块0/**`、`start_dev.py`、`cherry .../OpenCodeKernelManager.ts`、`portSpectrum.ts`、`port_spectrum.json`、`STARTUP.md` | **必须** 共享核桥窗口（会杀/接管 4096、8770） | 双通道；W6 = 停任一 offset 实例看共享核桥存活 |
| **f27-agent-cluster-tree** | **等 B7 + CP-V**（R9 partial；CP-V Design/Value 均未闭合；V2a/V2b/V3/V4 未执行） | `modules/模块12/**`、cherry `pages/agents/components/ClusterTree*`、临时交集 `AgentChat.tsx:634` | **必须** baseline 9333 + 共享桥 8770 单窗口 | 通道 A（browser tests）+ 通道 B（CDP live + 人类观感） |
| **f25-eureka-planning-system** | A 批已执行（P1/P2/P3/T1/C1/H1/FC12）；B/C/D 波未启动；通道 B 全部"当前不可判定" | `.eureka/specs/_template/**`、`.eureka/skills/kongming-spec-forge/**`、`.eureka/documents/**`、两侧 `rules-1.md`（H1 已落） | 无（静态）；B/C/D 需核/桥 | 静态断言 + 通道 B（未跑） |
| **f29-runtime-config** | W1 WP3/WP6 叶完成；**G-WP6-1 待裁**；通道 B 当前不可判定 | `.eureka/skills/eureka-migration/**`、`.eureka/config/**`、`modules/模块0/u0_kernel_adapter.py`（reload_config）、cherry `useTopic.ts`/`sessionNaming.ts`（未开始） | WP3/WP6 = 无；后续需 dev + 核 | 通道 A 绿；通道 B 未跑 |
| **f26-mode-switch-system** | WP0~WP7 叶完成；**WP8 未开始**；C2/C4/C5 未闭合；应用接线未授权 | `modules/模块7/**`、`modules/模块3/**`（madoka，令牌 f26→f28）、`public/interface_stub/U7*`（s0601）、cherry `EurekaToggle`/`MadokaSwitch`/`useToggleTransition`、`modules/模块0` 段栈 | WP2/WP3/WP7/WP9 需共享核/桥 | 通道 A 绿；通道 B 未做 |

**盘面事实（本叶实测）**：当前只有**一个 dev 主实例在跑**（api 23333 = PID 37188 Cherry；核 4096 = PID 34132；桥 8770 = PID 12320）；**无 vite 5173 / cdp 9333 监听，无任何 offset 实例监听**；offset 登记表最后一条为 f29「未领用」，最近释放是 offset 14（2026-10-27）。

---

## ③ 支线 × 共享面 冲突矩阵

> 口径：**冲突** = 会改变对方运行结果/需要对方让路/需要同一独占窗口；**弱冲突** = 共享文件或资源但可并存，需纪律（分片/令牌/append）；**无** = 不共享。
> 列说明：配置 = `.opencode/opencode.json` 与实例配置缓存；写面 = 代码/契约写入路径；测试 = dev/CDP/探针装置；锚点 = `current-note.md` / `.trae/specs` / `.trae/documents` / `.eureka` / `.anchors`；进程 = 共享核 4096 / 桥 8770；端口 = offset 谱；快照仓 = 影子 gitdir。

| 支线 | 配置 | 写面 | 测试 | 锚点 | 进程(核/桥) | 端口 | 快照仓 |
|---|---|---|---|---|---|---|---|
| f37 | **冲突**：同 worktree，snapshot 语义变更作用于其会话 | 无（只写 modules13 / agent_config / 证据；与基线不重叠） | **冲突**：B7 需共享 8770 单窗口 | **弱冲突**：`.trae/documents/**` append；`current-note` 单文件 | **冲突**：B7 稳定门要真实回合 + 8770 | 无（离线） | **冲突**：同 worktree 同一 gitdir；旧实例未停 |
| f28 | **冲突**：同上；且 revert 能力依赖 snapshot | **弱冲突**：`modules/模块3/capability_keys.py`、`modules/模块0/u0_session_capability_bridge.py`（与 f26/f29 同模块不同文件） | 弱（本轮无 dev） | 弱（`.trae/documents`） | 弱（未来通道 B 需核） | 弱（未来需 offset） | **冲突**：同 worktree；语义上"回滚"被关快照削弱 |
| f34 | **冲突**：live 期间若热改配置/重启旧实例 | 无（`modules/模块0/f34_*`；定向改核已授权，与"O(Δ) 改核"同一文件族风险） | **冲突**：T2/T3 需共享核 4096+8770+offset | 弱（本支线目录 + documents） | **强冲突**：需要独占共享核桥窗口 | **弱冲突**：需领用 offset（避开 1~10） | **冲突**：同 worktree；live 期间旧实例仍 tracking |
| f36 | **冲突**：W6 会停/接管共享核桥，与配置热改叠加风险 | **冲突（潜在）**：`start_dev.py` + `OpenCodeKernelManager.ts` + `portSpectrum.ts` 与"独立实例/独立 cwd 起核"方案同一路径 | **冲突**：W6 = 杀共享核/桥的窗口 | 弱 | **强冲突**：owner 变更本身 | **弱冲突**：offset 领用 | **冲突**：同 worktree |
| f27 | **冲突**：同上 | 无（modules12 / cherry 集群树；与基线不重叠） | **冲突**：baseline 9333 + 8770 单窗口 | 弱（本支线目录 + documents）；`current-note` 单文件 | **强冲突**：R9/CP-V 需真实共享面 | **弱冲突**：V1 曾在 baseline，不占 offset | **冲突**：同 worktree |
| f25 | **冲突**：理论上同 worktree；实际只用静态 | 无（只写 `.eureka/specs/_template` / skills / documents + rules-1） | 无（通道 B 未跑） | **弱冲突**：`.eureka/specs/**` 与 f37 H-14c 的"文档 staging"不同落点（f37 写 `test_reports/`，无冲突）；`rules-1` 双本已改（若本方案要改 rules 需令牌） | 无 | 无 | 弱（不做 live） |
| f29 | **冲突**：WP6 正是"配置热加载"——与本方案共享同一 reload 语义 | **弱冲突**：`modules/模块0/u0_kernel_adapter.py` 与 f34/f36 同模块 | 弱（本轮无 dev） | 弱（`.eureka/config` / `.eureka/skills`） | 弱（后续 live） | 弱（后续 offset） | 冲突（同 worktree，同上） |
| f26 | **冲突**：档位/启闭涉及实例配置与四门控层 | **弱冲突**：`modules/模块7`、`modules/模块3`（f26→f28 令牌）、cherry `EurekaToggle`/`MadokaSwitch`、`modules/模块0` 段栈 | **冲突**：通道 B 需共享核/桥（注入活测） | 弱（本支线目录 + documents）；`public/interface_stub/U7*` 走 s0601 | **冲突**：WP2/WP3/WP7/WP9 需核 | 弱 | 冲突 |
| **本方案（关快照/三族/O(Δ)）** | **冲突（已发生）** | **冲突（O(Δ) 必须改 `opencode/`）** | **冲突（live 必占窗口）** | 弱（本方案只写证据域） | **强冲突** | 弱（可领新 offset） | **冲突（同 worktree）；独立 cwd 则无** |

**矩阵读法（要点）**：
- **配置列几乎全冲突**，因为 `.opencode/opencode.json` 是按 worktree 生效的**单点**（源码：`config.ts:407-441` + `config/paths.ts:10-35`），不是按支线。
- **写面列大多"无/弱"**：各支线的实现文件是**文件级隔离**的；真正的写面冲突集中在三处模块：`modules/模块0`（f34/f36/f29/f26/f28/f28 + 本方案）、`modules/模块3`（f26/f28/f37 + 本方案若动治理调度）、`opencode/`（本方案 vs §4.2）。
- **测试/进程列是强冲突的真正来源**：共享核桥只有一套。

---

## ④ 动作级冲突清单（把方案拆成动作）

| # | 动作 | 具体冲突 | 冲突对象 | 等级 | 依据 |
|---|---|---|---|---|---|
| **A0** | **写 `"snapshot": false` 到 `.opencode/opencode.json`**（已执行） | ① 影响 cwd=D:\eureka_agent 的**全部**会话（含 f37/f28/f25/f26 当前会话），不是本支线；② **旧实例不生效**（配置在 Location/Instance 打开时缓存），旧 run `d7059e1e` 仍在 tracking；③ `.opencode/` 不在 AGENTS §4.1 自建资产白名单，属开发侧加载面，按 L-STOP A-1 需人类授权 + §4.15 协同；④ 产品面上 `revert` 依赖快照（f28 能力清单） | 全支线 / 旧实例 / f28 | **强** | `L-VERIFY` 严格计数；`snapshot/index.ts:167-170,318-322`；`config.ts:604-646` |
| **A1** | **清理 0B `index.lock`** | 影子仓按 `hash(worktree)` 分桶 ⇒ **同 cwd 全实例共用同一把 git 锁**；删除是破坏性动作，若真有活跃 git 写会损坏 index | 全支线（同 worktree） | **强** | `snapshot/index.ts:71`；`.lock` 0B / mtime 2026-10-17 14:46:06 |
| **A2** | **给参考仓加 ignore / 改 `.git/info/exclude`** | 收益 ≈0（66k 主体是 `modules/`，不是三参考仓）；会改变 rg 检索面（影响所有支线检索）；`.git/**` 不在白名单 | 全支线（检索面） | 弱→不强推 | 本叶实测：untracked 72,427 / modules 66,310 / opencode 205 |
| **A3** | **三族时机点**（每 step×3 → 每 submission/task 1 次） | ① 真正的挂点在 `processor.ts:111/434/445` ⇒ **改 `opencode/` 基线**（§4.2 红线）；② 若用外部编排（Go 侧在治理边界调 capture），需核暴露 API（同样改基线）；③ 语义覆盖只到三族自己的写，业务叶漏网（L-TRIG：漏网 71.9% step）；④ 与 f34 的"定向改核"、f25 T2（三族 prompt）、f37（三族 prompt 所有者）、f26（module3 令牌）交叉 | §4.2 / f34 / f25 / f37 / f26 | **强** | `processor.ts`；L-TRIG §二 |
| **A4** | **O(Δ) 采集**（pathspec add + write-tree + commit-tree/update-ref + restore 差异 checkout） | ① 全在 `snapshot/index.ts` 内 ⇒ 基线改动；② 影子 index 是**整体结构**，仍有 O(F) 解析（L-ALGO：0.5–0.9s/步，非纯 O(Δ)）；③ `restore()` 仍是 `checkout-index -a -f`（多 agent 同仓会抹掉他人已接受改动）；④ 改了要**全支线重启实例**才生效；⑤ 当前 `snapshot:false` 下**没有消费者**，改了也测不出收益（除非临时开回） | §4.2 / 全支线 | **强** | `snapshot/index.ts:349-358,386-388`；L-ALGO |
| **A5** | **`core.fsmonitor`** | ① 基线在 init 时**显式写 `core.fsmonitor false`**（`snapshot/index.ts:333`），开启必须改代码或改影子 gitdir config；② 若用 `git config --global`，**影响全机所有 repo**（含 cherry/opencode 及他支线影子仓）；③ 影子仓是独立 gitdir + `--work-tree`，fsmonitor 是否按其工作未验 | §4.2 / 全机 / 全支线 | **强（若全局）/ 弱（若单 gitdir）** | `snapshot/index.ts:330-340`；L-ALGO §3 |
| **A6** | **独立临时被测仓实验**（纯 git） | 无冲突 | — | 无 | 见 §④ 隔离清单 A |
| **A7** | **live 验证（真实三族派发 / 真实回合）** | 占共享核 4096 + 桥 8770；与 f34 T2/T3、f36 W6、f27 R9、f37 B7 同一类窗口 | f27/f34/f36/f37 | **强** | 四锚原文 |
| **A8** | **重开/重启旧实例以让 `snapshot:false` 全局生效** | 会中断当前所有会话（含 f37/f28/f25/f26 在跑的工具循环）；旧实例 PID 17444 **无监听端口**，只能整实例重启 | 全支线 | **强** | L-VERIFY §①.3；本叶 netstat |
| **A9** | **改三族 prompt / agent_config** | 双源：`.opencode/agents/**`（活源，推断）vs `modules/.../agent_config/**`（f37 所有）；改错源=不生效；两处同改=写面冲突 | f37 / f25 | **中** | 本叶 hash/bytes 对照 + `config/agent.ts` 合并顺序 |

---

## ⑤ 独立并行可行性裁决 + 可执行隔离清单

### 5.1 裁决（明确回答）

**能，但只限于"隔离形态"；不能做成"共享面改造形态"。**

| 并行目标 | 能否并行 | 理由 |
|---|---|---|
| 只读分析 / 源码研读 / 日志与 DB 只读查询 / 写本证据文件 | **能** | 无共享写面；DB 用 `mode=ro`；日志只读 |
| 纯 git 算法实验（临时仓、合成阶梯、fsmonitor 实测） | **能** | 完全不经过 opencode；不占核/桥/端口/影子仓 |
| 独立 cwd（副本/临时工作区）+ 独立 offset 实例 + 独立临时被测仓 | **能** | 影子仓 = `<project.id>/<hash(worktree)>`，**不同 worktree 天然不同桶**（`snapshot/index.ts:71`）；端口谱独立；核/桥可 attach 或 SI 自管 |
| 仅换 offset / `--self-iteration`（同 cwd） | **不能隔离快照** | SI 只隔离端口（+20000）、桥（28770）、核（24096）、XDG_DATA_HOME/DB；**worktree 不变 ⇒ 同一 gitdir**（`start_dev.py:550-560,617-672`） |
| 改 `.opencode/opencode.json` / 改 `opencode/` 基线 / 停启共享核桥 / 清共享影子仓 | **不能并行** | 见 §⑥ |

### 5.2 可执行隔离清单（目录 / 配置 / 实例 / 端口 / 核桥 / 影子仓 / 报告 / 锚点 / 预算）

| # | 面 | 做法（可执行） | 依据 / 注意 |
|---|---|---|---|
| 1 | **目录** | 算法实验落 `test_reports/investigation/post_snapoff_20261102/_algo_<tag>/`（临时仓，实验后精确删除自己建的目录/PID）；**不要**在 `D:\eureka_agent` 内建"第二 worktree"来绕快照（会变成同仓双写） | 证据域惯例；peer 已用 `_tmp_algo/` 先例 |
| 2 | **独立 cwd（若必须）** | 只有确实需要"不同影子仓"时才复制一份；**复制前必须排除** `opencode/node_modules`、`cherry-studio-v1.9/node_modules`、`modules/**/node_modules`、`.git`、`test_reports/`（否则 23.8GB / 556K 文件不可行）。复制后**必须带 `.opencode/opencode.json`**（否则回落到全局配置，`snapshot` 变默认 true） | `ConfigPaths.files` 从 directory 上溯到 worktree；全局配置只在 `~/.config/opencode` |
| 3 | **配置隔离** | 优先用**环境变量按进程覆盖**（只对**你自起的核**有效）：`OPENCODE_CONFIG_CONTENT='{"snapshot":true}'`（最后合并，local 胜）；`OPENCODE_CONFIG=<file>`；`OPENCODE_DISABLE_PROJECT_CONFIG=1`（完全不读项目配置）。**attach 到共享 4096 的客户端进程改 env 无效**（配置在核进程内按 Location 缓存） | `config.ts:399-441`；`config.ts:604-646` |
| 4 | **不要碰的配置** | `~/.config/opencode/opencode.json`（21,588B）= **全机共享**（provider key / 三族定义 / 权限）；`.opencode/opencode.json` = **本 worktree 全部支线共享**。两者改动都需人类授权 + 协同 | 本叶读文件 |
| 5 | **实例 offset** | 领 `EUREKA_SPECTRUM_OFFSET=60`（或 61+）；**避开** 1~10 保留段与近期已用 11/12/13/14/20/21/22/23/31/32/33/41；领用前对本实例三口做 bind 实测；用后在 `test_reports/instances/OFFSET_REGISTRY.md` **append 一行**（不改他人行） | `OFFSET_REGISTRY.md`；§4.15 |
| 6 | **CDP / API** | 一律连本实例 `9333+N` / `23333+N`；**禁连 baseline 9333**（f27 已有 V1 在 baseline 跑的事故）；vite = `5173+N` | 同上 |
| 7 | **核 / 桥** | 只读分析 → attach 共享 4096/8770（不重启、不 reload）；需要停/杀/重启 → **只用 SI 私面**（核 24096 / 桥 28770，`--self-iteration`），并按 §4.13 R-04-3 注明"替代覆盖，非共享面执行"；**绝不触碰共享 4096/8770** | §4.15；f36 W6 窗口纪律 |
| 8 | **快照影子仓** | 默认**不动**（共享）；若必须验"修锁后成本"→ 在临时仓复现（`git init` + 70k 文件阶梯），**不要**在 `...\snapshot\global\ee07c444…` 上做实验；`index.lock` 只能在协同窗口按"0B + mtime 停滞 + 无持有者"三条判据删 | L-STOP A-2；本叶实测 |
| 9 | **测试报告落点** | 本叶只写 `test_reports/investigation/post_snapoff_20261102/L-CONFLICT.md`；实验产物落同目录 `_algo_*/`；不写他支线 `test_reports/f2x/**` | 任务硬约束 |
| 10 | **锚点写入边界** | 不写 `current-note.md`（单文件、主线程所有）；不写 `.trae/specs/**`（各支线所有）；不写 `.eureka/specs/**`（f25）、`.eureka/config/**`（f29）、`.anchors/**`（Homura/f37）；`.trae/documents/**` 仅 append 且需变更档（rules-6） | §4.1 / §4.1.1 |
| 11 | **资源预算** | 当前 avail **9,245MB** / 28,357MB，4 个 opencode 进程 ≈ 2,044+1,121+973+867 MB。单 dev ≈2.6GB ⇒ **本轮最多再加 1 套**；spawn 门 = avail ≥6,144MB；目标 8,192MB。**不要**与 f34/f36 的 live 窗口叠加 | 本叶实测；§4.15/§4.16 |
| 12 | **装置卫生** | 探针/轮询一律带无窗旗标（py `creationflags=0x08000000`，node `windowsHide`）；所有循环带 deadline/迭代上限（§4.16）；单轮 ≤5min | §4.15/§4.16 |

---

## ⑥ 哪些动作绝对不能并行 / 哪些可以

**绝对不能并行（任一命中即停手 → 走 `cross-branch-coordination`）**：

1. **改 `opencode/` 基线**（`snapshot/index.ts`、`session/processor.ts`、任何 `packages/**`）——§4.2 零改动红线；改了会影响**所有支线下一次重启后的核行为**。要改必须人类授权 + 独立支线 + 窗口（f34 的"定向改核"是单次人类授权的先例，不等于本方案自动获授权）。
2. **停/重启/替换共享核 4096 或桥 8770**——f34 T2/T3、f36 W6、f27 R9、f37 B7 全在排队等这类窗口；单方执行=打断全部在飞支线。
3. **`POST /config/reload` 或再次热改 `.opencode/opencode.json`**——只对收到请求的那个进程生效（L-VERIFY），但会**改变该进程上所有会话**的 snapshot/revert 语义；且旧实例（17444）无法 reload。
4. **删除/重建共享影子仓、删 0B `index.lock`**——同 worktree 全实例共用；属破坏性共享面。
5. **跨支线清场（按进程名 kill、树杀）**——§4.15 明令；会连带他人 launcher/stdout（EPIPE 退化）。
6. **写 `public/**`**（契约，s0601）、**根 `AGENTS.md` / `rules`**（本方案无此需求）、**`.opencode/agents/**` 或 `modules/.../agent_config/**`**（f37/f25 所有，且双源）。
7. **在 f34/f36/f27/f37 的 live 窗口内叠加本方案 live 验证**（同一核桥、同一资源预算）。

**可以并行**：

- 只读源码/日志/DB 分析、源码归因、复杂度论证、红先证设计。
- 纯 git 临时仓实验（`_algo_*`）：pathspec 增量、write-tree cache-tree、commit-tree、fsmonitor daemon 可行性、restore 差异 checkout。
- 在**新起且独立 offset**的实例上做只读/UI 观察（不动共享核桥、不重启）。
- 写本证据文件与同目录 `_algo_*` 产物。
- 静态测试（pytest / vitest main）——只要不 spawn dev/kernel。

---

## ⑦ 工程（开发 harness）vs 最终产品 eurekaagent

| 维度 | 本工程（dev harness） | 最终产品 eurekaagent | 对本方案的影响 |
|---|---|---|---|
| git 历史 | **无 commit**：`rev-parse --verify HEAD` → `fatal: Needed a single revision`；`ls-files` = **0** | 真实用户仓，通常有 commit | `seed()`（从源仓 index 复用）在本工程**恒不成立** ⇒ 全部文件恒为未跟踪；产品侧 seed 可生效，**基础成本更低** |
| worktree 基数 | 未跟踪 **72,427**；`modules/` **66,310**（含 node_modules/dist）；`.trae` 3,297；`evidence` 399；`理论基础` 227；`.opencode` 205；`.eureka` 102；`.anchors` 57 | 用户工程，通常 10²~10⁴ 文件 | "66k 主体是三参考仓"**是错的**；"给参考仓加 ignore 可止血"**不成立**（实测三仓合计仅 3 条目，嵌套仓折叠） |
| 实例拓扑 | **多实例共 worktree**（4 个 opencode 进程；历史上双 dev）；影子仓单桶 | 单实例多会话（+ 治理三族子会话） | 开发态有**跨进程 `index.lock` 互踩**；产品态主要是**进程内单 permit 排队**，少了跨进程互踩这一层 |
| 配置面 | 项目 `.opencode/opencode.json`（116B）+ 全局 `~/.config/opencode/opencode.json`（21,588B）+ 多处 `.opencode/` | 随包分发的默认配置 + 用户项目配置 | 本工程"关快照"只需改 1 个 116B 文件；产品要改**默认值/契约**，影响所有用户，属设计取舍 |
| 治理三族 | 核内 subagent，与业务会话**同进程同 worktree**（`u0_kernel_adapter.py:750/1192-1198`；`tool/task.ts` → `processor.ts:111`） | 同构（同一核） | "三族时机点"在产品上同样只能降低**三族自己的**快照量，不能覆盖业务写（L-TRIG 漏网 71.9%） |
| 回滚语义 | 现无 UI 消费；`revert` 5 次 / `restore` 1 次（全量日志，且 42 次 session revert 的 `session_diff` 全空） | f28 明确要把"回滚/压缩/分叉"做成产品能力（备忘点 17） | **"产品默认关快照"不能直接搬**：会削掉 f28 计划中的文件级回滚；必须与 f28 对账（当前 HTTP handler 未接线，`u0_http_bridge.py` 对 capability 路由 0 命中） |
| DB | `opencode-dev.db` 16.25GB（历史报告；本轮未复测） | 用户库通常远小 | DB 是次级放大，非主因；结论可迁移但量级不可搬 |
| 隔离手段 | SI（端口 +20000、私核/私桥/私 DB）**但同 worktree** | 每用户工程可能是独立 worktree | SI 在本工程**不能隔离快照**；产品侧"一工程一 worktree"天然隔离影子仓 |
| 影子锁健康 | index 541,252B / 6,109 条目；**`index.lock` 0B，mtime 2026-10-17 14:46:06（15 天）** | 新装环境无陈旧锁 | 本工程 100% track 失败（hash=""）是**状态性放大**，不是设计必然 |

**不能直接搬运的结论（明确列出）**：

1. **"66k 未跟踪主体是三参考仓"** → 错，主体是 `modules/`（66,310/72,427）。任何"给三仓加 ignore 止血"的方案作废。
2. **"每步 3×O(D+F+U)"的绝对数值**（7.2s/步、11.6s/步）→ 依赖本仓 0 commit + 66k 未跟踪 + 坏锁；产品侧 seed 生效 + 仓库小，**不能按同值外推**。
3. **"关快照损失可接受"** → 本工程成立（无 commit、无 UI 回滚消费、revert 全空 diff）；**产品不成立**（f28 回滚能力在建）。
4. **"双实例共库/互踩"** → 开发 harness 特有；产品单实例不成立，但"进程内 N 会话排队"仍然成立。
5. **"SI 可隔离"** → 只隔离端口/核/桥/DB，**不隔离快照影子仓**；产品侧应表述为"一工程一 worktree"而非"SI"。
6. **三族派发频率 4.7~11.3 次/天**（L-TRIG）→ 含**开发期直派**（Homura 369/478 无 parent），产品路径比例未知，**不能当产品频率**。

---

## ⑧ 查询 / 命令 + 原始计数（可复算）

> 所有命令均为只读；SQLite 以 `mode=ro` 打开；日志读取一律用 `-Tail` 有界切片（全量 425MB，直接 `Select-String` 会超时——本叶已踩到一次 120s 超时）。

### 8.1 配置与开关

```powershell
Get-Item "D:\eureka_agent\.opencode\opencode.json" | Select-Object Length,LastWriteTime
Get-Content "D:\eureka_agent\.opencode\opencode.json" -Raw
```
```
Length=116 ; LastWriteTime=2026/11/2 4:39:43
内容 = { "$schema": "...", "instructions": [".opencode/rules/*.md"], "snapshot": false }
```
全局配置：`C:\Users\jopsa\.config\opencode\opencode.json` = **21,588B，无 `snapshot` 键**（L-VERIFY 复算：命中 0；本叶读文件确认）。

### 8.2 快照运行态（严格计数，引用 L-VERIFY 独立复算 + 本叶复核）

```python
pat = re.compile(r"^timestamp=(\S+) level=\S+ run=(\S+) message=tracking hash=")
```
```
run=d7059e1e count=4036 first=2026-11-01T09:12:45.260Z last=2026-11-01T20:48:09.952Z
run=349274cd count=56
run=f1583656 严格计数 = 0
全量：tracking=170,575 / removing gitignored=176,735 / failed to add snapshot=157,247
边界（>=2026-11-01T20:43:54Z）后：d7059e1e 各 19；f1583656 各 0
track 尾部耗时：p50=3,301ms / p95=7,443ms / p99=11,876ms / n=3,502
```
本叶 naive 复核（`Get-Content -Tail 30000` 后按 run 分组）：
```
d7059e1e 2199 / 385c5a19 455 / 349274cd 56 / f1583656 3
```
> **口径陷阱（实证）**：`f1583656` 的 3 条是 `message=evaluated permission=bash pattern="... tracking ..."` 的回显，不是真 tracking；严格行首正则后为 **0**。后续任何"关快照已生效"的判断必须用严格口径。

### 8.3 影子仓与 git 状态

```powershell
$snap="$env:USERPROFILE\.local\share\opencode\snapshot\global\ee07c444da3ef7d99067a020116bfa8f3c5793da"
(Get-Item "$snap\index").Length                  # 541252
(git --git-dir $snap --work-tree D:\eureka_agent ls-files | Measure-Object -Line).Lines   # 6109
(Get-Item "$snap\index.lock").Length              # 0
(Get-Item "$snap\index.lock").LastWriteTime       # 2026-10-17 14:46:06
```
```
git -C D:\eureka_agent rev-parse --verify HEAD  → fatal: Needed a single revision
git -C D:\eureka_agent ls-files | Measure-Object -Line  → 0
git -C D:\eureka_agent ls-files --others --exclude-standard | Measure-Object -Line → 72,427
按顶层：modules 66,310 / .trae 3,297(+1,546 引号变体) / evidence 399 / 理论基础 227 / .opencode 205 / .eureka 102 / .anchors 57
git status --porcelain=v1 → 49 行（全部 `??` 顶层条目）
```
`project` 表（只读）：
```python
sqlite3.connect('file:~/.local/share/opencode/opencode-dev.db?mode=ro', uri=True)
select id, worktree from project
→ ('dd9ae275…','D:/eureka_agent/cherry-studio-v1.9')
  ('global','D:/eureka_agent')
  ('012780c4…','D:/eureka_agent/opencode')
```
⇒ 本仓 `project.id = "global"`，影子仓 = `snapshot/global/<Hash.fast(worktree)>`。

### 8.4 进程 / 端口 / 资源

```powershell
netstat -ano | Select-String "LISTENING"
Get-Process -Id ... | Select-Object Id,ProcessName,@{n='WS_MB';e={[int]($_.WorkingSet64/1MB)}},StartTime
```
```
LISTENING 总数 = 49
127.0.0.1:4096  LISTENING 34132   (opencode, start 2026-11-01 20:00:52, WS 117MB)
127.0.0.1:8770  LISTENING 12320   (python,   start 2026-11-01 16:48:47)
127.0.0.1:23333 LISTENING 37188   (Cherry Studio, start 2026-11-01 21:01:54)
5173 / 9333 / 5xxx / 9xxx → 无监听
opencode 进程：17444(2044MB, 17:12:31) / 35360(1121MB, 04:43:54) / 15144(973MB, 04:34:14) / 29552(867MB, 04:50:07) / 34132(117MB)
avail=9,245MB / total=28,357MB / procs=340
```
`runtime_ports.json` 内容为 dev-default（asOf 2026-10-30T19:30:06Z，pid 27360），与当前实际 owner（34132/37188/12320）**不一致** ⇒ **事实面必须按实际端口 owner，不能只信 runtime_ports.json**。

### 8.5 三族 prompt 双源（hash / bytes）

```powershell
Get-FileHash <file> -Algorithm SHA256 ; (Get-Item <file>).Length
```
```
Geass  .opencode/agents/Geass/prompt.md          9539BC6375942439  5294B  (mtime 2026-10-18)
Geass  modules/模块3/agent_config/Geass/Geass_prompt.md  E62CDB20C3FE293D  5638B  (mtime 2026-10-30)
Homura .opencode/agents/Homura/prompt.md         569CC8380CD1587E 10925B  (mtime 2026-10-20)
Homura modules/模块2/agent_config/Homura/Homura_prompt.md 2684E7E2FC540000 14614B  (mtime 2026-10-30)
GN-004 .opencode/agents/GN-004/prompt.md         250055453C7F244B  9564B
GN-004 .trae/documents/AC核文件/words.md         250055453C7F244B  9564B   (一致)
```
> 合并顺序（源码）：`config.ts:417-441` 先合并 `.opencode/opencode.json` 的 `agent`，随后 `ConfigAgent.load(dir)`（`config/agent.ts:12-31`）把 `agents/**/*.md` 覆盖上去 ⇒ **[推断] 活源 = `.opencode/agents`**；f37 H-03 的 Homura 11 条硬规则（10-30 写入 modules）**可能未进入活源**。

### 8.6 U0 `revert` 能力面

```
modules/模块0_核适配层/u0_session_capability_bridge.py: CAPABILITIES 含 revert / unrevert；
CAPABILITY_ROUTES["revert"] = POST /session/{session_id}/revert
Select-String u0_http_bridge.py -Pattern "CAPABILITY_ROUTES|capability|revert|unrevert" → 0 命中（未接线）
```
⇒ `revert` 是**已定义的桥层能力形状，尚未接入 HTTP handler**；f28 WP3/WP4（渲染层）仍阻于写面授权。

---

## ⑨ 不可判定项（明确列出，不沉默）

| # | 项 | 缺什么观测 | 影响 |
|---|---|---|---|
| U-1 | `.opencode/opencode.json` 写入的**人类授权凭据** | 本叶读到的文档（L-STOP A-1）明写"待授权"；在 `20261102*.md` / `investigation/**` 中未见批准原文 | 是否合规无法在本叶判定；建议主线程核对授权留痕 |
| U-2 | run id ↔ PID 的精确映射（`d7059e1e`=17444？`f1583656`=35360？） | 日志无 PID 字段；只能按时间对齐 | L-VERIFY 标 [推断]；本叶沿用 |
| U-3 | `.opencode/agents` 是否真的在运行期覆盖 `modules/.../agent_config` prompt | 需一次运行期读 `GET /config` 或实际派发观测 | 影响"三族时机点"改 prompt 的正确落点 |
| U-4 | 旧实例重启后，f37/f28/f25/f26 当前会话的连续性损失 | 需重启窗口 + 会话续接验证（禁本轮执行） | 决定"关快照全局生效"的时机 |
| U-5 | f28 是否/何时把 `revert` 路由接入产品 HTTP handler | 后续 WP 决策 | 决定"产品默认关快照"是否与 f28 冲突 |
| U-6 | `modules/` 66,310 中 node_modules/dist 的占比 | 需按目录统计（本轮未做，成本高） | 决定"排除构建产物"能降多少 |
| U-7 | 产品侧真实并发画像（单实例多少 tab / 三族并行度） | 需产品活测 | 决定产品侧是否同样触顶（L-TRIG/RB 报 U-6/U-7 同类） |
| U-8 | `core.fsmonitor` 在"独立 gitdir + --work-tree"下是否正确工作 | 需在临时仓实测（可做，但本轮未做） | 决定 O(Δ) 的最高杠杆项是否成立 |
| U-9 | 旧实例是否会在无 tracking 需求时仍持有 git 锁、阻塞他人 | 需看旧实例 track 期间是否有并发新会话（当前 snapshot off 的会话不排队，故影响有限） | 影响"是否可以等旧实例自然退出" |

---

## ⑩ 给主线程的 ≤20 行摘要

1. **冲突面结论**：3 强（共享核桥窗口 / `opencode/` 基线改造 / 配置热改+实例缓存）+ 4 弱（cherry 写面 / 锚点 / offset / 证据域）。
2. **能否独立并行：能——但只限"只读分析 + 自管或独立 offset 实例 + 临时被测仓"**；**不能**并行做"改基线 / 停启共享核桥 / 热改共享配置 / 清共享影子仓"。
3. 独立 cwd（副本）才是快照隔离的**唯一**手段（影子仓 = `snapshot/<project.id>/<hash(worktree)>`）；**仅换 offset 或 SI 不隔离快照**（SI 只换端口/核/桥/DB）。
4. 配置隔离优先级：`OPENCODE_CONFIG_CONTENT`/`OPENCODE_CONFIG`（只对自起核有效）> 项目 `.opencode`（按 worktree）> 全局（全机，禁碰）。
5. **关快照已执行但只对新实例生效**：旧 run `d7059e1e` 在 20:44:12Z~20:51:56Z 仍 tracking；新 run `f1583656` 严格 tracking=0。要让本 worktree 全局生效 = 重启旧实例（无监听口，不能 reload）。
6. 最大冲突点：**共享核 4096 / 桥 8770 的单窗口**（f27 R9/CP-V、f34 T2/T3、f36 W6、f37 B7 全在等）；本方案 live 验证会第五个排队。
7. 第二冲突点：**O(Δ) 与三族时机点的真正实现都在 `opencode/` 基线**（§4.2 红线）；不改基线只能用"关快照"这一档。
8. 第三冲突点：**f28 在建产品级回滚能力**（`revert`/`unrevert` 已在 U0 能力清单，HTTP 未接线）⇒ "产品默认关快照"与 f28 有语义冲突，**不能把本工程结论直接搬**。
9. 第四冲突点（易漏）：**三族 prompt 双源漂移**（`.opencode/agents` vs `modules/.../agent_config`，Geass/Homura 不等）⇒ 改 prompt 必须先确认活源。
10. 工程 vs 产品不可搬：`tracked=0` ⇒ `seed()` 失效；66k 主体是 `modules/`（不是三参考仓）；双实例共 worktree；陈旧 0B 锁 15 天；SI 不隔离快照。
11. 资源：avail 9,245MB；4 个 opencode ≈5GB；本轮**最多再加 1 套 dev**（≈2.6GB），spawn 门 6,144MB。
12. 立即可并行：纯 git 临时仓实验（pathspec 增量、write-tree、commit-tree、fsmonitor 可行性、restore 差异 checkout）+ 只读论证。
13. 绝对不可并行：改 `opencode/**`、停启 4096/8770、`/config/reload`、删共享 `index.lock`/重建影子仓、按名清场、写 `public/**`、写 `.opencode/agents`/`agent_config`。
14. 建议给本方案的**最小可行隔离**：新 offset 60 + 独立临时仓 + 只读 attach 共享核桥 + 全部证据落 `test_reports/investigation/post_snapoff_20261102/**`。
15. 未解阻塞：授权凭据（U-1）、run↔PID（U-2）、prompt 活源（U-3）、旧实例重启窗口（U-4）。
16. **本文件不宣称闭合**；结论仅供主线程裁决，不可作为"已授权/已协调"的证据。
