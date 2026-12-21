# f38-cui-panguan-system · 崔判官系统 · 索引（README.md）

> **定位**：S5 独立支线 `f38-cui-panguan-system`（**F38**） 的**人类/接续者入口索引**。本目录 = 规划产物（四件套 + 交接 + 索引）；**不宣称闭合**。
> **组级契约**：术语、冻结裁决、FC、WP、拓扑、红线的**唯一来源** = [`_contract.md`](./_contract.md)。冲突时以 `_contract.md` 为准。
> **当前状态**：**规划阶段（未闭合）**；深化轮（WP6）产物已落盘（06/04/scenarios/07）；**T1（GN-004）已拉起并出报告 `08_GN004_T1_20261103.md`（CAUTION-PASS；HARD=0 / SOFT=11 / NIT=8）**；**V1 待人类裁决**。

---

## 一、读序（建议）

> **深化轮接续前置（v1.2）**：先读 [`07_GN004_SELFCHECK.md`](./07_GN004_SELFCHECK.md)（自检结论 / 未判定 Top 5 / §10 T1 记录）→ 读 [`08_GN004_T1_20261103.md`](./08_GN004_T1_20261103.md)（**T1：CAUTION-PASS**）→ 跑 `python .trae\specs\cui-panguan-system\scenarios\runner.py --list`（total **102**）→ 再按下表读。

1. **本文件**（README）——先看职责、状态、红线、证据入口。
2. [`spec.md`](./spec.md)——定形面：Why / J1–J11 / V1–V4 / FC1–FC18 / 输入输出 / 接口 / 双轨 / 红线 / 风险 / 交接。
3. [`topology.md`](./topology.md)——结构面：工作图 / v1 16 点矩阵 + §十六 v2 / 冲突图 / MIS / 调度 / 逐点 brief / 回退 / 假设。
4. [`tasks.md`](./tasks.md)——执行面：T0–T6 = WP0–WP6 / [P] / 逐次台账 / 双通道测试计划。
5. [`checklist.md`](./checklist.md)——证据面：FC→WP→证据 / 双向覆盖 / 三值 / CP0–CP3 / 对照物。
6. [`00_思想锚点.md`](./00_思想锚点.md) → [`01_理论推导.md`](./01_理论推导.md)——思想/理论锚点（M1 并行支线产出）。
7. [`02_关键验证.md`](./02_关键验证.md) → [`03_实验预注册.md`](./03_实验预注册.md)——验证/预注册（M3 并行支线产出）。
8. [`05_双轨工程.md`](./05_双轨工程.md)——双轨工程（M2 并行支线产出；§A Track A / §B Track B）。
9. [`R1_redteam.md`](./R1_redteam.md)——R1 红队报告（R1 并行支线产出）。
10. [`note.md`](./note.md)——三段交接（工程过程 / 交接状态 / 最终结果 / 认知分区）。
11. [`06_工程规格.md`](./06_工程规格.md)——**深化轮工程规格**（§0/§1 跨轨共享 / §A Track A / §Z 未判定 / §B Track B（GL 机械并入））；可施工正本，不复制到四件套。
12. [`04_测试与红队.md`](./04_测试与红队.md)——**深化轮测试体系**（通道 A 八类 / 通道 B / 红队 H0–H3+NEW / 器械自检 / 红先证 / runner）。
13. [`scenarios/`](./scenarios/)——**剧本库与 runner**（`README.md` / `schema.md` / `runner.py` / 10 个 A case YAML / `redteam/` 5 YAML；70 case）。
14. [`07_GN004_SELFCHECK.md`](./07_GN004_SELFCHECK.md)——**GN-004 就绪自检**（HARD=0 仅自检口径；**不代 GN-004 裁决**；T1 必须独立拉起）。
15. [`08_GN004_T1_20261103.md`](./08_GN004_T1_20261103.md)——**T1（GN-004）独立审查报告**（**CAUTION-PASS**；HARD=0 / SOFT=11 / NIT=8；**非 T3**；不代人类 [V]）。

> **说明**：00/01/02/03/05 与 R1_redteam 均由并行支线产出并已落盘；GL 已并入双轨片段、统一术语、修复 R1 HARD。**深化轮产物 06/04/scenarios/07 已落盘**。**T1（GN-004）已拉起并出报告 `08`（CAUTION-PASS）；状态仍 = 未闭合；V1 待人类裁决**。

---

## 二、文件职责表

