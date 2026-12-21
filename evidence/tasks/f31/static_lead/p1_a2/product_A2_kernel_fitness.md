# f31 · P1-A2 核侧 eureka 语境可切性判定（product_A2_kernel_fitness.md）

> **锚位**：f31 追加批 P1（产品视角补审）**P1-A2「核侧 eureka 语境判定」** 的交付件。写面 = 本册 + `test_reports/f31/static_lead/p1_a2/**`（本叶不写 ledger 四锚、不写 tasks.md）。
> **依据**：`append_P1_product_plan.md` §三.1（核侧边界 / 切法分层 K-CUT-1/2/3 / K-ADAPT / K-KEEP / K-UNKNOWN / 判据来源 / 禁止项）、§四.2（P1-A2 字段 / 判据 / 回退）、§五.3（四值判据决策树 Q1~Q6）、§五.5（证据格式）、§五.6（器械自检 / 红先证）；`product_A1_kernel_inventory.md` §二（114 行枚举）+ §三/§四（U0 暴露面 / cherry 消费面）；根 `AGENTS.md` §〇 / §4.2 / §4.4 / §5.1~§5.4；`loc_A01_kernel.md`（落位事实参照）。
> **纪律**：只读判定——不改核、不改 cherry、不改 public/、不改 rules/AGENTS、不执行任何删除或移动、不启实例、不碰核/桥、不嵌套子代理；写面仅本目录。禁词面从立案档沿用（不转写）。脚本 deadline ≤240s。
> **撰写时间**：2026-10-20；执行者：f31·P1·A2 委派 subagent（general 叶）。

---

## 〇、三段交接（rules-5 §二）

| 段 | 内容 |
|---|---|
| (1) 工程过程 | ① 读立案档 §三.1 / §四.2 / §五.3 / §五.5 / §五.6 与 A1 枚举件全文（114 行 + 消费面三值 + U0 暴露面清单）；② 读根 AGENTS §〇 / §4.2 / §4.4 / §5.1~§5.4 与 `loc_A01_kernel.md` 落位事实，锁定判据来源；③ 建立本叶判定口径（§一：四值 + 六切法 + 判定规则 + 本叶补充准则）；④ 逐行对 114 个对象求值 Q2→Q3→Q6（能力层另走 Q2 透传红利），每行给恰一个四值 + 一个切法 + 判据 + 影响 + 建议 + 可解析证据；⑤ 写 `assert_a2.py`（六检查 + 双 RED），跑 GREEN / RED 两跑；⑥ 落本册 + 计数对账 + U0 交叉表 + 可切候选分组 + 器械自检。 |
| (2) 交接状态 | **P1-A2 核侧判定 = 已完成（叶级）**；**未越级宣称闭合**——GN-004 与人类裁决由上级链按协议执行。**P1-C1 汇总 = 未启动**（本册为其输入）。**tasks.md §六 台账行 = 由拉起方回填**（本叶写面不含 tasks.md）。 |
| (3) 最终结果 | 114 行全部恰一个四值：**可切 52 / 需适配 2 / 保留 58 / 当前不可判定 2 = 114**；切法：**K-CUT-1 42 / K-CUT-2 10 / K-CUT-3 0 / K-ADAPT 2 / K-KEEP 58 / K-UNKNOWN 2 = 114**。每个「可切」行均满足四项条件（无消费证据 + 无正当前价值 + 切法安全不触受保护资产；K-CUT-3 = 0 故无授权豁免项）；每个「保留」行有理由；每个「当前不可判定」行写明缺口 + 可机判探针。断言 `assert_a2.py`：GREEN 全过（退出码 0），RED 双变异体（删一行 / 无证据强制可切）均 `AssertionError`（预期）。 |

---

## 一、判定口径

### 1.1 四值定义（沿用立案档 §五.3，逐字口径）

| 值 | 定义 | 本叶落地判法 |
|---|---|---|
| **可切** | 无 eureka 正当前价值 + 有明确切法路径（分发不携带 / 接入不暴露 / 路由或入口移除 / 门控）+ 不触受保护资产；**不是执行授权** | 同时满足四项：① A1 消费面 = `无`（或 `有` 仅指容器，本叶按实际消费面复核为无正向行使）；② 与产品身份 / 治理 / 模式无正当前价值；③ 切法路径明确且不触碰 `public/` / `modules/` / rules / 核源码；④ 若 K-CUT-3 须注明「须人类授权改核，P1 不执行」（本册 K-CUT-3 = 0） |
| **需适配** | 有正当前价值，但需 eureka 化（品牌 / 治理信号 / 模式 / 权限 / 状态 / 映射）后才能进入产品 | 能力本身被 eureka 行使，但**行使面不是该对象本身**（经替代面承载），需显式映射 / 守卫 |
| **保留** | eureka 已用、能力层透传红利、或无害 chatbox 基线 | 三选一：A1 消费面 = `有`（直接或服务链组成）；或属核重建 / 启动必需；或上游开发面（分发天然不含、零产品收益）→ 无害基线 |
| **当前不可判定** | 静态证据不足；必须写明缺失证据 + 补证探针 + 判定时点 | 静态证据面存在部分链或无法归属；探针须可机判（计数 / 命中 / 装载证据） |

### 1.2 切法定义（沿用立案档 §三.1-2）

| 切法 | 语义 | 本叶用途 |
|---|---|---|
| **K-CUT-1** | 分发面不携带：产品打包 / 安装 / 启动不包含该 app / 包 / 资源（**不改源码**） | 他产品形态、产品文档 / 品牌面、部署残留 |
| **K-CUT-2** | 接入面不暴露：U0 桥 / 产品 UI 不暴露该 API / CLI 子命令 / 工具 / 配置入口（**不改源码**） | 未被 U0 消费的 API 组 |
| **K-CUT-3** | 源码切除：仅当人类显式授权改核时另评（P1 不产出执行动作） | 本册 0 项（核基线零改动硬约束） |
| **K-ADAPT** | 需适配：能力需要 eureka 映射 / 守卫 / 品牌 / 语义适配后才能进入产品 | 能力有值但经替代面承载 |
| **K-KEEP** | 保留：eureka 已用、能力层透传红利、或切除成本高于收益 | 消费面有命中 / 重建必需 / 无害基线 |
| **K-UNKNOWN** | 当前不可判定：证据不足，须补探针 | 2 项（codemode / effect-sqlite-node） |

### 1.3 判定规则（本叶执行序）

