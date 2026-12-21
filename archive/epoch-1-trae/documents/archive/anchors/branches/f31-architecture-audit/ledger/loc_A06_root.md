# f31 · A-06 根级与游离落位审计（loc_A06_root.md）

> **锚位**：f31 支线（架构审计与清理）Route A 工作包 **A-06「根级与游离落位审计」** 的交付件（ledger 分册）；第二落点 = `.trae/specs/f31-architecture-audit/ledger/`。
> **依据**：`topology.md §三` A-06 行独立闭合判据（"对账根级目录/游离文件：游离对象落位 + `evidence/` vs `test_reports/` 语义 + `.anchors/`/`.eureka/`/`.dbg/`/`skill_tune_env/` 落位，偏差逐条登记"）；`tasks.md §3.1` VB-A 行；`checklist.md §二` A-06 行（"须全枚举根级文件"）；A-00 基准 = 同目录 `loc_audit_base.md`（域6 节 + §二 口径 + §一 规则2/4/5）+ `baseline_snapshot_T0.md`（§三-6）；落位基准 = `.trae/specs/工程目录拓扑.md` §六 + 根 `AGENTS.md` §4.1/§4.2/§4.3（只读对账，I4）。
> **审计期纪律**：只读对账、不改现状（I1/I3；根级对象零写入、零移动、零删除）；A 路只登记不定性（架构意图裁定归 C-01；修复/排期归 C-02）；判定必挂依据行 + 实体证据（I6）；证据不足 → 当前不可判定；不判"有无用"（B 路镜头）。
> **全枚举纪律**：根级对象以本分册 §一-1.4 实测全枚举为准（`a06_root_scan.txt`），**不以** `topology.md §十二` 候选清单穷尽；T0 仅作参照，差异逐条登记。
> **撰写时间**：2026-10-17；执行者：f31·B1·A-06 委派 subagent（只读根级；写面 = 本文件 + `test_reports/f31/vb-a/a06/**`）。
> **证据总目录**：`test_reports/f31/vb-a/a06/`（树枚举 / 根级全枚举 / 隐藏域计数 / evidence 递归 / 指纹回执 / 专项探针 / 引用检索 / 红先证两跑）。

---

## 一、审计范围、口径与基准复核

### 1.1 范围与对账单位

- **范围**：域6 · 根级游离 = 工程根直属文件/目录（上五域之外）+ 隐藏域（只读）。
- **对账单位（A-00 域6 原文）**：全枚举逐条（文件 + 目录 + 隐藏域 + 嵌套异常）；每对象判三级或「当前不可判定」；观察 ≠ 判定——判 L1/L2 须有实体证据。
- **重点对象群覆盖对照**：a) 根级文件 24 → §二；b) 根级目录 27 → §三；c) `evidence/` vs `test_reports/` 语义专项 → §五；d) 隐藏域（`.dbg/`/`.eureka-self-iteration/`/`.tsc-verify/`/`skill_tune_env/`/`__pycache__/` 等）→ §四。
- **枚举口径**：`os.scandir` 顶层全枚举（含隐藏项）+ `f31_tools.py tree --path . --depth 1`（E12 单点工具，双证计数）；隐藏域只清点计数与顶层名单，不深展（`test_reports/` 不逐项）。证据 = `a06_root_tree.txt`（tree 工具）+ `a06_root_scan.txt`（scandir 全枚举 + size/mtime）。

### 1.2 基准指纹复核（I4 防私改）

- 复算：SHA256 = `298B7B5B11132726B2096FFA07BA95584E27A6C84FD4DBA9D8C10E6377B9171C`，与 A-00 §3.1 冻结值**逐字一致**（26161 bytes / mtime 2026-10-15 12:43:02）→ **未触发重开条件**（topology §十三 行1）。
- 证据：`a06_hash_recheck.txt`。

### 1.3 标题与禁词纪律（防断言自败）

- 本分册**不设**行首为「## 域」编号的标题行（用「## 一、…」式）——保持全局 `loc_*.md` 的该前缀标题计数恒为 6（现全部由 `loc_audit_base.md` 承载；复算：`Select-String .trae/specs/f31-architecture-audit/ledger/loc_*.md -Pattern "^## 域"`）。
- 本分册**不内联** `checklist.md §三` 行2 所列两处悬置词字面（防断言自败，不转写其词面）；未决态一律写「当前不可判定」或「待裁」。
- 以上两条由 `assert_a06.py` 机判（见 §七）。

### 1.4 计数对账（T0 vs 实测）与差异登记（DT）

- **顶层合计**：T0 = 文件 24 + 目录 27（51）；实测 = **文件 24 + 目录 27（51）**——**对象集零漂移**（名单逐名一致，`FILES_ADDED/REMOVED=空`；证据 `a06_root_scan.txt` §"对 T0 名单差分"）。
- **子域计数差异 2 处**（逐条登记如下；两处均为活动域，处置信息面归 C-01/C-02）：

| ID | 对象 | 基准依据 | 实际观测 | 判定 | 证据 | 备注 |
|---|---|---|---|---|---|---|
| DT-01 | `cherry-studio-v1.9/` 顶层计数 | A-00 §一 域2（T0=76） | 实测 **78**；差分链 = T0 76 → A-02 实测 77（+`out-offset-11/`，A-02 分册在案）→ 本分册实测 78（+`out-offset-20/`，目录 mtime 2026-10-17 21:31:34） | 偏差（观测差异，处置归 C-01/C-02 信息面） | `a06_root_scan.txt`（COUNT_DRIFT 行）+ `a06_hidden_counts.txt`（78 全名单）+ A-02 `loc_A02_presentation.md` L38 | 增量对象 = 多实例构建输出目录（活动域持续生成）；域2 明细判定归 A-02，本分册仅登记差分 |
| DT-02 | `test_reports/` 顶层计数 | A-00 §一/快照 T0=1116 | 实测 **1132**（审计窗内亦观测 1131→1132 持续活动）；今日（2026-10-17）mtime 顶层项 = 25 名（含 `f23`/`f24`/`f27`/`f30`/`f31`/`f32` 批次目录、`dev-11`/`dev-20` 运行日志、桥/核日志与锁文件） | 偏差（观测差异，处置归 C-01/C-02 信息面） | `a06_root_scan.txt`（COUNT_DRIFT 行）+ `a06_hidden_counts.txt`（TODAY_ENTRIES=25 名单） | 证据域不逐项（A-00 §一 特例规则）；增量候选集合已列档，精确逐项差分信息面备查 |

