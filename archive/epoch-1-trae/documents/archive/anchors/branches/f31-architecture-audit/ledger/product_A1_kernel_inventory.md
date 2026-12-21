# f31 · P1-A1 核侧功能面枚举（product_A1_kernel_inventory.md）

> **锚位**：f31 追加批 P1（产品视角补审）**批 1 · P1-A1「核侧功能面枚举」** 的交付件（ledger 分册）；第二落点 = `.trae/specs/f31-architecture-audit/ledger/`。
> **依据**：`append_P1_product_plan.md` §三.1（核侧边界/切法分层/判据来源/禁止项）、§四.2（P1-A 阶段与判据）、§五（采证方法）；`loc_A01_kernel.md`（A-01 落位基准：顶层 64 / packages 32）；`debt_intake.md:52`（B 路 OUT 声明）；根 `AGENTS.md` §4.2/§4.4/§5.1~§5.4。
> **纪律**：只读（核 `opencode/**` 零写入；本叶未执行任何改动）；写面 = 本册 + `test_reports/f31/p1/a1/**`；只登记不定性——**可切性四值判定归 P1-A2**（本册不含「可切/应删除」结论）；禁词与标题纪律从 P1 立案档（词面不转写）；脚本 deadline ≤240s；不嵌套子代理。
> **撰写时间**：2026-10-19；执行者：f31·P1·A1 委派 subagent。
> **证据总目录**：`test_reports/f31/p1/a1/`（枚举 / 消费面扫描 / 清单指针 / 器械自检 / RED-GREEN）。

---

## 〇、三段交接（rules-5 §二）

| 段 | 内容 |
|---|---|
| (1) 工程过程 | ① 读立案档全文（§三.1/§四.1/§四.2/§五/§2.2）与 A-01 分册、`debt_intake.md:52`；② 重跑三组枚举（`tree`：核顶层 / `packages/` / `protocol/src/groups`），落 `test_reports/f31/p1/a1/`；③ 采证消费面：U0 模块与 cherry 主进程两面的 8 组扫描 + 清单指针脚本（pkg_manifest_lines / dep_lines / top_meta_probe）；④ 逐一构造 114 行映射（64 + 32 + 18），逐行挂可解析 `file:line` 与消费面三值+证据；⑤ 写断言脚本并跑 RED/GREEN 两跑；⑥ 落本册 + 计数对账 + 器械自检。 |
| (2) 交接状态 | **P1-A1 枚举 = 已完成（叶级）**。**P1-A2 = 未启动**（判定归其承接）。**tasks.md §六 台账行 = 由拉起方回填**（本叶写面不含 tasks.md）。**P1 批 1 的 B1 叶（cherry 渲染枚举）独立进行，本册不涉及。 |
| (3) 最终结果 | 对象总数 **114**（64 + 32 + 18）全量出现、未覆盖 = 0、证据缺失 = 0；消费面三值分布 = 有 16 / 无 97 / 当前不可判定 1；U0 暴露面清单（桥 24 路由 + 适配器 14 处核调用）与 cherry 主进程消费面清单在案；断言 `assert_a1.py` RED（删一行 → `AssertionError`）/ GREEN（原件全过）在案。 |

---

## 一、范围、口径与方法

### 1.1 范围与计数基准

- **范围（WP）**：核顶层 64 项（FILES=46 + DIRS=18）+ `packages/` 32 项（逐一）+ `opencode/packages/protocol/src/groups/**` 18 个 API 组（锚点枚举）＝ **114 个对象**。
- **枚举证据（本叶重跑，2026-10-19）**：
  - `test_reports/f31/p1/a1/kernel_top_tree.txt`（FILES=46 DIRS=18 = 64，第 67 行回显）；
  - `test_reports/f31/p1/a1/kernel_packages_tree.txt`（DIRS=32，第 35 行回显）；
  - `test_reports/f31/p1/a1/protocol_groups_tree.txt`（FILES=18 DIRS=0，第 21 行回显）。
- 与 A-01 基准一致（顶层 64 / packages 32）；groups 数为本册声明数 **18**（断言按 64+32+18=114 核对）。

### 1.2 字段与三值口径

行字段：`ID | 对象 | 类型 | 证据（file:line） | eureka 消费面（三值 + 证据） | 初步影响 | 备注`。

**类型词表**（本案用；封闭集）：`app` / `package` / `CLI` / `API group` / `tool` / `config` / `auth` / `share` / `build` / `docs` / `meta`。其中 `docs` 与 `meta` 为对上游仓文档面与元数据的细分扩展；`auth`/`share` 在本批对象面内未产生实例。

**eureka 消费面三值（纯证据口径，不作可切判据）**：

| 值 | 判法 |
|---|---|
| `有` | 消费证据面存在正向命中：U0 桥/适配器或 cherry 主进程调用面对本对象的引用（端点/包名/源码锚点/vendored 依赖），或本对象为被行使核服务链的组成并有链证据。 |
| `无` | 上述证据面零正向命中，且对象属核仓开发/构建/文档面、独立产品形态或他不消费的组成面（备注给依据）。 |
| `当前不可判定` | 证据面存在部分链或无法归属的命中，静态不足以给出二值（备注写明缺口）。 |

**口径边界（重要）**：三值只描述**静态证据面**，**不构成可切性判定**；「零引用」不判「可切」，「eureka 不用」不等同「应删除」（立案档 §三.1-5 同口径）。切法与四值判定归 P1-A2。

### 1.3 采证方法（命令与产出）

扫描器 = `test_reports/f31/tools/f31_tools.py`（E12 单点工具，内建 deadline/护栏）。消费证据面 = `modules/**`（主引 `模块0_核适配层/**`）与 `cherry-studio-v1.9/src/main/services/**`（主引 `EurekaAgentService` / `OpenCodeKernelManager`）。

