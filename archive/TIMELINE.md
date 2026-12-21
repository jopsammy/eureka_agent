# Eureka Agent 时间线（有出处的关键节点）

> 本页只写有原始出处的关键节点，不编造细节；更完整过程见根 `current-note.md`、根 `ANCHORSHISTORY.md`、`archive/epoch-1-trae/documents/` 与 `archive/epoch-3-eureka/`。路径均为 **W4 开仓卫生后（2026-12-22）** 的现行位置。

## 2026-08：工程启动与 S0–S3a

- **2026-08-05 · S0 筹备闭合**：冻结工程根与资产边界、阶段契约、全局契约与模板；GN-004 T3 警示放行 + 人类批准。出处：`archive/epoch-1-trae/documents/S0_筹备记录.md`。
- **2026-08-11 · S1「能动」（MVP-0）闭合**：IC 初始化与首轮行动能力落地。出处：`README.md` 阶段表；`archive/epoch-1-trae/specs/s1-activation/`。
- **2026-08-13 · S2「不忘」闭合**：U2 断面投影 / checkpoint / 三值闭合 + U0 跨进程通道；同日 **S2-b 委派显式展示闭合**（SUBAGENT block + 侧栏委派收纳区 + 子会话只读）。出处：`ANCHORSHISTORY.md` 七-1 台账；`archive/epoch-1-trae/specs/s2-continuity/`、`s2-b-delegation/`。
- **2026-08-21 · S3a「拦得住」闭合**：Case 1–8 通过 + GN-004 T3 CAUTION-PASS + 人类批准。出处：`ANCHORSHISTORY.md` 七-1 台账；`archive/epoch-1-trae/specs/s3a-power-control/`。
- **2026-08-31 · S3b 冻结吸收进 S4.5**：Task 1–6 闭合 + Task 7 五步全通过；人类裁决冻结吸收进 S4.5。出处：`README.md` 阶段表；`archive/epoch-1-trae/specs/s3b-independent-review/`。

## 2026-09：双通道机测与锚点体系

- **2026-09-22 · 机测闸门升格为双通道（通道 A 过饱和机测 + 通道 B MDLT 机器活测）**：两通道全绿才可进入人类活测；唯一测试入口后续在 F40 收敛为 `test_reports/_harness/test_entry_adapter.py`。出处：`AGENTS.md` §4.13；`archive/epoch-1-trae/documents/20261120_模块0_MDLT体系升级.md`。
- **2026-09-22 · F12 锚点体系建立**：确立锚点分类理论总纲与工艺锚点族分置（第四类锚点前身）。出处：`archive/epoch-1-trae/documents/20260922_模块0_锚点体系建立.md`。

## 2026-10：OpenCode 迁移、S4.5 闭合、Eureka v7

- **2026-10-05 · Trae→OpenCode 能力迁移落根**：`OPENCODE_MIGRATION.md` 定映射（rules/skills/subagent 解锁）与边界（`.trae/**` 源侧只读、`.opencode` 派生工作副本）。出处：`archive/epoch-2-opencode-transition/OPENCODE_MIGRATION.md`；`archive/epoch-1-trae/documents/20261005_模块0_opencode能力迁移与subagent解锁.md`。
- **2026-10-08 · 多开并行活测纪律与资源护栏固化**：默认并行、真阻塞口径、offset 领用登记、spawn 资源门与代码级时间墙（背景：同整机崩溃事故后立规）。出处：`AGENTS.md` §4.15/§4.16；`archive/epoch-1-trae/documents/20261008_模块0_自迭代隔离补口与STARTUP多开指引.md`。
- **2026-10-13 · S4.5 正式全部闭合（MVP-1 达成）**：T1~T18 全闭合；收敛 task `converge-s45-render-alignment`（F16~F22）全闭合；F7 暂当完毕；支线 f8~f14 全闭合。出处：`archive/epoch-1-trae/documents/20261013_模块0_S4.5闭合登记与锚点净化.md`；`archive/epoch-1-trae/specs/converge-s45-unified/`。
- **2026-10-16 · Eureka v7 方向修正（f23）**：直接落 `.eureka/` 构造 eureka 形态（含 GN-004 / Geass / Homura）。出处：`archive/epoch-1-trae/specs/f23-ac-paradigm-migration/ledger/human_review_20261016.md`；`.eureka/README.md`。
- **2026-10-17 · f23 正式闭合**：人类裁决「批准 F23 正式闭合。确认现状，对齐锚点，为下一波做好准备」。出处：`archive/epoch-1-trae/specs/f23-ac-paradigm-migration/ledger/closure_20261017.md`。
- **2026-10-17 · 一级事故登记：规则载体误导**（留痕见 `ANCHORSHISTORY.md` §四-6）。
- **2026-10-20 · 拓扑与委派动态优化五要点（AGENTS v38）**：组级语义层正类 / 每轮拓扑复核 / 现状变化驱动锚点调优 / 资源充足时最大化进度 / 中层自主再分拆。出处：`archive/epoch-1-trae/documents/20261020_模块0_委派拓扑五要点规则补丁.md`；`AGENTS.md` §4.17。
- **2026-10-21 · S5 W1 条件闭合**：S5 W1 双通道测试套装 + 153 条语义映射表条件闭合（A 66/66、B 设计 136/136·执行 28/136；11 条残余）。出处：`ANCHORSHISTORY.md` 七-1 台账；`archive/epoch-1-trae/specs/s5-finalization/`。