> 其余已知基线计数（`.anchors/`=82、`.eureka/`=8、`.dbg/`=13、`modules/`=13、`public/`=3、`opencode/`=64、`vscode/`=42、`evidence/`=2、`sandbox/`=191、`tests/`=12、`skill_tune_env/`=6、`probe-targets/`=10 等）与 T0 一致——见 §四 计数回显表。

---

## 二、根级文件逐一判定（24 项）

> 枚举：`os.scandir`（含隐藏）+ tree 工具双证；证据 = `a06_root_scan.txt`（24 行 files 段，含 bytes/mtime）。判定依据缩写：R5 = A-00 域6 规则5（游离判定基线）；§4.1/§4.2 = 根 AGENTS.md 条款。

| ID | 对象 | 基准依据 | 实际观测 | 判定 | 证据 | 备注 |
|---|---|---|---|---|---|---|
| RF-01 | `.gitignore` | AGENTS §4.1 白名单之外——引授权：R18 工程 git 化（`20261012_模块0_R18工程git化与ignore语境.md` related_files） | 在位；822 B；内容 = 3 条根锚定纯数据域规则；SHA256 与 R18 档定稿值**逐字一致** | 合规（授权例外） | `a06_gitignore_hash.txt`（MATCH=True，`A79768840F…A9BB`）；R18 档 §2.1 | R18 P2 授权（人类批「D系列优化批准」）；本仓 git 化即其组成部分 |
| RF-02 | `1759600000000` | R5（非五域内 / 非环境基建 / 无来源可引） | 在位；**0 B 空文件**；mtime 2026-10-15 12:43:03；名称 = 毫秒时间戳形态 | 偏差（游离候选） | `a06_root_scan.txt`；`.trae/**` 检索仅命中 f31 自身文件（候选清单），无来源文档 | 性质/去留定性归 C-01；排期归 C-02；本路不判有无用 |
| RF-03 | `AGENTS.md` | AGENTS §4.1（白名单锚点） | 在位；73010 B | 合规 | `a06_root_scan.txt` | 根级最高规则载体（rules-4） |
| RF-04 | `ANCHORSHISTORY.md` | AGENTS §4.1（"2026-10-13 人类授权新建——锚点历史与留痕路由中枢"） | 在位；52947 B | 合规 | `a06_root_scan.txt`；AGENTS §4.1/§4.3 | — |
| RF-05 | `OPENCODE_MIGRATION.md` | 人类授权新增根文档（`20261005_模块0_opencode能力迁移与subagent解锁.md`："规范正本 = OPENCODE_MIGRATION.md（根级，人类授权新增）"） | 在位；13155 B | 合规（授权在案） | `a06_root_scan.txt`；20261005 变更档 | 后续被 f23 判为历史来源（skill 不读取不依赖，f23 verdict_S-18 在案）——去留信息面归 C-01/C-02 |
| RF-06 | `README.md` | AGENTS §4.1（白名单锚点）+ rules-5 锚点#1 | 在位；10668 B；mtime 2026-10-17 18:53（f23 闭合批更新） | 合规 | `a06_root_scan.txt`；f23 `closure_20261017.md` §二 | 每阶段闭合后更新状态列（在案） |
| RF-07 | `STARTUP.md` | AGENTS 文首引用（"工程启动/重启：最短路径见 STARTUP.md"）+ `20261008_模块0_自迭代隔离补口与STARTUP多开指引.md` | 在位；22504 B | 合规（扩张物引证） | `a06_root_scan.txt`；AGENTS 头部段 | 启动/重启最短路径锚（与 `start_dev.py` 体系配套） |
| RF-08 | `bridge_guardian.py` | 相关变更档 `20260928_模块0_E17桥守护与并发韧性.md`（related_files 明列）+ `tests/test_bridge_guardian.py` | 在位；41136 B | 合规（装置在案） | `a06_root_scan.txt`；20260928 档；`tests/` 枚举（tests 内同名单测在位） | E17 桥守护模块；其后多次变更档续引（20261003/20261007 等） |
| RF-09 | `current-note.md` | AGENTS §4.1（白名单锚点，rules-5 七字段） | 在位；31551 B；mtime 2026-10-17 22:20 | 合规 | `a06_root_scan.txt`；AGENTS §4.1 | 跨断面状态传递锚（唯一权威现状源） |
| RF-10 | `debug-blackbox-bringup-flash.md` | `20260920_模块10_启动演出与面板交互修复.md`（§1.7 会话名 + §7 证据批"debug 会话 = debug-blackbox-bringup-flash.md"）；`20260921_模块10_重构开灯与干扰.md` L720 引用 | 在位；6152 B | 合规（调试会话主档在案） | `a06_root_scan.txt`；20260920/20260921 档 | 调试期根级工作位；去留/归档排期归 C-02（B 路交叉） |
| RF-11 | `debug-u6-question-card-lost.md` | `20260904_模块0_U6请示卡渲染断链归因.md`（"假设清单与已排除环节见根目录 debug-u6-question-card-lost.md（调试会话主档案）"）；`08_历史断面带`（"待插桩清理后关闭"在案） | 在位；10495 B | 合规（调试会话主档在案） | `a06_root_scan.txt`；20260904 档 | 与 RF-10 同形态；关闭状态跟踪归 C-02/B 路 |
| RF-12 | `deepseekapi.md` | 人类授权（f17/f18/f21 spec 系列"机械活测 API 一律使用"+`20261007_模块0_跨支线协同纪律skill设计.md`"独立测试 API（human 2026-10-07 批准）"） | 在位；115 B；url/key/modelid 三字段（**含量凭证；本审计不转写其值**） | 合规（授权在案） | `a06_root_scan.txt`；f22 spec E3 行；20261007 设计档 | 使用纪律在案：凭证不外泄、预算自控、结果落测试目录；处置须人类（B-00 T5 禁判删） |
| RF-13 | `deepseekapi-oc.md` | f22 spec E3a 行（"机械活测 API（opencode 侧）…… 同上（opencode 运行环境用）"）+ f22 note（".opencode 侧独立 API 凭据"实存） | 在位；150 B；同三字段（值不转写） | 合规（授权在案） | `a06_root_scan.txt`；f22 spec E3a；f22 note L33 | 同 RF-12 纪律 |
| RF-14 | `dummy` | R5（无来源可引） | 在位；56359 B / 1061 行；内容为 TSX 组件源码（`@logger`/`@renderer` 导入 + `useDelegatedSubagentBlocks`/`persistDelegationBlockFields` 等 AgentChat 面依赖）；与 cherry `AgentChat.tsx` **非同文**（1061 vs 1289 行；前缀仅 3 行相同） | 偏差（游离候选） | `a06_root_scan.txt`；`a06_dummy_probe.txt`；`.trae/**` 检索无来源文档 | 疑似编辑过程副本（不伸张定性）；性质归 C-01；排期归 C-02；本路不判有无用 |
| RF-15 | `run_pnpm.py` | `20260901_模块0_data0005迁移.md` L244（"工作区根 run_pnpm.py 为该 workaround 的固化载体，供后续任务复用"）+ 多变更档复算入口引用（20260911/20260912 系列） | 在位；781 B；内容 = pnpm.cmd 经 Python subprocess 绕行（对齐 AGENTS 工具链约束） | 合规（装置在案） | `a06_root_scan.txt`；20260901 档 L244 | 工具链装置（P-A2 绕行载体） |
| RF-16 | `seq_X1.log` | R5；来源可考 = f17 R3 序列复跑（`20261005_模块0_F17_R3兜底设计与注入验证.md`：`test_reports/f17_r3/f17_r3_seq.py`） | 在位；1162 B；内容自证 = "run X1 … f17_r3_userdata" 序列运行日志 | 偏差（游离候选；落点未登记） | `a06_root_scan.txt`；20261005 档（`f17_r3_seq.py` 复算入口）；本文件内容读取 | 根级落点（日志产出位置）无登记；定性归 C-01；排期归 C-02 |
| RF-17 | `seq_X1_err.log` | 同 RF-16 | 在位；0 B（空） | 偏差（游离候选；落点未登记） | `a06_root_scan.txt` | 同 RF-16 |
| RF-18 | `seq_X2.log` | 同 RF-16 | 在位；0 B（空） | 偏差（游离候选；落点未登记） | `a06_root_scan.txt` | 同 RF-16 |
| RF-19 | `seq_X2_err.log` | 同 RF-16 | 在位；96 B；内容 = "python: can't open file '.…f17_r3_seq.py': No such file"（缺脚本运行报错残留） | 偏差（游离候选；落点未登记） | `a06_root_scan.txt`；本文件内容读取 | 同 RF-16；残留属性与 RF-16..19 一组 |
| RF-20 | `start_dev.py` | `20260920_模块0_dev一键启动脚本.md`（dev 一键启动脚本变更档；替代方案否决记录在案）+ `20261008_…STARTUP多开指引` | 在位；43141 B | 合规（装置在案） | `a06_root_scan.txt`；20260920 档 | 一键启动体系核心（与 STARTUP.md 配套） |
| RF-21 | `不要阅读的人类备忘.md` | R5（人类资产；无来源登记可引） | 在位；14682 B；mtime 2026-10-17 15:20:10（近期活动） | 偏差（游离候选·人类资产） | `a06_root_scan.txt`；全文档域检索仅命中 f31 候选清单，无登记来源 | 本审计**未读取其内容**（文件名自述语义）；去留人类自决（B-00 T5 保守档；禁 LLM 判删） |
| RF-22 | `人类S5前备忘笔记.md` | `s5-finalization/spec.md` §效力来源（"人类关于S5启动提示词版.md + 人类S5前备忘笔记.md（22 点）"）+ topology L10 依据行 | 在位；16704 B | 合规（效力来源在案） | `a06_root_scan.txt`；s5-finalization spec/topology | 上游四锚效力来源（人类资产） |
| RF-23 | `人类关于S5启动提示词版.md` | 同上（s5-finalization spec §效力来源 + topology L10） | 在位；3217 B | 合规（效力来源在案） | `a06_root_scan.txt`；s5-finalization spec/topology | 同 RF-22 |
| RF-24 | `资本论_读书笔记.md` | 来源/沿革登记在案（`20261012_模块0_资本论打油诗嵌套委派台账.md`/`20261012_模块0_资本论艾泽拉斯版映射考证台账.md` related_files；"2026-10-11 由人类第九轮试用会话内生成，非工程资产"） | 在位；86313 B / 706 行 | 合规（来源登记在案） | `a06_root_scan.txt`；20261011/20261012 系列台账 | 人类会话产物/测试对象；去留人类自决（B-00 T5） |

