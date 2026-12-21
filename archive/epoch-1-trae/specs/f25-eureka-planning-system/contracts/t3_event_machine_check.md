# T3 续 · 事件条件机判化 + 观测器降级细化 + 通道 B 草案（2026-11-02 追加）

> **工作包**：T3（FC7）续项。**上游**：`contracts/t1_trigger_contract.md`（契约正本，**不改写**）+ `test_reports/f25/w1/t3_channelA.json`（56/56）。
> **性质**：离线可完成项的**追加**——把 C1–C5 从文字条件落成**可执行判定口径**、把 DG-A~DG-D 落成**可核对的降级动作**、把通道 B 落成**触发路径与判据草案**。
> **日期**：2026-11-02。**写面**：仅 `contracts/` + `test_reports/f25/w1/`；**未新增产品代码**、**未改治理层**、**未开 dev**。
> **三值**：C1/C2/C3/C5 的**离线判定器** = `已闭合`（本地 fixture 红先证成立）；**C4（观测动作发生）= `当前不可判定`**（无 runtime 观测器）；**通道 B = `当前不可判定`**；**FC7 整体仍 = `未闭合`**（不得以离线判定器冒充真实触发）。
> **append-only**：原 `t1_trigger_contract.md` 的条款原文与结论**保留不动**；本文件只追加机判化与草案，冲突时以原契约为准。

---

## 一、C1–C5 机判化（逐条）

> **总口径**：事件 `EV-PLAN-LANDED` 是**状态迁移**，不是执行者自述。下列判定器只覆盖「可离线复算」的部分；**C4 及运行期写事件观测不在离线可判范围**。

| ID | 原条件 | 机判输入 | 判定函数（离线可执行） | 通过 | 不通过 | 离线可判？ |
|---|---|---|---|---|---|---|
| **C1** | 本次写入集合 ⊆ `.eureka/specs/<task>/` | `write_set[]`（相对/绝对路径）+ `task_dir` | 逐路径 `resolve()` 后 `is_relative_to(task_dir)`；`_template/` 写入不算；空集合不成立 | 全部路径在 task_dir 内且非空 | 任一越界 / 空集合 | **可判**（判定器） |
| **C2** | `spec/topology/tasks/checklist/note` 五件存在且非空 | `task_dir` 文件系统 | 五件 `exists() and size > 0` | 五件齐 | 任缺 / 零字节 | **可判** |
| **C3** | 四锚含三值标记、三段交接、判据→证据映射；`topology` 含点级矩阵/冲突图/独立集/调度 | 五件文本 | **结构代理断言**（见 §1.1） | 全部代理断言成立 | 任一缺失 | **可判（代理）**；语义质量不可判 |
| **C4** | 观测器确实收到该次写入事件 | 事件流记录 / 文件指纹 / 拉起记录（三者至少一项可独立复核） | 外部证据 JSON 的 `observation_action_occurred === true` 且证据引用非空 | 明确 true + 引用可复核 | 缺失 / false / 无法复核 | **不可判**（无观测器 → 只能 `当前不可判定`） |
| **C5** | 同 `<task>` + 锚件内容指纹在同一迭代内只触发一次 | 五件内容 + `iteration_id` + 已见指纹集 | `sha256` 有序串联（§1.2）；同 iteration 同指纹 = 重复 | 新指纹 → 可触发 | 同 iteration 同指纹 → 去重（不重复拉起） | **可判**（比对逻辑）；持久化归 runtime |

### 1.1 C3 结构代理断言（明确边界：代理 ≠ 语义审查）

| 断言 | 范围 | 判据 |
|---|---|---|
| SV-三值 | 五件每一件 | 至少含 `已闭合` / `未闭合` / `当前不可判定` 之一 |
| SV-三段 | `note.md`、`tasks.md`、`checklist.md` | 同时含 `工程过程`、`交接状态`、`最终结果` |
| SV-判据证据 | `checklist.md` | 含 `判据` 与 `证据` |
| SV-拓扑结构 | `topology.md` | 含 `矩阵`、`冲突图`、`独立集`、`调度` |
| SV-判据编号 | `spec.md` | 至少命中一个 `FC\d+` |

