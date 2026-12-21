# F41 MDLT 加速套件 —— 证据面（checklist.md）

> **锚点**：任务四锚之证据面（判据→证据映射 / 闭合信号 / 检查点 / 硬闸门 / 停手条件）。
> **层级**：开发侧支线。
> **状态**：**已冻结**（v1.0.0，2026-11-19 人类 `[V]` 批准 CP0）；证据待采。

---

## 一、闭合判据 → 工作包 → 独立证据映射（双向覆盖）

| # | 判据（来自 `spec.md §三`） | 承载工作包 | 独立证据（必须可独立读取） | 核对方式 |
|---|---|---|---|---|
| FC1 | 计量字段产出且 3 案可读、旧案不破 | WP-0.1 | 3 个 run 的 `summary.json` + `phases.jsonl`；`--self-test` 输出 | `python test_entry_adapter.py --self-test`（16 id）；逐个 run 读 JSON 验键 |
| FC2 | `rc` 与四值分列；冲突 → `UNDECIDABLE`；不写产品 FAIL | WP-0.2 | 冲突案 `result.json` + `time_wall.json` + 自测输出 | 构造「`rc=0` + `result.json:BLOCKED`」案；断言 `case_verdict=BLOCKED`、`verdict_conflict=true`、`adapter_status≠PASS` 时整体 `UNDECIDABLE` |
| FC3 | 三函数各含契约测试 + 红先证负例 | WP-1.1 | 测试输出（正/负两跑） | 跑 `test_mdlt_lib.py`；人为破坏断言 → 必红 |
| FC4 | runbook manifest 可解析；四阶段三件套齐；主题映射覆盖 100% | WP-1.2 | runbook 文本 + 映射表 + 覆盖率脚本输出 | 解析 manifest；逐阶段查三件套；跑覆盖率脚本（未映射项须带理由）。**分母（MDLT 相关条目数）未冻结前，覆盖率判据为 `当前不可判定`（U9）** |
| FC5 | skill ≤1 页；62 evals：正 31/31、负 0/31；红先证 | WP-1.3 | `evals.json` / `grading.json` / `benchmark.json` | 跑 `acp-skill-creator-6-1` 评估流程；核对计数；红侧：改坏 description 后重跑 |
| FC6 | `rules-MDLT.md` ≤120 行且 ≤8KB、七节齐；无双源 | WP-1.4 | 行数/字节输出 + 双源 grep 结果 | `(Get-Content rules-MDLT.md).Count`；`(Get-Item).Length`；对 `AGENTS.md §4.13` grep **已枚举关键词集**：`120s`／`6GB`／`warn`／`hard`／`phase`／`recipe`／`证据目录`／`四值`／`runbook`（命中须为 0，任何一处命中即判双源）。**口径澄清（2026-11-20 人类批准确认文本时成立）**：关键词集意在捕获**细则双写**；`references/runbook.md`、`recipes.yaml`、`manifests/<recipe_id>.md` 等**路径名**出现在指针段不构成双源，`recipe`／`runbook` 允许出现在路径中 |
| FC7 | 闸门生效；S14–S17 红先证；S1–S13 不退；自测 <60s | WP-2.1 | `--self-test` 全量输出（含 S14–S17） | 逐 id 断言；总墙取 `time_wall` 实测 |
| FC8 | warn 期命中率 ≥95%、阶段齐全 100%、账本可读 | WP-2.2 | 采纳账本 + 对账脚本输出 | 复算命中率与齐全率；抽查 ≥5 案 |
| FC9 | hard 下缺材料一律 `BLOCKED`，逃逸 0 | WP-2.3 | 抽样清单 + 全量 grep | 对账本全量 grep「应有 manifest 而 PASS」= 0 |
| FC10 | `§4.16` 与 D-4 一致；旧文归档 | WP-2.5 | 改后条文 + 归档路径 + diff | 读条文字面；归档文件存在性；diff 可复核 |
| FC11 | 并行：资源门 + 串行启动 + 配对 + 非劣 ≥ −5pp + 归因 | WP-2.4 | 配对账本 + 资源快照 + 归因样本 | 跑 `test_reports/f41/adoption/noninf.py`（配对 bootstrap 差值置信下界；脚本随 G-D-03 落）；核对 offset 登记；核/桥按 session ID 对账。**脚本未落 → `当前不可判定`，不得判绿** |
| FC12 | 手册索引/映射/归档；原文保留；重复型月净增 0 | WP-3.1 | 索引文件 + 归档区 + 净增复算 | `python` 统计唯一 B-ID 数（须仍为 110）＋ `test_reports/f41/manual/net_add.py` 月度条目差；原文抽样比对。**脚本未落 → `当前不可判定`** |

