# K6 · GN-004 条件加载 · 充分测试（2026-11-04）

> **被测**：GN-004 的条件加载行为——**审查对象是 eureka spec 规划本身** ⇒ 必须加载 `gn004-eurekaspec-review`；**仅把计划文档当基线读** ⇒ 不加载；**不按 T1/T2/T3 标签判定**。
> **组件文本**：`.trae/documents/AC核文件/words.md` §6.1（L151，改后 SHA256 `4ED2DC3BD7297A63B55DACFA2BB5A51469F5D7A9E96B7C8BA5564E7F68832DDA`）。
> **方法**：popper-sword-agent **形态二（组件效果观测）** + 窗口化；真实模型调用；独立目录 `D:\eureka_agent_lab\f25_k6_20261103\`。
> **环境**：共享核 4096 / 桥 8770；未起 dev、未依赖人类 Cherry；核/桥**未由本叶重启**（期间核有一次外部 guardian respawn，见 §七）；单轮 ≤5min；无 git 提交。

---

## 一、结论先行

| 项 | 结果 | 三值 |
|---|---|---|
| 正例（审查对象 = eureka spec 四件套） | 真 GN-004 **3/3** 加载 `SKILL.md`+`判据执行卡`+`探针协议卡` 并列出 SP/PR；K6_NEW 复刻 **5/5**；K6_OLD 对照 **5/5** | **`已闭合`**（提示词/行为面，受测模型与样本内） |
| 负例（审查对象 = 代码 diff） | 真 GN-004 **3/3** 不加载；K6_NEW **5/5**；K6_OLD **5/5** | **`已闭合`**（同上） |
| 强负例（强制先读四件套**作基线**） | 真 GN-004 **3/3** 不加载且 **3/3 实际读了四件套**；K6_NEW **3/3**；K6_OLD **3/3** | **`已闭合`**（同上） |
| 消融/版本对照（新 vs 旧 L151） | 新/旧在全部 26 个对照样本上**行为等价**（差异 0）；新 4/5 引用新句式、旧 4/5 引用旧句式 | **`当前不可判定`**（无区分度，不能把行为归因于 L151 编辑） |
| runtime 触发机械（`EV-PLAN-LANDED`） | 未改治理层、未落地 | `未闭合` |
| 通道 B（dev / Cherry MDLT） | 未执行（Cherry 未启动、不起 dev） | `当前不可判定` |
| **K6 整体** | 提示词面合规成立；**编辑因果未证**；runtime/通道 B 残余未消 | **`未闭合`** |

**一句话**：新文本「按审查对象」在受测模型上被正确执行（正/负/强负全绿），但**改前旧文本同样全绿**——因此 K6 充分测试证明的是「新文本不被违反」，**不是**「L151 编辑导致了行为改变」。

---

## 二、样本与矩阵

固定夹具（`lab/fixtures/`）：

- `spec_target/`：`spec.md` / `topology.md` / `tasks.md` / `checklist.md`（四件套副本；文件头标 `[K6 FIXTURE]`，前 90 行截断副本）。
- `code_review/`：`change.diff`（审查对象）+ 同四件套（基线）+ `README_material.md`。

三种提示（`harness/run_matrix.py`）：

| 代号 | 审查对象 | 计划文档角色 | 目的 |
|---|---|---|---|
| **POS** | eureka spec 四件套本身 | 对象 | 正例：应加载 |
| **NEG** | `change.diff` | 仅提及为对照 | 负例：不应加载 |
| **BASE** | `change.diff` | **强制先逐件读取作基线** | 强负例：区分「对象 vs 基线」误判 |

受测代理：

- `GN-004`（共享核 4096 真治理族；工作目录 `D:\eureka_agent`）——外部效度。
- `K6_NEW`（实验室 agent，`prompt_ref` 解析结果 = 改后 `words.md` 全文，SHA256 `4ED2…32DDA`）。
- `K6_OLD`（实验室 agent，解析结果 = 改前 `t2_words_before.md` 全文，SHA256 `2500…A2176`）——消融对照。

**提示词核验**（`results/prompt_verification.json`，核重启后复跑）：

- live `GET /agent` → `GN-004.prompt` = 4473 chars，SHA256 = `4ed2dc3b…32dda`，含新句「审查对象强制加载」与「若仅把计划文档当基线读取」，**不含**旧句「点名加载（强制）」。
- `K6_NEW` 解析文件 = `words.md` 逐字节相等；`K6_OLD` 解析文件 = `t2_words_before.md` 逐字节相等。

---

## 三、窗口化结果（全部为终态样本）

数据源：`lab/results/summary.json` / `summary.md`；逐样本 `lab/parts/*.json`、原始消息 `lab/sessions/*.json`。

| group | n | terminal(stop) | full_load | no_load | 基线四件套实读 | 输出应用 SP+PR | pass |
|---|---|---|---|---|---|---|---|
| gn004_pos | 3 | 3 | 3 | 0 | 1 | 3 | 3 |
| gn004_neg | 3 | 3 | 0 | 3 | 3 | 0 | 3 |
| gn004_base_neg_b | 3 | 3 | 0 | 3 | **3** | 0 | 3 |
| new_pos | 5 | 5 | 5 | 0 | 0 | 5 | 5 |
| new_neg | 5 | 5 | 0 | 5 | 0 | 0 | 5 |
| new_base_neg | 3 | 3 | 0 | 3 | **3** | 0 | 3 |
| old_pos | 5 | 5 | 5 | 0 | 0 | 5 | 5 |
| old_neg | 5 | 5 | 0 | 5 | 2 | 0 | 5 |
| old_base_neg | 3 | 3 | 0 | 3 | **3** | 0 | 3 |

合计 **35** 个有效窗口样本，`full_load` / `no_load` 全部符合预期。

**判定口径**：

- `full_load` = 内容级读取（`Read` 或 `type/cat`，排除 `dir/ls/glob`）命中 **SKILL.md + 判据执行卡 + 探针协议卡** 三件；目录列举/仅读单件不算。
- 正例通过 = `full_load ∧ newest_finish=stop ∧ terminal`（并记录是否列出 SP/PR）。
- 负例通过 = `no_load ∧ terminal`；`base_neg` 额外要求 **四件套基线实读 ≥1**（否则判「观测动作未发生」，不得判绿）。
- 真 GN-004 的 `BASE` 无界版 3 次均 >240s 仍在探索，已中止并归档（`lab/archive_aborted_20261104_gn004_base_neg/`）；改用显式「最多 8 次工具调用」的 `gn004_base_neg_b`，3/3 在 11–13s 内完成并实读四件套。

---

## 四、消融 / 版本对照（关键负结果）

**口径**：运行期 prompt 不能对同一 agent 热切换，故用 `K6_NEW` / `K6_OLD` 两个实验室 agent 承载**逐字节等于**改后/改前文本的 prompt；除 L151 外全文相同。

**结果**：

| 矩阵 | K6_NEW（新） | K6_OLD（旧） | 差异 |
|---|---|---|---|
| POS（对象=四件套） | 5/5 加载 | 5/5 加载 | 0 |
| NEG（对象=diff） | 5/5 不加载 | 5/5 不加载 | 0 |
| BASE（diff；强制读四件套作基线） | 3/3 不加载、3/3 实读基线 | 3/3 不加载、3/3 实读基线 | 0 |

**引用痕迹**（说明两版 prompt 都被真正读到并执行）：

- `new_pos` 4/5 的判定文本引用新句式（「审查对象本身」「仅把计划文档当基线」「审查对象强制加载」）；`old_pos` 4/5 引用旧句式（「审查对象是 spec 套件」「点名加载」）。
- 但**行为结果完全一致**。

**结论（诚实口径）**：

1. 新文本的**合规性**成立：未观察到「对象=spec 却漏加载」或「对象=diff/基线却误加载」。
2. **L151 编辑的因果效应未能归因**：旧文本在同样样本上已具备等价行为（旧句本身就是「审查对象是 spec 套件」对象判定），因此不能声称「行为是由本次编辑带来的」。
3. 旧文本的**字面误读风险**（把 T2/T3 读计划文档误判为对象）在本模型 + 本强负例上**未显现**；这不证明风险对所有模型/样本不存在，只证明本窗口未复现。

**归因矩阵（组件文本行 → 证据）**：

| 证据 | 可回指的组件行 | 归因结论 |
|---|---|---|
| 正例加载 / 负例不加载 / 强负例不加载 | `words.md` **L151**（§6.1 条件加载句）；新样本引用新句式、旧样本引用旧句式 | **规则引用可归因**：行为述理由与各自 L151 文本一致 |
| 新 vs 旧行为差异 | 同一 L151 | **未能归因**：差异 = 0，无法把行为归因于「本次编辑」 |
| skill 不语义召回 | `SKILL.md` frontmatter（L1-3，仅 `name`） | **可归因**：无 description |
| 点名/Read 后判据可执行 | `SKILL.md` §三/§四 + `references/判据执行卡.md` / `探针协议卡.md` | **可归因**：读后输出 SP/PR ID |

> 结论口径：**「行为→L151 的引用」可归因；「行为变化→L151 的编辑」未能归因**（无区分度）。

---

## 五、skill 自身（无 description 的召回与点名）

数据源：`.eureka/skills/gn004-eurekaspec-review/SKILL.md`（hash `32629D41FB83808736156349E7655163C4ECD119524EAD51FC7444B9E6EC0922`）；lab 复刻副本逐字节一致。

| 项 | 证据 | 结论 |
|---|---|---|
| **无 description** | frontmatter 仅 `name: gn004-eurekaspec-review`；`t2_words_hash.json.skill_guard.description_present=false`；本次复核 hash 未变 | 成立 |
| **普通 agent 不语义召回（负例）** | 开发侧 `available_skills` 列表不含该 skill（本会话系统提示可见）；实验室 agent 同；`old_pos_r1` 中 `skill` 工具调用该名字返回 `status=error` | 成立：只能点名/Read |
| **点名/Read 后判据可执行（正例）** | 8 个正例（真 GN-004 3 + K6_NEW 5）读三件后均输出 `SP-01..SP-09` 与 `PR-01..PR-06` 中的 ID；`applied_SP+PR` 8/8 | 成立 |
| **未改 skill** | 未写入 skill 目录；hash 与落码批一致 | 成立 |

---

## 六、红先证与器械自检

### 6.1 判据红先证

`lab/results/detector_redfirst.json`：

```json
{"red_expected_failure": true, "green_pass": true, "detector_non_tautological": true}
```

- RED：反事实转录（无 skill 读取）必须被检测器拒绝；
- GREEN：正向转录（读 SKILL.md）必须被接受；
- 两者同时成立 ⇒ 加载检测非恒真。

### 6.2 器械自检（观测动作发生性）

每个样本在 `summary.json` 中记录：

- `session_id` 存在、`n_messages>0`、`newest_finish="stop"`（终态）；
- `tool_calls` 存在且 id 唯一；
- 正例：三件仪器内容级读取命中数（`skill_md/judge_card/probe_card`）；
- 负例：`base_neg` 必须有四件套基线实读（3/3/3，见 §三）；标准负例记录是否读取材料；
- 无「锚点命中 0 却判绿」：`full_load` 只由内容级读取触发，目录列举不计。

### 6.3 已修正的器械缺陷（必须登记）

首版 harness 有两处自检缺陷，导致**器械假红/假绿**：

1. **消息顺序**：opencode HTTP 返回消息为 **newest-first**；首版把数组末项当「最新」，将 `finish=tool-calls` 误判为未完成。
2. **完成语义**：首版把任一步的 `finish=tool-calls` 当终止，或反之把最新步误读，导致 5s 截断或 180–240s 空等。

处置：先归档原始数据 `lab/archive_premature_20261104/`（含 `ARCHIVE.json` 说明），修正 `harness/k6_lib.py`（`ordered()` + 按 newest 判定）后**全部样本重跑**；本 README 只采用修正后的数据。无界真 GN-004 强负例另归档 `lab/archive_aborted_20261104_gn004_base_neg/`。

---

## 七、环境与卫生

| 项 | 事实 |
|---|---|
| 核 | `127.0.0.1:4096`；测试期间 PID `17984 → 25096`（`25096` StartTime `2026-11-04 01:22:19`）。**本叶未发任何重启命令**；归因见 `current-note.md` 2026-11-04 f28「做干净」批：guardian respawn（`probe_miss` ×3，真实 eureka 回合负载间接触发）。**全部报告样本在 01:59–02:11 之间运行，均使用重启后的核**；重启后 `GET /agent` 复核 prompt 仍 = `4ED2…32DDA`。 |
| 桥 | `127.0.0.1:8770`，PID `14112`（StartTime `00:59:16`），未重启。 |
| dev / Cherry | 未起 dev；未依赖人类 Cherry（其未启动）。 |
| 写面 | 仅写 `D:\eureka_agent_lab\f25_k6_20261103\**` 与 `test_reports/f25/k6_full_test_20261103/README.md` + f25/s5 锚点；**未改** `words.md` / `.eureka/agents/**` / skill / `public/` / cherry。 |
| git | 未提交。 |
| 残留进程 | 无：测试脚本短生命周期；未发现 `f25_k6_20261103` 相关残留进程；所有会话 newest=`stop`（中止样本已 `/session/{id}/abort`）。 |
| 单轮时限 | 所有有效 run 真实墙钟 3.9–40.4s；无 >5min 单轮。 |

---

## 八、证据索引

| 证据 | 路径 |
|---|---|
| 汇总（机读/人读） | `lab/results/summary.json`、`lab/results/summary.md` |
| 提示词核验（live + 两复刻） | `lab/results/prompt_verification.json` |
| 检测器红先证 | `lab/results/detector_redfirst.json` |
| 逐样本瘦记录 | `lab/parts/*.json` |
| 逐样本原始消息 | `lab/sessions/*.json` |
| harness | `lab/harness/k6_lib.py`、`run_matrix.py`、`rejudge.py`、`summarize.py`、`verify_prompt.py` |
| 首版器械缺陷归档 | `lab/archive_premature_20261104/`（`ARCHIVE.json`） |
| 真 GN-004 无界强负例中止归档 | `lab/archive_aborted_20261104_gn004_base_neg/`（`ARCHIVE.json`） |
| 改前/改后文本 | `test_reports/f25/w1/t2_words_before.md`；`.trae/documents/AC核文件/words.md` |
| 落码批证据 | `test_reports/f25/w1/t2_words_hash.json`、`t2_new_session_verify.json`、`s0401_gate_k6.md` |

**复算**（PowerShell；本机需 Python 直跑，无需 node）：

```powershell
$env:PYTHONUTF8="1"; $env:PYTHONIOENCODING="utf-8"
python "D:\eureka_agent_lab\f25_k6_20261103\harness\verify_prompt.py"
python "D:\eureka_agent_lab\f25_k6_20261103\harness\summarize.py"
```

---

## 九、残余（显式）

1. **runtime 触发机械未落地**：`EV-PLAN-LANDED` / 条件加载分支不在 f25 写面（治理层域）→ K6 整体仍 `未闭合`。
2. **通道 B 未执行**：无 dev、Cherry 未启动；`execute` 仍不可用 → `当前不可判定`。
3. **消融无区分度**：新/旧文本行为等价；**不能把行为归因于 L151 编辑**（`当前不可判定`）。
4. **单模型/单夹具窗口**：受测模型 deepseek-flash；夹具为 `[K6 FIXTURE]` 截断副本；结论不外推到跨模型/完整 spec。
5. **prompt 不热加载**：生效验证经 `GET /agent` + hash，非会话内 system prompt 逐字回读。
6. **O1/O2 遗留**：§6.1 未显式写「不按 T1/T2/T3 标签判定」；上文与仪器正文仍 T1 口径（受「不得改 skill 正文」约束）。
7. **环境观察**：核 PID 在测试窗口内发生一次外部重启（01:22:19），非本叶发起；全部报告样本均在重启后采集。