1. **Q2 优先**：先看 A1 消费面三值。`有`（直接 / 服务链）→ **保留 K-KEEP**（能力层透传红利，六稿 §5.3；AGENTS §〇 能力与治理物理分离——切核能力即削产品能力）；仅 `无` 才进 Q3。
2. **Q3 身份 / 形态冲突**：`是`（他产品形态、上游产品文档 / 品牌面）→ **可切**（K-CUT-1；六稿 §9.2「Cherry 1.9.13 是唯一表现层载体」，核自带 GUI / 站点 / 集成形态不进入产品）；`否` → **保留**（无害基线）。
3. **上游开发面准则（本叶补充，写入口径以免「零引用即可切」）**：仅上游开发使用、且不构成产品表面的资产（lint / editor / git / CI / 打包 / 构建工具链 / 贡献文档 / 内部规范）**不判可切**——它们既不在分发面、也不构成产品表面，切除无产品收益且触碰核基线零改动，按「无害基线」保留。
4. **Q6 切法安全**：可切路径只允许「分发不携带 / 接入不暴露」；任何需要改核源码、改 `public/`、改 `modules/` 的路径一律不采用（K-CUT-3 = 0）。
5. **当前不可判定**：A1 消费面 = `当前不可判定`，或静态证据存在但行使面不可归属 → K-UNKNOWN，必须写缺口 + 可机判探针。
6. **保守优先**：`core` / `llm` / `protocol` / `server` / `schema` / `plugin` / `sdk` / `opencode` 等能力层透传红利默认 K-KEEP，除非有证据表明 eureka 不用或冲突（本册无一冲突）。

### 1.4 证据口径

- 每行「证据」列给 A1 已核验的可解析 `file:line`（目标文件存在、行号在范围内），供 `assert_a2.py` 复算。
- 消费面证据（U0 桥路由 / 适配器调用 / cherry 主进程调用）本册不重复列举，统一引 A1 §三 / §四（`product_A1_kernel_inventory.md`）。
- 「可切」均为**候选判定，不是执行授权**；执行另批 + `G-f31-1~4` 闸门（立案档 §2.4 / §六.2）。

---

## 二、判定表（114 行）

### 2.1 核顶层对象（64 项；P1-A-001 ~ P1-A-064）