**小结**：24/24 逐条有判定；**合规 17 项、偏差 7 项**（RF-02/14/16/17/18/19/21）、违例 0、当前不可判定 0；对象集与 T0 逐名一致。

---

## 三、根级目录逐一判定（27 项）

> 枚举：`os.scandir` + tree 工具双证；证据 = `a06_root_scan.txt`（27 行 dirs 段，含 direct-entries/mtime）。域归属以 A-00 §一 表为唯一口径（规则6：不跨域重复登记）。

| ID | 对象 | 基准依据 | 实际观测 | 判定 | 证据 | 备注 |
|---|---|---|---|---|---|---|
| RD-01 | `.anchors/` | 拓扑 §一 治理 agent 族表（Homura"只有写 `.anchors/` 等锚点目录的权限"）+ AGENTS §5.3 + governance_submit 工具面 | 在位；**82 项**（`.gitkeep` + 81 个锚点状态 json：S2/S3a/S3b/f13/f14/F19/b8 等批，名单见计数档） | 合规（治理位在案） | `a06_root_scan.txt`；`a06_hidden_counts.txt`；拓扑 §一 | Homura 治理位；T0=82 无漂移 |
| RD-02 | `.dbg/` | `20260816_模块0_治理上交返回协议调试_原始记录.md`/`20260816_模块0_Geass审计回执调试_原始记录.md`（"Log File: `.dbg/*.ndjson`"）；`debug_archive/` 内档引用；`frontend_gate_T8…03_grep_residual.md`（登记为非生产调试留痕） | 在位；**13 项**（5 `.env` + 7 `trae-debug-log-*.ndjson` + 1 `vitest-logger-mock.env`） | 合规（调试日志目录在案） | `a06_root_scan.txt`；`a06_hidden_counts.txt`；20260816 两档 | 存量调试留痕（8-16 期调试批）；去留/清理排期归 C-02（B-00 T3"观察"档） |
| RD-03 | `.eureka/` | A-00 §一 规则4（f23 第二对照物）+ f23 `closure_20261017.md`（"E5c 后 .eureka 现状"）+ `.eureka/README.md` 现状清单 | 在位；**8 项**；对账 = 现状清单逐项一致（见 §四-4.2） | 合规（f23 判定覆盖） | `a06_root_scan.txt`；`a06_hidden_counts.txt`；`.eureka/README.md`；f23 closure §三 | f23 就绪性 A-00 §五 已核；本分册不重判，只对账 |
| RD-04 | `.eureka-self-iteration/` | F21/f14 自迭代实例体系（`20261003_模块0_桥口寻址真相源统一.md`、`20261008_模块0_自迭代隔离补口与STARTUP多开指引.md` 等；落点 = 自迭代实例数据根） | 在位；**4 项**（`self-iteration-20000/20100/20200/20300`，各含实例数据：`opencode-{data,cache,config,state}`/logs/userData 等）；`20000` 内一处旧路径遗物 `opencode.json` 已在 20261008 档登记（"待该实例释放后清理"） | 合规（运行态实例数据根在案） | `a06_root_scan.txt`；`a06_hidden_counts.txt`；20261008 档 L127；实例目录枚举 | 被 `.gitignore` 排除（纯数据域）；实例生命周期处置归 C-02 |
| RD-05 | `.git/` | A-00 §一 规则2（环境/基础设施——登记存在性）+ R18 工程 git 化文档（`git init`，不 add 不 commit） | 在位；7 项；本审计未执行任何 git 写命令 | 合规（环境/基建） | `a06_root_scan.txt`；R18 档 §2/§5 | 供 ripgrep/核原生 ignore 语境（R18 目的） |
| RD-06 | `.nodejs/` | A-00 §一 规则2（环境/基础设施，明列） | 在位；3 项 | 合规（环境/基建） | `a06_root_scan.txt` | 本地 Node 运行时（工具链） |
| RD-07 | `.opencode/` | 域5 归属（A-00 §一 表；rules 双本/技能/spec 域） | 在位；9 项（结构登记；明细对账归 A-05） | 合规（域5 归属；本域只登记） | `a06_root_scan.txt`；A-00 §一 域5 | 域间不重复登记（A-00 §一 规则6） |
| RD-08 | `.pytest_cache/` | 委派 brief 环境/基建组（A-00 §一 规则2 同类——登记存在性，不作清理对象） | 在位；1 项（`v/`）；mtime 2026-08-17 | 合规（工具缓存；登记存在性） | `a06_root_scan.txt` | 生成物属性登记；清理与否不作判定（B 路/C-02 另行评估） |
| RD-09 | `.trae/` | 域5 归属（A-00 §一 表） | 在位；6 项（结构登记；明细对账归 A-05） | 合规（域5 归属；本域只登记） | `a06_root_scan.txt` | 同 RD-07 |
| RD-10 | `.tsc-verify/` | R5（无来源可引） | 在位；**1 项（仅 `node_modules/`）**；mtime 2026-08-07；引用检索 = `.opencode`（145 文件）/`modules`（434 文件）**零命中**、文档域零登记来源（除 f31 自身审计件 3 件） | 偏差（游离候选） | `a06_root_scan.txt`；`a06_tscverify_scan.txt`（FILES_SCANNED=153172 / 定向复扫记录） | 来源/用途未取证（仅 node_modules 空壳态）；性质归 C-01；排期归 C-02 |
| RD-11 | `__pycache__/` | 委派 brief 环境/基建组（登记存在性） | 在位；2 项（`bridge_guardian.cpython-313.pyc`/`start_dev.cpython-313.pyc`——随根级宿主脚本） | 合规（工具缓存；登记存在性） | `a06_root_scan.txt`；`a06_hidden_counts.txt` | 生成物属性登记；同 RD-08 口径 |
| RD-12 | `cherry-studio/` | 域2 交叉归属（A-00 §一 域2；本域只登记不重判） | 在位；52 项（T0=52 一致） | 合规（引 A-02 判定 A02-ANOM-01"在册·功能宿主·五条证据"） | `a06_root_scan.txt`；A-02 `loc_A02_presentation.md` §十一 | 与 v1.9 为 git worktree 关系（A-02 已取证）；意图保留/清退归 C-01 |
| RD-13 | `cherry-studio-v1.9/` | AGENTS §4.2（表现层基底参考）；域2 明细归 A-02 | 在位；**78 项**（T0=76；差分见 DT-01） | 合规（参考资产在案；计数差异另判 DT-01） | `a06_root_scan.txt`；DT-01 行 | 多实例构建输出活动域；明细对账归 A-02 |
| RD-14 | `eureka规划前置思考与资料/` | `s5-finalization/topology.md` L10 依据行（"`02_S5_Spec方法论建设总纲.md`/`03_S5规划优质实践记录.md`"） | 在位；8 项（两总纲 + 报告 + frameworks/ + README + SUBAGENT_LEDGER + trae-笔记副本） | 合规（依据在案） | `a06_root_scan.txt`；`a06_hidden_counts.txt`；s5-finalization topology L10 | 规划依据资料域；"不改动"口径 |
| RD-15 | `evidence/` | f13 证据落点登记（`f13-infra-sweep/spec.md` §10.1 口径更正登记：T9/T9-N 证据落点=仓库根 `evidence/T9N/`，**不搬迁**〔绝对路径内嵌〕；checklist L146/L156 同案） | 在位；4 项（`T75/`{d6_fix,d10_fix}、`T9N/`{15 子批}） | 合规（登记落点；专项对账见 §五） | `a06_root_scan.txt`；`a06_evidence_tree.txt`；f13 spec §10.1 | 现存皆为 f13 案卷批（T75/T9N）历史证据；语义边界见 §五 |
| RD-16 | `modules/` | 域3 归属（A-00 §一 表） | 在位；13 项（12 模块 + `.pytest_cache` 杂项；结构登记，明细对账归 A-03） | 合规（域3 归属；本域只登记） | `a06_root_scan.txt` | 同 RD-07 |
| RD-17 | `opencode/` | AGENTS §4.2（核参考；域1 对账归 A-01） | 在位；64 项（T0=64 一致） | 合规（参考资产在案；本域只登记） | `a06_root_scan.txt` | 同 RD-07 |
| RD-18 | `probe-targets/` | S3b 探针产出落点（`s3b-independent-review/checklist.md` L53：`probe-targets/probe-gn004-rw-20260829-0025.txt`）+ `20260826_模块0_机械化测试过饱和策略与L5目标.md`（探针任务面）+ `20260926_模块0_integration夹具D4域校验…`（`probe-targets/itest-domain/` 夹具域根） | 在位；10 项（含 `itest-domain/`、`itest-target.txt`、7 个 GN-004 探针留存文件） | 合规（装置/夹具域在案） | `a06_root_scan.txt`；`a06_hidden_counts.txt`；s3b checklist；20260826/20260926 档 | GN-004 权限探针（2026-08-28..31）留存；清理须先证零消费+人类确认（B-00 T7 保守档） |
| RD-19 | `public/` | 域4 归属（受保护契约载体；本域只登记） | 在位；3 项（三层契约目录）；审计期零改写 | 合规（域4 归属；本域只登记） | `a06_root_scan.txt` | 受保护资产（rules-0 §四-10；明细对账归 A-04） |
| RD-20 | `sandbox/` | 治理测试沙盒（`20261007_模块0_跨支线协同纪律skill设计.md`"测试实机环境（`sandbox/`…）"+ s3b checklist（`sandbox/**` allow 探针）+ AGENTS §4.7.3 用例） | 在位；191 项（b6/f7 期诊断脚本与测试产物；T0=191 一致） | 合规（测试环境在案） | `a06_root_scan.txt`；`a06_hidden_counts.txt`；20261007 设计档 | `public/` 之外的可写测试面（治理 allow 探针实证在案） |
| RD-21 | `skill_tune_env/` | `popper-sword/spec.md`（T2"建 `skill_tune_env/` 测试环境骨架"；"根目录独立文件夹……不入 .trae"；T6 调优运行记录）+ checklist（"与 `.trae/skills/` 物理隔离"） | 在位；6 项（`behavior_sim.py`/三 skill 画布/`README.md`/`runs/`） | 合规（授权在案） | `a06_root_scan.txt`；`a06_hidden_counts.txt`；popper-sword spec T2/T6 + checklist | 调优隔离环境（与正式 skill 物理隔离） |
| RD-22 | `test_reports/` | 证据域（AGENTS §4.15"`test_reports` 属证据域、非 §4.1 自建资产路径；episode B §10.3/§11.1"；f31 自身证据落点惯例 = f31 spec §五/§八） | 在位；**1132 项**（T0=1116；差分见 DT-02；活动域持续增量） | 合规（证据域在案；计数差异另判 DT-02） | `a06_root_scan.txt`；`a06_hidden_counts.txt`；AGENTS §4.15；episode B 档 §10.3 | 多开 offset 登记表（`instances/OFFSET_REGISTRY.md`）亦在其内（§4.15 机制） |
| RD-23 | `tests/` | AGENTS §4.8/§4.9（`tests/renderer.browser.setup.ts`、`tests/__mocks__/LoggerService.ts`）+ 变更档（`20260928_模块0_E17…` `tests/test_bridge_guardian.py` 等） | 在位；12 项（含 `contract/`、`integration/`、`test_bridge_guardian.py`/`test_bridge_supervisor.py`/`test_start_dev_r9*` 等） | 合规（测试资产在案） | `a06_root_scan.txt`；`a06_hidden_counts.txt`；AGENTS §4.8/§4.9 | — |
| RD-24 | `vscode/` | AGENTS §4.2（"工程环境技术参考（Node/Electron 版本对齐）……零改动"） | 在位；42 项（T0=42 一致） | 合规（参考资产在案） | `a06_root_scan.txt` | 勿与参考仓隔离表冲突（同 §4.2） |
| RD-25 | `关于aisdk的useChat与长程实践的理解/` | R5（无来源可引） | 在位；**1 项**（`AI SDK useChat与长程实践理论的冲突分析.md`，196 行，自述时间 2026-08-04，理论对照分析） | 偏差（游离候选） | `a06_root_scan.txt`；`a06_hidden_counts.txt`；全文档域检索无登记来源 | 资料性质与去留定性归 C-01（若属规划依据可补登记，B 路交叉）；排期归 C-02 |
| RD-26 | `工程预思考/` | AGENTS §4.2（"施工依据（第一轮 + 第二轮）……非 Eukaryon runtime 产出目录，不改动"） | 在位；3 项（技术报告备忘/第一轮/（第二轮）预思考文档） | 合规（依据在案） | `a06_root_scan.txt`；`a06_hidden_counts.txt`；AGENTS §4.2 | 六稿所在域（AGENTS §4.3 锚点引用） |
| RD-27 | `理论基础/` | AGENTS §〇（"论文 `.tex` 源文件位于 `d:\eureka_agent\理论基础\`"）+ §4.3（三篇论文锚点） | 在位；3 项（AC技术报告/两篇论文目录） | 合规（依据在案） | `a06_root_scan.txt`；`a06_hidden_counts.txt`；AGENTS §〇/§4.3 | 论文源（只读） |

