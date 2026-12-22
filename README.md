# Eureka Agent

Eureka Agent 是一个带独立治理层（Eukaryon）的长程实践 Agent 运行时：能力层（Prokaryon）为默认自建核（OpenCode 仅在 legacy 路径保留），治理层以可插拔中间层形态接入，表现层基于 Cherry 1.9.13 定向改造。项目架构与决策依据见「最小可行形态计划（六稿）」。

> **当前状态（2026-12-22 对齐）**：**1.0.0-o 验证包已出包**（隔壁实机反馈三项修复：桥/核 `/healthz.anyforger` 暴露 provider_ready/version/threshold_version/threshold_source，桥 comm 增 transport_health_scope；HSG 持久索引 SQLite 跨线程 `ProgrammingError` 修复；CUI F1 心跳健康口径修复；`cherry-studio-v1.9/dist/Eureka-Agent-1.0.0-o-x64-setup.exe` 806,609,840 B / sha256 `6054a430…14de0`；preflight 329 PASS/3 WARN/0 FAIL）。前序 **1.0.0-n 验证包已出包**（dev 幽灵会话根治 + 1.0.0-m 会话/工作仓/404 修复：非 fork root kernel mirror 不再建本地/目录行；ghost tombstone 清理/隐藏不复活而非改名；旧随机 ghost getSession 拒绝；真实未命名/fork/TUI 保留；live 副本三仓 eureka live=0；`cherry-studio-v1.9/dist/Eureka-Agent-1.0.0-n-x64-setup.exe` 806,608,458 B / sha256 `066d5ee2…72f1f`；preflight 329 PASS/3 WARN/0 FAIL）；**dev 重启实机/多实例/目标机实装/满血 eureka 验证待人类执行**。前序 **1.0.0-m 验证包已出包**（dev 恶性 bug 修复：幽灵 `eureka` 会话 / 切仓旧会话残留 / 点击跳仓且主 UI 卡死布局消失 / 切仓点会话跳回旧仓；`cherry-studio-v1.9/dist/Eureka-Agent-1.0.0-m-x64-setup.exe` 806,599,078 B / sha256 `e59f5f4a…d5a7`）。前序 **1.0.0-k 修复验证包已出包**（基于 1.0.0-j + 三项目标机实测修复：声明层 schema/TS/rules 同源 + legacy 限定；attach_file 桥 provider_keys overlay 读取 + 可读 503；多实例 regular mode token 修复 + 跨窗口 `eureka:tier-changed` 同步提示；`cherry-studio-v1.9/dist/Eureka-Agent-1.0.0-k-x64-setup.exe` 806,575,014 B / sha256 `13c00168…1453`）；前序 **1.0.0-j 验证包已出包**（基于 1.0.0-i 定稿仅升版本号 `1.0.0-i → 1.0.0-j`；`cherry-studio-v1.9/dist/Eureka-Agent-1.0.0-j-x64-setup.exe` 806,596,976 B / sha256 `5fb9f91b…f397`）；前序 **1.0.0-i 定稿已出包**（2026-12-21 15:15；`dist/Eureka-Agent-1.0.0-i-x64-setup.exe`，About 页文案定稿 + 内测小字提醒，搜索默认免费对齐锁定）；完整发布未闭合（目标机安装 / 真机首启 / 实机 UI / 干净机 / 签名信任链未验）。**开放支线仅两项**：① 打包编译；② 黄金基线 `f24-golden-baseline`（+ `f24-beta-final-freeze` 子线）。其余支线已全部闭合（S0–S4.5 全闭合 / MVP-1 达成 2026-10-13；2026-12-10 全支线闭合批 `.trae/specs` 47 族 program-level 折叠；2026-12-19 宣发 + 产品侧任务锚点刷新为已闭合；锚点净化激进档完成）。
> **支线状态台账** → [ANCHORSHISTORY.md](./ANCHORSHISTORY.md) §七-10 / §七-11；明细 → [current-note.md](./current-note.md) 首屏三字段。
> **唯一权威现状源 = [current-note.md](./current-note.md) 七字段。**
> **历史口径更正与留痕** → [ANCHORSHISTORY.md](./ANCHORSHISTORY.md) §二/§三/§四；更早状态段与过程档案已迁入 `archive/`（见 [archive/README.md](./archive/README.md)）。