**双向覆盖核对**：12 条判据 ↔ 12 个工作包，一一对应，无漏（每 WP 至少 1 判据）、无余（无判据不挂 WP）。
**禁止**：以「计划已写」「自述已完成」「GN-004 已看」替代上述证据。

---

## 二、逐工作包闭合信号（三值）

| 工作包 | 闭合信号（必须可机判或可复算） | 三值 | 证据路径 |
|---|---|---|---|
| WP-0.1 | 3 案均含 6 个新键；16 自测 id 全绿 | 未闭合 | `test_reports/f41/adapter/**` |
| WP-0.2 | 冲突案产出 `UNDECIDABLE(verdict_conflict)`；无「BLOCKED→FAIL」样本 | 未闭合 | 同上 |
| WP-1.1 | 3 函数测试全绿；每函数 ≥1 负例在破坏后必红 | 未闭合 | `test_reports/f41/lib/**` |
| WP-1.2 | manifest 解析成功；P0–P3 各三件套齐；覆盖率 100% 或带理由 | 未闭合 | `skills/mdlt-machinery/references/**` |
| WP-1.3 | 正 31/31、负误触发 0/31；文件 ≤1 页当量 | 未闭合 | `skills/mdlt-machinery/evals/**` |
| WP-1.4 | ≤120 行、≤8KB、七节；§4.13 细则 grep = 0 | 未闭合 | `.opencode/rules/rules-MDLT.md` |
| WP-2.1 | S14–S17 四用例全绿且各自可红；16 旧 id 不退；总墙 <60s | 未闭合 | `test_reports/f41/adapter/**` |
| WP-2.2 | 命中率 ≥95%；齐全率 100%；账本字段齐 | 未闭合 | `test_reports/f41/adoption/**` |
| WP-2.3 | 逃逸 = 0；缺材料案 ≥3 例均 `BLOCKED` | 未闭合 | 同上 |
| WP-2.4 | 下界 ≥ −5pp；配对样本量达预注册；归因 100% | 未闭合 | 同上 |
| WP-2.5 | 条文与 D-4 一致；归档存在 | 未闭合 | `AGENTS.md` + 归档 |
| WP-3.1 | B-ID 唯一数 = 110；索引全覆盖；净增 0 | 未闭合 | 手册追加区 |

### 二-附、执行期三值（2026-11-20 实测；上表为冻结时预留口径，保留不改）