**小结**：27/27 逐条有判定；**合规 25 项、偏差 2 项**（RD-10/25）、违例 0、当前不可判定 0；对象集与 T0 逐名一致。

---

## 四、隐藏域与治理位计数回显 + 第二对照物对账（HD）

### 4.1 计数回显表（T0 → 实测）

> 计数来源 = `a06_hidden_counts.txt`（顶层 direct entries；含名单回显）；判定列沿 §二/§三 对应行口径（引用不重判）。

| ID | 对象 | T0 计数 | 实测计数 | 判定 | 证据 | 备注 |
|---|---|---|---|---|---|---|
| HD-01 | `.anchors/` | 82 | **82** | 合规（同 RD-01） | `a06_hidden_counts.txt` | 无漂移 |
| HD-02 | `.eureka/` | 8 | **8** | 合规（同 RD-03；对账见 4.2） | `a06_hidden_counts.txt` | 无漂移 |
| HD-03 | `.dbg/` | 13 | **13** | 合规（同 RD-02） | `a06_hidden_counts.txt` | 无漂移 |
| HD-04 | `.eureka-self-iteration/` | 4 | **4** | 合规（同 RD-04） | `a06_hidden_counts.txt` | 无漂移 |
| HD-05 | `.tsc-verify/` | 1 | **1** | 偏差（同 RD-10） | `a06_hidden_counts.txt` | 仅 `node_modules/` |
| HD-06 | `__pycache__/` | 2 | **2** | 合规（同 RD-11） | `a06_hidden_counts.txt` | 两 pyc 随宿主脚本 |
| HD-07 | `.pytest_cache/` | —（T0 未给根级计数） | **1**（`v/`） | 合规（同 RD-08） | `a06_hidden_counts.txt` | 登记存在性 |
| HD-08 | `skill_tune_env/` | 6 | **6** | 合规（同 RD-21） | `a06_hidden_counts.txt` | 无漂移 |
| HD-09 | `probe-targets/` | 10 | **10** | 合规（同 RD-18） | `a06_hidden_counts.txt` | 无漂移 |
| HD-10 | `evidence/` | 2 | **2** | 合规（同 RD-15；专项见 §五） | `a06_hidden_counts.txt` | 无漂移 |
| HD-11 | `test_reports/` | 1116 | **1132** | 合规（同 RD-22；差异见 DT-02） | `a06_hidden_counts.txt`（TODAY_ENTRIES=25） | 活动域 |
| HD-12 | `sandbox/` | 191 | **191** | 合规（同 RD-20） | `a06_hidden_counts.txt` | 无漂移 |
| HD-13 | `tests/` | 12 | **12** | 合规（同 RD-23） | `a06_hidden_counts.txt` | 无漂移 |
| HD-14 | `vscode/` | 42 | **42** | 合规（同 RD-24） | `a06_hidden_counts.txt` | 无漂移 |
| HD-15 | `cherry-studio-v1.9/` | 76 | **78** | 偏差（同 RD-13；差异见 DT-01） | `a06_hidden_counts.txt`（78 全名单） | 活动域 |
| HD-16 | `.trae/`、`.opencode/`、`modules/`、`public/`、`opencode/` | 6/9/13/3/64 | **6/9/13/3/64** | 合规（各域归属；本域只登记） | `a06_root_scan.txt` | 明细对账归 A-03/A-04/A-05/A-01 |