> **边界声明**：C3 只证明「结构字段在案」，**不证明**内容正确、不替代 GN-004 语义审查；字段清单以 `.eureka/specs/_template/` 为准。任何「结构在但内容空洞」的情形，仍须 T1 仪器/人工审查。

### 1.2 C5 指纹定义（可复算）

```
fingerprint = sha256( join("\n", sorted(f"{relpath}:{sha256(file_bytes)}")) )
scope       = (task_dir, iteration_id)
```

- `relpath` 相对 `task_dir`，按字典序排序；`file_bytes` 为原字节（不做换行归一）。
- 同一 scope 内出现相同 fingerprint ⇒ **重复触发，丢弃**（FP-4）；内容变化 ⇒ 新 fingerprint ⇒ 可再触发。
- **DG-A 自指规避**：若 `note.md` 含 DG-A 声明行（`计划落盘完成：…`），指纹计算前先剔除该行（保留原尾换行），否则声明会改变自身指纹。
- **持久化不在离线判定器内**：离线只验证「同指纹必判重」的比对逻辑；跨断面存储归 runtime / DG 降级记录。

---

## 二、离线可判 vs 运行期不可判（边界表）

| 面 | 离线 | 运行期 |
|---|---|---|
| C1 路径前缀 | ✅ 判定器（fixture 红先证） | 需真实写集 |
| C2 五件存在 | ✅ 判定器 | 需真实 task 目录 |
| C3 结构代理 | ✅ 判定器（代理） | 语义质量仍需 T1 |
| C4 观测动作 | ❌ `当前不可判定` | 需 U2/U5 观测器或三方证据 |
| C5 指纹去重 | ✅ 比对逻辑 | 需持久化 + 迭代号 |
| 触发类型判定 | ✅ 规则表（FULL/LITE/NONE/BLOCKED） | 需 runtime 按事件/档位判定 |
| GN-004 拉起 | ❌ `当前不可判定` | 需拉起授权 + 会话证据 |
| 通道 B 端到端 | ❌ `当前不可判定` | 需 live 窗口 |

> **结论**：T3「继续」的离线可补项 = C1/C2/C3/C5 判定器 + 降级动作细化 + 通道 B 草案；**C4 与真实触发不可离线闭合**，故 FC7 整体不闭合。

---

## 三、观测器降级路径细化（DG-A~DG-D）

> 原契约 §四 已定义四支并列必备；本节只补「**怎么执行、留什么证据、怎么机判**」。降级成立**不等于** FC7 闭合。

| ID | 可执行动作（细化） | 落盘证据格式 | 离线可判部分 | 仍不可判部分 |
|---|---|---|---|---|
| **DG-A 模型自觉** | 执行者在 `note.md` 追加**独占一行**：`计划落盘完成：<task> / 文件清单=<n> / 指纹=sha256:<hex> / 档位=L1\|L2` | note 该行 + 文件清单 | **行格式 + 指纹与 C5 一致**（解析器可判） | 声明是否真实（模型行为） |
| **DG-B 记录** | 在 `tasks.md` 台账追加一行，含 `触发类型=自觉降级` + 原因 + 指纹 | 台账行 | **字段存在性**（解析器可判） | 记录是否及时 |
| **DG-C 可见性** | L2 `notify_user` 或人类可见标记：`本轮为自觉触发，非机械触发` | 消息/标记引用 | 仅格式模板 | **是否真的可见**（需 live/人类） |
| **DG-D 人工拉起** | 主线程在检查点/交付前拉起 GN-004 T1（LC-3 读取范围） | 审查记录 + 结论 | 仅记录模板 | **拉起与结论**（需授权） |

