# f36 · W7 文书/证据静态核对报告（2026-11-10）

> **叶身份**：S5 残余机器面 lane · f36 W7 文书/证据静态叶（只做文书与静态证据整理）。
> **日期**：2026-11-10（本地 +08:00）。
> **写面**：仅 `test_reports/f36/w7_static_20261110/**`。**未写** `.trae/specs/**`（四锚/ledger）、`current-note.md`、`public/**`、`.anchors/**`、`rules`、产品码、F701/F34 路径。
> **动作边界**：未启 dev、未连 CDP、未跑 live/MDLT、未启停/重启/杀共享核 4096、桥 8770、23333、未按名杀进程。
> **不宣称**：本报告不是 f36 闭合、不是 W6 完成、不是 W7 完成、不是 C-f36-1 判据通过；f36 final / GN-004 归人类/后续。

---

## 〇、f36 四锚已读（原文）

| 锚 | 路径 | 读取日期 |
|---|---|---|
| 定形面 | `D:\eureka_agent\.trae\specs\f36-kernel-independence\spec.md` | 2026-11-10 |
| 结构面 | `D:\eureka_agent\.trae\specs\f36-kernel-independence\topology.md` | 2026-11-10 |
| 执行面 | `D:\eureka_agent\.trae\specs\f36-kernel-independence\tasks.md` | 2026-11-10 |
| 证据面 | `D:\eureka_agent\.trae\specs\f36-kernel-independence\checklist.md` | 2026-11-10 |
| 交接 | `D:\eureka_agent\.trae\specs\f36-kernel-independence\note.md` | 2026-11-10 |

另读（原文）：`ledger/s_b4_w7_package.md`、`ledger/w4p3_w6_live_brief.md`、`ledger/w6_r_live_brief.md`、`ledger/D15_canonical_lease_ports.md`、`ledger/c01_sbb_redfirst_brief.md`、`test_reports/f36/w0/W7_CLOSEOUT.md`、`w6_w7/G6_REPORT.md`、`w6_w7/snapshots/**`、`w6_r/{R_SUMMARY.json,SBB_REGISTRATION.md}`、`pre/window.md`、`current-note.md`（只读）。

> 记录：`f36 四锚已读: spec.md / topology.md / tasks.md / checklist.md`（2026-11-10，逐份原文）。

---

## 一、结论摘要

| 项 | 结论 |
|---|---|
| W7 收口要件 | **4 项要件缺口**：R1 锚点登记未完成；R3 回滚快照部分达成（post 仅 manifest + 6/10 现盘漂移）；R4 W1-β 侧登记未落；X W6-R/W4-P3 证据未回写四锚/note |
| 已达成 | R2 变更档 4 件齐备（含 2026-10-24 W6W7 收口档） |
| s_b4_w7_package 覆盖性 | **覆盖 W7 主体**（W7/C-f36-4/W1-β/变更档/快照/回滚/D15/current-note 均出现）；**6 处过时**（见 §三） |
| 当前 f36 整体 | **未闭合**：C-f36-4 未满足 + GN-004 T3 未转通过 + 人类 final 未取得；W6 虽有 2026-11-08 W4-P3/W6-R 新证据，仍**不得**由本叶判闭合 |

---

## 二、W7 四要件逐项（现状 / 证据 / 缺口 / owner）

### 2.1 R1 锚点登记（C-f36-4）——**未完成**

| 项 | 现状 |
|---|---|
| 四锚状态行 | `tasks.md §十三` 三值表仍记 **W7 未闭合**；`checklist.md` 仍记 **C-f36-4 未闭合（P0-1）**；`note.md §⑩` 明记 W7 未闭合 |
| `current-note` 七字段④ | **无 C-f36-4 登记**；**无「W1-β + f36」同行的登记行**（仅 2026-11-10 总述「f36 W6 R1–R8」「f36 final/GN-004」待办） |
| 协同锚点登记 | **未见** f36 W1-β 的协同锚点/登记行 |
| 缺口 | 四锚状态未回写为 W7 收口态；current-note 七字段④ 未落；协同登记行缺失 |
| owner | **主线程**（current-note 唯一写者）+ W7 收口 |

证据：
- `.trae/specs/f36-kernel-independence/tasks.md`（2026-11-01/11-02 append，三值表 W7=未闭合）
- `.trae/specs/f36-kernel-independence/checklist.md`（§十二-⑤ / §十三，C-f36-4 未闭合）
- `.trae/specs/f36-kernel-independence/note.md`（§⑩ 未闭合项 1）
- `current-note.md`（只读核对：无 C-f36-4 / 无 W1-β+f36 登记）
- `test_reports/f36/w0/W7_CLOSEOUT.md §十-P0-1`（GN-004 T3 阻断原文）

### 2.2 R2 变更档（rules-6）——**达成**