| ID | 对象 | 类型 | eureka 语境判据 | 可切性 | 切法 | 影响 | 建议 | 证据 |
|---|---|---|---|---|---|---|---|---|
| P1-A-001 | .dockerignore | config | Q2 无消费；Q3 否（上游构建辅助，非产品表面） | 保留 | K-KEEP | 无（构建面） | 保留：上游开发辅助，分发天然不含，切除无产品收益 | test_reports/f31/p1/a1/kernel_top_tree.txt:3 |
| P1-A-002 | .editorconfig | config | Q2 无消费；Q3 否（编辑器风格配置） | 保留 | K-KEEP | 无（开发面） | 保留：上游开发辅助，不为产品表面 | test_reports/f31/p1/a1/kernel_top_tree.txt:4 |
| P1-A-003 | .git/ | build | Q2 无消费（仅只读取证面）；Q3 否 | 保留 | K-KEEP | 无（版本控制） | 保留：只读使用面（REF:A-01 K-03），核基线零改动 | test_reports/f31/p1/a1/kernel_top_tree.txt:5 |
| P1-A-004 | .gitattributes | config | Q2 无消费；Q3 否（git 属性配置） | 保留 | K-KEEP | 无（开发面） | 保留：上游开发辅助，零产品表面 | test_reports/f31/p1/a1/kernel_top_tree.txt:6 |
| P1-A-005 | .github/ | build | Q2 无消费；Q3 否（上游 CI 与协作模板） | 保留 | K-KEEP | 无（CI 面） | 保留：上游协作基础设施，运行链不经 | test_reports/f31/p1/a1/kernel_top_tree.txt:7 |
| P1-A-006 | .gitignore | config | Q2 无消费；Q3 否（git 忽略表） | 保留 | K-KEEP | 无（开发面） | 保留：上游开发辅助，不构成产品表面 | test_reports/f31/p1/a1/kernel_top_tree.txt:8 |
| P1-A-007 | .gitleaksignore | config | Q2 无消费；Q3 否（密钥扫描配置） | 保留 | K-KEEP | 无（安全工具配置） | 保留：上游安全工具配置，分发不携带 | test_reports/f31/p1/a1/kernel_top_tree.txt:9 |
| P1-A-008 | .husky/ | build | Q2 无消费；Q3 否（git hooks） | 保留 | K-KEEP | 无（开发面） | 保留：上游开发钩子，零运行面 | test_reports/f31/p1/a1/kernel_top_tree.txt:10 |
| P1-A-009 | .opencode/ | config | Q2 无消费（运行加载工程根 .opencode，不加载核仓同名目录）；Q3 否 | 保留 | K-KEEP | 无（核仓自身开发配置） | 保留：与工程根活性配置面为不同对象，零运行冲突 | test_reports/f31/p1/a1/kernel_top_tree.txt:11 |
| P1-A-010 | .oxlintrc.json | config | Q2 无消费；Q3 否（lint 配置） | 保留 | K-KEEP | 无（开发面） | 保留：上游 lint 配置，产品分发不含 | test_reports/f31/p1/a1/kernel_top_tree.txt:12 |
| P1-A-011 | .prettierignore | config | Q2 无消费；Q3 否（格式化配置） | 保留 | K-KEEP | 无（开发面） | 保留：上游格式化配置，零产品表面 | test_reports/f31/p1/a1/kernel_top_tree.txt:13 |
| P1-A-012 | .vscode/ | config | Q2 无消费；Q3 否（编辑器配置样例） | 保留 | K-KEEP | 无（开发面） | 保留：上游编辑器样例，非产品资产 | test_reports/f31/p1/a1/kernel_top_tree.txt:14 |
| P1-A-013 | .zed/ | config | Q2 无消费；Q3 否（编辑器配置） | 保留 | K-KEEP | 无（开发面） | 保留：上游编辑器配置，零运行面 | test_reports/f31/p1/a1/kernel_top_tree.txt:15 |
| P1-A-014 | AGENTS.md | docs | Q2 无消费（eureka 规则载体为工程根 AGENTS.md）；Q3 否（核仓开发指导） | 保留 | K-KEEP | 无（文档面） | 保留：核仓自有开发指导，不参与产品运行 | test_reports/f31/p1/a1/kernel_top_tree.txt:16 |
| P1-A-015 | artifacts/ | app | Q2 无消费；Q3 是（演示工程产物，非产品形态） | 可切 | K-CUT-1 | 无（运行链不经） | 可切候选：分发不携带；源保留，非删除建议 | test_reports/f31/p1/a1/kernel_top_tree.txt:17 |
| P1-A-016 | bun.lock | build | Q2 无消费但属核重建依赖锁定；Q3 否 | 保留 | K-KEEP | 无（构建面） | 保留：核重建 / 依赖锁定必需（REF:A-01 T-10） | test_reports/f31/p1/a1/kernel_top_tree.txt:18 |
| P1-A-017 | bunfig.toml | config | Q2 无消费但属安装 / 构建配置；Q3 否 | 保留 | K-KEEP | 无（构建面） | 保留：核重建所必需，切除即断构建链 | test_reports/f31/p1/a1/kernel_top_tree.txt:19 |
| P1-A-018 | CONTEXT.md | docs | Q2 无消费；Q3 否（上游贡献者文档） | 保留 | K-KEEP | 无（文档面） | 保留：上游开发文档，分发天然不含 | test_reports/f31/p1/a1/kernel_top_tree.txt:20 |
| P1-A-019 | CONTRIBUTING.md | docs | Q2 无消费；Q3 否（上游贡献指南） | 保留 | K-KEEP | 无（文档面） | 保留：上游贡献文档，非产品表面 | test_reports/f31/p1/a1/kernel_top_tree.txt:21 |
| P1-A-020 | dist_backup_20260925/ | meta | Q2 无消费；Q3 是（部署批备份残留，非产品资产） | 可切 | K-CUT-1 | 无（运行链不经） | 可切候选：非分发面残留；处置排期 REF:A-01 T-13 / C-02，本叶不执行 | test_reports/f31/p1/a1/kernel_top_tree.txt:22 |
| P1-A-021 | flake.lock | build | Q2 无消费；Q3 否（Nix 打包锁定） | 保留 | K-KEEP | 无（构建面） | 保留：上游打包辅助，核重建参考 | test_reports/f31/p1/a1/kernel_top_tree.txt:23 |
| P1-A-022 | flake.nix | build | Q2 无消费；Q3 否（Nix 打包定义） | 保留 | K-KEEP | 无（构建面） | 保留：上游打包辅助，零产品表面 | test_reports/f31/p1/a1/kernel_top_tree.txt:24 |
| P1-A-023 | github/ | build | Q2 无消费；Q3 否（上游动作 / 模板目录） | 保留 | K-KEEP | 无（协作面） | 保留：上游协作资产，与 .github/ 并存均不运行 | test_reports/f31/p1/a1/kernel_top_tree.txt:25 |
| P1-A-024 | infra/ | build | Q2 无消费；Q3 否（上游 SST 部署编排） | 保留 | K-KEEP | 无（部署面） | 保留：上游部署编排，eureka 不经此链 | test_reports/f31/p1/a1/kernel_top_tree.txt:26 |
| P1-A-025 | install | build | Q2 无消费（eureka 走固定路径 exe）；Q3 否（上游安装器） | 保留 | K-KEEP | 无（安装面） | 保留：上游安装路径，与 eureka 启动链无关 | test_reports/f31/p1/a1/kernel_top_tree.txt:27 |
| P1-A-026 | LICENSE | docs | Q2 无消费但属分发合规义务；Q3 否 | 保留 | K-KEEP | 分发合规（MIT 义务） | 保留：许可证义务随分发同行，不可切 | test_reports/f31/p1/a1/kernel_top_tree.txt:28 |
| P1-A-027 | nix/ | build | Q2 无消费；Q3 否（Nix 打包辅助） | 保留 | K-KEEP | 无（构建面） | 保留：上游打包辅助，零产品表面 | test_reports/f31/p1/a1/kernel_top_tree.txt:29 |
| P1-A-028 | node_modules/ | build | Q2 无消费（运行体为编译产物 exe）；Q3 否 | 保留 | K-KEEP | 无（构建面） | 保留：核仓构建依赖，重建必需 | test_reports/f31/p1/a1/kernel_top_tree.txt:30 |
| P1-A-029 | package.json | build | Q2 无消费但属工作区构建清单；Q3 否 | 保留 | K-KEEP | 无（构建面） | 保留：重建 / 打包入口，切除即断构建 | test_reports/f31/p1/a1/kernel_top_tree.txt:31 |
| P1-A-030 | packages/ | package | Q2 有（核运行体由其子包构成）；Q3 否 | 保留 | K-KEEP | 运行体容器 | 保留：子项 065~096 逐行判定，容器随运行体保留 | test_reports/f31/p1/a1/kernel_top_tree.txt:32 |
| P1-A-031 | patches/ | build | Q2 无消费但属安装期 patch；Q3 否 | 保留 | K-KEEP | 无（构建面） | 保留：依赖 patch，重建必需 | test_reports/f31/p1/a1/kernel_top_tree.txt:33 |
| P1-A-032 | perf/ | docs | Q2 无消费；Q3 否（上游性能文档） | 保留 | K-KEEP | 无（文档面） | 保留：上游文档，分发天然不含 | test_reports/f31/p1/a1/kernel_top_tree.txt:34 |
| P1-A-033 | README.ar.md | docs | Q2 无消费；Q3 是（上游产品文档 / 品牌面） | 可切 | K-CUT-1 | 无（文档面） | 可切候选：产品文档不进分发；源保留 | test_reports/f31/p1/a1/kernel_top_tree.txt:35 |
| P1-A-034 | README.bn.md | docs | Q2 无消费；Q3 是（上游产品文档 / 品牌面） | 可切 | K-CUT-1 | 无（文档面） | 可切候选：产品文档不进分发；源保留 | test_reports/f31/p1/a1/kernel_top_tree.txt:36 |
| P1-A-035 | README.br.md | docs | Q2 无消费；Q3 是（上游产品文档 / 品牌面） | 可切 | K-CUT-1 | 无（文档面） | 可切候选：产品文档不进分发；源保留 | test_reports/f31/p1/a1/kernel_top_tree.txt:37 |
| P1-A-036 | README.bs.md | docs | Q2 无消费；Q3 是（上游产品文档 / 品牌面） | 可切 | K-CUT-1 | 无（文档面） | 可切候选：产品文档不进分发；源保留 | test_reports/f31/p1/a1/kernel_top_tree.txt:38 |
| P1-A-037 | README.da.md | docs | Q2 无消费；Q3 是（上游产品文档 / 品牌面） | 可切 | K-CUT-1 | 无（文档面） | 可切候选：产品文档不进分发；源保留 | test_reports/f31/p1/a1/kernel_top_tree.txt:39 |
| P1-A-038 | README.de.md | docs | Q2 无消费；Q3 是（上游产品文档 / 品牌面） | 可切 | K-CUT-1 | 无（文档面） | 可切候选：产品文档不进分发；源保留 | test_reports/f31/p1/a1/kernel_top_tree.txt:40 |
| P1-A-039 | README.es.md | docs | Q2 无消费；Q3 是（上游产品文档 / 品牌面） | 可切 | K-CUT-1 | 无（文档面） | 可切候选：产品文档不进分发；源保留 | test_reports/f31/p1/a1/kernel_top_tree.txt:41 |
| P1-A-040 | README.fr.md | docs | Q2 无消费；Q3 是（上游产品文档 / 品牌面） | 可切 | K-CUT-1 | 无（文档面） | 可切候选：产品文档不进分发；源保留 | test_reports/f31/p1/a1/kernel_top_tree.txt:42 |
| P1-A-041 | README.gr.md | docs | Q2 无消费；Q3 是（上游产品文档 / 品牌面） | 可切 | K-CUT-1 | 无（文档面） | 可切候选：产品文档不进分发；源保留 | test_reports/f31/p1/a1/kernel_top_tree.txt:43 |
| P1-A-042 | README.it.md | docs | Q2 无消费；Q3 是（上游产品文档 / 品牌面） | 可切 | K-CUT-1 | 无（文档面） | 可切候选：产品文档不进分发；源保留 | test_reports/f31/p1/a1/kernel_top_tree.txt:44 |
| P1-A-043 | README.ja.md | docs | Q2 无消费；Q3 是（上游产品文档 / 品牌面） | 可切 | K-CUT-1 | 无（文档面） | 可切候选：产品文档不进分发；源保留 | test_reports/f31/p1/a1/kernel_top_tree.txt:45 |
| P1-A-044 | README.ko.md | docs | Q2 无消费；Q3 是（上游产品文档 / 品牌面） | 可切 | K-CUT-1 | 无（文档面） | 可切候选：产品文档不进分发；源保留 | test_reports/f31/p1/a1/kernel_top_tree.txt:46 |
| P1-A-045 | README.md | docs | Q2 无消费；Q3 是（上游产品文档 / 品牌面） | 可切 | K-CUT-1 | 无（文档面） | 可切候选：产品文档不进分发；源保留 | test_reports/f31/p1/a1/kernel_top_tree.txt:47 |
| P1-A-046 | README.no.md | docs | Q2 无消费；Q3 是（上游产品文档 / 品牌面） | 可切 | K-CUT-1 | 无（文档面） | 可切候选：产品文档不进分发；源保留 | test_reports/f31/p1/a1/kernel_top_tree.txt:48 |
| P1-A-047 | README.pl.md | docs | Q2 无消费；Q3 是（上游产品文档 / 品牌面） | 可切 | K-CUT-1 | 无（文档面） | 可切候选：产品文档不进分发；源保留 | test_reports/f31/p1/a1/kernel_top_tree.txt:49 |
| P1-A-048 | README.ru.md | docs | Q2 无消费；Q3 是（上游产品文档 / 品牌面） | 可切 | K-CUT-1 | 无（文档面） | 可切候选：产品文档不进分发；源保留 | test_reports/f31/p1/a1/kernel_top_tree.txt:50 |
| P1-A-049 | README.th.md | docs | Q2 无消费；Q3 是（上游产品文档 / 品牌面） | 可切 | K-CUT-1 | 无（文档面） | 可切候选：产品文档不进分发；源保留 | test_reports/f31/p1/a1/kernel_top_tree.txt:51 |
| P1-A-050 | README.tr.md | docs | Q2 无消费；Q3 是（上游产品文档 / 品牌面） | 可切 | K-CUT-1 | 无（文档面） | 可切候选：产品文档不进分发；源保留 | test_reports/f31/p1/a1/kernel_top_tree.txt:52 |
| P1-A-051 | README.uk.md | docs | Q2 无消费；Q3 是（上游产品文档 / 品牌面） | 可切 | K-CUT-1 | 无（文档面） | 可切候选：产品文档不进分发；源保留 | test_reports/f31/p1/a1/kernel_top_tree.txt:53 |
| P1-A-052 | README.vi.md | docs | Q2 无消费；Q3 是（上游产品文档 / 品牌面） | 可切 | K-CUT-1 | 无（文档面） | 可切候选：产品文档不进分发；源保留 | test_reports/f31/p1/a1/kernel_top_tree.txt:54 |
| P1-A-053 | README.zh.md | docs | Q2 无消费；Q3 是（上游产品文档 / 品牌面） | 可切 | K-CUT-1 | 无（文档面） | 可切候选：产品文档不进分发；源保留 | test_reports/f31/p1/a1/kernel_top_tree.txt:55 |
| P1-A-054 | README.zht.md | docs | Q2 无消费；Q3 是（上游产品文档 / 品牌面） | 可切 | K-CUT-1 | 无（文档面） | 可切候选：产品文档不进分发；源保留 | test_reports/f31/p1/a1/kernel_top_tree.txt:56 |
| P1-A-055 | screenshot-uk.png | docs | Q2 无消费；Q3 是（文档配图 / 品牌面） | 可切 | K-CUT-1 | 无（文档面） | 可切候选：文档配图不进分发；源保留 | test_reports/f31/p1/a1/kernel_top_tree.txt:57 |
| P1-A-056 | script/ | build | Q2 无消费；Q3 否（上游发布脚本） | 保留 | K-KEEP | 无（发布工具） | 保留：上游发布辅助，非产品表面 | test_reports/f31/p1/a1/kernel_top_tree.txt:58 |
| P1-A-057 | sdks/ | package | Q2 无消费；Q3 是（VSCode 扩展形态，非产品） | 可切 | K-CUT-1 | 无（另一形态源码） | 可切候选：分发不携带；与参考资产 vscode/ 为不同对象 | test_reports/f31/p1/a1/kernel_top_tree.txt:59 |
| P1-A-058 | SECURITY.md | docs | Q2 无消费；Q3 否（上游安全政策文档） | 保留 | K-KEEP | 无（文档面） | 保留：上游治理文档，不参与产品运行 | test_reports/f31/p1/a1/kernel_top_tree.txt:60 |
| P1-A-059 | specs/ | docs | Q2 无消费；Q3 否（核仓内部规范） | 保留 | K-KEEP | 无（文档面） | 保留：核仓内部规范，与 eureka spec 为不同对象 | test_reports/f31/p1/a1/kernel_top_tree.txt:61 |
| P1-A-060 | sst-env.d.ts | build | Q2 无消费；Q3 否（SST 部署类型投影） | 保留 | K-KEEP | 无（构建面） | 保留：上游部署类型投影，零运行面 | test_reports/f31/p1/a1/kernel_top_tree.txt:62 |
| P1-A-061 | sst.config.ts | build | Q2 无消费；Q3 否（SST 部署配置） | 保留 | K-KEEP | 无（部署面） | 保留：上游部署配置，eureka 不经此链 | test_reports/f31/p1/a1/kernel_top_tree.txt:63 |
| P1-A-062 | STATS.md | docs | Q2 无消费；Q3 否（上游统计文档） | 保留 | K-KEEP | 无（文档面） | 保留：上游文档，分发天然不含 | test_reports/f31/p1/a1/kernel_top_tree.txt:64 |
| P1-A-063 | tsconfig.json | config | Q2 无消费但属构建配置；Q3 否 | 保留 | K-KEEP | 无（构建面） | 保留：核重建类型检查必需 | test_reports/f31/p1/a1/kernel_top_tree.txt:65 |
| P1-A-064 | turbo.json | config | Q2 无消费但属任务编排；Q3 否 | 保留 | K-KEEP | 无（构建面） | 保留：重建任务编排必需 | test_reports/f31/p1/a1/kernel_top_tree.txt:66 |

