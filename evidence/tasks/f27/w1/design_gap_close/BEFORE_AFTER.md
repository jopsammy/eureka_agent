# f27 · 判别式改写前后对账（Design 补齐批 · 2026-11-02）

> 目标：把「依赖未实现锚点」的判别式清零（**前 vs 后 = 0**），同时不删样例、不改母本、不改产品代码。
> 数据源：V1 = `test_reports/f27/r9/cp_v/CP_V_SAMPLES.json`（只读）；V2 = `CP_V_SAMPLES_V2.json`（本批新文件）。

---

## 一、总量对账

| 指标 | 前（V1 母本） | 后（V2） | 变化 | 说明 |
|---|---:|---:|---|---|
| 样例数 | 11 | 11 | 0 | 不删样例 |
| 帧数 | 46 | 46 | 0 | 帧原样保留（回放用） |
| 判别式载体 | 94 条 DOM checks | 126 条 criteria | +32 | V2 增加帧级/unit/计算值判据；不是删减 |
| red 断言 | 41 | 48 | +7 | 新增帧级/负向对照；旧 red 全部有 V2 对应 |
| 使用到的 distinct selector | 15 | 24 | +9 | 结构更细（节点/根/相位/场景/统计/usage） |
| **依赖未实现锚点的 occurrence** | **30** | **0** | **−30** | node-kind 26 + turn-visibility 1 + error-boundary 2 + REAL_FADE_IN 1 |
| **含未实现锚点依赖的样例** | **10/11**（GN-004 按主判别式记 8/11） | **0/11** | **−10** | 仅 S11 原本不依赖 DOM 主判据 |
| 产品代码改动文件数 | — | **0** | — | 纯材料改写；未写 `modules/**` / `cherry/**` |

### 1.1 30 个未实现依赖的分布（V1）

| 依赖 | occurrence | 涉及样例 |
|---|---:|---|
| `[data-r9-node-kind="real"]` | 15 | S1/S2/S3/S4/S5/S6/S7/S8/S9/S10 |
| `[data-r9-node-kind="root"]` | 7 | S1/S9/S10 |
| `[data-r9-node-kind="real"][data-r9-session-id="..."]` | 3 | S1/S2/S5/S7/S8（组合选择器） |
| `[data-r9-node-kind="real"][data-r9-turn-visibility="history"]` | 1 | S5 |
| `[data-r9-turn-visibility]`（独立计入） | 1 | S5 |
| `[data-r9-error-boundary]` | 2 | S4/S7 |
| `REAL_FADE_IN`（S2 `timing.realFadeIn`） | 1 | S2 |
| **合计** | **30** | — |

> 注：node-kind 的 26 次中，4 次与 session-id / turn-visibility 组合出现；按「未实现 token」计 occurrence 不重复计组合选择器里的 session-id（已实现）。

---

## 二、逐样例前后对照（摘要）

| 样例 | 前：未实现依赖 | 后：替代判据 | 后：可机判 |
|---|---|---|---:|
| S1 | node-kind real/root（4 处） | `data-cluster-solver` / `REAL_CHILD` / `entry-phase` / `pending-intents` | 是 |
| S2 | node-kind real（3 处）+ REAL_FADE_IN（1） | `REAL_CHILD`/`session-id` + 帧序 + rect + `getComputedStyle(opacity)` | 是（C15 预期红） |
| S3 | node-kind real（3 处） | `REAL_CHILD` + ghost 计数 + removal=timeout（MO） | 是 |
| S4 | node-kind real（3 处）+ error-boundary（1） | `REAL_CHILD` + `state=failed` + `action-error` + 面板存活 + removal=cancelled | 是 |
| S5 | node-kind real（4 处）+ turn-visibility（2 处） | 当前树 `REAL_CHILD`/`session-id` + 归档 `scene=archive`/`replay=true` | 是 |
| S6 | node-kind real（1 处） | `session-id`/`instance-id`/`usage-*` + UNIT planner/archive | 是 |
| S7 | node-kind real（3 处）+ error-boundary（1） | 节点 state/bucket/terminated + 统计 + `action-error` + 面板存活 + UNIT | 是 |
| S8 | node-kind real（4 处） | `intent-key` 身份 + `session-id` + 120ms 帧窗口 | 是 |
| S9 | node-kind root/real（3 处） | `entry-phase` + `REAL_CHILD` + `stat-total` + 治理 session id | 是 |
| S10 | node-kind root（2 处） | `entry-phase`/`root-phase` + 帧级 preparing 计数 | 是 |
| S11 | 无 node-kind；DOM ghost=0 单独无区分力 | UNIT guard 合法/非法/消费侧丢弃 + DOM 副证 | 是 |

---

## 三、改写后的未实现依赖 = 0（可复算）