| 扫描件（本目录） | 目标 | 结果回显 |
|---|---|---|
| `consume_pkgrefs.txt` | `@opencode-ai/*` 直接包引用 | MATCHES_TOTAL=9（仅 `@opencode-ai/plugin`，OpenCodeKernelManager.ts:718-775） |
| `consume_kernel_source_refs.txt` | `opencode/packages/*` 源码锚点引用 | MATCHES_TOTAL=7（schema / opencode / core 三包锚点） |
| `consume_cherry_calls.txt` | cherry 主进程 `/api/*` 与核基址引用 | MATCHES_TOTAL=62（2 文件） |
| `u0_kernel_calls.txt` | U0 adapter `_request_json` 调用点 | 主文件 14 处（另桥 2 / 测试 2） |
| `consume_lowuse_endpoints.txt` | 低消费 API 组端点（command/skill/agent/reference/credential/integration/location/fs/model/provider/pty） | MATCHES_TOTAL=0 |
| `consume_projectcopy.txt` | projectCopy / `/experimental/project` | MATCHES_TOTAL=0 |
| `consume_meta_tokens.txt` | 核仓 meta/build 词面批扫（S3） | 14 命中均为 cherry 自有 lint 注释（无核对象引用） |
| `consume_meta_tokens2.txt` | 第二批 meta 词面（S3b） | 49 命中均为 eureka/cherry 自有同名物（如 `.trae/specs/`、monaco `vscode` 名空间、cherry `FileStorage` 自有排除项） |
| `consume_skill_only.txt` / `consume_skill_subagent.txt` | skill / subagent 词面 | skill 命中均为 cherry 自有 skills 表（非核端点）；subagent 命中为治理链（U0 governance 面） |
| `consume_pty_share_lsp.txt` | pty/share/lsp 词面 | 命中均为 cherry 自有面（`humanTerminalService` node-pty / `packages/shared` 等） |
| `kernel_chain_imports.txt` / `kernel_chain_imports2.txt` | 核内工作区导入链（opencode/server/core src） | tui/sdk/codemode/effect-* 等的核内导入面 |
| `dep_lines.txt` | 核工作区依赖边精确行号 | opencode/server/core/... 的 `workspace:*` 行 |
| `pkg_manifest_lines.txt` | 32 包可解析清单指针 | 32/32 命中（无缺口） |
| `effect_sqlite_node_usage_all.txt` | effect-sqlite-node 全包引用 | 仅依赖声明 1 处（core/package.json:93），源码导入零命中 |
| `top_meta_probe.txt` / `pkg_probe.txt` / `pkg_probe2.txt` | 上层与包内容抽样 | 支撑类型归类与备注 |

### 1.4 纪律与边界

- 本叶只读：未写 `opencode/**`、`cherry-studio-v1.9/**`、`public/`、`modules/`、rules、AGENTS.md、tasks.md。
- 未执行任何清理/切除/改写；「可切」不是本册产出（归 A2 + 执行批 + 逐项闸门）。
- 器械自检与 RED/GREEN 见 §六；断言脚本 `test_reports/f31/p1/a1/assert_a1.py`。

---

## 二、对象映射（114 行）

### 2.1 核顶层对象（64 项；P1-A-001 ~ P1-A-064）

> 对象证据 = `test_reports/f31/p1/a1/kernel_top_tree.txt:<行>`（行 = 枚举位次 + 2）。消费面零命中类引用扫描件行（详见 §1.3）。

