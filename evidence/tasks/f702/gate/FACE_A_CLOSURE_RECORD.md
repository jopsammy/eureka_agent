# 面-A · 门与预置面 · CLOSURE_RECORD（program-level 收口）

> **产生者**：F702 面-A 权威主线程（lelouch），2026-11-26。
> **人类裁决（2026-11-26）**：面-A 按 **program-level 收口**（同 R15 / F34 / F701 / F701-a 口径）——属面-A 域的判据已达/已裁，非面-A 域与发行期项**显式登记**，**不宣称技术全绿**。
> **三值**：`已闭合（program-level）`；残差见 §三。

## 一、判据逐条（面-A 域）

| 判据 | 三值 | 证据 |
|---|---|---|
| **INV-GATE-1** R15 收口记录 | `已闭合`（program-level，人类 2026-11-25 签收） | `test_reports/f702/r15/CLOSURE_RECORD.md` |
| **INV-GATE-2** F701-a 17/17 + 形式校验 | `已闭合` | `test_reports/f702/gate/20261124T214831Z/**`（GN-004 独立复算） |
| **INV-GATE-3** C4a 门前跑 | `已闭合`（含 residual） | `test_reports/f702/c/c4a/run-20261124T135940Z_28220/**` |
| **FC3-C4a** | `已闭合`（含 residual：真核饱和时点） | 同上 |
| **FC6-F3** | `已闭合` | `test_reports/f702/f/f3/run-20261125T063817Z-23724/**` |
| **1-02 fixtures** | `已闭合（authoring）` | `test_reports/_harness/f702/fixtures/**`（36/36 点） |
| **1-03 红队** | `已闭合（authoring）` | `test_reports/f702/red/cases.jsonl`（50 条 / 36/36 点） |
| **1-04 清扫队列** | `已闭合（队列域）` | `test_reports/f702/findings/{queue.json,queue.md,scope_note.md}` + 8 探针 |
| **1-05 决策包** | `已闭合（材料域）` | `.trae/documents/f702_enhance_20261119/05_hgate/**`（38 待裁 / 114 选项） |
| **FC10** | **`已闭合（program-level）`** | 见 §二 归域表 |
| **FC12** | **`已闭合（program-level）`** | 决策包材料齐；裁决权在人类（38 项登记待议，非材料缺口） |
| **执行门** | `已闭合 / OPEN` | `test_reports/f702/gate/GATE_RECORD.md` |

## 二、FC10 归域表（为什么它是 program-level 而非全绿）

| 子点 | 归属 | 现状 |
|---|---|---|
| 1-01a 构建产物 | **面-A（已做）** | 真产物 + 可复现 PASS（结构口径）；**规范门红**（模块12 TS6133，他线）→ 见 §三 R-1 |
| 1-01b 核内嵌/路径解析 | **面-B**（门后，触 `OpenCodeKernelManager.ts`） | 未开始 |
| 1-01c 桥冻结 | **面-A（已做）** | 运行时冻结 PASS（无系统 python 下 `/healthz` 200）；SSE 绿侧待起核（依赖 1-01b） |
| 1-01d 首启向导 | **面-B/面-D**（门后，触 renderer onboarding） | 未开始 |
| 1-01e 签名 | **发行期（面-E 4-02）** | `accepted residual`（人类 2026-11-25：全开源 → OSS 免费签名通道） |
| 1-01f AV/卸载升级 | **发行期** | 未执行 |
| 1-01g 干净机验收 | **发行期** | `BLOCKED(cleanroom)` |
| 1-01h 发行冒烟 E2E | **发行期** | 未执行 |

> **对齐声明**：FC10 是唯一「跨门前/门后/发行期」的判据；任何单一面都无法使其全绿。面-A 只对 a/c/e 负责（e 已由人类裁为 accepted residual）。

## 三、残差（显式登记，不得沉默）

| # | 残差 | 归属 / 处置 |
|---|---|---|
| **R-1** | ~~1-01a 规范构建门红（模块12 `TS6133`）~~ → **2026-11-26 已清理**（人类授权：删未使用 import + 注释；`typecheck:web` rc=0）；同批修 **R15-F4 引入的 `typecheck:node` TS2322**（加 `async` 一行；回归 7 files/64 tests PASS） | 已完成。**规范门仍有第 2 个阻塞 → R-8** |
| **R-2** | 1-01c SSE 绿侧 | 依赖 1-01b（起核，面-B） |
| **R-3** | 1-01e 签名 / 1-01f/g/h | 发行期 4-02（面-E） |
| **R-4** | FC12 38 项裁决 | 人类（登记待议，建议发行前 2–3 批集中裁） |
| **R-5** | C4a 真核饱和时点 | 可选补测（面-E 窗口） |
| **R-6** | R15 R-1..R-5 | 见 `r15/CLOSURE_RECORD.md §四`（R-1 移交内核侧；R-2 已授权登记 recipes） |
| **R-7** | 面-A 产出的 45 份 MDLT manifest 曾 `recipe_unknown` | 人类 2026-11-26 授权登记 `f702_*` recipes（进行中） |
| **R-8** | ~~`node-pty` rebuild 失败~~ → **2026-11-26 已处置**：`electron-builder.yml` 增 `npmRebuild: false`（人类授权）；`package.json` 四个 Windows 脚本 + `build:unpack` 固化 `pnpm rebuild selection-hook`；`scripts/download-rtk-binaries.js` 幂等化 + `tar -xf` 解压 | **已完成，标准门 GREEN**：`npm run build:unpack` **rc=0 / 143.2s**（无任何 CLI 覆盖）；产物 `Eureka Agent.exe` 222,939,136 B + `binaries/win32-x64/rtk.exe` 在位 |

## 四、关于 R-1 的考古结论（供模块12 owner 参考）

- `canTerminateLifecycle = (l) => l === 'running'`（`ClusterTreeCardModel.ts:334`），注释写着「**节点级**终止门：只有 running 可停；unknown 只能刷新/重试（activity-scoped 子树停仍由 f39 门负责）」。
- 全仓**唯一**终止动作 = `NodeActionPanel.tsx:202` `terminateNode(node.id, 'subtree', …)`（**子树级**）。
- `f39` spec 明确「unknown / 假 idle ⇒ **终止门按 active 处理（不 no-op）**」。
- ⇒ **接入子树按钮会违反 f39**（把 unknown 错误地 no-op）；正确动作 = **删除未使用 import + 注释说明"node-level 门当前无消费者"**，并登记 latent 语义：**若未来引入节点级终止入口，必须接 `canTerminateLifecycle`**。
- 本项属他线写面，面-A **不代写**（见 R-1 处置）。

## 五、结论

- **面-A = `已闭合（program-level）`**：属面-A 域的 11 条判据全达/已裁；FC10/FC12 按域拆分后无"该做未做"的面-A 项。
- **不宣称**：FC10 全绿、技术全绿、发行就绪。
- **移交**：面-B（1-01b/d、E1 下游 S1–S16）、面-C（等 B1/B3）、面-D/E（渲染/发行）。
- **锚点**：本记录与 `GATE_RECORD.md` 为面-A 收口双证；锚点重定格见 `.eureka/.anchors/specs/F702-kernel-potential-release/FIXED.json`。