### 2.2 `packages/` 对象（32 项；P1-A-065 ~ P1-A-096）

| ID | 对象 | 类型 | eureka 语境判据 | 可切性 | 切法 | 影响 | 建议 | 证据 |
|---|---|---|---|---|---|---|---|---|
| P1-A-065 | app/ | app | Q2 无消费；Q3 是（核 GUI 共享前端形态；六稿 §9.2 Cherry 唯一载体） | 可切 | K-CUT-1 | 无（前端他形态） | 可切候选：分发不携带；源保留 | opencode/packages/app/package.json:2 |
| P1-A-066 | cli/ | CLI | Q2 无消费；Q3 是（独立 CLI 产品形态 lildax，非核主 CLI） | 可切 | K-CUT-1 | 无（他 CLI 形态） | 可切候选：分发不携带；源保留 | opencode/packages/cli/package.json:3 |
| P1-A-067 | client/ | package | Q2 无消费；Q3 是（SDK 前端链，仅服务未分发形态） | 可切 | K-CUT-1 | 无（前端链库） | 可切候选：分发不携带；eureka 走原始 HTTP | opencode/packages/client/package.json:3 |
| P1-A-068 | codemode/ | tool | Q2 证据不足（工具承载在案，会话行使静态不可判） | 当前不可判定 | K-UNKNOWN | 工具面行使不可判 | 缺口=会话工具行使证据（静态不可得）；探针=真实会话事件流 part 采样 `tool=code-mode` 命中计数 >0 | opencode/packages/codemode/package.json:3 |
| P1-A-069 | console/ | app | Q2 无消费；Q3 是（控制台 / 分享 web 形态） | 可切 | K-CUT-1 | 无（web 他形态） | 可切候选：分发不携带；源保留 | opencode/packages/console/app/package.json:2 |
| P1-A-070 | containers/ | build | Q2 无消费；Q3 否（上游 CI 镜像工程） | 保留 | K-KEEP | 无（构建面） | 保留：上游 CI 辅助，分发不含 | opencode/packages/containers/README.md:1 |
| P1-A-071 | core/ | package | Q2 有（核引擎服务链组成）；Q3 否 | 保留 | K-KEEP | 服务链核心 | 保留：透传红利；S1/R18 授权改动在案（REF:A-01 T-01/02/06/07） | opencode/packages/core/package.json:4 |
| P1-A-072 | desktop/ | app | Q2 无消费；Q3 是（Electron 桌面产品形态） | 可切 | K-CUT-1 | 无（他产品形态） | 可切候选：分发不携带；源保留 | opencode/packages/desktop/package.json:2 |
| P1-A-073 | docs/ | docs | Q2 无消费；Q3 是（文档站产品形态） | 可切 | K-CUT-1 | 无（文档站） | 可切候选：分发不携带；源保留 | opencode/packages/docs/README.md:1 |
| P1-A-074 | effect-drizzle-sqlite/ | package | Q2 有（核存储服务链组成）；Q3 否 | 保留 | K-KEEP | 持久化组成 | 保留：存储链必需，切除即断持久化 | opencode/packages/effect-drizzle-sqlite/package.json:4 |
| P1-A-075 | effect-sqlite-node/ | package | Q2 证据不足（依赖声明在案、静态导入零命中） | 当前不可判定 | K-UNKNOWN | 持久化驱动装载面不可判 | 缺口=运行期驱动装载证据；探针=核启动后检查数据库驱动装载日志 / 进程模块句柄，或构建产物包含性扫描（可机判计数） | opencode/packages/effect-sqlite-node/package.json:4 |
| P1-A-076 | enterprise/ | app | Q2 无消费；Q3 是（企业界面形态） | 可切 | K-CUT-1 | 无（他形态） | 可切候选：分发不携带；源保留 | opencode/packages/enterprise/package.json:2 |
| P1-A-077 | function/ | package | Q2 无消费；Q3 是（云端函数后端集成形态） | 可切 | K-CUT-1 | 无（云端集成） | 可切候选：分发不携带；源保留 | opencode/packages/function/package.json:2 |
| P1-A-078 | http-recorder/ | package | Q2 无消费；Q3 否（上游测试录放工具） | 保留 | K-KEEP | 无（测试工具） | 保留：上游测试辅助，零运行面 | opencode/packages/http-recorder/package.json:4 |
| P1-A-079 | httpapi-codegen/ | build | Q2 无消费；Q3 否（上游构建期代码生成） | 保留 | K-KEEP | 无（构建面） | 保留：上游构建设施，核重建参考 | opencode/packages/httpapi-codegen/package.json:3 |
| P1-A-080 | identity/ | meta | Q2 无消费；Q3 是（核品牌图集，与 eureka 品牌冲突） | 可切 | K-CUT-1 | 无（品牌资产） | 可切候选：不进分发；eureka 品牌面归 f30，交叉引用不单方改 | opencode/packages/identity/mark-192x192.png:1 |
| P1-A-081 | llm/ | package | Q2 有（模型回合链组成）；Q3 否 | 保留 | K-KEEP | 模型面组成 | 保留：能力层透传红利（六稿 §5.3） | opencode/packages/llm/package.json:4 |
| P1-A-082 | opencode/ | CLI | Q2 有（核可执行体宿主，serve 启动）；Q3 否 | 保留 | K-KEEP | 核启动宿主 | 保留：唯一核启动面，不可切 | opencode/packages/opencode/package.json:4 |
| P1-A-083 | plugin/ | package | Q2 有（vendored 依赖预置、插件链行使）；Q3 否 | 保留 | K-KEEP | 插件链 | 保留：启动链行使，切除即断插件装载 | opencode/packages/plugin/package.json:3 |
| P1-A-084 | protocol/ | package | Q2 有（U0 端点映射源码锚点）；Q3 否 | 保留 | K-KEEP | API 面定义 | 保留：AGENTS §4.2 源码锚点目录，不可切 | opencode/packages/protocol/package.json:3 |
| P1-A-085 | schema/ | package | Q2 有（事件帧 / 载荷锚点）；Q3 否 | 保留 | K-KEEP | 事件 / 载荷定义 | 保留：事件帧契约基础包，不可切 | opencode/packages/schema/package.json:3 |
| P1-A-086 | script/ | package | Q2 无消费；Q3 否（上游 semver / 发布辅助） | 保留 | K-KEEP | 无（发布工具） | 保留：上游发布辅助，零产品表面 | opencode/packages/script/package.json:3 |
| P1-A-087 | sdk/ | package | Q2 有（插件链依赖 / 嵌入面）；Q3 否 | 保留 | K-KEEP | 插件 / 嵌入面 | 保留：插件链组成，透传红利 | opencode/packages/sdk/js/package.json:3 |
| P1-A-088 | sdk-next/ | package | Q2 无消费；Q3 否（SDK 组合包，无害基线） | 保留 | K-KEEP | 无（SDK 组合） | 保留：SDK 组合面，分发不含；切除无产品收益 | opencode/packages/sdk-next/package.json:3 |
| P1-A-089 | server/ | package | Q2 有（serve HTTP 服务面）；Q3 否 | 保留 | K-KEEP | HTTP 服务 | 保留：U0 唯一接入面，不可切 | opencode/packages/server/package.json:3 |
| P1-A-090 | session-ui/ | package | Q2 无消费；Q3 是（会话 UI 组件，未分发形态） | 可切 | K-CUT-1 | 无（前端他形态） | 可切候选：分发不携带；源保留 | opencode/packages/session-ui/package.json:2 |
| P1-A-091 | slack/ | app | Q2 无消费；Q3 是（Slack 集成形态） | 可切 | K-CUT-1 | 无（第三方集成） | 可切候选：分发不携带；cherry 自有 Slack 适配为另一对象 | opencode/packages/slack/package.json:2 |
| P1-A-092 | stats/ | app | Q2 无消费；Q3 是（统计站形态） | 可切 | K-CUT-1 | 无（站点形态） | 可切候选：分发不携带；源保留 | opencode/packages/stats/app/package.json:3 |
| P1-A-093 | storybook/ | app | Q2 无消费；Q3 是（UI 展示台，仅服务未分发前端链） | 可切 | K-CUT-1 | 无（UI 开发设施） | 可切候选：分发不携带；源保留 | opencode/packages/storybook/package.json:3 |
| P1-A-094 | tui/ | app | Q2 无消费（eureka 无 TUI 行使）；Q3 是（TUI 产品形态） | 可切 | K-CUT-1 | 无（终端形态） | 可切候选：分发不携带；源保留 | opencode/packages/tui/package.json:3 |
| P1-A-095 | ui/ | package | Q2 无消费；Q3 是（组件库，仅服务未分发前端链） | 可切 | K-CUT-1 | 无（前端链库） | 可切候选：分发不携带；源保留 | opencode/packages/ui/package.json:2 |
| P1-A-096 | web/ | app | Q2 无消费；Q3 是（站点产品形态） | 可切 | K-CUT-1 | 无（站点形态） | 可切候选：分发不携带；源保留 | opencode/packages/web/package.json:2 |