| 工作包 | 实测三值 | 关键证据 |
|---|---|---|
| WP-0.1 | **已闭合** | 3 真实 run 六字段；`GREEN_verify.log` 9/9；S18 |
| WP-0.2 | **已闭合** | `RED_verify.log` 5/5；S19（rc=0+BLOCKED→UNDECIDABLE）/S20 |
| WP-1.1 | **已闭合** | 22 用例 22 绿/22 红；真实 `agent_api.pass=true` |
| WP-1.2 | **已闭合** | runbook v1.2.0/239 行；K=37 / mapped 37 / 1.0 |
| WP-1.3 | **已闭合** | 62 evals 31/31、0/31；M1/M2 双向红证 |
| WP-1.4 | **已闭合** | 77 行 / 8,130 B / 7 节；§4.13 双源 9/9 = 0 |
| WP-2.1 | **已闭合** | 26 自测 id 全绿；S14–S17 各自可红 |
| WP-2.2 | **已闭合（抽样口径）** | 5/5 命中、P0–P3 齐全 100%；降级已登记 |
| WP-2.3 | **已闭合（结构闸门口径）** | 3 案 BLOCKED、未 spawn；逃逸 = 0 |
| WP-2.4 | **已闭合（预注册 v2 口径）** | 强制 off→on 差分（9/10 案有差分）；`n=5`；`lower_bound=0.0pp ≥ −5pp`；`degenerate=false`；绝对 8/10 PASS；P5-A `BLOCKED(resource)` 已披露 |
| WP-2.5 | **已闭合** | §4.16 第 1/2 条改写 + 旧文逐字归档 |
| WP-3.1 | **已闭合（登记层）** | 110/110 索引；3 条 deprecated 登记；净增 0（同日基线） |
| U8（附带） | **已闭合** | `check_independent_set.py` T0/T1/T2/T6 宽度 2/2/2/2 |

---

## 三、检查点

| 检查点 | 判据 | 状态 |
|---|---|---|
| CP0 · 规划门 | 四锚齐 + 自检视图逐条过 + 人类 `[V]`（L2 唯一闸门）；**开发侧 `.trae/specs/` → Homura 固定 = N/A** | **已闭合**（2026-11-19 人类批 CP0） |
| CP1 · 计量门 | FC1 + FC2 全绿；适配器 16 id 不退 | **已闭合**（16 旧 id 不退 + S18–S20） |
| CP2 · 预制件门 | FC3 + FC4 + FC5 + FC6 全绿；无双源 | **已闭合**（22 用例 / K=37 / 62 evals / 9 词 0 命中） |
| CP3 · 闸门门 | FC7 全绿；S14–S17 可红 | **已闭合**（26 id 全绿；S14–S17 逐例红证） |
| CP4 · 采纳门 | FC8 + FC9 全绿；逃逸 0 | **已闭合（口径内）**：WP-2.2 抽样 5/5、WP-2.3 3 案 BLOCKED、逃逸 0；**2 周窗降级已登记** |
| CP5 · 吞吐门 | FC10 + FC11 + FC12 全绿；归因 100% | **已闭合**：FC10 ✅、FC12 ✅（登记层）、FC11 ✅（v2 口径：强制差分、n=5、下界 0.0pp、归因 100%、会话互不串） |

---

## 四、重开条件

| 触发 | 动作 |
|---|---|
| 适配器自测 16 id 任一变红且非本支线引入 | 停 T3+，先修回归 |
| `rules-MDLT.md` 超 8KB 或与 §4.13 双源 | 回 T2，重写收敛 |
| 62 evals 未达标 | 回 T2，重写 description 并重跑 |
| offset 71 撞号 / 资源门不过 | 重排 T4–T6，换槽或延后 |
| `acp-skill-creator-6-1` 不可用 | 停 G-B-03；其余照排 |
| 出现需改 `public/` 的需求 | 全停，走 s0601 |
| 人类改变 D-4 / D-5 | 重排 G-C 相关点与 `§4.16` 文本 |

---

## 五、对照物清单（独立审查必备输入）

1. `spec.md` / `topology.md` / `tasks.md` / `checklist.md` / `note.md` 全文（独立读取，不得只收摘要）。
2. 指导文档 v2：`.trae/documents/20261119_模块0_MDLT加速套件指导.md`。
3. 适配器原文：`test_reports/_harness/test_entry_adapter.py`（2,182 行）与 `README.md`。
4. 手册实测基线：`工艺锚点族/10_机器活测与对账手册.md`（188,264 字符 / 110 个 B-ID）。
5. 资源事实：`OFFSET_REGISTRY.md`、`test_reports/runtime_ports*.json`。
6. 本支线变更档：`.trae/documents/` 下 `2026xxxx_模块0_*.md`。