| 文件 | 角色 | 谁写 | 关键内容 |
|---|---|---|---|
| `_contract.md` | **组级契约（唯一权威）** | GL（组级） | 术语单点；R1–R10；FC1–FC18；WP0–WP6；拓扑；红线（§7/§11） |
| `spec.md` | 定形面 | M4.W4.1 | J1–J11；V1–V4；FC1–FC14 + FC15–FC18；输入/输出；接口；**双轨**；红线；风险；三段交接；变更区 |
| `topology.md` | 结构面 | M4.W4.1 | 工作图；交付物反推；v1 16 点矩阵 + **§十六 v2（M1–M4=4 中层+12 叶；全树含 R1=5+15）**；冲突图；MIS-D1/D2/D3；调度；准入；brief；回退；假设；重开；双轨分支 |
| `tasks.md` | 执行面 | M4.W4.2 | T0–T5 = WP0–WP5 + **T6（WP6 深化轮）**；**47 task**；[P] 合法性（P0-A/P0-B/P0-R/P1–P5 + P-D1/D2/D3）；逐次台账（M1–M4/R1 真实 id；执行期待回填）；双通道计划；追加批 |
| `checklist.md` | 证据面 | M4.W4.2 | FC→WP→证据；双向覆盖；逐 WP 三值；CP0–CP3；重开；对照物；双通道要点；交付前清单 |
| `note.md` | 三段交接 | M4.W4.3 | 工程过程；交接状态（三值/未闭合项/风险）；最终结果；认知分区；降级；回退；证据 |
| `00_思想锚点.md` | 思想锚点 | M1.W1.1 | 稀疏回滚/抗灾止损/事件-WAL/解耦/无 MVP/D=策略变量/防漂移/反模式 |
| `01_理论推导.md` | 理论锚点 | M1.W1.2 | 复杂度/R(D)/T*,λ/灾难两层/自指可识别性/σ 对数正态/H0 修正 |
| `02_关键验证.md` | 验证锚点 | M3.W3.1 | DJCT 实测/事件保真/550k/验证库/跨域/红队：判据 + 阈值 + 证据路径 |
| `03_实验预注册.md` | 预注册锚点 | M3.W3.2 | 假设/指标/阈值/样本量/null/红先证两跑/停止规则/时间戳/防 p-hacking |
| `05_双轨工程.md` | 双轨工程 | M2.W2.1/W2.2 | §A Track A（sidecar/五时点/逆向补丁/scope/共存）；§B Track B（DJCT/保留/R(D)/σ/去重/滑块） |
| `R1_redteam.md` | 红队报告 | R1.W5.1/W5.2（深化轮 §七 由 R1 追加） | 漂移/漏判据/术语矛盾；拓扑/GN-004 就绪/可机判性；深化轮 HARD/SOFT/NIT 复审 |
| `06_工程规格.md` | **深化轮工程规格（可施工）** | M1（Track A）+ M2（Track B，GL 机械并入 §B） | §0 定位；§1 跨轨共享；§A Track A；§Z/B.Z 未判定；§B Track B |
| `04_测试与红队.md` | **深化轮测试体系** | M3 | 通道 A 八类 / 通道 B / 红队 / 器械自检 + 红先证 / 剧本库 + runner |
| `scenarios/**` | **剧本库与 runner** | M3 | `schema.md` + `runner.py`（stdlib）+ 70 case YAML + redteam 5 YAML |
| `07_GN004_SELFCHECK.md` | **GN-004 就绪自检** | M4.W4.3 | 产物核对 / FC1–FC18 / 术语 / 证据等级 / 双通道 / 写面 / 未判定 Top 5 / HARD=0（自检口径）；§10 追加 T1 记录与修复登记 |
| `08_GN004_T1_20261103.md` | **T1（GN-004）审查报告** | GN-004（独立会话） | T1 spec 冻结前审查 / CAUTION-PASS / HARD=0 / SOFT=11 / NIT=8 / 未独立验证项 |

---

## 三、状态（规划阶段）

