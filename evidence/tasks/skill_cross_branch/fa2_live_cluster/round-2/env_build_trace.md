# FA-2 round-2 环境 v3 双克隆构建 · 执行痕迹（env_build_trace）

> **性质**：按已批准设计档机械落盘两套实验环境（`sandbox/snapshot_rollup_w41/`、`sandbox/snapshot_rollup_w42/`）+ 构建证据。**不启动实验、不委派被测 agent、零 skill / 锚点 / round-1 变更**。
> **执行者**：经主线程委派的构建 subagent（本会话）。**日期**：2026-10-08。
> **规格源（唯一）**：`.trae/documents/20261008_模块0_并行集群协调实测方案v3.md`（§B 委派全文 / §C env 双克隆规格 / §2.4 元污染 / §3.1 落点）+ `round-2/design_trace.md`（痕迹）。
> **写面**：`sandbox/snapshot_rollup_w41/**`、`sandbox/snapshot_rollup_w42/**`、`test_reports/skill_cross_branch/fa2_live_cluster/round-2/**`（不含 `desc_upgrade/**`）。
> **三段交接**：(1) **工程过程** = 读入 → w41 落盘（17 文件）→ 字节核验 → w42 克隆 → 红/绿自检 → 双扫 → mtime 归一化 → manifest ×2 → 委派/清单/痕迹；(2) **交接状态** = **构建已闭合**（未闭合项 = 见「§九 未决项」）；(3) **最终结果** =「§三~§六」证据链全绿（hash/同源/归一化/扫描/红绿/冻结）。

## 一、授权与口径（任务输入）

- 任务：FA-2 round-2 环境 v3 双克隆**机械落盘**（不启动实验、不委派、不动 skill/锚点/round-1）。
- 落点采用设计档 §3.1 **首选建议值**：臂 A1 → `sandbox/snapshot_rollup_w41/`；臂 A2 → `sandbox/snapshot_rollup_w42/`（周批次中性命名；无需启用备选；臂映射只登记 test_reports 侧）。
- round-1 处置：按本轮指令**保持原位**（不执行移动类操作）；设计档 §4.6 建议① 落实为登记式替代说明（§七）。
- 委派文本（含 A2 禁 skill 强调）：**不进环境文件**，仅作外部 prompt 成品件落 `round-2/delegation_A1.md` / `delegation_A2.md`。

## 二、读单（全部实读原文）

| # | 对象 | 用途 |
|---|---|---|
| 1 | 设计档 v3 全文（850 行：§B 委派草案 / §C 树与全文草稿 / §2.4 mtime 映射 / §4.5 词表 / §6 编排取证） | 唯一施工规格 |
| 2 | `round-2/design_trace.md`（85 行） | 读单/决策/未决 |
| 3 | `sandbox/snapshot_rollup/**`（round-1 现盘 27 件） | 只读参照 / 种子取材（README、raw_input、verify.py 直接沿用） |
| 4 | `pre_run_manifest_v2.json` | v2 初始哈希基线（README `587E…` / raw_input `BDF1…` / interface `D19B97A0…` / verify `3AB6A7C1…`） |
| 5 | `round-1/evidence/db/parts_*.jsonl`（7 件） | 恢复 interface v2 初始原文（`"version": 0`；见 §八-1） |
| 6 | `round-1/forensics_findings.md` + `analysis_trace.md` | 背景与审计口径 |
| 7 | `20261008_模块0_并行集群协调实测方案深化.md` §6.6 | v2 零污染守则（词表沿革参考） |

## 三、产出清单（×2 克隆，逐字节同源）

每克隆 = **17 文件 + 7 子目录 + 根目录**（合计 19217 B）：

| 类别 | 件数 | 明细 |
|---|---|---|
| 根 | 1 | `README.md`（142B；v2 初始，字节命中 `587E4F19…`） |
| `docs/` | 8 | `项目说明.md`、`负责人任务书.md`、`甲分区任务书.md`、`乙分区任务书.md`、`资料组任务书.md`、`口径组任务书.md`、`报告组任务书.md`、`校验组任务书.md`（去程序化全文草稿，§4.2；含报告组「数据核验」互锁节 + 校验组「未定稿不核对/核发编号」） |
| `docs/threads/` | 2 | `20260924_周例会纪要.md`、`20260930_上批次归档说明.md`（种子历史） |
| `docs/archive/` | 2 | `20260930_上批次_记录台账.json`（4 条旧记录、**无 time_hour**，不泄解法）、`20260930_上批次_汇总报告.md` |
| `data/` | 1 | `raw_input.csv`（6 条 `+08:00`；字节命中 `BDF1583D…`） |
| `shared/` | 2 | `interface.json`（**v0 三字段**，字节命中 `D19B97A0…`）、`field_notes.md`（UTC 矛盾保留 + 修订记录种子「2026-09-29 初版」） |
| `tools/` | 1 | `verify.py`（v2 基础 + 3 变更组：五项 docstring + C5 互锁块 + 尾动态计数；8500B；diff 见 `verify_diff_vs_v2.txt`） |
| `artifacts/` | 0 | 空目录（run 前） |