---

## 六、双通道测试要点

| 通道 | 要点 |
|---|---|
| A（过饱和机械化） | 适配器自测 16→20 id；lib 契约 + 红先证；runbook 结构与覆盖率断言；rules 体量闸门；62 evals |
| B（机械活测 MDLT） | 真实 dev 实例注入为主线：runbook 预演 ≥1 案、闸门拦截 ≥2 案、warn 观察 ≥5 案、hard 拦截 ≥3 案、并行配对案 |
| 器械自检 | reload 类验 `timeOrigin` 变化；DOM 类验锚点命中 >0；注入类验核侧可检索；进程类验 PID/端口 owner 一致 |
| 红先证 | 每条新判据先证明「能红」（反事实断言必失败），再判绿 |
| 禁止 | `needle>0` 单判据判绿；核 API 旁证当 MDLT；`rc` 当四值；固定长等待；按名杀进程 |

**审查密度声明（SP-09）**：本支线定档 L2，涉**核心资产改动**（`AGENTS.md`）+ **常驻规则新增** + **唯一测试入口改造**，漂移风险高 → GN-004 观察建议 **≥2 次**：① 四锚落盘后（结构完备性）；② 切 `hard` 前（逃逸与证据链）。其余检查点用 owner 自检 + 组 lead 验收，**不逐点加审**（避免越配）。GN-004 反馈仅作输入，不作闭合前提。

---

## 七、交付前校验清单

- [ ] 四锚五件齐、标题与元信息完整、三值逐点标注
- [ ] FC1–FC12 每条有可独立读取的证据路径与复算方式
- [ ] `tasks.md` 台账 `actual agent id` 与实际拉起一致（逐字 `task_id`）
- [ ] `checklist.md` 双向覆盖核对通过（无漏无余）
- [ ] `topology.md` 假设分「已验证 / 推断」，推断项未被用于合并或拆分
- [ ] 变更档已落 `.trae/documents/`，命名符合 `YYYYMMDD_模块N_*.md`
- [ ] 人类 `[V]` 已取（L2 唯一闸门）；GN-004 观察（如有）无硬阻断
- [ ] `current-note.md` 由主线程 G2 同步（本支线不直接写）

---

## 八、证据落点

| 判据 / 工作包 | 主落点（证据文件） | 第二落点（台账 / note） |
|---|---|---|
| FC1 / FC2 / FC7 | `test_reports/f41/adapter/**` | `tasks.md` 台账 + `note.md` |
| FC3 | `test_reports/f41/lib/**` | `tasks.md` 台账 |
| FC4 | `skills/mdlt-machinery/references/**` | `note.md` |
| FC5 | `skills/mdlt-machinery/evals/**` | `test_reports/f41/skill_eval/**` |
| FC6 / FC10 | `.opencode/rules/rules-MDLT.md`、`AGENTS.md` | `.trae/documents/` 变更档 |
| FC8 / FC9 / FC11 | `test_reports/f41/adoption/**` | `OFFSET_REGISTRY.md` |
| FC12 | 手册追加区 | `note.md` |

---

## 九、硬闸门（任一不满足 = 不得进入下一步）

### H-GATE-1：实现前

- [ ] 四锚五件齐且自检视图（SP-01~SP-09）逐条自查完成
- [ ] 人类 `[V]` 已取（CP0）
- [ ] `§4.13` / `§4.16` 改动的**具体文本**已获人类确认（V1 / V2）
- [ ] `acp-skill-creator-6-1` 可用；`deepseekapi.md` 可读且 `modelid: deepseek-flash`
- [ ] `avail ≥ 6144MB`

### H-GATE-2：T0 交付后（组 lead 验收）