### 4.2 `.eureka/` 第二对照物对账（实际 vs f23 判定）

- **口径（A-00 §一 规则4）**：f23 判定覆盖对象（rules/skills 落位与退役、`.eureka/` 落点）——f31 **不重判**，只对账"实际 vs f23 判定"。
- **实际（本分册实测）**：`.eureka/` = 8 项 = `rules/`（9 本）+ `skills/`（13 活性）+ `agents/`（Geass/GN-004/Homura 三族）+ `archive/skills/`（3 件：`s0201-…`/`s0301-…`/`S4-safe-file-writing`）+ `.anchors/`（6 项：`.anchor-drafts/`/`craft/`/`documents/`/`README.md`/`specs/`/`state/`）+ `HISTORY.md` + `README.md` + `sessions.index.jsonl`。
- **f23 判定（对照物）**：`closure_20261017.md` §一（"skills 落位 16 件〔14 活性 + 2 融合归档〕…E5c 后 archive 共 3"）+ `.eureka/README.md` 现状清单（rules 9 / skills 13 活性 / archive 3 / agents 三族 / `.anchors/` 分区）。
- **对账结论**：逐项一致（9 本 = 9；13 活性 + 3 归档 = 16；三族齐；`.anchors/` 6 项与 README 分区表一致）；`sessions.index.jsonl` = f14 E62 运行时数据落点（`F14a_58/63` 显式登记；f23 GN-004 复核注明"非 f23 产物"）→ **合规**（f23 判定覆盖 + f14 登记引用；证据 = `a06_hidden_counts.txt` + `.eureka/README.md` + f23 closure + f14 ledger 索引）。