### 2.3 API 组对象（18 项；P1-A-097 ~ P1-A-114）

| ID | 对象 | 类型 | eureka 语境判据 | 可切性 | 切法 | 影响 | 建议 | 证据 |
|---|---|---|---|---|---|---|---|---|
| P1-A-097 | agent.ts（server.agent） | API group | Q2 无消费（agent 身份经 session.create 字段驱动）；Q3 是（非产品暴露面）；Q6 安全 | 可切 | K-CUT-2 | API 面未接入 | 可切候选：接入面不暴露；agent 配置经 session.create / config 注入 | opencode/packages/protocol/src/groups/agent.ts:7 |
| P1-A-098 | command.ts（server.command） | API group | Q2 无消费；Q3 是（核命令列表非产品面）；Q6 安全 | 可切 | K-CUT-2 | API 面未接入 | 可切候选：接入面不暴露；源保留 | opencode/packages/protocol/src/groups/command.ts:7 |
| P1-A-099 | credential.ts（server.credential） | API group | Q2 无消费；Q3 是（凭据管理非 eureka 面）；Q6 安全 | 可切 | K-CUT-2 | API 面未接入 | 可切候选：接入面不暴露；凭据面归 cherry / 配置层 | opencode/packages/protocol/src/groups/credential.ts:6 |
| P1-A-100 | event.ts（server.event） | API group | Q2 有（U0 SSE 主通道 + 桥 + cherry 全局 SSE）；Q3 否 | 保留 | K-KEEP | 事件流主面 | 保留：治理观测唯一事件入口，不可切 | opencode/packages/protocol/src/groups/event.ts:33 |
| P1-A-101 | fs.ts（server.fs） | API group | Q2 无消费；Q3 是（文件端点非产品面，模块8 走 cherry / ripgrep）；Q6 安全 | 可切 | K-CUT-2 | API 面未接入 | 可切候选：接入面不暴露；文件面由产品自有通道承载 | opencode/packages/protocol/src/groups/fs.ts:20 |
| P1-A-102 | health.ts（server.health） | API group | Q2 有（核就绪门）；Q3 否 | 保留 | K-KEEP | 就绪探测 | 保留：启动 / 健康链必需 | opencode/packages/protocol/src/groups/health.ts:4 |
| P1-A-103 | integration.ts（server.integration） | API group | Q2 无消费；Q3 是（OAuth 集成非产品面）；Q6 安全 | 可切 | K-CUT-2 | API 面未接入 | 可切候选：接入面不暴露；源保留 | opencode/packages/protocol/src/groups/integration.ts:10 |
| P1-A-104 | location.ts（server.location） | API group | Q2 无消费；Q3 是（位置解析非产品面）；Q6 安全 | 可切 | K-CUT-2 | API 面未接入 | 可切候选：接入面不暴露；源保留 | opencode/packages/protocol/src/groups/location.ts:29 |
| P1-A-105 | message.ts（server.message） | API group | Q2 有（消息投影 + 历史反查）；Q3 否 | 保留 | K-KEEP | 消息投影 | 保留：会话内容读取必需 | opencode/packages/protocol/src/groups/message.ts:24 |
| P1-A-106 | model.ts（server.model） | API group | Q2 有正价值但经替代面（/config）承载；Q6 需映射 | 需适配 | K-ADAPT | 模型面经配置注入 | 适配点：模型清单以 config 注入承载，端点不暴露；不得删除能力 | opencode/packages/protocol/src/groups/model.ts:8 |
| P1-A-107 | permission.ts（server.permission） | API group | Q2 有（治理 reply 通道）；Q3 否 | 保留 | K-KEEP | 权限裁决通道 | 保留：U3 唯一干预口依赖此通道 | opencode/packages/protocol/src/groups/permission.ts:21 |
| P1-A-108 | project-copy.ts（server.projectCopy） | API group | Q2 无消费；Q3 是（项目副本管理非产品面）；Q6 安全 | 可切 | K-CUT-2 | API 面未接入 | 可切候选：接入面不暴露；源保留 | opencode/packages/protocol/src/groups/project-copy.ts:23 |
| P1-A-109 | provider.ts（server.provider） | API group | Q2 有正价值但经替代面（全局 config 注入）承载；Q6 需映射 | 需适配 | K-ADAPT | provider 经配置注入 | 适配点：provider 以 config 注入承载，端点不暴露；与 D3 双层缺口交叉引用 | opencode/packages/protocol/src/groups/provider.ts:8 |
| P1-A-110 | pty.ts（server.pty） | API group | Q2 无消费；Q3 是（PTY 非产品面，cherry 自有终端）；Q6 安全 | 可切 | K-CUT-2 | API 面未接入 | 可切候选：接入面不暴露；终端由 cherry 自有 node-pty 承载 | opencode/packages/protocol/src/groups/pty.ts:21 |
| P1-A-111 | question.ts（server.question） | API group | Q2 有（治理 question 应答 / 拒绝通道）；Q3 否 | 保留 | K-KEEP | 治理请示通道 | 保留：U6 EC-7 信号依赖此通道 | opencode/packages/protocol/src/groups/question.ts:18 |
| P1-A-112 | reference.ts（server.reference） | API group | Q2 无消费；Q3 是（项目引用非产品面）；Q6 安全 | 可切 | K-CUT-2 | API 面未接入 | 可切候选：接入面不暴露；源保留 | opencode/packages/protocol/src/groups/reference.ts:7 |
| P1-A-113 | session.ts（server.session） | API group | Q2 有（会话生命周期主面）；Q3 否 | 保留 | K-KEEP | 会话主面 | 保留：create / prompt / abort / status 全链依赖 | opencode/packages/protocol/src/groups/session.ts:107 |
| P1-A-114 | skill.ts（server.skill） | API group | Q2 无消费；Q3 是（eureka 技能面为 .eureka/skills）；Q6 安全 | 可切 | K-CUT-2 | API 面未接入 | 可切候选：接入面不暴露；产品技能面在 .eureka/skills | opencode/packages/protocol/src/groups/skill.ts:7 |