**降级纪律（重申）**：DG-A~DG-D **并列必备**；缺任一 → 降级不成立；四支全成立也只表示「过渡期可运行」，**不表示 FC7 闭合**。

---

## 四、通道 B 触发路径与判据草案（下一 live 窗口执行）

> **状态**：`当前不可判定`（本轮无 dev / 无核桥 / 无真实模型回合）。本节是**可执行草案**，不是已执行证据。

### 4.1 触发路径（两变体，按观测器是否落地选择）

| 变体 | 前提 | 路径 | 预算 |
|---|---|---|---|
| **B-T3-DG**（当前唯一可走） | runtime 观测器未落地 | ① 领用 offset → 单实例起 dev；② 注入「接任务」→ 产出**探针任务**四锚到 `.eureka/specs/_f25_t3_probe_<ts>/`；③ 断言 DG-A 行 + DG-B 台账 + DG-C 可见；④ 主线程授权后 DG-D 拉起 T1；⑤ 清理探针目录 + 实例 | 每观测段 ≤5min；DUT 回合按 §4.16 v31 不计入装置限 |
| **B-T3-OBS**（观测器落地后） | U2/U5 观测器可用 | ① 同上前两步；② 断言事件流存在 `EV-PLAN-LANDED` 记录且 C1~C5 全满足；③ 断言 GN-004 被拉起且仪器已加载/Read 等价 | 同上 |

### 4.2 逐环机判（M 表）

| 环 | 判据（等值/计数/结构） | 器械自检 |
|---|---|---|
| M1 | dev 端口 owner 属本实例树；CDP 可连；`#/agents` | 端口 owner + timeOrigin |
| M2 | 注入内容在核侧可检索（首条 user === 注入文本） | 核侧消息计数 |
| M3 | 四锚五件落盘；C1 写集全在 task_dir | 文件存在 + 指纹 |
| M4 | C2/C3 判定器 PASS | 判定器输出 |
| M5 | DG-A 行可解析且指纹 == C5 指纹 | 正则 + 指纹比对 |
| M6 | DG-B 台账行存在且含 `自觉降级` | 行解析 |
| M7 | DG-C 可见性记录存在 | 消息/标记引用 |
| M8 | DG-D：GN-004 会话存在 + 仪器已读 + 六字段输出 | 拉起记录 |

### 4.3 红先证（两跑制，必须）

| 判据 | RED（反事实，期望 AssertionError） | GREEN（正向） |
|---|---|---|
| C1 写集 | 注入一条越界路径 → 判定器必须 FAIL | 真实写集全在 task_dir → PASS |
| C2 五件 | 删除 `checklist.md` → FAIL | 五件齐 → PASS |
| C3 结构 | 删除 `topology.md` 的「独立集」→ FAIL | 结构齐 → PASS |
| C5 去重 | 同 iteration 同指纹二次 → 必须判重 | 新指纹 → 可触发 |
| DG-A 行 | 篡改指纹 → 解析/比对必须 FAIL | 真实指纹 → PASS |

### 4.4 失败与回退

| 情形 | 动作 | 三值 |
|---|---|---|
| 观测器缺失且 DG-A~DG-C 任一缺 | 降级不成立 → 不做 T1 拉起；登记原因 | `当前不可判定` |
| GN-004 拉起未授权 | 停在 DG-D 前，返回闸门包 | `未闭合` |
| 探针写入越界 | 立即停止，清理，登记 FP-3 | `不适用` |
| 探针任务残留 | 按 PID/路径精确清理（不树杀、不按名） | — |

---

## 五、三值与残余（本节追加后）

| 项 | 三值 | 证据 |
|---|---|---|
| C1/C2/C3/C5 离线判定器 | `已闭合`（离线逻辑；红先证成立） | `test_reports/f25/w1/t3_event_eval.{py,json}` |
| C4 观测动作发生 | `当前不可判定` | 无 runtime 观测器 |
| DG-A/B 解析器 | `已闭合`（离线逻辑） | 同判定器 |
| DG-C/D | `当前不可判定` | 需 live / 授权 |
| 通道 B（B-T3-DG / B-T3-OBS） | `当前不可判定` | 无 live |
| **FC7 整体** | **`未闭合`** | 契约 + 通道 A + 离线判定器已落；真实触发未验 |