### 4.3 `.eureka-self-iteration/` 明细（4 实例数据根）

- 4 项 = `self-iteration-20000/20100/20200/20300/`；`20000` 实测含 `bridge_guardian_events.log`/`bridge_stderr.log`/`events.jsonl`/`logs/`/`opencode-{cache,config,data,state}/`/`opencode.json`/`submission_events.jsonl`/`userData/`（实例运行数据）。
- 已知登记项：`20000/opencode.json` 旧路径遗物（`20261008_模块0_自迭代隔离补口与STARTUP多开指引.md` L127："本批未碰；待该实例释放后清理"）——**在案**（本分册不处置；实例生命周期清理归 C-02 + 执行期闸门）。
- 证据：`a06_root_scan.txt`（4 项计数）+ 实例目录枚举（本分册撰写期只读枚举）。

---

## 五、`evidence/` 与 `test_reports/` 语义专项对账（EV）

> 触发 = f31 note §⑤ U7（"`evidence/` 与 `test_reports/` 语义分工"为未闭合项）+ topology §十二"推断"节（"`evidence/` 目录语义及其与 `test_reports/` 的分工——须 A-06 对账"）。**方法**：两目录全枚举 + 内容时段 + 登记来源逐条引证；以证据给出判定。

| ID | 对象 | 基准依据 | 实际观测 | 判定 | 证据 | 备注 |
|---|---|---|---|---|---|---|
| EV-01 | `evidence/`（根级） | f13 证据落点登记：`f13-infra-sweep/spec.md` §10.1 口径更正登记（2026-09-30；"T9/T9-N 批证据落点 = 仓库根 `d:/eureka_agent/evidence/T9N/`（自 T9-A 起沿用）……**不搬迁**（证据内嵌绝对路径，搬迁造断链）"）+ `checklist.md` L146/L156 | 2 项：`T75/`（`d6_fix/` 4 文件 + `d10_fix/` 8 文件）+ `T9N/`（`e23`~`e37`、`p1` 共 15 子批）。内容时段 = 2026-09-24 ~ 2026-09-30（目录 mtime 佐证：`T75/` 2026-09-24 20:43、`T9N/` 2026-09-30 06:12；`e29/` 2026-09-29 20:53） | 合规（登记落点；存量案卷） | `a06_evidence_tree.txt`（递归 399 条全枚举）+ f13 spec §10.1 + checklist L146/L156 | 现存皆为 f13 案卷批历史证据（T75 = 决策落地批；T9N = T9/T9-N 批）；`T75/` 顶层实测仅 `d6_fix`/`d10_fix` 二支（其余历史引用支不在本目录枚举内——案卷内部结构差异登记备查，不属本域处置） |
| EV-02 | `test_reports/`（根级） | AGENTS §4.15（"`test_reports` 属证据域、非 §4.1 自建资产路径；episode B §10.3/§11.1"）+ f31 证据落点惯例（f31 spec §五/§八：本支线证据落 `test_reports/f31/`）+ episode B 档（`20261008_模块0_F21F20_多开共存与清场纪律协同.md` §10.3：`test_reports/instances/OFFSET_REGISTRY.md` 登记机制） | 顶层 1132 项；活动域持续增量（今日 mtime 顶层 25 名：`f23`/`f24`/`f27`/`f30`/`f31`/`f32` 批次目录、`dev-11`/`dev-20` 运行日志、桥/核日志、锁与 sidecar 件等）；承载 = 各支线测试脚本/探针/报告/运行日志/实例登记 | 合规（证据域在案） | `a06_hidden_counts.txt`（TODAY_ENTRIES=25）+ AGENTS §4.15 + episode B 档 §10.3 | 计数差异见 DT-02；多实例 offset 登记表亦在其内（§4.15 机制件） |
| EV-03 | 两域**语义边界判定**（专项结论） | 同上两行 + `notes`：f31 note §⑤ U7 / topology §十二 | 两域**并存且各有独立登记**：`evidence/` = 单案卷批历史落点（内容时段止于 2026-09-30；其后新证据未见落此域）；`test_reports/` = 跨支线现行通用证据域（f13 之后至今全部支线的证据主落点，含本次审计证据）。**分工口径**：历史案卷（f13 T75/T9N）按登记冻结原位（不搬迁理由在案）；**新生证据一律落 `test_reports/`**（现行实践，f31 自身即例）——两域语义边界**可区分、无冲突** | 合规（边界澄清；U7 以证据闭合） | EV-01/EV-02 证据 + f13 spec §10.1 + AGENTS §4.15 | 残留仅为**排期事项**（`evidence/` 存量是否归并/归档）→ 归 C-02 清单；A-06 不定性、不处置 |
| EV-04 | `evidence/` 存量属性（T75 二支 + T9N 十五支） | 同 EV-01 | T75/t9N 均为 f13 案卷证据（探针 json/红绿对照/导出包/复算脚本）；文件时段 2026-09-24 ~ 2026-09-30 | 合规（历史案卷；去留排期归 C-02） | `a06_evidence_tree.txt` | 与 B 路（有用性）交叉在 C-01；本路不判有无用 |

