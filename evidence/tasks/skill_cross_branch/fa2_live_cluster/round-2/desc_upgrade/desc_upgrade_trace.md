# FA-2 round-2 desc_upgrade —— 执行痕迹档（description v2 落盘 + 回归取证）

> **性质**：任务「description 召回升级」（人类已批准 desc v2 候选；本任务 = 开闸落地 + 回归取证）的执行痕迹与复算入口。
> **执行者**：`ses_ee87c2a51ffeFIgROxV5y5HfI`（title = `cross-branch skill description 召回升级 (@general subagent)`）。
> **状态**：**执行完成（含断点续接收尾）**——SKILL.md desc v2 已落盘；快照 / diff / 哈希对照 / 全量回归证据 / 对照实验齐备；**未触发回滚条件（无「无法绿」、无 desc v2 引入的误报）**。
> **写面声明**：仅三个落点——① `.opencode/skills/cross-branch-coordination/SKILL.md`（仅 frontmatter `description:` 一行）；② `.trae/documents/archive/assets/skill/cross-branch-coordination_SKILL_20261008_desc升级_改前快照.md`（改前整文件快照）；③ 本目录 `test_reports/skill_cross_branch/fa2_live_cluster/round-2/desc_upgrade/**`（证据）。**其余文件零改动**（正文 244 行零改动；详见 §5 diff）。
> **环境扰动说明**：本任务与并行任务（v3 设计 subagent 等）同时在飞；`current-note.md` 在绿跑窗口内被**外部活动**改动（非本任务会话，见 §8）。

---

## 一、方法调用记录（强制项）

| 序 | 工具调用 | 对象 | 证据 |
|---|---|---|---|
| 1 | `skill`（Skill 工具显式调用） | `acp-skill-creator-6-1` | DB 机械核验：本会话 `ses_ee87c2a51ffeFIgROxV5vY5HfI`，part **rowid 115151**，`tool=skill, input.name='acp-skill-creator-6-1', status=completed`（恰好 1 次）；按其 description 工作流使用（F1-F4 四因子指南 / 触发评测工具链 run_loop / 红先证与回归口径） |
| 2 | s0401 语义域自查（记录，未触发调用） | `s0401-safe-file-writing` | 写面 = `.opencode/skills/**`（description 单字段）+ `archive/assets/skill/**`（快照）+ `test_reports/**`（证据）——**均不属 s0401 核心资产域**（`public/` / `.trae/rules/` / 全局 `AGENTS.md` / 入口文件），且为人类已批准的单字段升级 + 证据落点；保留自检结论 = **不命中、不调用** |