**残余（显式）**：
1. **C4 无观测器**：`EV-PLAN-LANDED` 仍只能走 DG 降级；机械触发面不可判。
2. **C3 为结构代理**：不能替代语义审查；「结构齐但内容空」仍可能漏过。
3. **C5 持久化未落**：离线只验证比对逻辑，跨断面去重仍依赖 runtime/DG 记录。
4. **通道 B 未跑**：本文只给草案；不得据此宣称触发已验证。

## 六、证据与复算入口

```powershell
python d:\eureka_agent\test_reports\f25\w1\t3_event_eval.py
```

- 输出 `t3_event_eval.json`：逐条 C1/C2/C3/C5 判定 + 红先证 + 三值。
- 判定器只在**临时 fixture** 上运行，不读写真实 `.eureka/specs/`，不触碰产品代码。
- 回退：删除本文件 + `t3_event_eval.{py,json}` 即回到「T3 契约 + 通道 A」的既有状态（原契约不受影响）。

---

## 七、续项 v2：C4 / DG-C / DG-D 的离线可判边界（2026-11-02 追加）

> **性质**：§二 已判「C4 不可离线闭环」，但**不可判 ≠ 不可写判定器**。本节把三者拆成「**离线可判的证据/格式门**」与「**运行期不可判的发生性**」，逐条给出可执行判定函数与明确的不可判理由；**不改变 FC7 整体三值**。
> **证据**：`test_reports/f25/w1/t3_event_eval_v2.json`（both）、`t3_event_eval_v2_green.json`（正向 22/22）、`t3_event_eval_v2_red.json`（反事实 13/13 被拒）。
> **纪律**：v1 证据 `t3_event_eval.{py,json}` 不覆写；v1 的 18 项在 v2 中全部保留且仍 PASS。

### 7.1 三者拆分：可判的部分 vs 不可判的部分

| ID | 离线**可**判（判定器） | 离线**不可**判（必须留 `当前不可判定`） |
|---|---|---|
| **C4 观测动作发生** | 证据包是否**可接受**：`observation_action_occurred === true`、`observer ∈ {runtime, degraded(DG-A)}`、`evidence_refs` 非空且每项含 `kind` + `ref`、**降级观察者不得自称 C4 通过**（fail-closed） | 该次观测**是否真的发生**；无 runtime 观测器时证据包只能来自 DG-A 自觉 |
| **DG-C 可见性** | 可见性标记的**格式**：独占一行、含「本轮为自觉触发，非机械触发」+ 通道 + 引用 | 该标记**是否真的对人类可见**（需 live / 人类确认） |
| **DG-D 人工拉起** | 拉起记录的**模板与自洽**：触发类型 ∈ {TR-T1-FULL, TR-T1-LITE}、`session_id` / `reviewer` / `authorization_ref` 非空、`instrument_loaded ∈ {skill, read}`、六字段齐且「读取实体」非空、结论 ∈ {通过, 警示放行, 阻断} 且与「结论等级」一致 | GN-004 **是否真的被拉起**、结论是否成立（需拉起授权 + 会话证据） |

> **结论**：C4 / DG-C / DG-D 的**门**可以离线判（红先证成立），但门的绿**只证明「证据/记录合格」**，不证明「事情发生」。故 `C4 观测动作发生 = 当前不可判定` 的旧口径**不变**。

### 7.2 判定函数与 fail-closed 规则