## 2026-11：.eureka 受控治理、规则收敛与锚点净化

- **2026-11-01 · `.eureka/**` 受控写白名单 + cherry 受控写面授权**：AGENTS §4.1.1 / §4.2.1 建立逐子路径白名单。出处：`AGENTS.md` §4.1.1/§4.2.1；`ANCHORSHISTORY.md`。
- **2026-11-04 · 任务四锚统一 + 重入闸门**：`spec.md / topology.md / tasks.md / checklist.md` 标准名与四锚读原文闸门。出处：`archive/epoch-1-trae/documents/20261104_模块0_四锚统一与重入闸门.md`。
- **2026-11-04 · 元纪律与仪式落地**：G0 元纪律仪式 / 拓扑前提 / 信息集 + 契约/净收益门槛。出处：`archive/epoch-1-trae/documents/20261104_模块0_元纪律与仪式落地.md`。
- **2026-11-07 · kongming 去 T1 与锚点固定口径统一**：草案 `.eureka/specs` → GN-004 → 人类 `[V]` → 点名 Homura 固定到 `.eureka/.anchors/specs`，固定完成前不得执行。出处：`archive/epoch-1-trae/documents/20261107_模块0_kongming去T1与锚点固定口径统一.md`。
- **2026-11-07 · 测试入口唯一化纪律与 F40 适配器**：通道 A/B/红队正式执行一律经 `test_entry_adapter.py`（时间墙 / 资源门 / 证据结构）。出处：`archive/epoch-1-trae/documents/20261107_模块0_测试入口唯一化纪律.md`、`20261107_模块0_测试入口适配器.md`。
- **2026-11-07 · f39 runId 探针卡死事故**（留痕）。出处：`archive/epoch-1-trae/documents/20261107_模块0_f39runId探针卡死事故.md`。
- **2026-11-08 · F3-A UI 唯一模式通道**：桥机器令牌门 403 + 模式审计 `.eureka/config/mode_switch.jsonl` + cherry UI IPC；SI-20000 MDLT B1–B4 PASS，整体未闭合。出处：`archive/epoch-1-trae/documents/20261108_模块0_F3A残余裁决包.md`。
- **2026-11-15 · W3 资源事故检讨**。出处：`archive/epoch-1-trae/documents/20261115_模块13_W3资源事故检讨.md`。
- **2026-11-16 · 2048MB 重载测试永久例外获批 + 内存优化器接入**。出处：`archive/epoch-1-trae/documents/20261116_模块0_2048永久获批与内存优化器接入.md`。
- **2026-11-20 · MDLT 体系升级**：AGENTS §4.13 收敛为语义指针，操作细则外移 `.opencode/rules/rules-MDLT.md` + `mdlt-machinery` skill。出处：`archive/epoch-1-trae/documents/20261120_模块0_MDLT体系升级.md`。
- **2026-11-20 · undoA 叶卡死一级事故复盘**。出处：`archive/epoch-1-trae/documents/20261120_模块0_undoA叶卡死一级事故复盘.md`。
- **2026-11-24 · 锚点净化 Wave1（激进档）+ 任务族折叠**；同批 **X5-zhongda 控制面 skill 与方法论**。出处：`archive/epoch-1-trae/documents/20261124_模块0_锚点净化.md`、`20261124_模块0_X5-zhongda控制面skill与方法论.md`。