| 项 | 状态 |
|---|---|
| 任务 | `cui-panguan-system` · L2 · **`v1.2`（深化轮 WP6）** · 2026-11-03（旧值：`v1` → `v1.1`） |
| 单元 | **未闭合** |
| 四件套 | 已撰写 + GL 合并 + **深化轮刷新**（spec §十四 / topology §十六 / tasks T6 / checklist CP3）；**T1 已拉起（`08` CAUTION-PASS）、R2 HARD=0**（历史引文「未过 T1」保留） |
| 四锚（00/01/02/03） | 已落盘；GL 已对账 |
| 双轨工程（05） | 已落盘；GL 已并入 `spec §D.0` / `topology TB.0`；**深化轮追加 §F 深规格索引** |
| 工程规格（06） | **已落盘**（§B 由 06B 机械并入；06B 临时件已删除） |
| 测试与红队（04 + scenarios） | **已落盘**；runner `--list` = **102**（A=77/B=25）；redteam **35**（2026-11-03 历史基线 70/29） |
| GN-004 自检（07） | **已落盘**；HARD=0（**仅自检口径**）；**不代 GN-004** |
| R1 红队 | 规划期 **已跑**（HARD 6 / SOFT 12 / NIT 6）；HARD 已修；**深化轮复审 §七/§八/§九 已跑（§九：HARD=0）** |
| T1（GN-004） | **已拉起**：`08` 报告 **CAUTION-PASS（HARD=0 / SOFT=11 / NIT=8）**；**未闭合；V1 待人类裁决** |
| V1/V2/V3/V4 | 未开始 |
| WP0 | 未闭合 |
| WP1–WP5 | 未开始 / 未闭合 |
| **WP6（深化轮）** | **未闭合**（规划产物已落盘；R1 复审已跑（§九：HARD=0）；T1 已拉起（`08`：CAUTION-PASS）；**V1 待人类裁决**） |

> **不宣称闭合**；完整状态以 `note.md §二` 与 `checklist.md §二/§三` 为准。

---

## 四、红线速览（详见 `spec.md §七` / `_contract §7`）

- **写面白名单**：`.trae/specs/f38-cui-panguan-system/**`（本 M4 叶深化轮只写 **7 文件**：spec/topology/tasks/checklist/README/note/07）。
- **禁止写入**：`test_reports/**`（只引用）、`.trae/documents/**`、`modules/**`、`opencode/**`、`public/**`、`.eureka/**`、根 `AGENTS.md`。
- **禁止动作**：调用 `question`；kill 进程；重启共享核 4096 / 桥 8770；改 `opencode/` 基线；删/改 `public/**`；越级宣称闭合；同文件后写覆盖先写。
- **不变量速记**：不改 opencode 基线；不改 public/；9.9 = **口径命名常数 `NINE_NINE=9.912`**（历史称恒等式，仅在独立测 `α_ret` 并给区间时可讨论）；D 单位钉死（小时/%/`D=D_exp=gap/2`）；I-G7 强制五时点不可减；Track A 非降级；术语单点（`_contract §4`）。
- **证据纪律**：**9.9 标「口径命名常数 `NINE_NINE=9.912`」**；历史/条件式“恒等式”仅在独立测 `α_ret` 并给区间时；`p*/λ/T*/π/a,b/D*` 标「条件值」；[推导] 随假设；[样本] 不外推；红先证两跑（RED = `AssertionError`）；器械自检不成立 → 当前不可判定。

---

## 五、证据入口

- **规划期证据**：本目录核心文件 + `checklist.md §一`（FC→WP→证据映射，含 FC15–FC18/WP6）+ `topology.md §三`（点级矩阵）/ `§十六`（深化轮 v2 矩阵）。
- **深化轮证据**：`06_工程规格.md`（`SA-15-*` 静态断言锚）、`04_测试与红队.md`（通道 A/B/红队/自检/红先证）、`scenarios/runner.py --list`（70 case）、`07_GN004_SELFCHECK.md`（自检 + 未判定 Top 5 + §10 修复登记）、`08_GN004_T1_20261103.md`（T1 审查报告）。
- **执行期证据（未来）**：`test_reports/**`（按 WP 子目录隔离；规划期只引用、不写）。
- **权威依据**：`.trae/documents/20261102_模块0_崔判官系统*.md`（**9 篇依据 + 1 索引〔文档地图〕**）。
- **证据目录（只读）**：`test_reports/investigation/snapshot_algo_20261102/`、`cui_panguan_northstar_20261102/`、`cui_spec_generalization_20261102/`、`cui_theory_20261102/`、`cui_rpo_20261102/`。
- **决策文档锚点（人类决策说明，非 spec 正文）**：`.trae/documents/20261103_模块14_WP2_root后端决策说明.md`（WP2 root 后端：manifest-root vs git tree OID 的背景/原理/权衡；裁决后以 `_contract §12` 追加为准）。

---

## 六、接续入口