**配对结论**：`evidence/` vs `test_reports/` **语义专项对账完成**——双域合规、边界可机判复算（证据链 EV-01/02/03/04）；f31 note §⑤ U7 由本对账以证据收束（残留排期事项移交 C-02）。

---

## 六、器械自检（观测动作发生性）

| 项 | 记录 |
|---|---|
| 根级枚举确发生（非空） | `a06_root_scan.txt`：**FILES=24 DIRS=27**（回显 §"FILES=…DIRS="行；与 tree 工具 `a06_root_tree.txt` 的 FILES=24/DIRS=27 双证一致） |
| 隐藏域计数确发生 | `a06_hidden_counts.txt`：16 组对象计数 + 名单回显（`.anchors/=82` 等；全部 >0 或显式 MISSING=无） |
| 扫描确发生（FILES_SCANNED>0） | `a06_tscverify_scan.txt`：FILES_SCANNED=153172（test_reports 面）；定向复扫 `.opencode=145`/`modules=434`/`.trae=4162` 均 COMPLETE=True |
| 基准指纹复算回执 | `a06_hash_recheck.txt`：SHA256=298B…B9171C（与冻结值一致） |
| 附属探针回执 | `a06_gitignore_hash.txt`（MATCH=True）；`a06_dummy_probe.txt`（形态对照）；`a06_evidence_tree.txt`（ENTRIES=399） |
| 判据非恒真（红先证） | `red.txt`（3 变异体全部 `AssertionError`）/ `green.txt`（原 ledger 全过）——见 §七 |