---

## 三、汇总

### 3.1 四值计数

| 值 | 顶层 64 | packages 32 | API 组 18 | 合计 |
|---|---|---|---|---|
| 可切 | 26 | 16 | 10 | **52** |
| 需适配 | 0 | 0 | 2 | **2** |
| 保留 | 38 | 14 | 6 | **58** |
| 当前不可判定 | 0 | 2 | 0 | **2** |
| **合计** | **64** | **32** | **18** | **114** |

### 3.2 切法计数

| 切法 | 数 | 明细 |
|---|---|---|
| K-CUT-1 | **42** | 顶层 26（015 / 020 / 033~055 / 057）+ 包 16（065 / 066 / 067 / 069 / 072 / 073 / 076 / 077 / 080 / 090 / 091 / 092 / 093 / 094 / 095 / 096） |
| K-CUT-2 | **10** | 097 / 098 / 099 / 101 / 103 / 104 / 108 / 110 / 112 / 114 |
| K-CUT-3 | **0** | 核基线零改动硬约束，本叶不产出源码切除建议 |
| K-ADAPT | **2** | 106 / 109 |
| K-KEEP | **58** | 顶层 38 + 包 14 + API 组 6 |
| K-UNKNOWN | **2** | 068 / 075 |
| **合计** | **114** | — |