| 函数 | 输入 | 返回 | 关键规则 |
|---|---|---|---|
| `check_c4_evidence(evidence)` | 证据包 dict / `None` | `accepted` / `rejected` / `undetermined` | `None` → `undetermined`（不默认通过）；`false`/缺引用/未知 observer → `rejected`；降级观察者 + 自称 C4 passed → `rejected` |
| `parse_dg_c(marker_text)` | 标记文本 | `(bool, detail)` | 必须**恰好一行**且整行匹配模板；多行/改词 → 失败 |
| `parse_dg_d(record)` | 拉起记录 dict / `None` | `(bool, detail)` | 六字段缺任一 → 失败；`authorization_ref` 空 → 失败；结论与结论等级不一致 → 失败 |

**fail-closed 依据**：C4 的失效形态是「假绿」（无观测却判通过），代价高于误判不可判定；因此 `None` / 不完整证据一律不通过，而不是默认放行。

### 7.3 红先证（两跑制，已执行）

| 跑次 | 内容 | 结果 | 证据文件 |
|---|---|---|---|
| GREEN | 22 项正向断言（含 v1 的 18 项 + C4 证据门 + DG-C + DG-D + C4 fail-closed） | 22/22 PASS | `t3_event_eval_v2_green.json` |
| RED | 13 项反事实变异，逐项必须被拒（observed = `AssertionError`） | 13/13 成立 | `t3_event_eval_v2_red.json` |
| BOTH | 汇总 | overall PASS（22 PASS / 0 FAIL / 3 当前不可判定；RED 13/13） | `t3_event_eval_v2.json` |

RED 用例清单：`RED-C1` / `RED-C2` / `RED-C3` / `RED-C5` / `RED-DGA` / `RED-DGB` / `RED-C4-false`（occurred=false）/ `RED-C4-no-refs`（引用空）/ `RED-C4-bad-observer`（observer 非法）/ `RED-C4-overclaim`（降级观察者自称 C4 通过）/ `RED-DGC`（标记被改词）/ `RED-DGD-no-read`（缺「读取实体」）/ `RED-DGD-no-auth`（缺授权引用）。

### 7.4 复算入口

```powershell
python d:\eureka_agent\test_reports\f25\w1\t3_event_eval.py --mode green
python d:\eureka_agent\test_reports\f25\w1\t3_event_eval.py --mode red
python d:\eureka_agent\test_reports\f25\w1\t3_event_eval.py --mode both
```

- 仅写 `test_reports/f25/w1/t3_event_eval_v2*.json`；**不覆盖 v1**。
- fixture 仍在临时目录；不读写真实 `.eureka/specs/`。

### 7.5 本节追加后的三值（不变项）

| 项 | 三值 | 说明 |
|---|---|---|
| C4 / DG-C / DG-D 的**证据/格式门** | `已闭合`（离线逻辑 + 红先证） | §7.2~§7.3 |
| C4 **观测动作发生** | `当前不可判定` | 无 runtime 观测器 |
| DG-C **真实可见性** | `当前不可判定` | 需 live / 人类确认 |
| DG-D **真实拉起** | `当前不可判定` | 需拉起授权 + 会话证据 |
| 通道 B | `当前不可判定` | 未跑 |
| **FC7 整体** | **`未闭合`** | 离线门不替代真实触发 |

---

## 八、通道 B 执行脚本准备（2026-11-03 追加；**只准备，不执行**）

> **性质**：把 §四 的文字草案落成**可复跑的执行骨架 + 机判判据 + 红先证模板**。本批**不开 dev、不调共享核 4096 / 桥 8770 / guardian、不做真实模型回合**，故脚本**未执行**。
> **证据**：`test_reports/f25/w1/t3_channelB_prepared.py`（脚本）、`t3_channelB_selfcheck.json`（离线接线自检 16/16 PASS）、`t3_channelB_status_v2.json`（状态 = `当前不可判定`，`executed=false`）。

### 8.1 脚本形态与边界