> 任一自检不成立 → 该项判「当前不可判定」；本次全部成立。

---

## 七、红先证（两跑制）与断言案卷

- **断言脚本**：`test_reports/f31/vb-a/a06/assert_a06.py`（可重复运行；`--ledger`/`--scan-dir` 可指晶体）。断言集（(a)~(e)）：
  - (a) 根级文件对账 ≥24 条、目录对账 ≥27 条（行计数；实测差异须证据 + 修正口径 = §一-1.4 DT 表）；
  - (b) 每对象行（RF/RD/HD/EV 前缀）含判定词（合规/偏差/违例/当前不可判定 四选一）；
  - (c) `evidence/` vs `test_reports/` 专项节存在（`语义专项对账` 标题 + ≥3 条 EV 行）；
  - (d) ledger 悬置词命中 = 0（两处禁词以 unicode-escape 形内置，防转写）；
  - (e) 全局 `loc_*.md` 行首「## 域」计数 == 6。
- **两跑制（物理变异体留痕）**：`run_redgreen.py` 生成 fixture（全量 loc_*.md 副本）后按三种变异独立两跑：
  - **RED-1 删节**：删 fixture 的 EV 专项节 → 断言 (c) `AssertionError`（红因 = EV 行/节缺失）；
  - **RED-2 悬置词注入**：fixture 注入禁词字面 → 断言 (d) `AssertionError`（红因 = 命中 ≥1）；
  - **RED-3 域标题注入**：fixture 注入行首「## 域7」标题 → 断言 (e) `AssertionError`（红因 = 计数 7≠6）；
  - **GREEN**：原 ledger 原样 → 全过（exit=0）。
- **记录**：`red.txt`（三红逐案输出 + 退出码）/ `green.txt`（全过输出）；复算命令 = `python run_redgreen.py`（VB-A；属于 A-06 交付证据）。
- **纪律**：三红均落在**设计预期断言**上（删节/注入各自命中断言）；(a)(b) 在 GREEN 中为正向通过对证（非恒真由 RED-1/2/3 覆盖文档结构面区分力）。

---

## 八、未闭合项与交接口

1. **DT-01/DT-02**（两处活动域计数差异）：本分册已登记差分链与增量候选；精确逐项归属/处置 = C-01/C-02 信息面（本域不定性）。
2. **游离候选 9 项**（RF-02/14/16/17/18/19/21 + RD-10/25）：性质定性（是否合规化/清理/保留）= C-01 呈裁候选 + B 路交叉；排期 = C-02 清单；**A-06 不处置**（I9）。
3. **`evidence/` 存量排期**（EV-03 残留）：归并/归档与否 = C-02 清单；不搬迁理由已在 f13 §10.1 在案。
4. **敏感件提示**（RF-12/13）：授权在案（合规），但为明文凭证载体——使用纪律（凭证不外泄）在案；本审计不转写其值；处置涉人类（B-00 T5 禁判删）。
5. **`.eureka-self-iteration/self-iteration-20000/opencode.json`** 旧路径遗物：已在 20261008 档登记；清理归 C-02 + 执行期闸门。
6. **交接口**：C-01 汇总引本分册 §二/§三（判定行）/§七（游离候选 9 项）/§一-1.4（DT）；C-02 清理候选 = 游离候选 9 项 + `evidence/` 存量排期 + RF-10/11 调试档去留 + RD-02 调试留痕存量；C-03 收本分册断言与红先证（`test_reports/f31/vb-a/a06/`）；A-05 交叉 = `.trae`/`.opencode` 明细（本分册只登记顶层计数）；A-02 交叉 = `cherry-studio-v1.9/` 计数差分（DT-01）。

---

## 九、append 区（修订留痕）

- v1（2026-10-17）：初版——A-06 产出（根级文件 24 + 目录 27 全枚举逐条判定，合规 42 / 偏差 9 / 违例 0 / 当前不可判定 0；隐藏域计数回显 16 组；`.eureka/` 第二对照物对账；`evidence/` vs `test_reports/` 语义专项对账〔U7 收束〕；DT 差异 2 项；器械自检 + 红先证两跑案卷）。