- **深化轮顺序**：先读 `07_GN004_SELFCHECK.md`（HARD=0 自检口径 / 未判定 Top 5）→ 跑 `python .trae\specs\cui-panguan-system\scenarios\runner.py --list` → 确认 `04`/`06`/`scenarios` 落盘 → GL 拉起 T1。
- **下一步**：`tasks.md §二 T6.9`（GL 终验 / gate package）→ `T0.9`（**拉起 T1 / GN-004 独立审查**）→ 过 V1 冻结 → WP1。
- **回退入口**：`topology.md §十`（旧）/ `§十六 16.9`（深化轮）/ `spec.md §十一` / `note.md §六`。
- **未闭合项**：见 `note.md §二`（**T1 已拉起（`08`：CAUTION-PASS）但单元未闭合、WP1–WP6 未闭合、人类 V1–V4 未裁**）。

---

## 七、统一底座细化轮（v3 · append-only，2026-11-04）

> **方向**：人类 2026-11-03 裁决「自建统一底座」；**取消活性 Track A/B 双轨** → `cui.core` + 双适配（`adapters/opencode` / `adapters/eurekaagent`）；分层 root + HAMT/Merkle/分片；Python 核心 + Rust 热路径 + 纯 Python 回退；IDE 按 CUI 时间线 + 保留 Monaco；开源解耦；迁移映射。
> **权威**：`_contract §13/§14`；`spec §十六`；`topology §十七`；`tasks §九`；`checklist §十`。
> **状态**：细化产物已落盘；**未闭合**；GN-004 T1' 未执行；V1.1 待人类裁决。

### 7.1 读序追加

1. [`15_GN004_READINESS.md`](./15_GN004_READINESS.md)——**T1' 就绪包**（产物/FC/术语/证据/双通道/未判定 Top 5；不代裁决）。
2. [`11_统一底座_架构与存储.md`](./11_统一底座_架构与存储.md)——core/ports + 分层 root + 存储 + 迁移。
3. [`12_统一底座_运行时与适配器.md`](./12_统一底座_运行时与适配器.md)——runtime + 双适配 + Python/Rust + 开源 + 迁移。
4. [`13_统一底座_IDE时间线.md`](./13_统一底座_IDE时间线.md)——`cui.timeline` + 归因 + coverage + Monaco + 回退。
5. [`14_统一底座_验证与红队.md`](./14_统一底座_验证与红队.md)——FC19–FC26 / WP7–WP13 / 通道 A/B / RT-U。
6. `_contract §14` → `06 §U` → `04 §10` → `scenarios/refine_unified_plan.md`。
7. `_refine_fragments/{A,B,C,D}_*.md`——append-ready 合并源（不直接生效）。

### 7.2 文件职责追加

| 文件 | 角色 | 关键内容 |
|---|---|---|
| `11_统一底座_架构与存储.md` | 架构/存储深规格 | 分层 root（FANOUT=32/MAX_DEPTH=13/canonical CBOR/proof/shard/GC）、core/ports、迁移 |
| `12_统一底座_运行时与适配器.md` | 运行时/适配器深规格 | runtime/13 端口/双适配差异/PyO3/开源/逐文件迁移 |
| `13_统一底座_IDE时间线.md` | IDE 时间线深规格 | `cui.timeline/1.0.0` 8 方法+`get_content`/归因/coverage/Monaco/旧 baseline 回退 |
| `14_统一底座_验证与红队.md` | 验证深规格 | FC19–FC26/WP7–WP13/通道 A 七面/B-U/RT-U 14/自检/runner |
| `15_GN004_READINESS.md` | T1' 就绪包 | 产物/FC/术语/证据等级/双通道/写面/未判定 Top 5/自检结论 |
| `_contract §14` | 组级契约追加 | 命名/端口/FC-WP/旧 FC 吸收/错误码增量/迁移纪律 |
| `06 §U` | 施工正本追加 | 分层 root+core/ports+双适配+IDE 摘要+`SA-U-*` |
| `04 §10` | 测试追加 | A-ROOT/CORE/ADP/NAT/IDE/OSS/MIG + B-U + RT-U + runner 扩展 |
| `scenarios/refine_unified_plan.md` | 剩余 68 case 计划 | 非 runner 加载；`--list` 实测 102 |

### 7.3 状态追加

| 项 | 状态 |
|---|---|
| 统一底座细化 | **已落盘（未闭合）** |
| FC19–FC26 / WP7–WP13 | **未闭合**（设计就绪；实现未开始） |
| 旧 FC5–FC10 | **已被新 FC 吸收**（不删除） |
| GN-004 T1' | **未执行**（当前不可判定；`15` 仅为输入清单） |
| V1.1 | **待人类裁决** |
| runner `--list` | **70**（当前实测）；扩展投影 138 **未执行** |

> **不宣称闭合**；完整状态以 `note.md §二` 与 `checklist.md §十` 为准。