```powershell
python "D:\eureka_agent\test_reports\f27\w1\design_gap_close\run_probe.py"
# V2-GREEN-02：no V2 selector/assertion depends on unimplemented anchors / REAL_FADE_IN → pass
# V2-RED-01：注入 node-kind → AssertionError（证明该扫描能红）
```

- `probe_output.json.v2_summary.unimplemented_anchor_deps_before = 30`
- `probe_output.json.v2_summary.unimplemented_anchor_deps_after = 0`
- `V2-GREEN-02` 扫描范围 = 所有 criteria 的 `selector` + `assertion` + 所有 red 的 `assertion`；**不含** `code_ref` / `note`（解释性文本允许提旧名）。

> **口径声明（P1-4，2026-11-02 复审修正批）**：**`before=30` 为人工分解（§1.1 的 15+7+3+1+1+2+1），不是脚本复算**；`build_v2.py` 已把该字段标注 `..._basis = manual decomposition`，并额外给出 V1 母本 JSON 的**原始 token 出现次数**（`data-r9-node-kind=33` / `turn-visibility=2` / `error-boundary=2` / `REAL_FADE_IN=0`，合计 37）——两者口径不同，不得互相当作反证。
> **`after=0` 由 `run_probe.py` 独立佐证**：`V2-GREEN-02` 覆盖 `selector` / `assertion` / `red assertion` 三类字段，**不覆盖** `desc` / `anchors_used`（这两个字段允许解释性提旧名）；`V2-RED-01` 注入旧锚点证明该扫描能红。

---

## 四、母本与产品代码未被改动

| 对象 | 证据 |
|---|---|
| `test_reports/f27/r9/cp_v/CP_V_SAMPLES.json` | 本批只 `json.load` 读取；V2 写新文件；未 open(...,'w') 该路径 |
| `modules/模块12_集群树可视化/src/**` | 未写入；6 个关键文件 SHA256 见 `SELFCHECK.md §六` |
| `cherry-studio-v1.9/src/renderer/src/pages/agents/components/ClusterTreeTrigger.tsx` | 未写入；SHA256 见 `SELFCHECK.md §六` |
| git | 未执行任何写操作；`git diff --stat`（上述路径）为空 |

---

## 五、仍未闭合的项（不计入「未实现锚点依赖」）

| 项 | 类型 | 处置 |
|---|---|---|
| `S2-C15` 淡入首帧 opacity ≥0.6 | **产品实现缺口**（`REAL_FADE_IN` 未实现；现 700ms grow 首帧 0） | SUP-R9-05 子项 = 待实现 → **CP-V-Design 未闭合**；见 `SUP_R9_DISPOSITION.md` |
| 11/11 运行态证据 | **未执行**（本批无 live） | 三值 = 当前不可判定；下一批按 `frame_probe_design.md §五` 取 |
| GN-004 复审 | **待复审**（阻断结论 `ses_e68d29ee2ffeYjgQ09LCcxAcMD` 仍在案） | 本叶不拉起、不自签；三项清后由上级/另叶送审 |

> **结论（2026-11-02 复审修正批后）**：① 锚点/判别式改写 **清**（未实现依赖 30 → 0，零产品改动）；② 帧级判据 **部分清（离线）**（设计与 5 项判据已实装、红先证通过；运行态未执行）；③ SUP 定态 **未清（≥2 子项：SUP-R9-01 呼吸未验证 + SUP-R9-05 淡入未实现）**。**CP-V-Design 仍为未闭合**。

---

## 六、2026-11-02 r3 后陈旧表述附注（append-only，保留原文）

> 本节不修改上文任何一行；上文 §四「产品代码未被改动」/ §五「S2-C15 = 产品实现缺口」均为 **r3 实现批之前**的口径。

- **S2-C15 静态预期红已失效**：r3 已实现真实节点淡入 `REAL_FADE_IN_MS=120` / 首帧 `opacity:0.6`（`ClusterTreeCanvas.tsx:123/1206/1515`；离线证据 `r3/GREEN_run.log`）。`CP_V_SAMPLES_V2.json` 的 `summary.static_expected_red_criteria=["S2-C15"]` **内容不改**（改前快照），但其「静态预期红」已不成立；**运行态 `first_2_frames_after_swap` 仍待 live**（离线无法逐帧采样）。
- **产品代码改动记录移交**：r3 批次改动见 `.trae/documents/20261102_模块12_CPV呼吸与淡入实现.md` §五/§六；r3b 复审修正见 `r3b/IMPL_NOTES_R3B.md`。
- **r3b（P1-2）**：既有锚点 `data-cluster-tree-breathing` 恢复 `= active`；preparing 呼吸只由 add-only 新锚 `data-r9-entry-breathing` 承载（锚点语义与视觉解耦）。