| 项 | 内容 |
|---|---|
| 两变体 | `B-T3-OBS`（runtime 观测器路径）/ `B-T3-DG`（降级路径） |
| 触发步骤 | 每变体 6 步：offset 领用 → 单实例起 dev → 注入「接任务」产出探针四锚 → 断言（OBS: 事件 C1–C5；DG: DG-A/B/C） → DG-D 拉起 / 仪器断言 → 按 PID/路径精确清理 |
| 机判判据 | M1–M8（见 §4.2），脚本内以 `Check` 结构逐条落成 `judgement / self_check / red_case / green_case` |
| deadline | `DEADLINE_SECONDS = 300`；每步 `budget_s <= 300`；DUT 回合按 §4.16 v31 不计入装置限 |
| 无窗旗标 | `CREATE_NO_WINDOW = 0x08000000`、`windowsHide = True`（常量 + `subprocess_window_kwargs()`） |
| offset 纪律 | 保留段 1–10 直接拒绝；端口谱 = 5173/9333/23333 + offset |
| 执行闸 | `--mode execute` 需**同时** `--i-understand-this-starts-dev` + `EUREKA_F25_T3_LIVE_OK=1`；离线批两者均不传，故永不触核 |

### 8.2 三模式（仅 plan / self-check 可离线跑）

```powershell
python d:\eureka_agent\test_reports\f25\w1\t3_channelB_prepared.py --mode plan
python d:\eureka_agent\test_reports\f25\w1\t3_channelB_prepared.py --mode self-check
```

- `plan`：打印两变体的步骤、判据、红先证与门禁，**不写盘、不起进程、不触网**。
- `self-check`：离线接线自检（deadline / 无窗旗标 / 端口谱 / 保留段拒绝 / 两变体存在 / 每判据均有 RED+GREEN / `executed=false`），当前 **16/16 PASS**。
- `execute`：离线批一律拒绝（`refused` 或 `NotImplementedError`），**live driver 归 live 窗口**。

### 8.3 红先证模板（16 条，两变体合计）

| 变体 | RED 模板（必须 `AssertionError`） | GREEN 对照 |
|---|---|---|
| 共用 | CDP 指向 baseline 9333；注入尾部加随机串；write_set 追加越界路径；删 `checklist.md` / 移出「独立集」 | 本实例 CDP；逐字等值；写集全在 task_dir；五件齐且结构齐 |
| B-T3-DG | 篡改 DG-A 指纹；移除 DG-B 台账行；DG-C 改词；删 DG-D `authorization_ref` / 「读取实体」 | 真实指纹；台账在案；标记逐字；记录齐且授权引用非空 |
| B-T3-OBS | 事件缺 `content_fingerprint`；C4 `occurred=false` 或缺 refs；输出缺「读取实体」；结论写「大概通过」 | 事件字段齐；runtime 证据包齐；六字段齐；结论等级合法 |

> **声明**：以上模板是**准备态**；未在 live 窗口两跑，故**不构成**红先证已成立的证据。通道 B 三值仍为 `当前不可判定`。

### 8.4 本节追加后的三值（不变项）

| 项 | 三值 | 说明 |
|---|---|---|
| 通道 B 执行脚本与判据 | `已闭合`（准备文本 + 离线接线自检 16/16） | §8.1~§8.3 |
| 通道 B 真实执行 | `当前不可判定` | `executed=false`；无 live / 无核桥窗口 / 无 GN-004 授权 |
| **FC7 整体** | **`未闭合`** | 脚本准备不替代真实触发 |

### 8.5 复核补强（2026-11-03；append-only，不改 §8.1~§8.4 原文）

> **口径更正**：§8.2 的「16/16 PASS」是上一轮数字；本轮补强后 self-check = **27/27 PASS**。**红先证模板仍 16 条**（M1–M8 × 两变体），未增减。