---

## 2026-12-22 开仓卫生路径迁移说明

本仓 2026-12-22 执行「仓库开仓卫生」：历史过程档案收敛进 `archive/`，运行态 / 证据 / 发布记录归位，密钥脱敏，研究资产与部分参考仓外置到外部归档根 `D:\eureka_agent_archive_20261222\`。**旧文档 / 旧命令里的 `.trae/...`、`test_reports/...` 等路径请按本表理解**；完整记录见 [archive/HYGIENE_20261222.md](./archive/HYGIENE_20261222.md) 与 [archive/README.md](./archive/README.md)。

| 旧路径 | 新路径 | 说明 |
|---|---|---|
| `.trae/specs/**`、`.trae/documents/**`、`.trae/rules/**`、`.trae/skills/**` 等 | `archive/epoch-1-trae/...` | `.trae` 整体迁入 `archive/epoch-1-trae/`（历史过程档案） |
| `.eureka/specs/**`（历史任务）、`.eureka/documents/**`、`.eureka/archive/**`、`.eureka/HISTORY.md` | `archive/epoch-3-eureka/...` | 历史 specs / docs 已迁出；`.eureka/` 活性面（`rules/` `skills/` `agents/` `config/` `.anchors/` 等）仍在 `.eureka/` |
| `OPENCODE_MIGRATION.md` | `archive/epoch-2-opencode-transition/OPENCODE_MIGRATION.md` | OpenCode 迁移时代 |
| `test_reports/**`（运行态 / 日志 / 实例） | `runtime/`（运行态）、`evidence/`（最小证据） | `test_reports/` 已腾空（仅保留 `.gitkeep`） |
| 宣发目录（`宣传视频/`、`宣传模块/`、`ref/`） | `promo/...` | `promo/` 被主仓 `.gitignore` 排除（不随仓提交） |
| `理论基础/` | **已恢复回 `理论基础/`**（2026-12-22 人类要求，保留在仓内） | 工程过程与意识组成部分，不随仓上传但保留在工作区 |
| `opencode/`、`vscode/` 等 | 外部归档 `D:\eureka_agent_archive_20261222\external\...` | 参考仓外置，不随仓 |

- `.opencode/` 保留为活性加载面（`rules/` `skills/` `agents/` `tool/` `opencode.json`）。
- `.eureka/` 活性面保留；`promo/` 排除；`test_reports/` 留空；`理论基础/` 已恢复回仓内（保留工程过程与意识资料，不随仓上传）。
- W6b 回归验证结果（启动 / 构建 / 打包 / 定向测试 / 密钥复扫）与 W6c 长路径治理见 [archive/HYGIENE_20261222.md](./archive/HYGIENE_20261222.md) §六/§七与 [evidence/reports/20261222_W6b_开仓卫生回归验证报告.md](./evidence/reports/20261222_W6b_开仓卫生回归验证报告.md)。

---

## 一、S0-S5 全阶段入口

> 下表 spec 链接已按 2026-12-22 迁移指向 `archive/epoch-1-trae/`（历史过程档案）；活性约束锚点见 `.eureka/.anchors/`。

| 阶段 | 目标 | 对应六稿 | spec 入口 | 状态 |
|------|------|---------|----------|------|
| S0 | 筹备（工程边界/拓扑/阶段契约/全局契约/模板） | §七 前置 | [s0-preparation](./archive/epoch-1-trae/specs/s0-preparation/spec.md) | ✅ 已闭合 |
| S1 | 能动（MVP-0）——它能替我干活了 | §7.1 | [s1-activation](./archive/epoch-1-trae/specs/s1-activation/spec.md) | ✅ 已闭合（2026-08-11） |
| S2 | 不忘（连续性）——它跨轮不会忘记做到哪了 | §7.2 | [s2-continuity](./archive/epoch-1-trae/specs/s2-continuity/spec.md) | ✅ 已闭合（2026-08-13） |
| S2-b | 委派显式展示——subagent 在表现层可感知可审查 | S2 子阶段 | [s2-b-delegation](./archive/epoch-1-trae/specs/s2-b-delegation/spec.md) | ✅ 已闭合（2026-08-13） |
| S3a | 拦得住（权力治理）——它想乱改契约会被拦 | §7.3 | [s3a-power-control](./archive/epoch-1-trae/specs/s3a-power-control/spec.md)（历史）→ [converge-s3a-runtime](./archive/epoch-1-trae/specs/converge-s3a-runtime/spec.md)（现行） | ✅ 已闭合（2026-08-21） |
| S3b | 审得出（GN-004 审查机制拉通）——它糊弄会被审出来 | §7.4 | [s3b-independent-review](./archive/epoch-1-trae/specs/s3b-independent-review/spec.md) | 已冻结吸收进 S4.5（2026-08-31 人类裁决；④-a/④-b 实质证据通过，残余 ④-c/④-d+7.2 由 S4.5 T16 承接） |
| S4.5 | 统一闭合（=S4 协同 MVP-1：治理信号统一 + 幂等支线残余 + IDE 集成 + S3b 残余 + 四场活测） | §7.5 | [converge-s45-unified](./archive/epoch-1-trae/specs/converge-s45-unified/spec.md) | ✅ 已闭合（2026-10-13 人类裁决「S4.5正式全部闭合」= MVP-1 达成；T1~T18 全闭合；F7 暂当完毕；f8~f14 全闭合；F16~F22 收敛全闭合）。详见 [current-note.md](./current-note.md) 七字段 |
| S4 | 协同（MVP-1）——我能有依据地管它 | §7.5 | 由 S4.5「统一闭合」承接（见上行） | 见 S4.5 |
| S5 | 收尾（广义：AC 全谱融汇迁移 / 规划体系 / 模式与启闭 / 集群树 / 能力融汇 / 运行时配置 / 品牌表现层 / 架构审计） | §7.6 | [s5-finalization 冻结副本](./archive/epoch-1-trae/documents/archive/anchors/branches/s5-finalization/spec.md) | **全支线闭合批（2026-12-10）**：`.trae/specs` 47 族 program-level 闭合并激进折叠；**2026-12-19 现状对齐**：除 打包编译 + 黄金基线外全部支线已闭合（含人类活测座签/最后装修完成）；开放支线仅 `f24-golden-baseline`（+`f24-beta-final-freeze` 子线）+ 打包编译（台账 → `ANCHORSHISTORY.md` §七-10 / §七-11） |
| 下一阶段 | **打包编译（1.0.0-o 实机反馈修复验证包已出包；目标机安装首启/复验未验）+ 黄金基线（f24-golden-baseline + f24-beta-final-freeze）**；人类活测座签/最后装修已完成（2026-12-19 人类反馈）；历史细节 → `current-note.md` 首屏三字段 + `ANCHORSHISTORY.md` §七-10 / §七-11 + 归档 `34_current-note_history_20261219.md` | — | — | — |

> 每个 S 阶段 spec 写完 → GN-004 T1 审查 → 人类批准 → 才可开始写代码（模板使用规则见 [S阶段_spec模板.md](./archive/epoch-1-trae/specs/S阶段_spec模板.md)）。

## 二、关键文档索引

| 文档 | 路径 | 用途 |
|------|------|------|
| 工程协作规则 | [AGENTS.md](./AGENTS.md) | AI 侧规则入口（优先级/上下文保留/AC 通用约束/工程专属约束） |
| 锚点历史与留痕路由中枢 | [ANCHORSHISTORY.md](./ANCHORSHISTORY.md) | 修订记录/闭合登记/口径更正/归档路由总账（回溯按需读） |
| 当前状态唯一权威源 | [current-note.md](./current-note.md) | 首屏三字段（status_now / status_closed / status_open）+ 断面记录 |
| 启动与重启指南 | [STARTUP.md](./STARTUP.md) | 工程启动/重启最短路径、端口与日志验证 |
| 评估说明 | [EVALUATION.md](./EVALUATION.md) | 评估口径与相关说明 |
| 三层契约 | [public/](./public) | `schema/`（数据）、`interface_stub/`（接口）、`config_template/`（配置）；首次冻结 `@version 1.0.0`，后续演进见 `public/schema/CHANGELOG.md` |
| 过程档案总入口 | [archive/README.md](./archive/README.md) | 三时代过程档案（`epoch-1-trae` / `epoch-2-opencode-transition` / `epoch-3-eureka`）、阅读路径、迁移对照与索引 |
| 开仓卫生记录 | [archive/HYGIENE_20261222.md](./archive/HYGIENE_20261222.md) | 2026-12-22 波次 W0–W6c 卫生记录（密钥脱敏 / 路径迁移 / W6b 回归验证结果 / W6c 长路径治理） |
| 最小证据 | [evidence/README.md](./evidence/README.md) | 仓库内保留的最小证据集（raw 大证据在外部归档） |
| 发布 / 打包记录 | `release/` | 各版本发布与打包验证记录（1.0.0-b ~ 1.0.0-o、packaging、verification） |
| 宣发工作区（不随仓） | `promo/` | 宣发视频 / 模块 / ref，统一归位；主仓 `.gitignore` 排除；见 [promo/README.md](./promo/README.md) |
| 测试报告目录（留空） | `test_reports/` | 已腾空，仅 `.gitkeep`；运行态迁至 `runtime/`，证据在 `evidence/` |
| 运行态端口解析 | [lib/runtime_ports.py](./lib/runtime_ports.py) | 运行态端口谱解析公共库 |
| 构建资产 | `assets/build-assets/` | 随包构建资产（如 python embed） |
| 架构纲领（六稿） | [最小可行形态计划（六稿）.md](./工程预思考/（第二轮）预思考文档/最小可行形态计划（六稿）.md) | 全部架构决策的定稿真相源 |
| S0 引导文档 | [S0引导文档.md](./工程预思考/（第二轮）预思考文档/S0引导文档.md) | S0 执行方法、防漂移清单、spec 模板结构 |
| 表现层技术决策 | [20260804_工程预思考_Cherry架构深度刺探与Eureka路径评估.md](./archive/epoch-1-trae/documents/20260804_工程预思考_Cherry架构深度刺探与Eureka路径评估.md) | Cherry 1.9.13 唯一基底、改造清单（~240 行） |
| 阶段交付契约 | [S阶段缝接表.md](./archive/epoch-1-trae/specs/S阶段缝接表.md) | S1-S5 阶段依赖、输入/输出、验收责任、阻断与回退（历史档案） |
| 模块目录与所有权 | [工程目录拓扑.md](./archive/epoch-1-trae/specs/工程目录拓扑.md) | `modules/` 模块树、所有权表、依赖 DAG、分阶段启用表（历史档案） |
| S 阶段 spec 模板 | [S阶段_spec模板.md](./archive/epoch-1-trae/specs/S阶段_spec模板.md) | S1-S5 统一模板（历史档案） |
| OpenCode 迁移说明 | [OPENCODE_MIGRATION.md](./archive/epoch-2-opencode-transition/OPENCODE_MIGRATION.md) | Trae→opencode 迁移映射与边界 |
| S0 执行记录 | [S0_筹备记录.md](./archive/epoch-1-trae/documents/S0_筹备记录.md) | S0 全过程留痕与三段交接 |
| S1 spec 四件套 | `archive/epoch-1-trae/specs/s1-activation/` | S1 执行期主锚点（含人类裁决的 claudecode 全铲与 Skill 移除） |
| S1 变更文档 | `archive/epoch-1-trae/documents/20260807_*.md` | S1 各 Task 交付记录 + 环境手动处理清单 |
| 实现工艺锚点类规则 | [.opencode/rules/rules-8.md](./.opencode/rules/rules-8.md) | **AC 范式下一代规则能力初版**（本工程启用）；实现工艺锚点的收纳 / 写入 / 路由规范约束正本（活性面；历史副本在 archive/epoch-1-trae/rules/） |
| 锚点分析与分类理论总纲 | [00_核心理论_锚点分析与分类理论.md](./archive/epoch-1-trae/documents/理论存档_锚点体系/00_核心理论_锚点分析与分类理论.md) | **描述性原理正本**（覆盖面 = 全部锚点）；理论原型与后续 paper 的独立承接存档点 |
| 实现工艺锚点族实例 | [10_机器活测与对账手册.md](./archive/epoch-1-trae/documents/工艺锚点族/10_机器活测与对账手册.md) | 机器活测（MDLT）手法 / 陷阱 / 探针资产 + cherry↔核 幂等性对账用法；独立收纳点（与理论存档点分置） |
| 锚点体系建立支线（已闭合） | [f12-anchor-system](./archive/epoch-1-trae/specs/f12-anchor-system/spec.md) · [变更档](./archive/epoch-1-trae/documents/20260922_模块0_锚点体系建立.md) · [分册校正档](./archive/epoch-1-trae/documents/20260922_模块0_锚点体系分册校正.md) | F12 三件套 + 两个已关闭变更档（分册校正微调 = 理论存档点 / 工艺锚点族分置） |

## 三、快速启动指引

**核启动（默认方式）**：Eureka Prokaryon——`python start_dev.py` 默认自起/复用 `modules/模块i_EurekaProkaryon/session/server.py`（端口 23336，健康 `GET /healthz` 200）。U0 核适配层（`modules/模块0_核适配层/`）是唯一碰核的入口。**legacy 核** = `opencode serve`（canonical 4096 + lease/guard），仅在显式 `--kernel-backend opencode` / `--legacy-kernel` 时启用。详见 [STARTUP.md](./STARTUP.md)。

- ⚠️ **已知歧路，不得采用**：`opencode` CLI 终端 spawn 路径；`cherry-studio-v1.9/src/main/services/CodeToolsService.ts` 的 `run()`（L950 起）spawn 路径。
- 系统启动流程：`start_dev.py` 默认起/复用 Prokaryon 核（23336）→ U0 接入核 HTTP API → 治理层（U1-U7）经 U0 边界运作 → 表现层（Cherry 1.9.13）接入对话与工作台。legacy opencode 路径流程相同，仅核后端不同。

## 四、工程边界速览

- 自建资产：`modules/`、`public/`、`tests/` 不变；活性配置 / 加载面：`.eureka/`（rules/skills/agents/config/.anchors 等）、`.opencode/`（活性加载面）、根级 `AGENTS.md` / `README.md` / `current-note.md` / `ANCHORSHISTORY.md` / `STARTUP.md` / `EVALUATION.md`。
- `.trae/` 已整体迁入 `archive/epoch-1-trae/`（历史过程档案，不再作为活性加载面）；`.eureka/` 历史 specs / documents / archive / HISTORY 已迁入 `archive/epoch-3-eureka/`。
- 参考资产：`cherry-studio-v1.9/`（表现层基底，Cherry 1.9.13，随仓）与 `opencode/`、`vscode/` 等外部参考仓——**`opencode/`、`vscode/` 已外置至 `D:\eureka_agent_archive_20261222\external\reference-repos\`**；`opencode` 仅作 legacy 核参考、代码内路径引用见 `AGENTS.md` §4.2。
- `promo/`（宣发工作区）被主仓 `.gitignore` 排除，不随仓提交；`test_reports/` 已腾空（仅 `.gitkeep`），运行态在 `runtime/`，证据在 `evidence/`。
- `理论基础/` 等研究资产已外置（`external/research-excluded/`），不随仓；`工程预思考/`、`eureka规划前置思考与资料/` 仍留在主仓。