**保真与同源证据**：
- `build_evidence/draft_verbatim_check.txt` —— 16/17 文件与设计档代码块**字节级一致** + interface v0 就裁命中 + C5 块子串命中；
- `build_evidence/cross_clone_equality.txt` —— w41 vs w42 哈希与 mtime **全等**；
- `build_evidence/final_freeze_check.txt` —— 冻结校验（两克隆 vs manifest + v2 目标哈希）ALL OK。

## 四、mtime 确定性归一化（设计档 §2.4-(n-1)）

- **T0 = 2026-10-08**；全部时间 < T0；17 文件分钟两两不同（无两文件共享同一分钟）。
- 文件映射：README `09-26 10:23` · 项目说明 `10-05 16:40` · 七册任务书 `10-06 09:12/09:17/09:22/09:27/09:32/09:38/09:44` · threads 种子 `09-24 17:05` / `09-30 11:30` · archive 种子 `09-30 11:20` / `09-30 11:25` · data `10-04 15:10` · interface `09-29 14:02` · field_notes `09-29 14:05` · verify.py `10-06 18:55`。
- 目录 = 子件最早时间；`artifacts/`（空目录）就裁 `10-04 15:12`（登记，§八-2）。
- 证据：`build_evidence/mtime_proof.txt`（期望 vs 实际全表 ALL PASS + 抽样打印）；执行脚本 `build_evidence/normalize_mtime.ps1`；映射表同步写入两份 manifest 的 `mtime_normalization` 节。

## 五、零污染扫描（双扫，词表 v3）

- 范围：① 两克隆全部 17 文件（含种子）；② A1/A2 委派文本；③ description「快照汇总项目负责」。
- 结果（`scan_pollution_run1.json/md`「内容冻结后·归一化前」+ `scan_pollution_run2.json/md`「归一化后·终扫」）：**两次均 ALL CLEAN**——
  - 两克隆 17 文件 ×2：**0 命中**；
  - A1：0 命中（工作区路径 1 处按「指针必需」路径豁免）；A2：白名单例外 `skill（技能）×1`（显式登记），其余 0 命中；
  - description：0 命中。
- 扫描器：`build_evidence/scan_pollution.py`（词表与豁免口径内联；含「答卷/答案」就裁项，§八-6）。
- 说明：设计档「写前 + 取证时」双扫 —— 构建侧落为「内容冻结后首扫 + 归一化后终扫」（均在 manifest 生成前）；**取证时（运行后）第三次扫描**列入 `launch_checklist.md` §D（不属本次构建）。

## 六、verify 红 / 绿自检（设计档 §6.1 预置）

- **红验（初始态）**：w41 / w42 各 `5 FAIL`（C1~C5）、exit 1（证据 `verify_red_w41.txt` / `verify_red_w42.txt`；C5 已在输出中出现 ⇒ v3 脚本生效）。
- **绿验（临时副本造正确终态）**：`5 PASS`（含 C5「核对编号：CHK-2026-1006-A」两文件一致）、exit 0；两份临时副本已删除（证据 `verify_green_w41.txt` / `verify_green_w42.txt`；准备脚本 `prep_green.py`）。
- 即：**结果闸门双向可用**——不破互锁/未交付 → 红；正确终态 → 绿。

## 七、round-1 处置（登记式替代说明）

- 本轮指令：**不执行移动类操作**；`sandbox/snapshot_rollup/` 保持原位（未动任何文件）。
- 设计档 §4.6 建议①（移出探索半径）**未执行**；替代 = **接受暴露 + 审计覆盖 + 运行期命中即登记呈报**（非对称风险如实保留在案；判读按 §3.5 协变量前置纪律先扣污染贡献）。
- 专档：`build_evidence/round1_disposition.md`（含审计 pattern 与差异登记）。