## 2026-12：终局收尾、1.0.0 打包与开仓卫生

- **2026-12-02 · 响应延迟极致调优收口**。出处：`archive/epoch-1-trae/documents/20261202_模块0_响应延迟极致调优收口.md`。
- **2026-12-04 · Eureka 会话假死事故组级修复**；同日 **f48 GUI 托盘感知与退出治理**。出处：`archive/epoch-1-trae/documents/20261204_模块0_Eureka会话假死事故组级修复.md`、`20261204_模块0_f48GUI托盘感知与退出治理.md`。
- **2026-12-10 · 全支线闭合批（47 族 program-level 闭合）**：`.trae/specs` 47 族闭合 + 激进折叠（773 md 冻结 / 0 失配；213 指针桩 / 0 断链）。出处：`archive/epoch-1-trae/documents/20261210_模块0_全支线闭合与锚点净化.md`；`ANCHORSHISTORY.md` §七-10。
- **2026-12-14 · 锚点契约统一与关键进展纪律**（运行态锚点统一写当前工程仓 `.eureka/.anchors/state/`；关键进展须调度 Homura 规范纪律）；同日 **HSG 跟随当前工程仓**。出处：`archive/epoch-1-trae/documents/20261214_模块0_锚点契约统一与关键进展纪律.md`、`20261214_模块13_HSG跟随当前工程仓.md`。
- **2026-12-15 · 锚点固定机械头与草稿归档**（`anchor_freeze.py` / `anchor-header/v1` / `FREEZE.json` / `_draft-archive`）；同日 **内置 opencode 与 opencode-go provider 接入** 与 **opencode 连接失败 aiCore 请求头修复**。出处：`archive/epoch-1-trae/documents/20261215_模块13_锚点固定机械头与草稿归档.md`、`20261215_模块0_opencode内置provider接入.md`、`20261215_模块0_opencode连接失败_aiCore请求头修复.md`。
- **2026-12-18 · 首次正式打包成功（1.0.0-a）**。出处：`archive/epoch-1-trae/documents/20261218_模块0_首次打包版本号1.0.0-a.md`。
- **2026-12-19 · 1.0.0-b / 1.0.0-c / 1.0.0-d 出包**：资源门分级、随包 Python `_pth` 等首启预热阻断修复、内核看护 6144→3072 硬门与旧 guardian 替换。出处：`archive/epoch-1-trae/documents/20261219_模块0_版本号1.0.0-b.md`、`..._c.md`、`..._d.md`；`current-note.md`。
- **2026-12-19 · 全支线闭合补齐 + 锚点刷新 + 锚点净化（激进档）**：宣发与产品侧任务闭合；开放支线仅打包编译 + 黄金基线 `f24-golden-baseline`。出处：`archive/epoch-1-trae/documents/20261219_模块0_全支线闭合补齐与锚点净化.md`；`ANCHORSHISTORY.md` §七-11。
- **2026-12-20 · 1.0.0-e / 1.0.0-f / 1.0.0-g / 1.0.0-h 出包**：免费搜索对齐 OpenCode 与 DeepSeek 方案、DeepSeek 搜索 Key 解析与回退、打包态浅隔离多开、打包态深隔离 self-iteration 多开 + HSG/CUI `aux` 保留名修复 + blackbox 诊断增强。出处：`archive/epoch-1-trae/documents/20261219_模块0_版本号1.0.0-e.md`、`20261220_模块0_版本号1.0.0-f.md`、`..._g.md`、`..._h.md`；`current-note.md`。
- **2026-12-21 · 1.0.0-i 定稿**：About 页文案与内测提醒、搜索默认免费核对锁定、环境受限打包回退（`-mx=5`）；同日 **三锚点 0 字节事故修复**。出处：`archive/epoch-1-trae/documents/20261221_模块0_版本号1.0.0-i.md`、`20261221_模块0_关于我们页定稿文案.md`、`20261221_模块0_三锚点0字节事故修复.md`；`current-note.md`。
- **2026-12-22 · W4 开仓卫生：过程档案块 `archive/` 建立**：`.trae/` → `archive/epoch-1-trae/`；`OPENCODE_MIGRATION.md` → `archive/epoch-2-opencode-transition/`；`.eureka/` 历史 specs/documents/archive/HISTORY → `archive/epoch-3-eureka/`；大 raw 证据与运行态外置；活性面保留。出处：`archive/README.md`、`archive/W4_MIGRATION_REPORT.md`。