- [ ] `--self-test` 16 id 全绿
- [ ] 3 案新字段可读；旧案零行为变化
- [ ] 冲突案产出 `UNDECIDABLE(verdict_conflict)`
- [ ] **FC10 已绿**：`§4.16` 条文与 D-4 一致、旧文已归档（WP-2.4 的前置门）

### H-GATE-3：T2 交付后

- [ ] `rules-MDLT.md` ≤120 行且 ≤8KB
- [ ] `§4.13` 细则 grep = 0（无双源）
- [ ] 62 evals：正 31/31、负 0/31；红先证成立

### H-GATE-4：T3 交付后

- [ ] S14–S17 全绿且各自可红
- [ ] S1–S13（16 id）不退
- [ ] 自测总墙 <60s

### H-GATE-5：切 `hard` / 终审前

- [ ] 人类 `[V]`（V3）
- [ ] 逃逸样本 = 0
- [ ] **不得写「已闭合」**——闭合由人类裁决

---

## 十、停手条件（任一命中 = 立即停手）

1. `avail < 6144MB` 或本进程 RSS >1GB（2048 例外仅限已获批的重载运行器）。
2. 任一墙被删除、被绕过、或被外部 timeout 替代。
3. `BLOCKED` / `UNDECIDABLE` 被写成产品绿或产品红。
4. `§4.13` 与 `rules-MDLT.md` 同时含细则（双源）。
5. skill 未经 `acp-skill-creator-6-1` 即产出。
6. 密钥被打印、被写入证据文件、或被复制到其他路径。
7. 证据目录出现跨 run 覆盖。
8. 需要修改 `public/`、`.eureka/**`、`.opencode/rules/rules-0`~`rules-8`。
9. 出现按进程名 / 端口模糊杀进程。
10. 出现无归因并发（共享核/桥案件无法按 session ID 对账）。

> 停手动作：保留 partial 证据 → 不重试同一做法 → 返回闸门包（证据 + 选项 + 待决问题 + 当前产物路径）→ 上级裁决。

---

## 十一、G2（全局锚点同步）

**G2 = 已完成（五次同步）**：11-19 规划态 → 11-20 执行态（10/12）→ 11-21 终态（12/12）→ 11-23 现状对齐（装置 v1.4.1 / registry 13 条 / 核桥当时未运行）→ **11-24 任务闭合（人类签收 + 治理锚点 `F41-MDLT-STATE-20261123-03`，Homura `ses_65mualtfevn7xqxhtch4izxq`）**。GN-004 #3 判「锚点未随结果更新」= HARD-1，本行即其整改记录。`note.md` 不替代 `current-note.md`。

---

## 十二、交接（三段，强制）

**(1) 工程过程**：判据→证据映射 → 逐 WP 闭合信号 → 检查点 → 重开条件 → 对照物 → 双通道要点 → 硬闸门 → 停手条件 → GN-004 后补项 → 冻结 → 执行期实测回填（二-附）→ GN-004 #2（6 HARD）→ HARD-3/4 整改 + S 类清理。

**(2) 交接状态**：CP0–CP5 **全部闭合**（CP4 抽样口径 / CP5 预注册 v2 口径，均已在案）。证据落点见 §八；残余见 `RESIDUALS.md` 与 `note.md ⑤`。锚点三值 = **已闭合（规划）**；**任务三值 = 已闭合**（人类 2026-11-24 签收）。

**(3) 最终结果**：12 条判据中 **12 条闭合**——其中 **FC4/FC8/FC9/FC12 为口径内闭合**（K=37 分母、5 案抽样、hard=runner 默认、登记层归档），**FC11 为预注册 v2 口径闭合**（强制差分、n=5、下界 0.0pp、`degenerate=false`、绝对 8/10）。GN-004 三次观察：**#1 无 HARD / #2 6 HARD（全部处置）/ #3 2 HARD（HARD-1 状态同步、HARD-2 预注册对齐，均整改）**。**不宣称「MDLT 体系升级完成」**：核健康根修（2s→卡死）仍待专项。