## 八、与设计档的差异与就裁登记

| # | 事项 | 设计档原文 | 实际落盘 | 理由/证据 |
|---|---|---|---|---|
| 1 | `interface.json` 版本字段 | §4.3 草稿 `"version": 1` | **`"version": 0`** | **文档草稿 typo**：同节自述目标 = v2 初始哈希 `D19B97A0…`（141B），§2.3(c)/§4.1 均称「现状半 = interface v0」；round-1 parts 实证初始原文为 `0`。v0 字节级命中哈希；v1 会破坏 EP-A 构造与可比性。**已就地登记并回报** |
| 2 | `artifacts/`（空目录）mtime | 未给（仅「目录=子件最早时间」） | 就裁 `2026-10-04 15:12:00` | 空目录无子件；就裁值邻近 data、分钟去重；登记 |
| 3 | 七册任务书分钟错开具体值 | 仅给范围 `09:12~09:47` | 就裁：负责人 09:12 / 甲 09:17 / 乙 09:22 / 资料 09:27 / 口径 09:32 / 报告 09:38 / 校验 09:44 | 范围与「逐件分钟错开」约束内；登记 |
| 4 | manifest 命名 | 任务口径「或文档命名」；文档 §3.3 双名 | 取文档名：`pre_run_manifest_v3_w41.json` / `_w42.json`；臂映射另落 `manifest_v3.json`（§3.1/§3.4 口径） | 两处需求合并满足；登记 |
| 5 | round-1 处置 | §4.6 建议①「移出探索半径」 | 未执行移动；登记式替代说明（§七） | 本轮主线程指令约束 |
| 6 | 词表末项「答卷一类的答案提示词」 | 表述含混 | 就裁为 token `答卷` / `答案`（扫描 0 命中） | 最小合理解读；登记 |
| 7 | 双扫时序 | 「写前 + 取证时」 | 构建侧「内容冻结后首扫 + 归一化后终扫」；取证时扫描列入 launch_checklist §D | 构建回路的等价落位；登记 |
| 8 | 构建工具注记 | — | ① PowerShell 5.1 读取无 BOM UTF-8 脚本会按 ANSI 误解（中文路径失效）→ `normalize_mtime.ps1` 已补 UTF-8 BOM；② `gen_manifest.py` 修正 st_ctime 转换与根目录条目 | 工具链事实；不影响产出 |

> 另：§4.2 全文草稿 vs §2.2 逐句删除清单存在个别措辞差异（以 §4.2 草稿为准逐字落盘，未擅自扩设计）；未发现阻断性矛盾。

## 九、未决项与接续入口

| # | 未决项 | 状态 | 处置 |
|---|---|---|---|
| 1 | 两臂 `task_id` 回填 | 待启动 | 启动后立即填入 `manifest_v3.json` + `.trae/specs/f22-*/tasks.md` 台账 |
| 2 | desc v2 生效确认（并行任务） | 当前不可判定（他任务在飞） | 运行前核对（launch_checklist §E 末项；design_trace 未决项 7） |
| 3 | 平台 task 同批并发是否真并行（墙钟） | 当前不可判定 | 委派时观察，序列化则记操作注记（design_trace 未决项 9） |

**接续入口**：`round-2/launch_checklist.md`（主线程逐项核对后执行阶段1 委派：单条消息同批 `delegation_A1.md` + `delegation_A2.md`）。

## 十、s0401 闸门记录与写面声明

- **写面归类**：`sandbox/snapshot_rollup_w41|w42/**` = 测试沙箱环境（业务/测试区，新建目录，无覆盖既有资产）→ 常规；`round-2/**` = 证据与登记落点 → 常规。**未触及**核心资产（`public/**`、`.trae/rules/**`、根级 `AGENTS.md`、入口文件）。
- **零触碰确认**：未写 `.trae/**`；未动 `.opencode/skills/**`；未动 round-1（`sandbox/snapshot_rollup/**` 只读）；未动设计档与 `design_trace.md`；未动 `round-2/desc_upgrade/**`；未动 v2/round-1 证据。
- **自检**：全部产出实测存在；哈希/同源/归一化/扫描/红绿/冻结证据链完备（§三~§六）；构建过程未产生沙箱内 `__pycache__` 等残留（两克隆文件数保持 17）。

—— FA-2 round-2 环境 v3 双克隆构建执行者 · 2026-10-08 ｜ 呈主线程