| ID | 对象 | 类型 | 证据 | eureka 消费面（三值 + 证据） | 初步影响 | 备注 |
|---|---|---|---|---|---|---|
| P1-A-001 | .dockerignore | config | test_reports/f31/p1/a1/kernel_top_tree.txt:3 | 无（批量零命中：consume_meta_tokens.txt:10） | 运行面：不涉及（构建） | 上游 docker 构建忽略表 |
| P1-A-002 | .editorconfig | config | test_reports/f31/p1/a1/kernel_top_tree.txt:4 | 无（批量零命中：consume_meta_tokens.txt:10） | 运行面：不涉及（构建） | 编辑器风格配置 |
| P1-A-003 | .git/ | build | test_reports/f31/p1/a1/kernel_top_tree.txt:5 | 无（版本控制面；运行链起始于固定路径可执行体：OpenCodeKernelManager.ts:83-93） | 运行面：不涉及 | A-01 登记为只读使用面（K-03） |
| P1-A-004 | .gitattributes | config | test_reports/f31/p1/a1/kernel_top_tree.txt:6 | 无（批量零命中：consume_meta_tokens2.txt:10） | 运行面：不涉及（构建） | — |
| P1-A-005 | .github/ | build | test_reports/f31/p1/a1/kernel_top_tree.txt:7 | 无（CI/上游协作面；运行链不经本对象） | 运行面：不涉及 | 上游 CI 定义 |
| P1-A-006 | .gitignore | config | test_reports/f31/p1/a1/kernel_top_tree.txt:8 | 无（批量零命中：consume_meta_tokens2.txt:10；命中均为 cherry 自有 `.gitignore` 注释——ripgrepSearch.ts:345） | 运行面：不涉及（构建） | — |
| P1-A-007 | .gitleaksignore | config | test_reports/f31/p1/a1/kernel_top_tree.txt:9 | 无（批量零命中：consume_meta_tokens.txt:10） | 运行面：不涉及（安全工具配置） | — |
| P1-A-008 | .husky/ | build | test_reports/f31/p1/a1/kernel_top_tree.txt:10 | 无（批量零命中：consume_meta_tokens.txt:10） | 运行面：不涉及（git hooks） | — |
| P1-A-009 | .opencode/ | config | test_reports/f31/p1/a1/kernel_top_tree.txt:11 | 无（核仓自身开发配置——agent/command/plugins/skills/themes；serve cwd=工程根（OpenCodeKernelManager.ts:658），加载工程根 `.opencode/` 而非核仓同名目录） | 运行面：不涉及 | 与工程根 `.opencode/`（eureka 活性配置面）为不同对象 |
| P1-A-010 | .oxlintrc.json | config | test_reports/f31/p1/a1/kernel_top_tree.txt:12 | 无（批量零命中；命中仅为 cherry 自有 `oxlint-disable` 注释——consume_meta_tokens.txt:23-30） | 运行面：不涉及（lint 配置） | — |
| P1-A-011 | .prettierignore | config | test_reports/f31/p1/a1/kernel_top_tree.txt:13 | 无（批量零命中：consume_meta_tokens.txt:10） | 运行面：不涉及（格式化配置） | — |
| P1-A-012 | .vscode/ | config | test_reports/f31/p1/a1/kernel_top_tree.txt:14 | 无（批量零命中；命中均为 cherry 自有 `.vscode` 排除项——consume_meta_tokens2.txt:68-70） | 运行面：不涉及（编辑器配置样例） | 仅 example 配置 |
| P1-A-013 | .zed/ | config | test_reports/f31/p1/a1/kernel_top_tree.txt:15 | 无（批量零命中：consume_meta_tokens2.txt:10） | 运行面：不涉及（编辑器配置） | — |
| P1-A-014 | AGENTS.md | docs | test_reports/f31/p1/a1/kernel_top_tree.txt:16 | 无（文档面向；eureka 运行链的规则载体为工程根 AGENTS.md，非核仓同名文件） | 运行面：不涉及 | 核仓开发指导 |
| P1-A-015 | artifacts/ | app | test_reports/f31/p1/a1/kernel_top_tree.txt:17 | 无（演示工程产物；运行链不经本对象） | 运行面：不涉及 | 含 glm52-rise-video 子工程 |
| P1-A-016 | bun.lock | build | test_reports/f31/p1/a1/kernel_top_tree.txt:18 | 无（批量零命中：consume_meta_tokens.txt:10；构建锁文件） | 运行面：不涉及（构建） | A-01 T-10 差异面（URL-only）在案 |
| P1-A-017 | bunfig.toml | config | test_reports/f31/p1/a1/kernel_top_tree.txt:19 | 无（批量零命中：consume_meta_tokens.txt:10；构建/安装配置） | 运行面：不涉及（构建） | — |
| P1-A-018 | CONTEXT.md | docs | test_reports/f31/p1/a1/kernel_top_tree.txt:20 | 无（文档面向；运行链不经本对象） | 运行面：不涉及 | 核仓上下文文档 |
| P1-A-019 | CONTRIBUTING.md | docs | test_reports/f31/p1/a1/kernel_top_tree.txt:21 | 无（批量零命中：consume_meta_tokens.txt:10） | 运行面：不涉及 | — |
| P1-A-020 | dist_backup_20260925/ | meta | test_reports/f31/p1/a1/kernel_top_tree.txt:22 | 无（eureka 部署批备份残留；非消费面——A-01 K-45/T-13 在案） | 运行面：不涉及 | 保留/清理排期归 C-02（A-01 口径） |
| P1-A-021 | flake.lock | build | test_reports/f31/p1/a1/kernel_top_tree.txt:23 | 无（批量零命中：consume_meta_tokens.txt:10；Nix 打包面） | 运行面：不涉及（构建） | — |
| P1-A-022 | flake.nix | build | test_reports/f31/p1/a1/kernel_top_tree.txt:24 | 无（批量零命中：consume_meta_tokens.txt:10；Nix 打包面） | 运行面：不涉及（构建） | — |
| P1-A-023 | github/ | build | test_reports/f31/p1/a1/kernel_top_tree.txt:25 | 无（上游 github 动作/模板面；运行链不经本对象） | 运行面：不涉及 | 与 `.github/` 并存的核仓上游目录（A-01 K-48） |
| P1-A-024 | infra/ | build | test_reports/f31/p1/a1/kernel_top_tree.txt:26 | 无（批量零命中：consume_meta_tokens2.txt:10；上游部署编排面） | 运行面：不涉及 | SST 部署编排（app/console/enterprise 等） |
| P1-A-025 | install | build | test_reports/f31/p1/a1/kernel_top_tree.txt:27 | 无（安装脚本面向核独立安装；eureka 启动经固定路径 exe——OpenCodeKernelManager.ts:83-93） | 运行面：不涉及 | bash 安装器 |
| P1-A-026 | LICENSE | docs | test_reports/f31/p1/a1/kernel_top_tree.txt:28 | 无（运行面不涉及；分发合规面（许可证义务）另论） | 运行面：不涉及 | MIT（核仓） |
| P1-A-027 | nix/ | build | test_reports/f31/p1/a1/kernel_top_tree.txt:29 | 无（批量零命中：consume_meta_tokens2.txt:10；Nix 打包面） | 运行面：不涉及（构建） | — |
| P1-A-028 | node_modules/ | build | test_reports/f31/p1/a1/kernel_top_tree.txt:30 | 无（运行体为编译产物 exe（OpenCodeKernelManager.ts:83-93）；本目录服务核仓开发/构建） | 运行面：不涉及（构建） | 运行期插件 node_modules 为另一对象（工程根/全局配置目录） |
| P1-A-029 | package.json | build | test_reports/f31/p1/a1/kernel_top_tree.txt:31 | 无（工作区构建清单；运行链不经本对象） | 运行面：不涉及（构建） | — |
| P1-A-030 | packages/ | package | test_reports/f31/p1/a1/kernel_top_tree.txt:32 | 有（容器：子项 P1-A-065~P1-A-096 逐一见 §2.2） | 运行面：涉及（核运行体由其子包构成） | 32 子项零漂移（A-01 基准） |
| P1-A-031 | patches/ | build | test_reports/f31/p1/a1/kernel_top_tree.txt:33 | 无（批量零命中：consume_meta_tokens2.txt:10；bun 安装期 patch） | 运行面：不涉及（构建） | 16 个依赖 patch |
| P1-A-032 | perf/ | docs | test_reports/f31/p1/a1/kernel_top_tree.txt:34 | 无（性能套件文档；运行链不经本对象） | 运行面：不涉及 | test-suite.md |
| P1-A-033 | README.ar.md | docs | test_reports/f31/p1/a1/kernel_top_tree.txt:35 | 无（文档面向：运行链不经本对象） | 运行面：不涉及 | — |
| P1-A-034 | README.bn.md | docs | test_reports/f31/p1/a1/kernel_top_tree.txt:36 | 无（文档面向） | 运行面：不涉及 | — |
| P1-A-035 | README.br.md | docs | test_reports/f31/p1/a1/kernel_top_tree.txt:37 | 无（文档面向） | 运行面：不涉及 | — |
| P1-A-036 | README.bs.md | docs | test_reports/f31/p1/a1/kernel_top_tree.txt:38 | 无（文档面向） | 运行面：不涉及 | — |
| P1-A-037 | README.da.md | docs | test_reports/f31/p1/a1/kernel_top_tree.txt:39 | 无（文档面向） | 运行面：不涉及 | — |
| P1-A-038 | README.de.md | docs | test_reports/f31/p1/a1/kernel_top_tree.txt:40 | 无（文档面向） | 运行面：不涉及 | — |
| P1-A-039 | README.es.md | docs | test_reports/f31/p1/a1/kernel_top_tree.txt:41 | 无（文档面向） | 运行面：不涉及 | — |
| P1-A-040 | README.fr.md | docs | test_reports/f31/p1/a1/kernel_top_tree.txt:42 | 无（文档面向） | 运行面：不涉及 | — |
| P1-A-041 | README.gr.md | docs | test_reports/f31/p1/a1/kernel_top_tree.txt:43 | 无（文档面向） | 运行面：不涉及 | — |
| P1-A-042 | README.it.md | docs | test_reports/f31/p1/a1/kernel_top_tree.txt:44 | 无（文档面向） | 运行面：不涉及 | — |
| P1-A-043 | README.ja.md | docs | test_reports/f31/p1/a1/kernel_top_tree.txt:45 | 无（文档面向） | 运行面：不涉及 | — |
| P1-A-044 | README.ko.md | docs | test_reports/f31/p1/a1/kernel_top_tree.txt:46 | 无（文档面向） | 运行面：不涉及 | — |
| P1-A-045 | README.md | docs | test_reports/f31/p1/a1/kernel_top_tree.txt:47 | 无（文档面向） | 运行面：不涉及 | — |
| P1-A-046 | README.no.md | docs | test_reports/f31/p1/a1/kernel_top_tree.txt:48 | 无（文档面向） | 运行面：不涉及 | — |
| P1-A-047 | README.pl.md | docs | test_reports/f31/p1/a1/kernel_top_tree.txt:49 | 无（文档面向） | 运行面：不涉及 | — |
| P1-A-048 | README.ru.md | docs | test_reports/f31/p1/a1/kernel_top_tree.txt:50 | 无（文档面向） | 运行面：不涉及 | — |
| P1-A-049 | README.th.md | docs | test_reports/f31/p1/a1/kernel_top_tree.txt:51 | 无（文档面向） | 运行面：不涉及 | — |
| P1-A-050 | README.tr.md | docs | test_reports/f31/p1/a1/kernel_top_tree.txt:52 | 无（文档面向） | 运行面：不涉及 | — |
| P1-A-051 | README.uk.md | docs | test_reports/f31/p1/a1/kernel_top_tree.txt:53 | 无（文档面向） | 运行面：不涉及 | — |
| P1-A-052 | README.vi.md | docs | test_reports/f31/p1/a1/kernel_top_tree.txt:54 | 无（文档面向） | 运行面：不涉及 | — |
| P1-A-053 | README.zh.md | docs | test_reports/f31/p1/a1/kernel_top_tree.txt:55 | 无（文档面向） | 运行面：不涉及 | — |
| P1-A-054 | README.zht.md | docs | test_reports/f31/p1/a1/kernel_top_tree.txt:56 | 无（文档面向） | 运行面：不涉及 | — |
| P1-A-055 | screenshot-uk.png | docs | test_reports/f31/p1/a1/kernel_top_tree.txt:57 | 无（批量零命中：consume_meta_tokens.txt:10；文档配图） | 运行面：不涉及 | — |
| P1-A-056 | script/ | build | test_reports/f31/p1/a1/kernel_top_tree.txt:58 | 无（核仓开发/发布脚本面；运行链不经本对象） | 运行面：不涉及（发布工具） | 17 个脚本（changelog/publish/format 等） |
| P1-A-057 | sdks/ | package | test_reports/f31/p1/a1/kernel_top_tree.txt:59 | 无（批量零命中：consume_meta_tokens2.txt:10；VSCode 扩展源码） | 运行面：不涉及 | 含 vscode 扩展子工程 |
| P1-A-058 | SECURITY.md | docs | test_reports/f31/p1/a1/kernel_top_tree.txt:60 | 无（批量零命中：consume_meta_tokens.txt:10） | 运行面：不涉及 | — |
| P1-A-059 | specs/ | docs | test_reports/f31/p1/a1/kernel_top_tree.txt:61 | 无（批量零命中：consume_meta_tokens2.txt:10；核仓内部规范） | 运行面：不涉及 | 命中均为 eureka 自有 `.trae/specs/` 引用，非本对象 |
| P1-A-060 | sst-env.d.ts | build | test_reports/f31/p1/a1/kernel_top_tree.txt:62 | 无（批量零命中：consume_meta_tokens.txt:10；SST 部署类型投影） | 运行面：不涉及（构建） | — |
| P1-A-061 | sst.config.ts | build | test_reports/f31/p1/a1/kernel_top_tree.txt:63 | 无（批量零命中：consume_meta_tokens.txt:10；SST 部署配置） | 运行面：不涉及（构建） | — |
| P1-A-062 | STATS.md | docs | test_reports/f31/p1/a1/kernel_top_tree.txt:64 | 无（批量零命中：consume_meta_tokens.txt:10） | 运行面：不涉及 | — |
| P1-A-063 | tsconfig.json | config | test_reports/f31/p1/a1/kernel_top_tree.txt:65 | 无（批量零命中：consume_meta_tokens2.txt:10；构建配置） | 运行面：不涉及（构建） | — |
| P1-A-064 | turbo.json | config | test_reports/f31/p1/a1/kernel_top_tree.txt:66 | 无（批量零命中：consume_meta_tokens.txt:10；任务编排配置） | 运行面：不涉及（构建） | — |