| 补强项 | 新增判据 | 红先证（必须 FAIL） |
|---|---|---|
| 资源门 | `SC-resource-gate`：硬门 6144MB / 目标 8192MB；常量绝对相等 + 边界 fail-closed | `RESOURCE_GATE_MB=0` → FAIL |
| baseline 拒绝 | `SC-offset-baseline`：offset 0（人类 baseline 端口谱）必须拒绝 | `BASELINE_OFFSET=-1` → FAIL |
| 器械自检 | `SC-<variant>-selfcheck-required`：每条判据 `self_check` 非空 | 清空 `self_check` → FAIL |
| 判据唯一性 | `SC-<variant>-unique-ids`：同变体内判据 id 唯一 | （结构性，随重复 id 注入即 FAIL） |
| 清理纪律 | `SC-<variant>-cleanup`：必须含 `S9-cleanup` 步 | （结构性，删步即 FAIL） |
| 预算正数 | `SC-<variant>-budget-positive`：每步 `budget_s > 0` | （结构性，置 0 即 FAIL） |
| 无 live 导入 | `SC-source-no-live-imports`：源码不得导入 `subprocess/socket/http/requests/httpx/urllib` | 注入 `import subprocess` → FAIL |

**证据**：
- 绿：`test_reports/f25/w1/t3_channelB_selfcheck.json`（27/27 PASS，`executed=false`）。
- 红先证：`test_reports/f25/w1/t3_channelB_selfcheck_red.json`（6/6：1 绿基线 + 5 条变异均按预期 FAIL）。
- 生成器：`test_reports/f25/w1/t3_channelB_selfcheck_redgreen.py`（离线，无子进程 / 无网络 / 无写盘除两 JSON）。

**边界**：补强只提升**准备面**判据强度；不改变 `B-T3-OBS` / `B-T3-DG` 的真实执行三值（仍 `当前不可判定`），**FC7 仍 `未闭合`**。

### 8.6 二次复核记录（2026-11-03 二次复核轮；append-only，不改 §8.1~§8.5 原文）

> **本轮性质**：无 dev 窗口（本支线本轮不分配 dev，dev 窗口归 WP2）；无 live 预算；不触共享核 4096 / 桥 8770 / guardian。**未 execute**。

| 复核项 | 复算命令 | 结果 |
|---|---|---|
| 离线接线自检 | `python test_reports/f25/w1/t3_channelB_prepared.py --mode self-check` | **27/27 PASS**，`rc=0`，`executed=false`，`status=当前不可判定` |
| 红先证（只读复算，不重写证据） | 只读变异脚本（导入模块后在内存中变异，**不调用** `t3_channelB_selfcheck_redgreen.py`，避免覆写证据） | **6/6**：GREEN 基线 PASS；`RED-deadline` / `RED-offset-baseline` / `RED-resource-gate` / `RED-source-no-live-imports` / `RED-selfcheck-required` 均按预期 FAIL |
| 证据文件完整性 | 未重写 `t3_channelB_selfcheck.json` / `t3_channelB_selfcheck_red.json` | 两者内容与本轮复算结论一致，留痕时间不变 |
| `execute` 可用性 | `--mode execute` 需 `--i-understand-this-starts-dev` + `EUREKA_F25_T3_LIVE_OK=1`，通过后仍 `NotImplementedError` | 离线批不可执行（设计如此） |

**本轮轮次原因（逐条）**：
1. **无 dev 窗口**：本支线本轮不分配 dev；offset 22 由另一组在用，不得抢占。
2. **无 live 预算 / 无真实模型回合**：任务书明令「只做只读 + 文本 + 离线判定」。
3. **无 GN-004 拉起授权**：`B-T3-DG` 的 DG-D 环需授权引用与六字段仪器读取。
4. **runtime 观测器未落地**：`B-T3-OBS` 的 C4 发生性无法观测。

**三值（本轮后不变）**：通道 B 脚本准备 `已闭合`（准备面，27/27 + 6/6）；通道 B 真实执行 `当前不可判定`；C4 / DG-C / DG-D 发生性 `当前不可判定`；**T3 / FC7 `未闭合`**。