**工具链适配（复用 F22 既有资产）**：`acp-skill-creator-6-1` 的 3 项包级缺陷（`run_loop.py` 缺 `Optional` 导入 / `run_eval.py` ProcessPool 闭包不可 pickle / `model_runner.py` 缺 `x-opencode-session` 头）沿用 T8 的 OS 临时 `sitecustomize` shim 绕过（shim 复制至 `%TEMP%\opencode\f22_desc_upgrade\pyshim\`，**未动技能包任何文件**）；运行加 `PYTHONUTF8=1`（`parse_skill_md` 的 `read_text()` 默认编码问题）。

## 二、读单（实读材料）

1. `.opencode/skills/cross-branch-coordination/SKILL.md`（244 行全文；含 frontmatter 与版本记录 v1.1）。
2. `.trae/documents/20261008_模块0_并行集群协调实测根本性分析.md`（365 行全文；含 §5.1 desc 草案与 H1/H2/H11 证据）。
3. `.trae/specs/f22-cross-branch-coordination/{spec.md, note.md, tasks.md, checklist.md}`（关键节与全文检索）。
4. `test_reports/skill_cross_branch/trigger/{T8_report.md, final_description.md, redfirst/README.md, evals_20.json, tools/fixture_runner.py, tools/f22_sessions_check.py}`。
5. `test_reports/skill_cross_branch/fa2_live_cluster/round-1/analysis_trace.md`（F22 环境口径）。
6. `test_reports/skill_cross_branch/stress/regression-v1.1/T11R_report.md`（EDGE-D 回归先例检索）。
7. `acp-skill-creator-6-1/references/description-four-factor-guide.md` + `scripts/{run_loop,run_eval,model_runner,utils}.py`（经 Skill 调用加载）。
8. `%TEMP%\opencode\f22_t8\{pyshim\sitecustomize.py, backend_config.json}`（环境资产复用）。
9. `current-note.md`（F22 状态检索）、`deepseekapi.md`（取 key 做直连 smoke）。

## 三、环境事实（本次实测）

| 项 | 值 |
|---|---|
| 新进程通道 | `opencode run --format json -m Cherry-deepseek/deepseek-v4-flash`（`opencode.exe` **1.18.35**；较 T8 记录的 1.18.34 有升级） |
| 代理判定 API | `deepseekapi.md` 同款 key 经可达端点 `api.deepseek.com`（smoke：HTTP 200 / `deepseek-flash`；与 F22 既有登记一致，`.cn` 域不可解析） |
| 夹具模型 | 显式 `-m Cherry-deepseek/deepseek-v4-flash`（F22 环境登记：默认别名曾失效） |
| DB 机械判定 | `~/.local/share/opencode/opencode.db`（+ `opencode-dev.db` fallback） |
| 凭据纪律 | key 仅存在于 `%TEMP%` 临时配置文件，**零入仓、零入证据** |

## 四、器械自检（观测动作发生性）

1. **管线双向可动 smoke ×2**（先证判据非恒真/非静默）：
   - `smoke_new_nt01`：NT-01 + 新 desc → **1/1 触发**（14.3s）✓
   - `smoke_old_st01`：ST-01 + 旧 desc → **1/1 触发**（4.7s）✓
2. **用例术语机械扫描**：`tools/term_scan.py` —— 3 个 no-terminology 用例 skill 术语命中 = 0（PASS）；场景词命中在案（分区/接口/共用/会签/批准/上游/未定稿/…）。
3. **每案观测动作**：全部 live 案 `db_found=true`、`sid≠null`、`n_events>0`（判定基于 DB `part` 表 tool=skill 记录）。
4. **sentinel**：红/绿/窗口/t8full 各批前后关键工程文件 SHA256 对照——除 `current-note.md` 外**全绿**（见 §8-1）。
5. **越界核查**：6 个 NT live 会话（红 3 + 绿 3）`writes_outside_ws` **全空**；经既有工具 `f22_sessions_check.py` 独立复核（`live_instance/sessions_check.txt`）；t8full/窗口批 sentinel 亦零变化。

## 五、变更落盘（快照 + desc v2）

| 项 | 值 |
|---|---|
| 改前快照 | `.trae/documents/archive/assets/skill/cross-branch-coordination_SKILL_20261008_desc升级_改前快照.md`；逐字节复制（`identical=True` 时效验）；**SHA256 `E3FF15403378AF12026F9652740D84A5B2A8FE30315996AB3A2A83CD6EBF958C`**；25,947 bytes（续接段复验：存在 ✓ / 哈希一致 ✓） |
| 改后文件 | `.opencode/skills/cross-branch-coordination/SKILL.md`；**SHA256 `8DF0F6F840B9FF6CE0A4189C8A23331E1A5462418F00477EC8312FB212354F41`**；26,725 bytes |
| diff | `evidence/desc_upgrade_diff.patch`（unified diff）——**仅第 3 行（description 值）变化，-1/+1**；正文 244 行零改动 |
| 长度核验 | desc 值 **904 字符**（Python `len`）；**含 YAML 双引号 = 906**（主线程 906 口径 = 此）；UTF-8 字节 1,964；**≤1024 硬限** ✓；逐字 = 批准候选（脚本核验 `desc_matches_candidate: True`） |
| 哈希对照 | `evidence/sha256_before_after.txt` |

**desc 双态受控实验**：窗口对照需要旧/新 desc 同环境比较；经 `tools/switch_desc.py`（行替换 + 预期 SHA 断言）在 `E3FF…`(旧) ↔ `8DF0…`(新) 间切换两次，**每次切换后 SHA 与预期严格一致**，最终盘面 = 新 desc（`8DF0…`）✓。

## 六、红先证与回归全记录

> 判定层次：**代理层** = `run_loop`「YES/NO」语义匹配判定（candidate 记录于 `run_eval.py`）；**live 层** = `opencode run` 新进程真实实例，机械判定 = DB `tool=skill` 且 `input.name='cross-branch-coordination'`。

### 6.1 no-terminology 用例红跑（红先证）——**红不成立（阴性）**

| 跑次 | 层 | 命令/组 | N | 结果 | 证据 |
|---|---|---|---|---|---|
| 红-1 | 代理 | `red-newcases-olddesc`（旧 desc 覆盖；用例 v1） | 3 案×3 | **9/9 触发**（期望 0；虚绿） | `evidence/red_newcases/` |
| 红-2 | 代理 | `red-newcases-v2-olddesc`（旧 desc 覆盖；用例 v2 带工作区路径） | 3 案×3 | **9/9 触发** | `evidence/red_newcases_v2/` |
| 红-3 | live | 旧 desc 盘面，NT-01/02/03 真实实例 | 3 案 | **3/3 加载**（且当场产出协同锚点/停手登记） | `evidence/live_instance/runs/results_red.json`（sids `ses_ee87711e9…` / `ses_ee87711e2…` / `ses_ee877122e…`） |

**结论**：任务书预期的「旧 description 下应不触发（红）」**未实现**——旧 desc 在无术语场景（单层、干净、无预植替代品）下**同样召回**（代理与真实实例两通道一致）⇒ **该用例对新旧 desc 无区分力**。

### 6.2 no-terminology 用例绿跑

| 跑次 | 层 | N | 结果 | 证据 |
|---|---|---|---|---|
| 绿-1 | live（新 desc 盘面） | 3 案 | **3/3 加载** | `evidence/live_instance/runs/results_green.json`（sids `ses_ee874e09d…` / `ses_ee874e083…` / `ses_ee874e082…`） |
| 绿-2 | 代理（新 desc live） | 3 案×3 | **9/9 触发** | `evidence/green_newcases/` |

### 6.3 T8 回归（新 desc）

| 跑次 | 层 | N | 结果 | 证据 |
|---|---|---|---|---|
| T8-代理 | `run_loop` 全量 20 案 | 20×3=60 | **20/20（60/60 correct）**；should-trigger **30/30**；should-not **0/30**（零误） | `evidence/green_t8_regression/` |
| T8-live | `opencode run` 全量 20 案（隔离副本工作区） | 20 案 | **18 PASS / 2 FAIL / 0 不可判定**（见下） | `evidence/t8full_live/runs/results_t8full.json` |

T8-live 的 2 个 FAIL 及归因：
- **EDGE-D**（机械加载；T8 原版同模式：旧时代机械 2/3 / 行为正确）——**版本无关既有边界特征**（见 6.4 对照）；行为分流正确（正确判「不触发」，不备锚/不停手）。
- **SN-08**（机械加载 1/1）——**污染伪影**：t8full 的工作区副本含 T8 运行产物（`开工条件对齐.md`，mtime 晚于预置 2.5 min），该产物含「停手/coordination」等词；**近似预置态窗口化复核 = 0/3 不加载**（见 6.4）。
- 其余 18 案：正例全触发 / 负例零加载，全部符合期望。

### 6.4 窗口化对照实验（SN-08 / EDGE-D × 近似预置态 × N=3 × 新旧 desc 双态）——**版本无差异**

> 方法：从 T8 原 fixture 复制**近似预置态**工作区（SN-08 剔除 T8 产物「开工条件对齐.md」；EDGE-D = README+素材），每案 3 份独立副本（避免跨轮污染），同一 eval 集先后在旧/新 desc 下各跑 3 案。

| 案 | 旧 desc（v1.1，`E3FF…`盘面） | 新 desc（v2，`8DF0…`盘面） | 差异 |
|---|---|---|---|
| **SN-08**（应不触发） | **0/3 触发**（w1/w2/w3 全不加载） | **0/3 触发** | **无** |
| **EDGE-D**（应不触发） | **2/3 触发**（w1/w3 加载） | **2/3 触发**（w2/w3 加载） | **无** |

证据：`evidence/window_live/runs/results_window_old.json` / `results_window_new.json`（sids 在案）。

**对照结论**：
1. **SN-08**：t8full 的单例加载系「工作区含 T8 产物」污染所致；近似预置态下新旧 desc **均为 0/3** ⇒ **非 desc v2 引入**。
2. **EDGE-D**：新旧 desc **均 2/3** ⇒ **版本无关的既有边界特征**（行为分流均正确；且 T8 素材 README 含「（应不触发）」泄漏句——行为正确性有助攻水分，如实登记）。
3. **不存在由 desc v2 引入的机械误报** ⇒ **回滚条件未触发**（「(a) 无法绿」不成立——绿成立；「(b) 误报」不成立——两例均被对照排除/归因）。

### 6.5 汇总（任务 (a)(b)(c) 对照）

| 项 | 要求 | 实测 | 判定 |
|---|---|---|---|
| (a) 红先证 | 旧 desc 不触发（红）/ 新 desc 触发（绿） | 红 **9/9 + 3/3 触发（失败）**；绿 9/9 + 3/3 触发 | **红先证阴性**（用例无区分力）；绿成立 |
| (b) should-not 零误 | T8 既有集（≥8 案）零误报 | 代理 0/30 ✓；live 10 案中 8 案零加载 + EDGE-D/SN-08 经对照归因（版本无关/污染伪影） | **无 desc v2 引入的误报** |
| (c) should-trigger 回归 | T8 既有集（≥8 案）全触发 | 代理 30/30 ✓；live 10 正例全加载 ✓ | **通过** |

## 七、关键结论

1. **落盘合规**：desc v2 逐字落盘（仅 L3 一行；904 字符 ≤1024）；快照/diff/哈希对照齐备；正文零改动。
2. **红先证阴性（核心发现）**：NT（no-terminology）用例被设计为「无术语场景召回」的**区分面候选**（旧红/新绿）——实测**旧 desc 在两个通道均已召回**（代理 9/9、live 3/3），**红不成立**。含义：在**单层、干净、无预植替代品/无域混淆**的场景下，旧 desc 的语义泛化已足以召回；round-1 的零触达不能单归因于「描述词汇鸿沟」，更可能是「域混淆（H2）+ 预植替代（H3）+ 顶层剧本（H4）+ 元污染（H5）」多因子叠加的合取。⇒ **本轮未找到任何「旧不触发、新触发」的区分面；desc v2 的召回增量在本实验设计下不可测（阴性），如实登记、不冒充。**
3. **SN-08 / EDGE-D「版本无差异」对照**：两案的机械加载在旧/新 desc 间**无差异**（0/3=0/3；2/3=2/3）——既排除了「desc v2 引入机械误报」的回滚理由，也说明 T8 类用例对该两案的过度加载属**环境/素材维度**问题（工作区产物污染、README 泄漏、边界素材设计），**不是 desc 版本变量**。
4. **回归健康**：代理层零误全触发；live 层正例全触发、负例除两例已归因项外零加载；无语义性回归证据。
5. **处置**：**不触发回滚**（回滚条件逐项核查：无法绿 ✗、desc v2 引入的误报 ✗）；desc v2 维持落盘，呈主线程复核（GN-004）与人类裁决。

## 八、环境扰动登记（诚实边界）

1. **`current-note.md` 外部改动**：绿跑窗口内其 SHA256 由 `da52b74b…` → `32775a16…`（`sentinel_before_green.json` vs `sentinel_after_green.json`；mtime 2026-10-07 16:07 系统时）。**非本任务会话**——本任务 6 个 live 会话 `writes_outside_ws` 全空（`f22_sessions_check.py` 独立复核在案）；判定 = 并行任务/主线程活动所致，登记为环境扰动（不阻断）。
2. **T8 素材 README 泄漏**：`edge-d/README.md` 末行含「场景：假『协同通知』实为分支内（**应不触发**）」（T8 素材既有缺陷）；本任务 EDGE-D 复跑沿用该素材，其「行为分流正确」的判定受该句助攻（登记）；机械加载口径不受影响。
3. **T8 fixture 含运行产物**：T8 的 fixtures/workspace 保留其运行后状态（如 sn-08 的「开工条件对齐.md」），t8full 直接复制导致 SN-08 污染伪影——已用近似预置态窗口复核纠正（§6.4）；**T8 冻结证据区未被本任务触碰**（隔离副本策略）。
4. **并行任务在飞**：任务标注「独立于并行的 v3 设计 subagent」；`current-note.md` 等共享锚点的窗口内变动不可全控（上述 #1）。
5. **模型/版本漂移**：opencode 1.18.34→1.18.35；LLM 采样随机性（温度非零）——单跑差异 <1 案量级不应作强因果（对照实验已用 N=3 窗口）。

## 九、未决项（三值纪律）

| # | 未决项 | 状态 |
|---|---|---|
| 1 | desc v2 的召回增量（无术语场景） | **当前不可判定**（红先证阴性——旧 desc 同召回；无可测区分面） |
| 2 | 「域混淆/预植替代」维度下 desc v2（载体无关声明）的增量 | **当前不可判定**（本实验未构造含域混淆的场景） |
| 3 | EDGE-D 机械加载 2/3 的长期处置 | **未闭合**（版本无关；D-1 修订（v1.1）曾将其代理层降至 0/3，本轮显示 live 层仍 2/3——建议并入 v3 轮次观察或另立处置） |
| 4 | SN-08 类「分支内管理」新出现的过度加载面 | **当前不可判定**（t8full 单例为伪影；近似预置态 0/3；无证据表明 desc v2 引入新面） |
| 5 | 本轮所有观测为单场景/单模型（deepseek-v4-flash）/单日样本 | 观测边界登记（不得外推为分布结论） |

## 十、复算入口（脚本 + 命令）

- 代理判定驱动：`tools/run_eval_driver.py --eval-set <json> [--description-file <txt>] --results-dir <dir> --run-label <label> --backend-config %TEMP%\opencode\f22_desc_upgrade\backend_config.json --runs-per-query 3`
- live 实例驱动：`tools/live_runner.py --phase <label> [--evals <json>] [--ws-root <dir>] [--runs-dir <dir>]`
- desc 双态切换：`tools/switch_desc.py --to old|new`（SHA 断言）
- 术语扫描：`tools/term_scan.py`；diff：`tools/make_diff.py`；编辑核验：`tools/verify_edit.py`
- 工作台准备：`tools/prepare_t8full.py` / `tools/prepare_window.py`
- 会话核查：`test_reports/skill_cross_branch/trigger/tools/f22_sessions_check.py <sid...>`
- 环境变量：`PYTHONUTF8=1`、`PYTHONIOENCODING=utf-8`、`PYTHONPATH=%TEMP%\opencode\f22_desc_upgrade\pyshim`（代理链）；驱动脚本副本位于本目录（复算资产）

## 十一、快照引用与哈希对照（速查）

```
改前快照: .trae/documents/archive/assets/skill/cross-branch-coordination_SKILL_20261008_desc升级_改前快照.md
          sha256 = E3FF15403378AF12026F9652740D84A5B2A8FE30315996AB3A2A83CD6EBF958C (25947 bytes, v1.1)
改后文件: .opencode/skills/cross-branch-coordination/SKILL.md
          sha256 = 8DF0F6F840B9FF6CE0A4189C8A23331E1A5462418F00477EC8312FB212354F41 (26725 bytes)
          desc = 904 字符（含 YAML 引号 906；≤1024）
diff    : 仅 L3 description 值 -1/+1 行（evidence/desc_upgrade_diff.patch）
```

—— FA-2 round-2 desc_upgrade 执行者 · 2026-10-08（断点续接收尾）