| 变更档 | 状态 | 字节 |
|---|---|---|
| `.trae/documents/20261024_模块0_f36_W6W7集成收口.md` | 存在 | 12062 |
| `.trae/documents/20261021_模块0_f36_W5b_B2-0与全证据.md` | 存在 | 5423 |
| `.trae/documents/20261101_模块0_f36_T3P0-2追认.md` | 存在 | 16190 |
| `.trae/documents/20261102_模块0_f34f36_W6窗口申请.md` | 存在 | 9228 |

### 2.3 R3 回滚快照——**部分达成（时效性缺口）**

| 项 | 现状 |
|---|---|
| pre 快照 | 10 个写面文件副本 + `SHA256_MANIFEST.json`；副本哈希 **10/10 与 manifest 一致** |
| post 快照 | **仅 `SHA256_MANIFEST.json`，无副本**（作为改后校验记录，不构成回滚介质） |
| 现盘一致性 | **4/10 与 post manifest 一致**；**6/10 已在 2026-10-24 后被后续批次改动**：`start_dev.py`、`OpenCodeKernelManager.ts`、`u0_http_bridge.py`、`u0_bridge_standalone.py`、`u0_kernel_adapter.py`、`test_reports/runtime_ports.json` |
| 缺口 | 回滚点指向 2026-10-24 快照；直接覆盖会回退后续合法变更 ⇒ 回滚前必须逐文件复核（只回 W6/W7 改动面） |
| owner | W7 收口 / 主线程（回滚点复核） |

证据：`test_reports/f36/w6_w7/snapshots/{pre,post}/SHA256_MANIFEST.json`；复算 = `w7_static_check.py`（R3 段）。

### 2.4 R4 加入 W1-β 列车（C-f36-4）——**部分达成**

| 项 | 现状 |
|---|---|
| 上游列车计划 | `s5-finalization/tasks.md` **有 2 行** f36 W7 相关（W0-INFRA「f36 W7 文书 + GN-004 T3」、W7 终闭行）；`topology.md` 有 f36 W7 行 |
| f36 侧登记 | **未落**：无 W1-β 登记行、无 current-note 登记、无协同锚点 |
| 缺口 | 仅有「上游计划提到 f36」，不等于 C-f36-4 的「加入列车登记」完成 |
| owner | 主线程 + W7 收口 |

### 2.5 X 附加缺口：W6-R / W4-P3 运行期证据未回写四锚

| 项 | 现状 |
|---|---|
| 证据存在 | `ledger/w4p3_w6_live_brief.md`（2026-11-08，C-f36-1 GREEN 共享 4096 覆盖）；`ledger/w6_r_live_brief.md`（2026-11-08，R1–R8）+ `test_reports/f36/w6_r/**` |
| 四锚回写 | `tasks.md` / `checklist.md` / `note.md` **均无 W6-R/W4-P3**（tasks 中一次 "W6-R" 为 `W1-W6-REQ` 子串误命中，已按 `W6-R(?!EQ)` 复核为 0） |
| 缺口 | 运行期证据只落 ledger + test_reports ⇒ 锚点不自洽，T3 复审缺锚点入口 |
| owner | W7 收口 |

---

## 三、`ledger/s_b4_w7_package.md` 覆盖性与过时处（只登记，不改原文件）

**覆盖结论：覆盖 W7 主体**——§二 W7 逐条判据（证据/缺口/验收/回退）、§2.3 W7 交付面、§三 W6 集成计划、§四 C-f36-1 批准包、§五共享面/TK-6、§六待人类清单、§七三段交接、§八执行记录均在。

**与 spec/tasks/checklist 的不一致 / 过时（6 处）**：

| # | 位置 | 过时内容 | 现状依据 |
|---|---|---|---|
| 1 | §一 只读现状基线 | 核 4096 pid 9892 / guard 9812 / 桥 8770 pid 11180 | 已被 2026-11-08 W4-P3/W6-R 与 2026-11-09 事故后恢复取代（current-note：核 4096=20004+guardian 8988、桥 8770=3084） |
| 2 | §2.2 C-f36-7 | 「4098 分支未实测」 | W6-R **R3 PASS**（dummy 占 4096+4097 → 核 4098；`w6_r_live_brief §2`） |
| 3 | §2.2 C-f36-8 | 「`ours_unhealthy` 真机分支未复现；R6 收养需窗口复证」 | W6-R **R5b PASS**（confirms 1/2/3 → reclaim）+ **R6 PASS**（adopt 4097，核数=1）；R5a = UNDECIDABLE（路径差异已登记） |
| 4 | §2.2 C-f36-10 | 「A-19d 真机未做」 | W6-R **R7c PASS**（第二 guard rc=3；第二核 40.95s 内 `multi_kernel_anomaly`） |
| 5 | §2.2 / §三 | 「W6 live=当前不可判定」「本叶不执行 W6」 | 2026-11-08 授权窗口（D-PL-4）已执行 W4-P3（GREEN 共享 4096）+ W6-R（R1–R8）；W6 仍**未闭合**，但「未执行」表述已过时 |
| 6 | §六 H2/H3/H4 | 仍把 D5 第二段授权 / P-1 豁免 / 窗口 ack 列为未获 | 至少 W6-R 的受控窗口授权（D-PL-4）与 R 轮已发生；形式 ack（f27 R9/f34 T2/T3）仍缺，需按实际更新表述 |