### 3.3 与 U0 暴露面交叉表

> U0 暴露面清单 = A1 §三（桥 24 路由 + 适配器 16 处核调用）/ §四（cherry 12 项）。下表按 API 组对账：

| API 组 | 判定 | 桥 / 适配器命中 | 交叉结论 |
|---|---|---|---|
| session.ts | 保留 | 桥 1/2/3/4/23；适配器 2/3/4/8/9/11/12/13 | 产品会话主面，双重消费 |
| event.ts | 保留 | 桥 7；适配器 14 | 治理事件流唯一入口 |
| permission.ts | 保留 | 桥 5；适配器 5 | U3 干预口通道 |
| question.ts | 保留 | 桥 6/24；适配器 6/7 | U6 EC-7 通道 |
| health.ts | 保留 | 桥 18 邻近 / cherry 健康检查；适配器 1（`/config` 邻接调用面独立） | 就绪门 |
| message.ts | 保留 | 桥 4；适配器 9/10/15/16 | 消息投影 |
| model.ts | 需适配 | 桥 0；适配器 0（能力经 `/config`：适配器 1） | 端点不暴露，能力经配置承载 |
| provider.ts | 需适配 | 桥 0；适配器 0（provider 经全局 config 注入） | 端点不暴露，能力经配置承载 |
| agent.ts / command.ts / credential.ts / fs.ts / integration.ts / location.ts / project-copy.ts / pty.ts / reference.ts / skill.ts | 可切 K-CUT-2 | 桥 0 / 适配器 0（A1 `consume_lowuse_endpoints.txt:9` 十端点零命中） | 接入面不暴露，产品不依赖 |

**交叉结论**：U0 暴露的 24 条桥路由 **全部**落在「保留 / 需适配」面，无一条落在可切组；10 个可切 API 组在桥路由与适配器调用面均为 0 命中——「接入面不暴露」路径与既有 U0 事实一致，不需要改核或改桥。

### 3.4 可切性的四项条件复核（52 行全量）

| 条件 | 复核方式 | 结果 |
|---|---|---|
| ① eureka 无消费证据 | A1 消费面三值（`无`）+ A1 §三/§四 消费面清单比对 | 52/52 无正向消费（容器 P1-A-030 本身判保留，其子项逐一分别判定） |
| ② 与产品身份 / 治理 / 模式无正当前价值 | Q3 判定（他形态 / 上游产品文档 / 品牌冲突 / 非产品暴露面） | 52/52 有明确判据，无「看起来旧」类推断 |
| ③ 切法路径明确且不触受保护资产 | K-CUT-1 / K-CUT-2 均不改源码；不触 `public/`、`modules/`、rules、AGENTS | 52/52 满足；K-CUT-3 = 0 |
| ④ K-CUT-3 授权注记 | 本册无 K-CUT-3 | 不适用（0 项） |

---

## 四、可切候选清单（按切法分组，含前置闸门）

### 4.1 K-CUT-1（分发面不携带；42 项）

| 优先级 | 组 | ID | 说明 | 前置闸门 |
|---|---|---|---|---|
| P1 | 独立产品形态 | 065 app / 066 cli / 069 console / 072 desktop / 076 enterprise / 090 session-ui / 093 storybook / 094 tui / 095 ui / 096 web / 073 docs / 077 function / 091 slack / 092 stats / 080 identity / 057 sdks | 与六稿 §9.2「Cherry 1.9.13 唯一表现层载体」冲突的他形态 / 品牌资产 | 执行批 + 分发清单变更（REF:C02-058 交叉）+ 不写核源码 |
| P2 | 前端链库 | 067 client | 仅服务未分发的前端形态链 | 同上 |
| P3 | 产品文档 / 品牌面 | 033~055（23 项 README 与配图） | 上游产品文档面，与 eureka 品牌无关 | 执行批 + 不写核源码 |
| P4 | 演示 / 残留 | 015 artifacts / 020 dist_backup_20260925 | 演示工程与部署残留，非产品资产 | 执行批；020 处置排期 REF:A-01 T-13 / C-02 |