### 2.2 `packages/` 对象（32 项；P1-A-065 ~ P1-A-096）

> 对象证据 = 各包清单指针（`pkg_manifest_lines.txt` 汇总；无顶层 `package.json` 的包取次级清单/README）。消费面中「链组成」= 核工作区依赖边证据（`dep_lines.txt` / `kernel_chain_imports*.txt`）。

| ID | 对象 | 类型 | 证据 | eureka 消费面（三值 + 证据） | 初步影响 | 备注 |
|---|---|---|---|---|---|---|
| P1-A-065 | app/ | app | opencode/packages/app/package.json:2 | 无（直接引用零命中：consume_pkgrefs.txt:10；桌面/企业前端组成——desktop/package.json:38） | 运行面：不涉及（前端他形态组成） | 核 GUI 共享前端 |
| P1-A-066 | cli/ | CLI | opencode/packages/cli/package.json:3 | 无（直接引用零命中：consume_pkgrefs.txt:10；bin=lildax 独立 CLI） | 运行面：不涉及 | 非核主 CLI（主 CLI=opencode 包） |
| P1-A-067 | client/ | package | opencode/packages/client/package.json:3 | 无（直接引用零命中：consume_pkgrefs.txt:10；属 app/session-ui/sdk-next 前端依赖链——client/package.json:18-19 反引） | 运行面：不涉及（SDK 链） | eureka 面走原始 HTTP（U0/cherry fetch） |
| P1-A-068 | codemode/ | tool | opencode/packages/codemode/package.json:3 | 当前不可判定（U0/cherry 零命中：consume_meta_tokens.txt:10；核内工具承载在案——opencode/packages/opencode/src/tool/code-mode.ts:4；会话面行使与否静态不可判） | 运行面：工具面（行使待判） | 受限代码执行环境 |
| P1-A-069 | console/ | app | opencode/packages/console/app/package.json:2 | 无（直接引用零命中：consume_pkgrefs.txt:10；控制台/分享 web 形态） | 运行面：不涉及 | 多包目录（app/core/function/mail 等） |
| P1-A-070 | containers/ | build | opencode/packages/containers/README.md:1 | 无（直接引用零命中：consume_pkgrefs.txt:10；CI 镜像工程） | 运行面：不涉及（构建） | 预构建 CI 镜像 |
| P1-A-071 | core/ | package | opencode/packages/core/package.json:4 | 有（间接：核引擎服务链组成——cherry 锚点引用 core 配置（OpenCodeKernelManager.ts:149）；U0 权限/工具调用链（u0_kernel_adapter.py:11-27）） | 运行面：涉及（服务链） | S1/R18 授权改动在 core（A-01 T-01/02/06/07） |
| P1-A-072 | desktop/ | app | opencode/packages/desktop/package.json:2 | 无（直接引用零命中：consume_pkgrefs.txt:10；核桌面应用形态） | 运行面：不涉及 | Electron 桌面壳 |
| P1-A-073 | docs/ | docs | opencode/packages/docs/README.md:1 | 无（直接引用零命中：consume_pkgrefs.txt:10；文档站） | 运行面：不涉及 | 文档工程 |
| P1-A-074 | effect-drizzle-sqlite/ | package | opencode/packages/effect-drizzle-sqlite/package.json:4 | 有（间接：核存储服务链——opencode/packages/core/src/database/database.ts:3） | 运行面：涉及（持久化组成） | core 依赖（core/package.json:92） |
| P1-A-075 | effect-sqlite-node/ | package | opencode/packages/effect-sqlite-node/package.json:4 | 无（调用面零命中：consume_pkgrefs.txt:10；核内仅依赖声明、源码导入零命中——effect_sqlite_node_usage_all.txt:16） | 运行面：不涉及（静态面） | core 依赖在案（core/package.json:93）；动态装载无证据 |
| P1-A-076 | enterprise/ | app | opencode/packages/enterprise/package.json:2 | 无（直接引用零命中：consume_pkgrefs.txt:10；企业界面形态） | 运行面：不涉及 | 企业版界面 |
| P1-A-077 | function/ | package | opencode/packages/function/package.json:2 | 无（直接引用零命中：consume_pkgrefs.txt:10；云端函数后端） | 运行面：不涉及 | GitHub app 后端（octokit/hono） |
| P1-A-078 | http-recorder/ | package | opencode/packages/http-recorder/package.json:4 | 无（直接引用零命中：consume_pkgrefs.txt:10；测试录放工具） | 运行面：不涉及（开发工具） | 依赖录放 cassettes |
| P1-A-079 | httpapi-codegen/ | build | opencode/packages/httpapi-codegen/package.json:3 | 无（直接引用零命中：consume_pkgrefs.txt:10；构建期代码生成） | 运行面：不涉及（构建） | TypeScript API 生成器 |
| P1-A-080 | identity/ | meta | opencode/packages/identity/mark-192x192.png:1 | 无（直接引用零命中：consume_pkgrefs.txt:10；品牌资产） | 运行面：不涉及 | 品牌图集（png/svg） |
| P1-A-081 | llm/ | package | opencode/packages/llm/package.json:4 | 有（间接：会话模型回合链——prompt payload `model` 字段（u0_kernel_adapter.py:13）；provider 注入（OpenCodeKernelManager.ts:268）） | 运行面：涉及（模型面组成） | 核 LLM 抽象层 |
| P1-A-082 | opencode/ | CLI | opencode/packages/opencode/package.json:4 | 有（直接：核启动 spawn——OpenCodeKernelManager.ts:657；U0 端点映射锚点——u0_kernel_adapter.py:10-27） | 运行面：涉及（核可执行体宿主） | bin=opencode（含 `serve`） |
| P1-A-083 | plugin/ | package | opencode/packages/plugin/package.json:3 | 有（直接：vendored 依赖预置——OpenCodeKernelManager.ts:742；核启动链行使） | 运行面：涉及（插件链） | 核插件系统包 |
| P1-A-084 | protocol/ | package | opencode/packages/protocol/package.json:3 | 有（直接：U0 端点映射锚点 groups/*.ts——u0_kernel_adapter.py:11-27；consume_kernel_source_refs.txt:18） | 运行面：涉及（API 面定义） | AGENTS §4.2 源码锚点目录 |
| P1-A-085 | schema/ | package | opencode/packages/schema/package.json:3 | 有（直接：事件帧锚点——sse_mapper.py:17；EurekaAgentService.ts:207；consume_kernel_source_refs.txt:17） | 运行面：涉及（事件/载荷定义） | 协议 schema 基础包 |
| P1-A-086 | script/ | build | opencode/packages/script/package.json:3 | 无（直接引用零命中：consume_pkgrefs.txt:10；核内源码导入零命中；发布/脚本辅助） | 运行面：不涉及（发布工具） | semver 辅助 |
| P1-A-087 | sdk/ | package | opencode/packages/sdk/js/package.json:3 | 有（间接：插件链依赖——plugin/package.json:25；核内引用在案——opencode/packages/opencode/src/plugin/index.ts:10） | 运行面：涉及（插件/嵌入面） | 多语言 SDK（js/openapi） |
| P1-A-088 | sdk-next/ | package | opencode/packages/sdk-next/package.json:3 | 无（直接引用零命中：consume_pkgrefs.txt:10；新一代 SDK 组合包） | 运行面：不涉及 | 组合 client/core/server |
| P1-A-089 | server/ | package | opencode/packages/server/package.json:3 | 有（直接：serve HTTP 服务面——健康探测（OpenCodeKernelManager.ts:573）；端点调用链（u0_kernel_adapter.py:623）） | 运行面：涉及（HTTP 服务） | core+protocol 组成 |
| P1-A-090 | session-ui/ | package | opencode/packages/session-ui/package.json:2 | 无（直接引用零命中：consume_pkgrefs.txt:10；UI 组成） | 运行面：不涉及（前端他形态组成） | 会话 UI 组件 |
| P1-A-091 | slack/ | app | opencode/packages/slack/package.json:2 | 无（直接引用零命中：consume_pkgrefs.txt:10；集成形态） | 运行面：不涉及 | Slack 集成（cherry 自有 Slack 适配器为另一对象） |
| P1-A-092 | stats/ | app | opencode/packages/stats/app/package.json:3 | 无（直接引用零命中：consume_pkgrefs.txt:10；统计站） | 运行面：不涉及 | 多包站点 |
| P1-A-093 | storybook/ | app | opencode/packages/storybook/package.json:3 | 无（直接引用零命中：consume_pkgrefs.txt:10；组件展示台） | 运行面：不涉及 | UI 开发设施 |
| P1-A-094 | tui/ | app | opencode/packages/tui/package.json:3 | 无（直接引用零命中：consume_pkgrefs.txt:10；TUI 形态——核内引用服务 tui 命令（opencode/packages/opencode/src/cli/cmd/tui.ts:7）） | 运行面：不涉及（eureka 无 TUI 行使） | 核终端界面 |
| P1-A-095 | ui/ | package | opencode/packages/ui/package.json:2 | 无（直接引用零命中：consume_pkgrefs.txt:10；组件库） | 运行面：不涉及（前端他形态组成） | — |
| P1-A-096 | web/ | app | opencode/packages/web/package.json:2 | 无（直接引用零命中：consume_pkgrefs.txt:10；站点形态） | 运行面：不涉及 | Astro/Starlight 站点 |

### 2.3 API 组对象（18 项；P1-A-097 ~ P1-A-114）

> 范围 = `opencode/packages/protocol/src/groups/**`（18 文件 = 18 组；`protocol_groups_tree.txt`）。对象证据 = 各组定义行。边界说明：核 server 侧另有实例路由组集 `opencode/packages/opencode/src/server/routes/instance/httpapi/groups/`（21 文件，含 U0 消费的 `/config`、`/session/status` 等 legacy 面）——**不在本 WP 的 groups 锚点范围内**，作为边界事实登记（probe_config_route.txt）。

| ID | 对象 | 类型 | 证据 | eureka 消费面（三值 + 证据） | 初步影响 | 备注 |
|---|---|---|---|---|---|---|
| P1-A-097 | agent.ts（server.agent） | API group | opencode/packages/protocol/src/groups/agent.ts:7 | 无（`/api/agent` 零命中——consume_lowuse_endpoints.txt:9；agent 身份经 session.create 字段驱动——u0_http_bridge.py:1618） | API 面：未接入 | 列表端点 `/api/agent` |
| P1-A-098 | command.ts（server.command） | API group | opencode/packages/protocol/src/groups/command.ts:7 | 无（`/api/command` 零命中——consume_lowuse_endpoints.txt:9） | API 面：未接入 | 命令列表端点 |
| P1-A-099 | credential.ts（server.credential） | API group | opencode/packages/protocol/src/groups/credential.ts:6 | 无（`/api/credential` 零命中——consume_lowuse_endpoints.txt:9） | API 面：未接入 | 凭据标签更新/移除 |
| P1-A-100 | event.ts（server.event） | API group | opencode/packages/protocol/src/groups/event.ts:33 | 有（直接：U0 adapter `GET /event`——u0_kernel_adapter.py:1151；桥 SSE 路由——u0_http_bridge.py:1336；cherry 全局 SSE——EurekaAgentService.ts:34） | API 面：核心消费 | SSE 事件流 |
| P1-A-101 | fs.ts（server.fs） | API group | opencode/packages/protocol/src/groups/fs.ts:20 | 无（`/api/fs` 零命中——consume_lowuse_endpoints.txt:9） | API 面：未接入 | 文件读/列/查找端点 |
| P1-A-102 | health.ts（server.health） | API group | opencode/packages/protocol/src/groups/health.ts:4 | 有（直接：cherry 健康检查——OpenCodeKernelManager.ts:573；U0 探活——u0_kernel_adapter.py:341） | API 面：核心消费 | `/api/health` |
| P1-A-103 | integration.ts（server.integration） | API group | opencode/packages/protocol/src/groups/integration.ts:10 | 无（`/api/integration` 零命中——consume_lowuse_endpoints.txt:9） | API 面：未接入 | 集成发现/OAuth 面 |
| P1-A-104 | location.ts（server.location） | API group | opencode/packages/protocol/src/groups/location.ts:29 | 无（`/api/location` 零命中——consume_lowuse_endpoints.txt:9） | API 面：未接入 | 位置解析端点 |
| P1-A-105 | message.ts（server.message） | API group | opencode/packages/protocol/src/groups/message.ts:24 | 有（直接：会话消息投影——u0_kernel_adapter.py:950；cherry 反查——EurekaAgentService.ts:1653） | API 面：核心消费 | 消息列表（分页游标） |
| P1-A-106 | model.ts（server.model） | API group | opencode/packages/protocol/src/groups/model.ts:8 | 无（`/api/model` 零命中——consume_lowuse_endpoints.txt:9；模型面经 `/config` 消费——u0_kernel_adapter.py:502） | API 面：未接入（替代面在案） | 模型列表端点 |
| P1-A-107 | permission.ts（server.permission） | API group | opencode/packages/protocol/src/groups/permission.ts:21 | 有（直接：reply 通路——u0_kernel_adapter.py:700；桥路由——u0_http_bridge.py:1327；cherry——EurekaAgentService.ts:2042） | API 面：核心消费 | 权限请求/应答面 |
| P1-A-108 | project-copy.ts（server.projectCopy） | API group | opencode/packages/protocol/src/groups/project-copy.ts:23 | 无（projectCopy 零命中——consume_projectcopy.txt:10） | API 面：未接入 | 项目副本管理 |
| P1-A-109 | provider.ts（server.provider） | API group | opencode/packages/protocol/src/groups/provider.ts:8 | 无（`/api/provider` 零命中——consume_lowuse_endpoints.txt:9；provider 经全局配置注入消费——OpenCodeKernelManager.ts:287-291） | API 面：未接入（配置面替代） | provider 列表/单取 |
| P1-A-110 | pty.ts（server.pty） | API group | opencode/packages/protocol/src/groups/pty.ts:21 | 无（`/api/pty` 零命中——consume_lowuse_endpoints.txt:9；cherry 终端为自有 node-pty 面——humanTerminalService.ts:157） | API 面：未接入 | PTY/WS 终端面 |
| P1-A-111 | question.ts（server.question） | API group | opencode/packages/protocol/src/groups/question.ts:18 | 有（直接：reply/reject——u0_kernel_adapter.py:759/785；桥路由——u0_http_bridge.py:1332/1390；cherry——EurekaAgentService.ts:991/1008） | API 面：核心消费 | question 请求/应答/拒绝面 |
| P1-A-112 | reference.ts（server.reference） | API group | opencode/packages/protocol/src/groups/reference.ts:7 | 无（`/api/reference` 零命中——consume_lowuse_endpoints.txt:9） | API 面：未接入 | 项目引用列表 |
| P1-A-113 | session.ts（server.session） | API group | opencode/packages/protocol/src/groups/session.ts:107 | 有（直接：create/prompt_async/abort/get/status——u0_kernel_adapter.py:636/674/807/623/992；cherry 镜像 list——EurekaAgentService.ts:6445） | API 面：核心消费 | 会话生命周期主面 |
| P1-A-114 | skill.ts（server.skill） | API group | opencode/packages/protocol/src/groups/skill.ts:7 | 无（`/api/skill` 零命中——consume_lowuse_endpoints.txt:9） | API 面：未接入 | skill 列表端点 |

---

## 三、U0 暴露面清单（桥路由 + 适配器核调用）

### 3.1 桥路由（u0_http_bridge.py，24 条；route 表 1321-1394）

| # | 路由 | 方法 | 行 | 消费者（face） |
|---|---|---|---|---|
| 1 | /api/session | POST | u0_http_bridge.py:1322 | cherry（EurekaAgentService.ts:1380） |
| 2 | /api/session/:sid/prompt | POST | u0_http_bridge.py:1323 | cherry（:1421） |
| 3 | /api/session/:sid/interrupt | POST | u0_http_bridge.py:1324 | cherry（:1433） |
| 4 | /api/session/:sid/message | GET | u0_http_bridge.py:1325 | cherry（:1653） |
| 5 | /api/session/:sid/permission/:rid/reply | POST | u0_http_bridge.py:1327 | cherry（:2042） |
| 6 | /api/session/:sid/question/:rid/reply | POST | u0_http_bridge.py:1332 | cherry（:1008） |
| 7 | /api/event | GET | u0_http_bridge.py:1336 | cherry（:34 全局 SSE） |
| 8 | /api/governance/cross-section | GET | u0_http_bridge.py:1338 | 治理面（U1/U2 观测） |
| 9 | /api/governance/reconcile | POST | u0_http_bridge.py:1339 | 治理面 |
| 10 | /api/governance/checkpoint | GET | u0_http_bridge.py:1340 | 核内 checkpoint 上报（OpenCodeKernelManager.ts:368） |
| 11 | /api/governance/submit | POST | u0_http_bridge.py:1342 | 治理上交入口 |
| 12 | /api/governance/submission/:sid/reply | POST | u0_http_bridge.py:1344 | cherry（:796） |
| 13 | /api/governance/submission/:sid/status | GET | u0_http_bridge.py:1349 | 治理面 |
| 14 | /api/governance/child/:sid/status | GET | u0_http_bridge.py:1355 | cherry（:3541/4531） |
| 15 | /api/governance/child/:sid/interrupt | POST | u0_http_bridge.py:1361 | cherry（:4181） |
| 16 | /api/governance/session/:sid/submissions | GET | u0_http_bridge.py:1367 | 渲染层轮询数据源（注释 :1365-1366） |
| 17 | /api/governance/submission/:sid/execution | POST | u0_http_bridge.py:1372 | 治理面 |
| 18 | /healthz | GET | u0_http_bridge.py:1378 | blackbox N1（契约 probes.registry.json） |
| 19 | /api/blackbox/units | GET | u0_http_bridge.py:1379 | blackbox N2 |
| 20 | /api/blackbox/ledger-tail | GET | u0_http_bridge.py:1380 | blackbox N3 |
| 21 | /api/blackbox/pending | GET | u0_http_bridge.py:1381 | blackbox N4 |
| 22 | /api/blackbox/units/touch | POST | u0_http_bridge.py:1384 | 跨进程 touch 上报 |
| 23 | /api/session/status | GET | u0_http_bridge.py:1387 | cherry（:3844） |
| 24 | /api/session/:sid/question/:rid/reject | POST | u0_http_bridge.py:1391 | cherry（:991） |

### 3.2 适配器核调用（u0_kernel_adapter.py；14 处 `_request_json`，另桥回查 2 处）

| # | 核调用 | 行 | 用途 |
|---|---|---|---|
| 1 | GET /config | u0_kernel_adapter.py:502 | 模型配置（ConfigV1.Info.model） |
| 2 | GET /session/:id | u0_kernel_adapter.py:623 | 会话复用探测（404=新建） |
| 3 | POST /session | u0_kernel_adapter.py:636 | 会话创建（透传 id/agent/model） |
| 4 | POST /session/:id/prompt_async | u0_kernel_adapter.py:674 | prompt 下发 |
| 5 | POST /permission/:id/reply | u0_kernel_adapter.py:700-702 | 权限应答 |
| 6 | POST /question/:id/reply | u0_kernel_adapter.py:759-761 | question 应答 |
| 7 | POST /question/:id/reject | u0_kernel_adapter.py:785-787 | question 拒绝（f23 E5b-3） |
| 8 | POST /session/:id/abort | u0_kernel_adapter.py:807 | 中断 |
| 9 | GET /session/:id/message | u0_kernel_adapter.py:950 | 消息投影 |
| 10 | GET /api/session/:id/message（legacy 回退） | u0_kernel_adapter.py:968 | 旧路由兼容 |
| 11 | GET /session/status | u0_kernel_adapter.py:992 | busy/retry 查询 |
| 12 | GET /session/status（全集） | u0_kernel_adapter.py:1019 | busy id 全集（D-B6-F） |
| 13 | POST /session（spawn_subagent） | u0_kernel_adapter.py:1064 | 子会话拉起（agent=AgentConfig.id） |
| 14 | GET /event（SSE build_request） | u0_kernel_adapter.py:1151/1165 | 事件流 |
| 15 | GET /session/:id/message（原始回查） | u0_http_bridge.py:1295 | 历史空结果确证 |
| 16 | GET /api/session/:id/message（原始回查 legacy） | u0_http_bridge.py:1301 | 同上 |

> 端点映射源档：`u0_kernel_adapter.py:11-27`（docstring，锚点 `packages/opencode/src/server/routes/instance/httpapi/`）。

---

## 四、cherry 主进程消费面清单（EurekaAgentService / OpenCodeKernelManager）

> 消费均经 U0 桥（`resolveBridgeBaseUrl()`：EurekaAgentService.ts:44/405）；另含**核镜像只读直连**（D1 先例）。

| # | 消费点 | 行 | 说明 |
|---|---|---|---|
| 1 | 核启动 spawn `serve --port` | OpenCodeKernelManager.ts:657-661 | 固定路径 exe（:83-93）+ 工程根 cwd（:658） |
| 2 | 健康检查 GET /api/health | OpenCodeKernelManager.ts:573 | 核就绪门 |
| 3 | 真并行旗标 env | OpenCodeKernelManager.ts:655 | OPENCODE_EXPERIMENTAL_BACKGROUND_SUBAGENTS |
| 4 | provider 同步 → 全局 config | OpenCodeKernelManager.ts:268-291 | Cherry provider → `config.provider` |
| 5 | eureka agent prompt 注入 | OpenCodeKernelManager.ts:296-327 | `agent.eureka.prompt` 唯一真相源 |
| 6 | 插件依赖预置（vendored） | OpenCodeKernelManager.ts:718-775 | `@opencode-ai/plugin` |
| 7 | 桥端点：session/prompt/interrupt/message/permission/question | EurekaAgentService.ts:1380/1421/1433/1653/2042/1008 | 经桥（:32-36 端点表） |
| 8 | 桥端点：governance child/submission | EurekaAgentService.ts:3541/4181/796 | 经桥 |
| 9 | 桥端点：session/status | EurekaAgentService.ts:3844 | busy 腿 |
| 10 | 核镜像只读：GET /session?limit（legacy） | EurekaAgentService.ts:6390 | KERNEL_MIRROR_BASE_URL（:6298） |
| 11 | 核镜像只读：GET /api/session（v2 cursor 主路） | EurekaAgentService.ts:6445 | 分页循环 |
| 12 | 核镜像只读：GET /session/:id | EurekaAgentService.ts:6493 | 单会话反查 |

---

## 五、计数对账

### 5.1 覆盖计数

| 项 | 期望 | 实测 | 说明 |
|---|---|---|---|
| 核顶层对象 | 64 | 64 | kernel_top_tree.txt:67（FILES=46 DIRS=18） |
| packages 对象 | 32 | 32 | kernel_packages_tree.txt:35（DIRS=32） |
| API 组对象 | 18 | 18 | protocol_groups_tree.txt:21（FILES=18） |
| **对象总数** | **114** | **114** | 逐 ID 可核（P1-A-001..P1-A-114） |
| 未覆盖数 | 0 | 0 | 逐对象行在案 |
| 证据缺失数 | 0 | 0 | 每行证据列含可解析 `file:line`（断言校验） |

### 5.2 类型分布（114）

| 类型 | 数 | 备注 |
|---|---|---|
| config | 13 | 顶层点文件与构建配置 |
| build | 19 | 含 containers/httpapi-codegen/script 三包 |
| docs | 32 | 含 README 全语言 22 项、docs 包 |
| meta | 2 | dist_backup_20260925/、identity/ |
| app | 10 | 含 artifacts/ 与 9 个产品形态包 |
| package | 17 | 库/SDK/清单容器等 |
| CLI | 2 | cli/、opencode/ |
| tool | 1 | codemode/ |
| API group | 18 | protocol groups |
| **合计** | **114** | — |

### 5.3 消费面三值分布（114）

| 值 | 数 | 明细 |
|---|---|---|
| 有 | 16 | packages/（容器）；core、effect-drizzle-sqlite、llm、opencode、plugin、protocol、schema、sdk、server；event、health、message、permission、question、session（API 组 6） |
| 无 | 97 | 63（顶层）+ 22（包）+ 12（API 组） |
| 当前不可判定 | 1 | codemode/（核内工具承载在案、会话行使静态不可判） |
| **合计** | **114** | — |

> 补充说明：`有` 中含**直接调用面命中**（如 event/health/permission/question/session/message 组、opencode/plugin/schema/protocol、packages/ 容器）与**服务链组成证据**（core/llm/server/sdk/effect-drizzle-sqlite）。`无` 明细与证据见各行的消费面列；其中效果待复核项（effect-sqlite-node）已在备注写明静态面事实。

---

## 六、器械自检（观测动作发生性）

| 检查 | 动作/命令 | 实测回显 |
|---|---|---|
| 枚举非空（顶层） | `f31_tools.py tree --path opencode --depth 1` | FILES=46 DIRS=18=64；落 kernel_top_tree.txt（67 行） |
| 枚举非空（包） | `tree --path opencode/packages --depth 1` | DIRS=32；落 kernel_packages_tree.txt（35 行） |
| 枚举非空（组） | `tree --path opencode/packages/protocol/src/groups --depth 1` | FILES=18；落 protocol_groups_tree.txt（21 行） |
| 消费面扫描确发生 | 8 组 f31_tools scan（§1.3） | FILES_SCANNED ∈ {2, 39, 405, 699, 792}（>0）；输出落档 |
| 清单指针确发生 | `_manifest_lines.py` | 32/32 指针命中（pkg_manifest_lines.txt:2） |
| 依赖边确发生 | `_dep_lines.py` | 16 包依赖行回显（dep_lines.txt） |
| 文档非空 | `assert_a1.py` 读取 | 行数/字节数 > 0；114 行解析成功 |
| 判据两跑（红先证） | `assert_a1.py` 内置 RED/GREEN | RED：副本删一行 → `AssertionError`（预期）；GREEN：原件全过（退出码 0） |

> 任一自检不成立 → 该案只能判「当前不可判定」；本次全部成立。

---

## 七、未闭合项与交接口

1. **判定承接**：114 行的可切性四值判定与切法分层（K-CUT-1/2/3 / K-ADAPT / K-KEEP）归 **P1-A2**（本册不产出）。
2. **边界事实（供 A2）**：核 server 另有实例路由组集（21 文件）承载 U0 消费的 `/config`、`/session/status` 等 legacy 面——超出本 WP 的 groups 锚点范围，登记于 §2.3 备注与 probe_config_route.txt。
3. **effect-sqlite-node**：依赖声明在案、静态导入零命中——已按证据口径标「无」并在备注写明；如需运行期复核建议归 A2 的补证评估。
4. **codemode**：唯一「当前不可判定」项；缺口 = eureka 会话工具行使证据（静态不可得）。
5. **tasks.md §六 台账行**：本叶不写；由拉起方回填（P1-A1 行，预期产物 = 本册 + test_reports/f31/p1/a1/**）。
6. **交接口**：A2 引本册 §二全表 + §三/§四清单；C1 汇总引 §五计数；C-03 收本册断言与红先证。

---

## 八、append 区（修订留痕）

- v1（2026-10-19）：初版——P1-A1 产出（114 行全量枚举：64 顶层 + 32 包 + 18 API 组；消费面三值分布 有 16 / 无 97 / 当前不可判定 1；U0 暴露面 24 路由 + 16 调用；cherry 消费面 12 项；计数对账与器械自检；断言 RED/GREEN 在案）。