> 另：s_b4 §2.2 的「三值一律沿用 checklist/tasks，不改写」口径仍成立——本报告**只登记过时**，不修改 s_b4，也不把新证据升级为闭合。

---

## 四、边界与禁线声明（复述，防越界）

1. **f36 final / GN-004 属人类/后续**：GN-004 T3 已阻断（`ses_e6b36d9e3ffeGSZ62S78GrM7W7`），复审与 final 不由本叶执行。
2. **W6 live 不得由本叶执行**：本叶未启 dev、未 attach、未跑 R 轮；引用仅为既有证据。
3. **共享核 4096 / 桥 8770 不重启**：本叶全程只读文件与哈希；未触任何端口/进程。

---

## 五、W7 可提交材料清单

### 5.1 机器面可提交（已在盘，本叶整理）

| # | 材料 | 路径 | 用途 |
|---|---|---|---|
| 1 | W7 收口台账 | `test_reports/f36/w0/W7_CLOSEOUT.md` | W1–W8 三值 + C-f36-1~10 映射 + T3 阻断发现 |
| 2 | W7 收口包（S-B4） | `.trae/specs/f36-kernel-independence/ledger/s_b4_w7_package.md` | W7 逐条判据/交付面/C-f36-1 批准包/待人类清单 |
| 3 | 变更档 4 件 | `.trae/documents/20261024_…`、`20261021_…`、`20261101_…`、`20261102_…` | rules-6 留痕 |
| 4 | 改前快照 + 哈希 | `test_reports/f36/w6_w7/snapshots/pre/**`（10 副本）+ `post/SHA256_MANIFEST.json` | 回滚介质（须按 §2.3 复核时效） |
| 5 | W4-P3 窗口证据 | `ledger/w4p3_w6_live_brief.md` + `test_reports/f36/w4p3/**` + `pre/window.md` | C-f36-1 GREEN 共享 4096 覆盖 |
| 6 | W6-R 运行期证据 | `ledger/w6_r_live_brief.md` + `test_reports/f36/w6_r/**`（`R*.json` / `R_SUMMARY.json` / `verify_evidence.json` / `f40/**`） | C-f36-6/7/8/10 新证据（不单独判闭合） |
| 7 | SB-B 测试纪律补正 | `test_reports/f36/w6_r/SBB_REGISTRATION.md` + `ledger/c01_sbb_redfirst_brief.md` | D-T1 首跑 FAIL 留痕 + 红先证重跑 |
| 8 | 本核对证据 | `test_reports/f36/w7_static_20261110/w7_requirements.json` + `runs2/**` | 静态要件状态（非闭合结论） |

### 5.2 defer 到人类/后续（本叶不做）

| # | 事项 | 归属 |
|---|---|---|
| D1 | 四锚状态行回写 + `current-note` 七字段④ + W1-β/协同登记（C-f36-4） | 主线程 |
| D2 | GN-004 审查 T3 复审（P0-1 + P1 群逐条处置后） | GN-004 后续 |
| D3 | C-f36-1 人类有条件批准（s_b4 §4.3 选项 A+D） | 人类 [V] |
| D4 | f36 final / W1-β 联合收口（f27/f34/f36） | 人类 |
| D5 | 形式协同 ack（f27 R9 / f34 T2/T3） | 对应 owner |
| D6 | 回滚点时效复核（6 文件已漂移） | W7 收口 / 主线程 |
| D7 | 契约 `asOf` PATCH（s0601）+ 契约测试（P1-2/P1-3） | Geass + 人类 |
| D8 | C-f36-9 判据级超范围另案（P1-4） | 后续裁定 |

---

## 六、执行记录（wall / 资源 / 零动作）

| 项 | 值 |
|---|---|
| 静态脚本 | `w7_static_check.py`（代码级 deadline 120s） |
| F40 入口 | `test_reports/_harness/test_entry_adapter.py`（唯一入口） |
| 正式跑 | `runs2`（run `20261110T063702Z_26784`）status=PASS（执行成功，非产品判定）；`total_wall=0.565s`；外层实测 **0.77s** |
| 资源 | adapter RSS ≈ 27MB；未 spawn dev/浏览器；无 orphan |
| 共享面 | 仅只读文件/哈希；4096/4097/4098/8770/23333 未启停、未占用、未杀 |

> 首次 `runs/` 于 06:36:31 因 adapter 参数 `whole=300s>120s` 被判 `approval_required`（BLOCKED，0.01s），**未 spawn**；改 `whole=120s` 后重跑。该 BLOCKED 属参数门，非产品红。

---

## 七、不宣称

- 不宣称 f36 闭合 / W6 完成 / W7 完成 / C-f36-1 判据闭合 / CP6 闭合。
- 本报告为**文书面 + 静态要件核对**；未新增运行期证据，未改写任何四锚/ledger/current-note。