### 4.2 K-CUT-2（接入面不暴露；10 项）

| ID | 组 | 说明 | 前置闸门 |
|---|---|---|---|
| 097 agent / 098 command / 099 credential | 身份 / 命令 / 凭据 | 桥与适配器 0 命中 | 无动作确认（现状已不暴露）+ 变更档登记 |
| 101 fs / 103 integration / 104 location / 112 reference | 文件 / 集成 / 位置 / 引用 | 同上；替代面在产品侧 | 同上 |
| 108 project-copy / 110 pty | 项目副本 / 终端 | 同上；终端由 cherry node-pty 承载 | 同上 |
| 114 skill | 技能列表 | 同上；产品技能面在 `.eureka/skills` | 同上 |

### 4.3 K-CUT-3（源码切除；0 项）

本册不产出任何源码切除建议。核基线零改动（AGENTS §4.2）；若未来需源码级切除，须人类显式授权并另立执行批——P1 不执行。

### 4.4 需适配与不可判定（非可切，登记供 C1 汇总）

| ID | 对象 | 判定 | 适配点 / 缺口 | 接续 |
|---|---|---|---|---|
| 106 | model.ts | 需适配 K-ADAPT | 模型清单经 `/config` 注入承载，端点不暴露 | C1 汇总 + 执行批（如需显式映射） |
| 109 | provider.ts | 需适配 K-ADAPT | provider 经全局 config 注入；与 D3 双层缺口交叉引用 | C1 汇总 + D3 交叉 |
| 068 | codemode | 当前不可判定 | 缺口 = 会话工具行使证据；探针 = 事件流 part 采样 `tool=code-mode` 计数 | 执行批 MDLT（offset + ≤5min + 无窗） |
| 075 | effect-sqlite-node | 当前不可判定 | 缺口 = 运行期驱动装载证据；探针 = 启动期驱动装载日志 / 进程模块句柄 / 构建产物包含性 | 执行批探针 |

---

## 五、未闭合项与接续

1. **分发清单未静态核验**：本轮 K-CUT-1 的「分发不携带」依据 = 核交付为编译产物 exe（A1 证据 `OpenCodeKernelManager.ts:83-93`）+ 包引用零命中；**未读取 eureka 分发打包清单本身**（C02-058 方向）。若打包脚本显式携带某些目录（如 docs / sdks），P1 组结论需按实调整——接续 = C1 汇总时与 C02-058 交叉核验；本册不因此改判（当前证据支持「不携带」）。
2. **边界事实（影响 106/109 判据）**：核 server 实例路由组集（21 文件，含 `/config`、`/session/status`）不在 A1 的 18 组 WP 内（A1 §2.3 备注），而 `/config` 正是模型 / provider 能力的承载面——本册按「替代面承载 → 需适配」判定，若后续将实例路由组纳入 WP，需复核 106/109。
3. **codemode（068）/ effect-sqlite-node（075）**：静态不可判，探针计划见 §4.4；探针由执行批按 `§4.15` offset 领用 + `§4.16` 资源门与 ≤5min 执行，本叶不启动任何实例。
4. **K-CUT-1 皆为「候选」非授权**：执行需另批 + `G-f31-1`（破坏性）/ `G-f31-3`（跨支线）/ `G-f31-4`（受保护资产）+ 人类授权；本册不执行任何删除 / 移动 / 清理。
5. **tasks.md §六 台账行**：本叶不写，由拉起方回填（预期产物 = 本册 + `test_reports/f31/static_lead/p1_a2/**`）。
6. **交接口**：P1-C1 引本册 §二全表 + §三计数 / 交叉表 + §四候选分组；C-03 收本册断言与红先证（`green.txt` / `red.txt`）。

---

## 六、器械自检 + 红先证

### 6.1 器械自检（观测动作发生性）

| 检查 | 动作 / 命令 | 实测回显 |
|---|---|---|
| 文档确被读取 | `assert_a2.py` 读取本册 | 行数 / 字节数 > 0；114 行解析成功 |
| 行数覆盖确发生 | 解析 `P1-A-nnn` 行 | rows=114；ID 连续且无重复 |
| 证据确可解析 | 逐行 `file:line` 解析 | 114/114 命中（文件存在、行号在范围内） |
| 四值确唯一 | 每行 `可切性` 列取值计数 | 52 + 2 + 58 + 2 = 114；每行恰一个值 |
| 禁词检测器非恒假 | 内存合成串正对照 | `BAN1` / `BAN2` 各命中 1 次（检测器有效） |
| 判定非恒真 | 内置 RED 双变异体 | 见 6.2 |

### 6.2 红先证（两跑制）

| 跑次 | 变异 | 预期 | 实测 |
|---|---|---|---|
| RED-1 | 副本删除一行（P1-A-050） | 覆盖检查 `AssertionError` | 见 `red.txt` |
| RED-2 | 把一条保留项（P1-A-001）强制标「可切」+ K-CUT-1 + 证据置空 | 可切四项条件检查 `AssertionError` | 见 `red.txt` |
| GREEN | 原件全量 | 全部检查通过，退出码 0 | 见 `green.txt` |

> 器械自检任一不成立 → 该案只能判「当前不可判定」；本次全部成立。

### 6.3 写面核验

- 本叶实际写入：`test_reports/f31/static_lead/p1_a2/product_A2_kernel_fitness.md`、`assert_a2.py`、`green.txt`、`red.txt`。
- **未写**：`.trae/specs/f31-*` 四锚 / note、`modules/**`、`cherry-studio-v1.9/**`、`public/**`、`.trae/rules/**`、`.opencode/rules/**`、`AGENTS.md`、`opencode/**`。
- **未执行**：删除 / 移动 / 清理 / 启动实例 / 触碰核或桥。

---

## 七、append 区（修订留痕）

- v1（2026-10-20）：初版——P1-A2 核侧判定（114 行恰一四值：可切 52 / 需适配 2 / 保留 58 / 当前不可判定 2；切法 K-CUT-1 42 / K-CUT-2 10 / K-CUT-3 0 / K-ADAPT 2 / K-KEEP 58 / K-UNKNOWN 2；U0 24 路由全部落在保留 / 需适配面；可切候选分组 + 前置闸门；未闭合项 6 条；器械自检 + RED/GREEN 在案）。
