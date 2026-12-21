# f38-cui-panguan-system · 崔判官系统 · 证据面（checklist.md）

> **锚位**：本支线**四锚点之「证据面」**（定形 = `spec.md` / 结构 = `topology.md` / 执行 = `tasks.md` / 证据 = 本文件）；交接 = `note.md`。
> **定位**：承载**判据 → 独立证据映射 / 逐 WP 闭合信号 / 检查点（三值）/ 重开条件 / 对照物清单 / 双通道要点 / 交付前校验 / 证据落点**。读者 = 验证者、接续者、GN-004。
> **组级契约**：FC/WP/术语唯一来源 = [`_contract.md`](./_contract.md)；本文件冲突时以 `_contract.md` 为准。
> **纪律**：**判据无独立证据 = 未定义**。勾选至多表示动作完成，**闭合须证据**。
> **不宣称闭合**：三值 = **未闭合**。

---

## 一、闭合判据 → 工作包 → 独立证据映射（双向覆盖）

| 判据 | 承载工作包 | 独立证据（可复算） | 复算命令 / 方式 |
|---|---|---|---|
| **FC1** | WP0 | 四件套 + 四锚（00/01/02/03）**+ `05_双轨工程.md`** 文件存在；关键节存在；术语 grep 对账 | 列文件 + `grep` 关键术语（`稀疏回滚`/`DJCT`/`三治理族 + 五时点`/`9.9`/`D`/`Track A`/`Track B`）与 `_contract §4` 逐项比对；差异表为空 |
| **FC2** | WP0 | `spec.md §2.2` R1–R10 十行 + `§2.3` 修复点归属表 | 逐行核对 `spec.md §2.2/§2.3` ↔ `_contract §2/§3`；无冲突项 |
| **FC3** | WP1 | 泄漏检测断言 RED→GREEN；H0-1..4 / G1/G2/G3 / G-RPO-4/G6 定死；验证库 v2 不读真值 π1/π0 | 两跑记录（RED = `AssertionError`；GREEN 通过）+ 泄漏断言输出；静态 grep 验证库无真值读取 |
| **FC4** | WP1 | I-G7 钳位（`density∈[min,1]`，拒 NaN/±inf）+ 自报降级 + σ 预算/DE host 级集成两跑（`SELFREPORT-DENY` / `DE-CORR` / p90-p95） | host 集成测试 RED/GREEN 记录；钳位非法值反例；自报字段不参与安全判定断言（=0）；DE=5 校正后误升级 ≤0.05 |
| **FC5** | WP2 | Track A **五时点强制 checkpoint（I-G7 不可减）** + sidecar 事件保真 + 逆向补丁 + 只回滚受影响路径；目标文件 MD5 前后对账 | MD5 对账表；回滚后快照；无关文件 MD5 不变断言；减点反例被拒 |
| **FC6** | WP2 | `opencode/` hash 不变；与在飞支线共存（§4.15）；`snapshot:false` 维持/可切换；**G8 回退（三治理族 + 五时点）** | git/hash 断言；共存探针；开关切换测试；G8 回退日志 |
| **FC7** | WP3 | DJCT checkpoint O(Δ)（Δ=0/≤10/100 → 6.4 / 18.6–37.9 / 253.7ms） | benchmark JSON；按 Δ 分档复算；阈值断言 |
| **FC8** | WP3 | `R(D)=a/D+b` 曲线可复算；SA 按最终 root（净变更） | 曲线数据点 + 计数脚本；SA 口径核对（非中间态） |
| **FC9** | WP3 | 集群/跨会话 CAS 去重 + 256-bit OID | 去重率记录；OID 长度断言（256-bit）；对抗生日测试 |
| **FC10** | WP3 | 滑块三档（1h/4h/1d）+ 手动 + 钳位 [15min,7d]；只写 θ；I-G7 五时点不可减 | host 集成；钳位反例（NaN/∞/≤0 拒绝回默认）；减点反例（强制点不减） |
| **FC11** | WP4 | τ_a / π 实测；稀有事件有界审计/部分识别（无 π 只报区间） | 实测记录；区间输出；无点估计断言 |
| **FC12** | WP4 | 550k unique-blob：有界 LRU + 外部归并（586s / 122MB） | benchmark JSON；按 10k/100k/550k 分片复算；内存/墙钟记录 |
| **FC13** | WP4（横切 WP1/WP3） | 跨域 + null 对照（AUROC ≤0.55）+ 红先证两跑 + R(D) 曲线 | 两跑记录（RED = `AssertionError`；GREEN 通过）；跨域表；null AUROC 数值 |
| **FC14** | WP5 | 双轨差异清单 + 技术报告章节 + GN-004 通过/警示放行 + 人类 [V] | 差异表；报告章节；GN-004 记录；[V] 记录 |
| **FC15**（深化轮） | WP6 | `06_工程规格.md` 九项（进程/事件/存储/算法/HostAdapter/错误码/预算/故障/并发恢复安全）逐节存在 + 关键字段 grep + 表行数 ≥ 下限；`SA-15-01..12` 机判（`SA-15-11` = `06 §B` 章节 + 来源标注） | 逐节 `grep` + 表行数统计 + `SA-15-*` 断言输出（`06 §1.7`） |
| **FC16**（深化轮） | WP6 | `04_测试与红队.md` + `scenarios/**` 存在；通道 A 八类矩阵 + 阈值；通道 B 破坏性 15 + 场景 7；`runner.py --list` 可解析；红队 24+NEW≥5；红先证/器械自检模板在案 | `python .trae\specs\cui-panguan-system\scenarios\runner.py --list` → total **102**（A=77/B=25）；`--json` category 分布；`04 §1.9/§3.3` 覆盖矩阵 |
| **FC17**（深化轮） | WP6 | `topology.md §十六` 工作图/点级矩阵/冲突图/MIS/波次/组级包/owner/动态复核齐；`tasks.md §四` 含「组级包/组级 owner」+ `task_id`；每波 `[P]` 逐对复算；无固定级数/无压平/无缩宽 | 矩阵逐对复算 + MIS 重算（3/1/1）+ 台账字段断言 + `topology §十六 16.10` 自检 A–F |
| **FC18**（深化轮） | WP6 | `07_GN004_SELFCHECK.md` §0–§9（10 节）齐（元信息/产物/FC1–FC18/术语/证据等级/双通道/写面/未判定/复算/声明）；**HARD=0（仅自检口径）**；未判定 Top 5 显式；不代 GN-004 裁决 | `07` 自检表 + 术语 grep 对账 + 未判定清单 + 「T1 未拉起」声明 |

> **细化轮吸收注（2026-11-04，append-only）**：FC5–FC10 行**原文保留**；其活性判据**部分/已被**新 FC 吸收——**FC5 部分吸收**（机制→FC20+FC21；抗灾面→FC27-C）；FC6→FC21；FC7→FC19；**FC8 部分吸收**（机制→FC19+FC20；SA/R(D)→FC27-B）；FC9→FC19；FC10→FC20+FC21。新证据映射见 §十；旧证据降为历史基线/迁移输入，不删除。

### 1.1 双向覆盖核对

- **判据 → 工作包（无漏）**：
  - WP0：FC1、FC2
  - WP1：FC3、FC4（+ FC13 横切）
  - WP2：FC5、FC6
  - WP3：FC7、FC8、FC9、FC10（+ FC13 横切）
  - WP4：FC11、FC12、FC13
  - WP5：FC14
  - **WP6：FC15、FC16、FC17、FC18**
  - **每条 FC 至少 1 个 WP，无漏。**
- **工作包 → 判据（无余）**：
  - WP0 → FC1/FC2；WP1 → FC3/FC4；WP2 → FC5/FC6；WP3 → FC7–FC10；WP4 → FC11–FC13；WP5 → FC14；**WP6 → FC15–FC18**。
  - **每个 WP 至少 1 条 FC，无余。**
- **跨点判据**：
  - **FC13 横切 WP1（验证库）/ WP3（实现）/ WP4（执行）**——跨域 + null + 红先证 + R(D) 曲线在三处均须出现，WP4 为最终收口。
  - **FC1 横切全部**——所有 WP 的产物均须与 `_contract §4` 术语一致。
  - **FC15 横切 WP2/WP3**（施工规格）；**FC16 横切 WP2/WP3/WP4**（执行期用例）；**FC17 横切 WP0 + 全部 WP**（委派/拓扑）；**FC18 横切全部**（就绪自检）。
- **两表说明（深化轮）**：FC1–FC14 表（上文）+ FC15–FC18 表（本节追加）**合并构成完整双向覆盖**；WP6 的 4 条判据与 FC15–FC18 一一对应（无余），FC1–FC14 的既有映射不变（无漏）。
- **细化轮扩展载体（2026-11-04，append-only）**：FC17 原 WP6 映射**保留**；细化轮扩展承载 = **`topology.md §十七` + `tasks.md §九`**。FC18 原 WP6 映射**保留**；细化轮扩展承载 = **`15_GN004_READINESS.md`**。FC15 扩展 = **`06 §U`**；FC16 扩展 = **`04 §10`**。旧行不删除。

---

## 二、逐工作包闭合信号（三值）

| 工作包 | 闭合信号（必须可机判或可复算） | 三值 | 证据路径 |
|---|---|---|---|
| **WP0** | 四件套 + 四锚齐备；FC2 对账无冲突；T1 无 HARD | **未闭合** | 本目录 + `_contract` + T1 记录 |
| **WP1** | FC3 泄漏断言 RED→GREEN；FC4 I-G7/自报降级/σ 两跑 | **未闭合** | 执行期 `test_reports/**`（登记） |
| **WP2** | FC5 MD5 对账 + 回滚快照；FC6 hash 不变 + 共存 + 开关 | **未闭合** | 执行期 `test_reports/**`（登记） |
| **WP3** | FC7 O(Δ) + FC8 曲线/SA + FC9 去重/OID + FC10 滑块/钳位/减点 | **未闭合** | 执行期 `test_reports/**`（登记） |
| **WP4** | FC11 τ_a/π 区间 + FC12 550k + FC13 跨域/null/红先证 | **未闭合** | 执行期 `test_reports/**`（登记） |
| **WP5** | FC14 差异表 + 报告 + GN-004 + [V] | **未闭合** | 差异表 + GN-004 记录 + [V] |
| **WP6**（深化轮） | FC15 06 九项可施工 + FC16 04/剧本/红队可执行 + FC17 拓扑/台账可复算 + FC18 07 自检 HARD=0（自检口径） | **未闭合** | `06_工程规格.md` / `04_测试与红队.md` / `scenarios/**` / `07_GN004_SELFCHECK.md` |

> 任一点证据缺失或器械自检不成立 → 该点判 **`当前不可判定`**（不得降级为「默认完成」）。
> 同一检查点连续 2 次仍不可判定 → **必须升级请示**（子代理返回闸门包；主线程 `question`），不得继续静默搁置。

---

## 三、检查点（三值）

| 检查点 | 判据 | 状态 |
|---|---|---|
| **CP0** 规划产物齐备 + T1 通过 | 6 文件存在；四锚（00/01/02/03）齐备或登记不可判定；FC↔WP 双向覆盖无漏无余；R1 红队已跑；T1 无 HARD | **未闭合** |
| **CP1** 首批收口 | WP0+WP1 达判据（FC1–FC4）；V1 已过；WP2 可开工 | **未闭合** |
| **CP2** 交付 | WP0–WP5 全部达判据（FC1–FC14）；V2/V3/V4 记录在案；GN-004 T3 通过/警示放行 | **未闭合** |
| **CP3** 深化轮就绪 | FC15–FC18 落点齐 + 双向覆盖两表（无漏无余）+ `07_GN004_SELFCHECK.md` HARD=0（**仅自检口径**）+ R1 深化复审已跑（§九：HARD=0，DEEP-H01 已闭环）+ **T1 已拉起（`08`：CAUTION-PASS；HARD=0/SOFT=11/NIT=8）** | **未闭合**（V1 待人类裁决；WP6 未闭合） |

---

## 四、重开条件

| 触发 | 动作 |
|---|---|
| `_contract` 术语/裁决/FC/WP 变更 | 重评 FC1/FC2；更新 `spec.md §2.2/§2.3/§三`、`tasks.md §二`、本文件 §一 |
| 00/01/02/03/05 实际内容与契约不符 | 重评对应 WP0 判据；更新术语对账与 FC1 |
| Track A/B 边界被推翻 | 重评 FC5–FC10 与 `spec §双轨`；呈 V1 重裁 |
| V2/V3 未通过 | WP2/WP3 回退；不放行 WP4/WP5 |
| 新增契约（s0601） | 重评接口/契约测试与 FC；public 变更由 Geass/人类执行 |
| 人类裁定 D/σ/RPO 口径变化 | 重评 FC2/FC3/FC8；重跑 M1/M3/M4/R1 |
| 器械自检失败 / 判据恒真 | 该案判当前不可判定；修正判据后重跑红先证 |

---

## 五、对照物清单（独立审查必备输入）

- [ ] `spec.md`（定形面）
- [ ] `topology.md`（结构面）
- [ ] `tasks.md`（执行面）
- [ ] `checklist.md`（证据面，本文件）
- [ ] `_contract.md`（组级契约）
- [ ] `00_思想锚点.md`（M1）
- [ ] `01_理论推导.md`（M1）
- [ ] `02_关键验证.md`（M3）
- [ ] `03_实验预注册.md`（M3）
- [ ] `05_双轨工程.md`（M2；含 §A/§B）
- [ ] `R1_redteam.md`（R1）
- [ ] `06_工程规格.md`（深化轮；§0/§1/§A/§B）
- [ ] `04_测试与红队.md`（深化轮；§0–§9）
- [ ] `scenarios/**`（README / schema / runner / 10 case YAML / redteam 5 YAML）
- [ ] `07_GN004_SELFCHECK.md`（深化轮新建；自检 ≠ 独立审查）
- [ ] 点级矩阵（`topology.md §三`；深化轮见 `§十六`）
- [ ] 冲突图 + 最大独立集（`topology.md §四/§五`）
- [ ] 调度设计（`topology.md §六`）
- [ ] 逐次委派台账（`tasks.md §四`）
- [ ] 双通道测试计划（`tasks.md §六`）
- [ ] 假设清单（`topology.md §十二`，已验证 vs 推断）
- [ ] 回退点清单（`topology.md §十`）
- [ ] 逐点委派就绪 brief（`topology.md §八`）
- [ ] `note.md`（三段交接）
- [ ] `README.md`（索引）
- [ ] **变更记录：各锚 append-only 变更区**（`spec §十三` / `tasks §七` / `topology §十四` / `05 §F.5` / `_contract §11`）

> **缺任一 → 审查不可进行，判 `当前不可判定`（组织不可评定）**。
> **只读依据（不计入缺件阻断，但 GN-004 核验 [实证] 数值时须抽查）**：`.trae/documents/20261102_模块0_崔判官系统*.md`（9 篇）+ `test_reports/investigation/{snapshot_algo,cui_panguan_northstar,cui_spec_generalization,cui_theory,cui_rpo}_20261102/`（5 目录）。
> **当前状态**：规划产物 00/01/02/03/05 + 四件套 + R1 均已落盘；R1 红队已跑（HARD 6 已修）；深化轮 06/04/scenarios/07 已落盘；**R1 深化复审已跑（§九：HARD=0）；T1（GN-004）已拉起（`08`：CAUTION-PASS）；状态仍未闭合，V1 待人类裁决**。

---

## 六、双通道测试要点

- 通道 A（过饱和机械化）+ 通道 B（提示词注入 → 端到端逐环机判），**两通道全绿才进人类活测**。
- **器械自检**：报红/绿前提交「观测动作确实发生」证据（reload = `timeOrigin` 变 + `nav_type=reload`；DOM = 命中数 >0；注入 = 核侧可检索；进程 = PID/端口 owner 一致；段账本 = 大小/行数/哈希；日志 = 本轮时间戳）；不成立 → `当前不可判定`。
- **红先证（两跑制）**：RED = 反事实断言期望 `AssertionError`；GREEN = 正向断言通过；两跑都成立方判「非恒真」。
- **行为系统必须走提示词注入范式**，不得以 UI 点选代替；纯 UI 形态类验证才允许 UI 手法单独收口。
- **单次 ≤5min**；超时拆批/请示；无可见窗；offset 领用；不碰 4096/8770/baseline。
- **本计划无法执行时**（无装置窗口/无 live 分配）→ 如实登记 `当前不可判定` + 理由，**禁止用静态断言冒充实测**。

**深化轮（WP6）双通道引用**：

- **通道 A 测试矩阵**：`04 §1`（八类：contract/property/integration/performance/fault/concurrency/security/calibration，每类「最低层钉一次 + 黄金路径 + 故障注入」三件套）。
- **通道 B 破坏性/场景**：`04 §2.3/§2.4`（B-DES-01..15 + B-SCN-01..07；提示词注入范式 + 八环逐环机判；**仅 UI 点选 ≠ 通过**）。
- **红队总回归**：`04 §3`（H0 4 + H1 6 + H2 10 + H3 4 = 24 + NEW 5；`case_id → expected → baseline → evidence → owner`）。
- **scenarios runner**：`scenarios/runner.py`（`--list`/`--channel A|B`/`--case`/`--deadline`/`--json`/`--dry-run`/`--live`/`--offset`/`--temp-dir`）；`--list` → total **102**（A=77/B=25）、redteam **35**。
- **逐案器械自检**：`04 §4.1`（benchmark/注入/进程端口/DOM/reload/文档静态）→ 自检不成立即 `UNDECIDABLE`。
- **红先证两跑**：`04 §4.2`（RED=`AssertionError` ∧ GREEN=通过；runner builtin `redgreen.pair_ok`）；external `not_run` 不判非恒真。
- **纪律**：剧本齐备 ≠ 产品通过；Track A/B 未落地 ⇒ 执行期 verdict = `UNDECIDABLE`；**不得只用 UI 点选**。

### 6.1 逐 WP 证据落点

| WP | 通道 A 证据 | 通道 B 证据 | 落点 |
|---|---|---|---|
| WP0 | 静态断言 + 术语 grep + 双向覆盖 | 认知探针（fresh general；修复前红） | 本目录（规划期）；执行期 `test_reports/**` |
| WP1 | 泄漏断言两跑 + I-G7 钳位 + σ/DE | 注入降点/自报安全 → 拒绝/降级 | `test_reports/**`（执行期） |
| WP2 | MD5 + hash + 事件保真 + 共存 | 注入写入 → checkpoint/回滚逐环机判 | `test_reports/**`（执行期） |
| WP3 | O(Δ) + 曲线/SA + 去重/OID + 滑块 | 注入调滑块/高风险命令 → 只 θ 变/五时点不减 | `test_reports/**`（执行期） |
| WP4 | 550k + 跨域/null + τ_a/π + 红先证 | 真实回合注入 → O(Δ)/回滚/覆盖率 | `test_reports/**`（执行期） |
| WP5 | 差异表 + 报告 + GN-004 | 人类 [V] 终验（非机器替代） | 差异表 + GN-004 + [V] |
| WP6 | `06` 静态断言（SA-15）+ `04` 八类矩阵 + runner `--list` + 红队基线 | 破坏性剧本（B-DES）+ 场景（B-SCN）+ 红队 NEW + 八环机判 | `06`/`04`/`scenarios`/`07`；执行期 `test_reports/**`（登记） |

---

## 七、交付前校验清单

- [ ] 全部闭合判据（FC1–FC14）的闭合信号已满足
- [ ] 判据镜像 / 跨点判据（FC13 横切 WP1/WP3/WP4；FC1 横切全部）对账差异清单为空
- [ ] `note.md` 终态处理已标注
- [ ] 三段交接结构完整（过程 + 状态 + 结果；`spec.md §十` / `tasks.md §八` / 本文件 §九 / `note.md`）
- [ ] 未闭合项已显式标记（非沉默）
- [ ] 锚点更新含 `topology.md`
- [ ] `[V]` 节点记录在案（V1–V4；GN-004 独立审查 + 人类裁决）
- [ ] 双轨差异清单已登记，无误用一轨掩盖另一轨
- [ ] 证据等级纪律：**9.9 标「口径命名常数 `NINE_NINE=9.912`」**；历史/条件式“恒等式”仅在独立测 `α_ret` 并给区间时；`p*/λ/T*/π/a,b/D*` 标「条件值」；[推导] 随假设；[样本] 不外推
- [ ] 红线核查：未写 `test_reports/**`（规划期）、未写 `public/**`、未改 `opencode/`、未越界
- [ ] **深化轮专项 · 06**：接口签名（`cui.trackA`/`cui.signals`/`cui.djct`/`cui.control`）/错误码分段/预算/故障/并发/安全九项齐（FC15）
- [ ] **深化轮专项 · 04**：通道 A 八类 + 通道 B 破坏性 15/场景 7 + 红队 24+NEW≥5 + 覆盖矩阵无空白（FC16）
- [ ] **深化轮专项 · 07**：§0–§9（10 节）齐 + HARD=0（**自检口径**）+ 未判定 Top 5 + 「不代 GN-004 裁决」（FC18）
- [ ] **深化轮专项 · topology**：`§十六` 树级自检 A–F 全过 + 台账组级包/owner + `[P]` 逐对复算（FC17）
- [ ] **深化轮专项 · 只读/清理**：06/04/scenarios/07 作为本叶只读输入未被改写；`06B_TrackB_深规格.md` 临时件已由 GL 删除

---

## 八、证据落点

| 判据 / 工作包 | 主落点（证据文件） | 第二落点（台账 / note） |
|---|---|---|
| FC1 | 本目录文件 + 术语 grep 输出 | `note.md §七` |
| FC2 | `spec.md §2.2/§2.3` | `_contract §2/§3`（引用） |
| FC3 / FC4（WP1） | 执行期 `test_reports/**`（登记） | `tasks.md §四` |
| FC5 / FC6（WP2） | 执行期 `test_reports/**` + MD5 对账 | `tasks.md §四` + `note.md` |
| FC7–FC10（WP3） | 执行期 benchmark/去重/滑块证据 | `tasks.md §四` + `note.md` |
| FC11–FC13（WP4） | 执行期实测/预注册/两跑记录 | 本文件 §一 + `note.md` |
| FC14（WP5） | 双轨差异表 + GN-004 记录 + [V] 记录 | `note.md §四 审查记录` |
| FC15（WP6） | `06_工程规格.md`（§1/§A/§B）+ `SA-15-*` grep 输出 | `note.md §七` + `tasks.md §四` |
| FC16（WP6） | `04_测试与红队.md` + `scenarios/**` + `runner.py --list/--json` | `note.md §七` + `tasks.md §四` |
| FC17（WP6） | `topology.md §十六` 自检 A–F + MIS 重算 + `tasks.md §四` 台账 | `note.md §七` |
| FC18（WP6） | `07_GN004_SELFCHECK.md`（§0–§9（10 节）+ HARD=0 自检 + 未判定） | `note.md §七` |

---

## 九、交接状态（三段，强制）

> **旧表述保留（v1.1，原文引文）**：
> - **(1) 工程过程**：从 `_contract §5` 的 FC1–FC14 反推证据；按「每边界契约最低层钉一次 + 每用户可见流程一条黄金路径 + 每类故障一个注入用例」铺双通道；为每案设计红先证与器械自检；建立 FC↔WP 双向覆盖与三值；R1 红队后修 HARD（S01–S06）。
> - **(2) 交接状态**：**证据面撰写完成；FC1–FC14 三值全部 `未闭合`；CP0 待 T1（GN-004）通过；CP1/CP2 未闭合** · 三值 = **未闭合**。
> - **(3) 最终结果**：FC→WP→证据映射 + 双向覆盖核对 + 逐 WP 三值 + 检查点 + 重开条件 + 对照物 + 双通道 + 交付前清单 + 证据落点；未闭合项 = **T1（GN-004）未拉起、全部执行期证据未取得**；接续入口 = CP0 → `tasks.md §二 T0.9`（T1 拉取）。

**v1.2（深化轮）刷新**：

- **(1) 工程过程**：在 FC1–FC14 之外追加 FC15–FC18（挂 WP6）→ 映射 06（FC15）/ 04+scenarios（FC16）/ topology+tasks（FC17）/ 07（FC18）→ 补齐六类双通道引用（04 测试矩阵 / scenarios runner / 红队回归 / 逐案器械自检 / 红先证）→ 新增 CP3；R1 深化复审（W3）已跑（§九：HARD=0）。
- **(2) 交接状态**：**FC1–FC14 + FC15–FC18 三值全部 `未闭合`；WP6 = `未闭合`；CP3 = `未闭合`（R1 复审已跑（§九：HARD=0）+ 历史引文「T1 未拉起」；**现状：T1 已拉起（`08` CAUTION-PASS）、R2 HARD=0**）；CP0 待 T1；CP1/CP2 未闭合** · 三值 = **未闭合**。
- **(3) 最终结果**：FC→WP→证据映射（两表：FC1–FC14 + FC15–FC18）+ 双向覆盖核对（含 WP6，无漏无余）+ 逐 WP 三值（含 WP6）+ 检查点 CP0–CP3 + 重开条件 + 对照物（含 06/04/scenarios/07）+ 双通道（含深化轮引用）+ 交付前清单（含深化轮专项）+ 证据落点（含 WP6）；未闭合项 = **历史引文「T1（GN-004）未拉起」；现状：T1 已拉起（`08` CAUTION-PASS）、R2 HARD=0；全部执行期证据未取得**；接续入口 = 先读 `07_GN004_SELFCHECK.md` → 跑 `scenarios/runner.py --list` → CP3 → `tasks.md §二 T6.9` → CP0/T1。

---

## 十、统一底座细化轮（v3 · append-only，2026-11-04）

> **性质**：追加；**不改** §一–§九 与 FC1–FC18 行。权威 = `_contract §14/§15/§16/§17`；细则 = `14_统一底座_验证与红队.md`；就绪包 = `15_GN004_READINESS.md`。
> **⚠️ 结果 vs 机制**：`FC19–FC26` 全绿 = **平台机制正确**，**≠ CUI 抗灾达成**；抗灾达成须 **FC27**（RTO/SA/稀疏恢复/事件保真/五时点灾难可达性）+ 人类 `[V]`。`FC28`（测试/红队升级）与 `FC29`（性能预注册）是支撑门。
> **纪律**：判据无独立证据 = 未定义；勾选 ≠ 闭合；旧 FC5–FC10 只标「部分/已被吸收」，**不删除**；FC5/FC8 不得再写旧式「全吸收」。

### 10.1 FC19–FC29 → WP → 独立证据（追加表）

| 判据 | 承载工作包 | 独立证据（可复算） | 复算命令 / 方式 |
|---|---|---|---|
| **FC19** | WP8 | `11` / `06 §U` 的节点/哈希/序列化/路径/算法/proof/分片/并发/GC/版本/迁移节齐；`SA-U-01..12` 命中；`A-ROOT-01..12` | `grep -c '^### §U\.' 06` ≥10；`grep 'FANOUT = 32'`/`MAX_DEPTH = 13`；`--case A-ROOT-01..12`；`evidence/wp8_root*.json` |
| **FC20** | WP7 | 7 子模块边界 + 13 端口（9 必需）+ 依赖规则；`A-CORE-01..05` | `python tools/check_imports.py --root cui --json` → `cycle=0/adapter_to_core=0/host_leak=0/core_io=0`；`evidence/wp7_core.json` |
| **FC21** | WP9 | 两适配器边界表（事件/路径/五时点/生命周期/设置/治理）+ `A-ADP-01..09` | `grep` 适配器节 + 导入检查 `adapter_to_core=0 ∧ host_leak=0`；`evidence/wp9_adapters.json` + `diff_matrix.json` |
| **FC22** | WP10 | 热路径 + PyO3 + 纯 Python 回退 + `A-NAT-01..07` | `evidence/wp10_native.json` → `byte_identical=true` 或 `python_only_pass=true`；`pytest -q tests/native` |
| **FC23** | WP11 | `13` 的 8 方法+`get_content` + hunk 归因 + coverage + Monaco + 回退 12 行；`A-IDE-01..07` | `13` 节存在 + `evidence/wp11_ide.json`；`--case A-IDE-01..07` |
| **FC24** | WP12 | 核心纯度/适配器薄/协议稳/可选依赖/安全默认/文档；`A-OSS-01..06` | 导入检查 + 依赖清单 grep + `evidence/wp12_oss.json` |
| **FC25** | WP13 | 20 攻击面 + 双通道 + 红先证 + 器械自检；`RT-U-01..20` | `14` + `04 §10` + `scenarios` + `evidence/cui/verify/*` |
| **FC26** | WP12 | keep/refactor/retire 逐文件 + 旧测试保持绿 + 旧证据仅迁移输入；`A-MIG-01..03` | `11 §9` + `12 §7` + `migration_test_map.json` + `evidence/wp12_migration.json` |
| **FC27** | WP14 | RTO/SA/稀疏恢复/事件保真/五时点灾难可达性；`A-ANTI-01..05` + `B-ANTI-01..05` | `14 §1 FC27` + `evidence/cui_anti_disaster/{rto,sa,sparse_recovery,event_fidelity,five_timepoint_coverage}.json` |
| **FC28** | WP13 | 通道 A 新 surface + 通道 B `B-U-01..08` + 红队 `RT-U-01..20` + 红先证/自检 + 覆盖无空白 | `20` + `04 §10.8` + `scenarios/**` |
| **FC29** | WP13 | 性能预注册可复算；阈值单点；`[未实测]` 诚实标注 | `19` + `03 §2.8/§10` + `evidence/cui_perf/*` |

> **P3.2 DR drill 交叉证据（append-only，2026-11-05）**：`test_reports/ursl/p3_2_dr_20261105/**`（4 场景 / 53 项 PASS）可作为 **FC27-C 稀疏恢复 + journal/ROOT 一致性** 的真实 FS 镜像补充证据；但 **FC27-A RTO / FC27-B SA 仍 `[未实测]`**（drill 输出 `rto_ms=null`/`sa=null`），FC27-D/E 未重跑。**FC27/CP5 三值不变（未闭合）**；本交叉证据不替代 FC27 五项证据包，不代 GN-004 / 人类 [V]。DR-F1/DR-F2 两处 P0 已在模块14 `cui/core/runtime.py` 修复（见 `14 §15.7` 与 `.trae/documents/20261105_模块14_DR演练与底座修复.md`）。

### 10.2 双向覆盖（无漏无余）

- **FC → WP**：FC19→WP8；FC20→WP7；FC21→WP9；FC22→WP10；FC23→WP11；FC24→WP12；FC25→WP13；FC26→WP12；**FC27→WP14；FC28→WP13；FC29→WP13**。
- **WP → FC**：WP7→FC20；WP8→FC19；WP9→FC21；WP10→FC22；WP11→FC23；WP12→FC24+FC26；WP13→FC25+FC28+FC29；**WP14→FC27**。
- **无漏**：每条新 FC ≥1 WP。**无余**：每个新 WP ≥1 FC（WP12 承载 2 条，WP13 承载 3 条，均属本 WP）。
- **旧映射不变**：FC1–FC18 ↔ WP0–WP6 原表保留；WP2/WP3 标「已被吸收」（→ WP7–WP10）；FC5/FC8 = **部分吸收**（FC5 抗灾面→FC27-C；FC8 SA→FC27-B）；其余 FC6/FC7/FC9/FC10 标「已被新 FC 吸收」；FC1–FC4/FC11–FC14 不变；FC15–FC18 扩展。

### 10.3 逐 WP 闭合信号（三值）

| 工作包 | 闭合信号（可机判/可复算） | 三值 | 证据路径 |
|---|---|---|---|
| **WP7** | FC20：导入图/端口/替身/不变量 | **未闭合** | `evidence/wp7_core.json` |
| **WP8** | FC19：root/OID/proof/merge/gc/bench/迁移 | **未闭合** | `evidence/wp8_root*.json` |
| **WP9** | FC21：事件/scope/零基线/G8/钳位/权限/一致 | **未闭合** | `evidence/wp9_adapters.json` |
| **WP10** | FC22：双后端字节等/fuzz/回退/打包 | **未闭合** | `evidence/wp10_native.json` |
| **WP11** | FC23：API/归因/coverage/回退/分页 | **未闭合** | `evidence/wp11_ide.json` |
| **WP12** | FC24+FC26：semver/依赖/安全/文档 + 迁移 | **未闭合** | `evidence/wp12_*.json` |
| **WP13** | FC25+FC28+FC29：攻击面 20 + 双通道 + 红先证/自检 + 性能预注册 | **未闭合** | `20`/`19` + `04 §10.8` + `evidence/cui/verify/*` |
| **WP14** | FC27：RTO/SA/稀疏恢复/事件保真/五时点灾难可达性 | **未闭合** | `evidence/cui_anti_disaster/*` |

> 任一点证据缺失或器械自检不成立 → **`当前不可判定`**；连续 2 检查点仍不可判定 → 升级（返回闸门包/主线程 `question`）。

### 10.4 检查点（追加 CP4/CP5）

| 检查点 | 判据 | 状态 |
|---|---|---|
| **CP4** 统一底座就绪 | FC19–FC29 落点齐；WP7–WP14 双向覆盖无漏无余；旧 FC 吸收标签齐；通道 A/B/`RT-U` 设计齐；`15_GN004_READINESS.md` 输入清单齐；T1'/R3 已过、**R4 未执行** | **未闭合** |
| **CP5** V1 抗灾门 | ① **FC27-A..E 五项证据全证**（RTO/SA/稀疏恢复/事件保真/五时点 coverage；任一项 `undecidable` 或 `[未实测]` ⇒ 未达成）；② **FC19–FC26 机制证据齐**（**前提，不替代**；不得以机制全绿替代抗灾）；③ **`19` 预注册可复算**（假设/指标/阈值/样本量/null/对照/红先证/停止规则/时间戳）；④ **`20` 可执行**（YAML 已落盘 + runner 已注册；**不得以 `planned_not_in_runner` 替代**；B 案未接 live 执行时返回 `UNDECIDABLE`）；⑤ **GN-004 R4 无 HARD**（独立拉起；CP5 不代裁决）；⑥ **人类 `[V]`** | **未闭合** |

> **CP5 ↔ `18A §5.2` 逐条对应**：CP5①↔18A-1（FC27-A..E 五项）；CP5②↔18A-2（FC19–FC26 前提）；CP5③↔18A-3（`19` 可复算）；CP5④↔18A-4（`20` 可执行；R2 收紧为“YAML 已落盘 + runner 已注册”，不接受仅 `planned_not_in_runner`）；CP5⑤↔18A-5（GN-004 无 HARD；R2 明确为 **R4**）；CP5⑥↔18A-6（人类 `[V]`）。
> **三值**：CP5 = `未闭合`；**不得以 FC19–FC26 全绿替代 CP5**；不得以 `FC19–FC26` 机制正确宣称 CUI 抗灾达成。

### 10.5 双通道要点（v3）

- **通道 A**：`04 §10` 面（root/core/adapter/native/ide/oss/migration/algorithm/git/fix）+ 新 category；本轮 32 case 已落盘 `scenarios/refine/*.yaml`；每类三件套齐；`uncovered_dimensions==[]` 或显式登记 `planned_not_in_runner`。
- **通道 B**：`04 §10`（`B-U-01..08` + `B-ANTI-01..05`）；10 环逐环机判；**仅 UI 点选 ≠ 通过**；未接 live 执行器 ⇒ `UNDECIDABLE`。
- **红队**：`RT-U-01..20`（root collision / path traversal / partial write / GC wrong-delete / adapter privilege / IDE misattribution / legacy fallback / proof forgery / shard split-brain / rename confusion / canonical ambiguity / native-Python divergence / config-theta tamper / out-of-band attribution + Git hooks/filters / metadata 伪造 / true-O(1) 退化 / 550k 内存 / 灾难可达性伪造 / RTO-SA 伪造）。
- **器械自检**：八类观测（benchmark/注入/进程端口/DOM/reload/文档静态/段账本/日志）；不成立 ⇒ `UNDECIDABLE`。
- **红先证**：每条新/改判据 RED=`AssertionError` ∧ GREEN=通过；`pair_ok=false` 不得判绿。
- **runner**：落盘前 `--list` **70（A=48/B=22）**；本轮落盘 **32（A=29/B=3；6 YAML，含 `A-GIT-01..11`）**；落盘后 `--list` 实测 **102（A=77/B=25，load_errors=0）**；旧 138/167 未落盘，不得写成实测。
- **纪律**：剧本齐备 ≠ 产品通过；未落地 ⇒ `UNDECIDABLE`；不代 GN-004 裁决。

### 10.6 逐 WP 证据落点（v3）

| WP | 通道 A | 通道 B | 主落点 | 第二落点 |
|---|---|---|---|---|
| WP7 | `A-CORE-01..05` | `B-U-01`（checkpoint/rollback 环） | `evidence/wp7_core.json` | `tasks §九` + `note §一` |
| WP8 | `A-ROOT-01..12` | `B-U-01`（root 环） | `evidence/wp8_root*.json` | 同上 |
| WP9 | `A-ADP-01..09` | `B-U-01/02/04/05` | `evidence/wp9_adapters.json` | 同上 |
| WP10 | `A-NAT-01..07` | `B-U-01`（OID 对账） | `evidence/wp10_native.json` | 同上 |
| WP11 | `A-IDE-01..07` | `B-U-03/04` | `evidence/wp11_ide.json` | 同上 |
| WP12 | `A-OSS-01..06` + `A-MIG-01..03` | `B-U-03/05` | `evidence/wp12_*.json` | 同上 |
| WP13 | `RT-U-01..20` + 覆盖矩阵 + `A-FIX-01..02` + `A-ALG-01..05` + `A-GIT-01..11` + `A-ROOT-13..17` | `B-U-01..08`（含 B-U-06..08） | `evidence/cui/verify/*` | `15` + `note §一` + `20` |
| WP14 | `A-ANTI-01..05` + `RT-ANTI` | `B-ANTI-01..05` | `evidence/cui_anti_disaster/*` | `14 §15` + `19/20` |

### 10.7 重开条件（v3 追加）

| 触发 | 动作 |
|---|---|
| `_contract §14` 命名/FC/WP 变更 | 重评 FC19–FC26 与 `11`–`14`；同步四件套；不删旧 FC |
| 分层 root 参数（FANOUT/DEPTH/序列化/分片键）变更 | 重评 FC19 与 `SA-U-*`；重跑 A-ROOT；旧参数以引文保留 |
| 分片方案（256 hash-range / 首组件）变更 | 重评 FC19/H-ALG-01；重跑 A-ROOT-13；`SHARD_COUNT_FIXED` 单点 |
| keep 参数（keep_last_n_roots / keep_versions_per_path）变更 | 重评 FC19-9；重跑 A-ROOT-08；禁止回到单义 K=7 |
| FC27 RTO/SA/稀疏/事件/五时点阈值变更 | 重评 FC27；重跑 A-ANTI/B-ANTI；不得事后放宽 |
| FC28/FC29 计数或阈值变更 | 重评 FC28/FC29；同步 19/20/03/04/scenarios；投影不得写成实测 |
| 双适配边界被推翻 | 重评 FC21；回 `_contract §13.2` |
| Python/Rust 逐字节对拍失败 | FC22 = `当前不可判定`；回纯 Python 基线 |
| IDE 时间线 API/回退矩阵变更 | 重评 FC23；重跑 A-IDE/RT-IDE |
| 迁移映射与旧测试冲突 | 回 `12 §7`；旧模块只读保留；不静默改断言 |
| 器械自检失败 / 判据恒真 | 该案 `当前不可判定`；修正后重跑红先证 |

### 10.8 交接状态（v3 刷新；v1.2 原文保留）

- **(1) 工程过程**：`_contract §14` 追加 → A/B/C/D 四叶产出 `11`–`14` + fragments → GL 合并 `06 §U` / `04 §10` / 四件套 §十六/§十七/§九/§十 → `15` 就绪包。
- **(2) 交接状态**：**FC19–FC29 三值全部 `未闭合`；WP7–WP14 `未闭合`；CP4/CP5 `未闭合`；GN-004 T1'/R3 已过、**R4 未执行**；V1.1 待人类裁决** · 三值 = **未闭合**。
- **(3) 最终结果**：新增 FC19–FC29 → WP7–WP14 映射 + 双向覆盖 + CP4/CP5 + 双通道 + 证据落点；未闭合项 = **实现未开始、R4 未执行、迁移未实施、FC27 五项未实测**；接续入口 = `15_GN004_READINESS.md` → `topology §十七` → `tasks §九 T7.1 / T7.14`。

### 10.9 Git 适配器（v3 追加，2026-11-04）

- 契约 = `_contract §15`（`cui.adapters.git/1.0.0`；`GitExportPort` 不计 core 13 端口）；测试 = `A-GIT-01..11`（唯一索引，已落盘 `scenarios/refine/git.yaml`；external 未执行前仍 `UNDECIDABLE`）；证据 = `evidence/A-GIT-*/`。
- 判据：`A-GIT-01` 确定性；`A-GIT-02` 安全硬化（hooks/filters/aliases/fsmonitor/outbound=0）；`A-GIT-03` root 不变；`A-GIT-04` 破坏性命令阻断；`A-GIT-05` 不支持面 `undecidable` + `loss_matrix`；`A-GIT-06` 对象格式 / 无 git-tree root；`A-GIT-07` 70k/550k 预算；`A-GIT-08` 恶意仓注入；`A-GIT-09` 零基线（`sha256_tree` 主、git 辅助三态）；`A-GIT-10` capability/scope/audit；`A-GIT-11` 契约静态（`§15` 12 小节 + 方法/错误码/生命周期）。
- 三值：**未闭合/当前不可判定**；不得计入 FC24 证据。

### 10.10 全方位修复登记（v4，2026-11-04）

- **FC27 抗灾不变量（WP14）**：A-ANTI-01..05 + B-ANTI-01..05；证据 `evidence/cui_anti_disaster/*`；**FC19–FC26 全绿 ≠ 抗灾达成**。
- **FC28 测试/红队升级（WP13）**：本轮落盘 32（A=29/B=3；6 YAML，含 `A-GIT-01..11`）；落盘后 `--list` 实测 102（A=77/B=25，load_errors=0）；`RT-U-01..20`；`B-U-01..08`；external/live 未执行前仍 `UNDECIDABLE`；旧 138/167 未落盘。
- **FC29 性能预注册（WP13）**：`19`；阈值单点 10/50/300 + 600s/150MB/1GB；未实测标 `[未实测]`。
- **Git/算法/意图 20 HARD**：见 `21_全方位修复记录.md`；**不宣称 HARD=0**；待专项复审 + GN-004 R4。

---

## 十一、A 确定性闭环收口（append-only，2026-11-04）

> 口径 = **A 确定性闭环**（人类 2026-11-04 裁决）。本节只登记确定性项与明确未实测项；**不构成 FC19–FC29 / CP5 全量闭合**。

### 11.1 A 口径可闭合清单（含证据）

| # | 项 | 判据 / 结果 | 证据路径 |
|---|---|---|---|
| A-1 | 迁移映射完整 | 52/52；`unmapped=[]`；`map_complete=true`；`result=pass` | `modules/模块14_崔判官系统/evidence/cui/migration/mapping.json` |
| A-2 | legacy 测试计数对齐 | 在盘 `test_wp*.py` = 14；14 文件 176 tests 全绿 | `evidence/cui/migration/legacy_tests.json` + `test_reports/f38/legacy_tests_pytest.txt` |
| A-3 | CUI 全量测试 | **208 passed**（194 core + 14 native；113 subtests），0 failed | `test_reports/f38/after_fix_pytest.txt` |
| A-4 | 抗灾 FC27-A..E | **5/5 PASS**（RTO/SA/稀疏恢复/事件保真/五时点 coverage；完整证据）；**FC27-B 的 a/b 为 fixture-conditional，不外推** | `evidence/cui_anti_disaster/summary.json` + 5 个分项 JSON |
| A-5 | 确定性红队 | **45 PASS / 0 FAIL / 8 UNDECIDABLE**；45/45 PASS 具 `red_first=verified` + `selfcheck.ok=true` | `evidence/cui/verify/redteam.json` + `selfcheck.json` |
| A-6 | import 边界 | `cycle=0 / adapter_to_core=0 / host_leak=0 / core_io=0`；`ok=true` | `evidence/cui/opensource/import_boundary.json` + `test_reports/f38/import_boundary_cli.json` |
| A-7 | 性能门 | Δ0/Δ10/Δ100 p50 分别 ≤10/50/300ms；红先证 14/14 `pair_ok`；**测量模式 = 纯 Python fallback（CUI_NATIVE 默认未启用）** | `evidence/cui_perf/summary.json` + `incremental.json` |
| A-8 | proof 门 | 中位 1211.5B ≤16KiB；最大 1326B ≤64KiB；全验签；**测量模式 = 纯 Python fallback** | `evidence/cui_perf/proof.json` |
| A-9 | native 单平台实测 | win_amd64 cp313：10 函数逐字节对拍 / fuzz / proof bytes / selectors 三态；14 native tests 绿 | `evidence/cui/native/{build,equivalence,fuzz,packaging}.json` |

### 11.2 未实测 / 不可判定清单（**不得写成 PASS**）

| # | 项 | 状态 | 理由 / 证据 |
|---|---|---|---|
| U-1 | 550k 冷建全量 | `[未实测]` | 仅 50k 缩规模实测（最新证据 25.9s / 811.1MB）；550k 投影 RSS 超 1GB 门，未执行；`evidence/cui_perf/550k.json` + `550k_scaling.json` |
| U-2 | native 三平台 CI / wheel 分发 | `[未实测]` / `UNDECIDABLE` | 本机仅 win_amd64 cp313 实测；三平台 ABI/CI/wheel 未做；`evidence/cui/native/*` |
| U-3 | F38 专有 live sidecar 环（FC21/FC25 B-U → CUI checkpoint/rollback） | `UNDECIDABLE` | MDLT v2 方法已用 dev-31 跑通一次（前置门 PASS、四环 PASS），但 F38 CUI sidecar 环未接线；红队 `RT-U-05-live-injection` / `RT-U-14-live-out-of-band` = UNDECIDABLE；`evidence/cui/live/*`。**已知产品可见异常**：attempt2 严格跑出现 `D_end` 回合中断（FLAKY），已披露、未隐藏；不据此判红/绿 |
| U-4 | FC22 三平台闭合 | **未闭合** | 单平台实测已做（A-9），三平台 CI 未做；不得写 FC22 完全闭合 |
| U-5 | Git 适配器执行面 | `UNDECIDABLE`/Defer | `A-GIT-01..11` 未执行；`RT-U-15-git-hardening` UNDECIDABLE |
| U-6 | 550k 相关 `RT-U-17/18`、冷 RTO/掉电/多写者、`RT-U-19/20` | `UNDECIDABLE`/`[未实测]` | 见红队 8 UNDECIDABLE 与抗灾 summary `not_measured` |

### 11.3 仍未闭合清单（A 口径不改变）

- **单元（cui-panguan-system）** = **未闭合**；**CP4/CP5** = **未闭合**；**人类 [V]** 未发生。
- **WP7–WP14 实现面**：本轮只闭环确定性与迁移/回归，不等于 WP 全量实现完成。
- **FC19–FC29**：A 口径不宣称全量闭合；FC22 见 U-4；FC27 证据齐但 CP5 仍需 ⑤ GN-004 R4 + ⑥ 人类 [V]。
- **GN-004 R4**：见 §11.4；**执行者不自行宣称闭合**。

### 11.4 GN-004 R4

- 提交：`governance_submit(submission_type="GN-004")` 两次（`f38-a-closure-r4-20261104` / `f38-a-closure-r4b-20261104`），均返回 **`当前不可判定`**（只读少量文件后提前终止、仅开场白，无六字段 ⇒ 审查未完成；如实登记，不伪装通过）。
- **独立审查补拉**：直接拉起 GN-004 子代理 **`ses_e5ab6a9d3ffe6laUHnfiuJTpR7`**，完成 T3 审查。
- **结论**：**CAUTION-PASS / 警示放行**｜**HARD=0**｜SOFT_BLOCK=0｜SOFT=1｜NIT=5。
  - HARD=0：A-1..A-9 均可由实体证据复算，未发现假闭合。
  - SOFT=1：live attempt2 `D_end` 回合中断（product-visible、FLAKY），A 口径外风险，已披露。
  - NIT=5：`selfcheck.json` 聚合计数不自洽；历史文档数字未统一；「Rust absent」注记；A-7/A-8 未标 fallback；A-4 未标 FC27-B fixture-conditional。
- **执行者不自行宣称闭合**；本结论不代人类 [V]；**A 口径 HARD=0 ≠ FC19–FC29/CP5 全量闭合**。
- 完整六字段记录 = `test_reports/f38/gn004_r4_review.md`。

### 11.5 NIT / 已知风险处置（append-only）

- **NIT-2（历史数字）**：本节 U-1 已更新为最新证据（25.9s / 811.1MB）；裁决说明 §2.2 为历史快照，保留原文不改，交付引用以 `evidence/cui_perf/summary.json` 为准。
- **NIT-4（fallback 标注）**：A-7/A-8 已注明「纯 Python fallback 测量」。
- **NIT-5（FC27-B 限定）**：A-4 已注明 `fixture-conditional`、不外推。
- **NIT-1（selfcheck 聚合计数）**：已知、非阻断；逐案 45/45 自检结论不受影响；**不在本轮改证据**（改后会与已审证据不一致），转 V1.2 与 next redteam 生成时修正。
- **NIT-3（Rust absent 注记）**：已知、非阻断；native 单平台实测与 `CUI_NATIVE` 默认 fallback 是两件事，转 V1.2 统一措辞。
- **SOFT-1（live D_end）**：已登记为已知产品可见异常（FLAKY），不作为 A 口径 PASS 证据，也不据此判产品红/绿；需人类裁定是否接受为已知风险。

## 十二、URSL P1 底座加固（append-only，2026-11-04）

> 本轮只登记 P1a/P1b 的通道 A 证据与三值；**P1 未过 GN-004 T2 前，全部 G 项 = 未闭合**。

| 项 | 判据 | 证据（`test_reports/f38/ursl_p1_20261104/`） | 三值 |
|---|---|---|---|
| G1 | fresh-process 可撤销；before 字节在 CAS；journal 可重放 | `fresh_process.json` + `test_cui_ursl_p1.py::ReverseDeltaPersistenceTests` | **未闭合** |
| G2 | protected 可注入；`public/` 仍拒绝 | `test_g2_*` | **未闭合** |
| G4 | `applied==requested ∧ skipped==0 ∧ conflict==0` 才 complete | `red_first.json` + `test_g4_*` | **未闭合** |
| G5 | OID/hash 前缀归一 | `test_g5_*` | **未闭合** |
| G7 | `parents/supersedes/branch_id` + DAG 可遍历 + 旧分支保留 | `test_cui_ursl_p1.py::CheckpointDagTests` | **未闭合** |
| G8 | residue append-only；AUDIT 不计失败；两 disposition 分列 | `red_first.json` + `test_cui_ursl_p1.py::ResidueLedgerTests` | **未闭合** |
| G9 | `cui.control/1.1.0` undo/restore + 单收据；不接 UI/传输 | `contract_roundtrip.json` + `ursl_fc30.json` | **未闭合** |
| G10 | receipt/open branch 不 GC；GC 后 redo 路径保留 | `red_first.json` + `test_cui_ursl_p1.py::RetentionKeepSetTests` | **未闭合** |

- **通道 A**：231 passed / 113 subtests / 57.86s（`pytest_full.txt`）；208 既有零回归。
- **红先证**：`red_first.json` 六案 RED=`AssertionError` + GREEN=`pass`。
- **器械自检**：`selfcheck.json` 观测动作全部发生（CAS 字节、journal 增长、receipt 落账、文件复原）。
- **未闭合**：GN-004 T2 未执行；`_contract` 1.1.0 append 未做；P2a-1 另叶实施待复核；P2b 未开始；不得写成全闭合。



---

## §十三 URSL P0 修复 / 单编译器重构证据（append-only，2026-11-05）

| 项 | 证据 | 三值 |
|---|---|---|
| P0-4 单一编译器 | `P04SingleCompilerTests`（raw intent blocked；plan executed；source 无 intent 字段） | 未闭合 |
| P0-5 旧 checkpoint / restore 非 head | `P05OldCheckpointAndRestoreTests` | 未闭合 |
| P0-6 residue 过滤 | `P06ResidueFilterTests` | 未闭合 |
| P0-7 G10 marker + retention | `P04SingleCompilerTests`（marker 字段 + `keep_set.stats.pinned`） | 未闭合 |
| G1 per-checkpoint delta | `test_per_checkpoint_reverse_delta_differs` | 未闭合 |
| git 保留分级 | `GitRetentionTests` | 未闭合 |
| CUI / 抢占 | `CuiRecoveryTests` + `CuiCommandSurfaceTests` | 未闭合 |
| 调用链 | `P2aToF38ChainTests` + `test_undo_semantics_orchestrator.py` | 未闭合 |

- 回归：F38 `249 passed / 113 subtests`（`f38_full_regression.txt`）；模块3 `499 passed / 16 skipped`（`m3_full_regression.txt`）。
- 红先证：`red_first_run.txt`；器械自检：`p0_selfcheck.json`。
- **未闭合**：GN-004 T2 未执行；不得写成全闭合。

## 十六、单写锁 / 默认阻塞 / 抢占证据（append-only，2026-11-05）

| 判据 | 证据 | 三值 |
|---|---|---|
| lease / stale takeover / 后来者只读 / 同进程第二实例 | `test_cui_ursl_lock.py::WriteLockTests` | 未闭合 |
| op 帧配对 + 崩溃恢复 | `OpJournalTests` | 未闭合 |
| 进程内互斥 | `probe_inprocess_lock.py`（`max_concurrent_mutation=1`、120 轮） | 未闭合 |
| 默认阻塞无副作用 | `DefaultBlockingTests` | 未闭合 |
| preempt 等安全点 / 双向抢占 | `PreemptionTests` | 未闭合 |
| 取消 fence 路径边界 | `CancellationFenceTests` | 未闭合 |
| 跨进程串行 / journal 完整 | `xproc.json`（3/3） | 未闭合 |
| 红先证 / 器械自检 | `red_first.json`（5/5）、`self_check.json` | 未闭合 |

- 回归：F38 `264 passed / 113 subtests`；模块3 `499 passed / 16 skipped`。
- 三值：本批执行态完成；F38 整体 **未闭合**（待独立 GN-004）。

---

## URSL T2 阻断回修（append-only，2026-11-05）

- **范围**：`cui/api.py`、`cui/cli.py`、`cui/lock.py`、`cui/compat.py`、`cui/core/{runtime,residue,retention,lock}.py`；不发散到其它 F38 行为。
- **取消/抢占收据**：F38 执行结果保持 `status=partial` + `cancelled` + `coverage=partial`；P2a 收据映射为 `status=applied + verdict=partial`，不抛 `ReceiptError`、不假 complete。
- **residue 窗口**：`ResidualLedger.summary_for(..., until_seq=head.seq)` 按 session + `(target.seq, head.seq]` 返回本次操作切片；不再只精确 root/seq。
- **priority**：execution envelope 的 `priority` 由 `_plan_and_meta` 读取；`ControlServer.undo(priority=None)` / CLI default None 时使用 envelope 值。
- **RTO/SA**：FC27 实测前 `rto_ms=null` / `sa=null`，不写 0/1.0。
- **retention**：git 式分级 small/medium 改为 OR（≤8 或 ≤16MB；≤32 或 ≤128MB）；仍只分级，不实际删除。
- **P2**：`TrackARuntime.read_only` 反映 runtime；`put_settings` 受写锁；`core/lock.py` 去静态 re-export（`check_imports` core_io 盲区）；`pid_alive` ACCESS_DENIED 视为存活；CLI bare plan 提升 P2a keys；`_load_executions` 重放 cancelled/partial。
- **回归**：F38 `273 passed / 113 subtests`；模块3 `508 passed / 16 skipped`；import boundary `cycle=0 adapter_to_core=0 host_leak=0 core_io=0`。
- **证据**：`test_reports/ursl/t2_repair_20261104/**`。
- **三值**：本批执行态完成；F38/URSL 整体 **未闭合**（待 GN-004 T2）。

---

## URSL T2-R3 回修批（append-only，2026-11-05）

- **范围**：URSL `undo_semantics/{receipt}.py` + 模块3 测试 + URSL `contract/**` + URSL/F38 锚点；F38 行为不变（本批不改 `cui/**`）。
- **P0**：`confirm_receipt` 传入 `pending.cancelled` + `_has_partial_evidence`（`preempted`/`coverage=partial`/leg 非 ok），`undecidable` 优先；verify 失败以 `OBS/verify_all` IN_SCOPE_UNRESOLVED residual 持久化，confirm 不可抹除。
- **P1/P2**：spec 状态口径与 §13 交叉引用；14→15 reason；`preempted` 口径「bool，默认 false」；新增 `write_locked` 正样例；42 passed 命令补录。
- **回归**：模块3 `512 passed / 16 skipped`；F38 `273 passed / 113 subtests`；F38 P0+lock `42 passed`；validator 正 23/23、反 44/44。
- **证据**：`test_reports/ursl/t2r4_repair_20261104/**`。
- **三值**：本批执行态完成；F38/URSL 整体 **未闭合**（待 GN-004 T2-R4 复审轮）。

---

## URSL T2-R5 终修批（append-only，2026-11-05）

- **范围**：URSL `undo_semantics/receipt.py` + 模块3 测试 + URSL `contract/**` + URSL/F38 锚点；F38 行为不变（本批不改 `cui/**`）。
- **P1-1**：`status=partial` 持久化为 receipt `coverage=partial`；`confirm(accept)` 不得翻 `complete`。
- **P1-2**：`preempted` 为审计属性（非 partial 证据）；成功抢占 + 全部 applied + `accept` → `complete`；`coverage=partial|undecidable` 为 partial 证据，apply/confirm/schema 同源。
- **回归**：模块3 `521 passed / 16 skipped`；F38 `273 passed / 113 subtests`；F38 P0+lock `42 passed`；validator 正 25/25、反 45/45；red_first 7/7；self_check PASS。
- **证据**：`test_reports/ursl/t2r5_repair_20261104/**`。
- **三值**：本批执行态完成；F38/URSL 整体 **未闭合**（待主线程最终 GN-004 确认与 G2）。

---

## URSL P2b + V-URSL-3 证据（append-only，2026-11-05）

| 判据 | 证据 | 三值 |
|---|---|---|
| artifact-only 不回归 | `test_cui_ursl_p2b.py::ArtifactOnlyRegressionTests` | 已完成（执行态） |
| 双腿并集 / 单次执行 | `test_cui_ursl_p2b.py::RevertDualLegRoutingTests` | 已完成（执行态） |
| 未接 session → partial + `session_leg_unwired` | 同上 | 已完成（执行态） |
| 注入 ok/partial/failed/异常 fail-closed | 同上 + `SessionLegDowngradeTests` | 已完成（执行态） |
| ops-only/重复 applied/ok+skipped 降级 | `SessionLegDowngradeTests` | 已完成（执行态） |
| fork/branch/terminal/compact 路由 | `CapabilitySessionOpTests` | 已完成（执行态） |
| 幂等不回归（二次 undo=noop） | `leaf_v3_f38/attack_result.json` | 已完成（执行态） |
| F38 不 import 模块3 / 四零 | `import_boundary.json`（0/0/0/0） | 已完成（执行态） |
| 回归 | F38 286/113；F38 URSL 78；模块3 561/16 | 已完成（执行态） |

- **证据**：`test_reports/ursl/p2b_20261105/**`（`leaf_v3_f38/` 为独立复核）。
- **三值**：本批执行态完成；F38/URSL 整体 **未闭合**（待 GN-004 + G2）。

---

## URSL T2-R6 条件性 P1 回修证据（append-only，2026-11-05）

| 判据 | 证据 | 三值 |
|---|---|---|
| required 未列 legs → blocked（文件不变） | `test_cui_ursl_p2b.py::RawPlanLegBypassTests::test_required_object_missing_from_legs_is_blocked` | 已完成（执行态） |
| dependency 未列 legs → blocked | `...::test_dependency_missing_from_legs_is_blocked` | 已完成（执行态） |
| 两腿相交 → blocked | `...::test_overlapping_legs_are_blocked` | 已完成（执行态） |
| recovery 入口拦截且不进入 recovery | `...::test_recovery_raw_plan_missing_legs_is_blocked_before_begin` | 已完成（执行态） |
| RecoveryPlan DTO 缺失/相交/多出 → ValueError | `test_undo_semantics_p2b.py::RecoveryPlanLegInvariantTests` | 已完成（执行态） |
| 红先证 / 器械自检 / 回归 | `t2r6_fix_20261105/red_first.json`（7/7+7/7）/ `self_check.json` / `f38_ursl_regression.txt` / `f38_full_regression.txt` | 已完成（执行态） |

- **证据**：`test_reports/ursl/t2r6_fix_20261105/**`。
- **三值**：本批执行态完成；F38/URSL 整体 **未闭合**（待主线程最终确认与 G2）。

---

## URSL P3.2 DR-F1/F2 写权追认（append-only，2026-11-05）

> **授权记录**：人类 2026-11-05（`.trae/documents/20261105_模块0_S5收尾待裁事项.md` §一，选 A 追认）追认 URSL P3.2 对模块14 `cui/core/runtime.py` 的 DR-F1 / DR-F2 修复为 **F38 owner 授权写面**；代码保留、不撤不改。
> **范围**：仅 DR-F1（缺失 `preempt.json` = 未取消）与 DR-F2（reverse_delta 帧内 `checkpoint_root/checkpoint_seq` 重放优先）两处最小修复及其聚焦回归；不扩大为模块14 全树写权。
> **证据**：`test_reports/ursl/p3_2_dr_20261105/**`；变更档 `.trae/documents/20261105_模块14_DR演练与底座修复.md`；URSL 四锚授权登记（spec §十七 / checklist §二十二 / note P3.2 / topology T1）。

---

## §W2-D 全范围验收判据（append-only，2026-11-08）

> **来源**：人类 D-01..D-15 裁决；权威重排件 = [`ledger/w2d_full_scope_brief.md`](./ledger/w2d_full_scope_brief.md)。
> **性质**：**判据 → 证据映射（计划）**；本表全部 = **未执行/未实测**，勾选 ≠ 闭合；不得写成 PASS。

### W2D.1 D-01..D-15 验收映射

| ID | 验收判据（可机判/可复算） | 独立证据（目标） | 当前状态 |
|---|---|---|---|
| D-01 | 全范围 FC19–FC29 科目清单 + 批次映射；每批护栏/资源门/独立证据；无「最小安全网」降级表述 | `ledger/w2d_full_scope_brief.md §一/§B` + 各批 evidence | 计划（未执行） |
| D-04 | 全量 shard/proof 在批次计划内；`shard_count=1` **不再**作 V1 收窄判据；split/merge/proof 每阶段红先证 + 三值 | `wp8_root*.json` + proof/merge/gc | 未开始（`[未实测]/seam`） |
| D-02 | 契约拆 FC22a/b；V1 判据只引 FC22a；FC22b 后置批次登记 | `wp10_native.json`（a/b 分段） | 未开始 |
| D-03 | root 单源断言；git tree OID 只读、不作 checkpoint 身份；无第二 root | `A-GIT-03/A-GIT-06` + `import_boundary` | 未开始 |
| D-05 | `_contract §15` 原文引用（只读 export/默认关/非 root/不做 import）；分歧清单空或已呈裁 | `16A §15.1–15.12` + `w2d...§四` | RECALLED（不升 R） |
| D-06 | 记录引用 + 执行口径（600s/150MB/1GB；单轮≤300s；逐轮 approval-ref）；550k 前标 `[未实测]`；估算表引用 | `20261104…裁决说明 §3.1/§3.1.1` + `550k_scaling.json` | RECALLED（subagent 身份不可判定） |
| D-07 | RTO n≥20 p50/p95；SA 5 D 点 R2≥0.99 + 最终 root 对账；未测写「不成立」 | `evidence/cui_anti_disaster/{rto,sa}.json` | 未实测（硬前置） |
| D-08 | 全项目判据只引 10/50/300；告警线带「非门」限定 | `19` + `03 §2.1` + 判据文本 | 计划 |
| D-09 | ①复现尝试记录（成功/失败+原因+可复算）；②19% 归因（系统性 vs 口径）；③回写 02/03；④不可复现则呈裁改入口判据 | 复现证据 + `de_corr` 原始 runs | PLANNED（未复现） |
| D-10 | ①记录定位+引用（缺失则如实标）；②双层标签/勘误（命名常数 + 经验拟合，附统计/区间、非定律）；③α_ret 独立测量未满足 → 保留未来项 | `01 §2.2` + `03 H-RD` + 检索记录 | 未定位（记录缺失） |
| D-11 | ①held-out 重测；②p50/p95 实证（raw runs，不删 outlier）；③系统性/噪音归因；④无事后改阈 | `02 §5` + `03 RK-1` + held-out 证据 | PLANNED |
| D-12 | registry 落地；每阶段红先证+自检；未接线 case 仍 `UNDECIDABLE`（不得写 PASS） | `tests/oracles/**` + `evidence/oracle/**` | 未接线 |
| D-13 | 全仓术语清扫；Track A/B 仅历史引文 | 术语 grep | 计划 |
| D-14 | V1.1 入口判据引执行级证据；无「文档齐备即签」 | `evidence/**` + oracle + 自检 + `time_wall` | 计划 |
| D-15 | 写面清单；无越界写；新公共契约走 s0601 | 写面审计 | 计划（本叶未越界） |

### W2D.2 硬闸门（未满足不得宣称全范围/抗灾达成）

- **D-04=B**：不得以 `shard_count=1`、split/merge 拒绝、proof 后置当作 V1 收窄判据。
- **D-07 硬前置**：RTO/SA 未实测 → V1 抗灾**不成立**，不得签。
- **D-14**：无执行级证据 → 只能判「就绪」，不得 PASS。
- **D-12**：external oracle 未接线 → `UNDECIDABLE`，禁人工点选替代。
- **全范围**：任一批次完成 ≠ 全范围完成；阶段门不得写成「全范围已完成」。

### W2D.3 三值

| 项 | 三值 |
|---|---|
| 本叶（W2-D 重规划件） | **已完成（静态规划/召回）**；≠ 执行/闭合 |
| f38 / V1.1 / FC19–FC29 / CP5 | **未闭合** |
| RTO/SA / 550k / external oracle / 0.061 held-out / 18.55% 复现 | **未实测 / 未接线 / 未复现 / PLANNED** |

> **不宣称**：本表不宣称任何 FC/CP5/V1.1 闭合；不代 GN-004、不代人类 `[V]`；未跑 live/未起 dev/未测资源/未启动 550k。

---

## §W2-D2 external oracle / D-09 / D-11 静态实现证据映射（append-only，2026-11-08）

> **来源**：W2-D2 叶；权威件 = [`ledger/w2d2_oracle_brief.md`](./ledger/w2d2_oracle_brief.md)。**判据 → 证据映射（静态准备）**；全部 = 未执行/未接线/未实测，勾选 ≠ 闭合。

| ID | 可机判/可复算判据 | 独立证据（目标） | 当前状态 |
|---|---|---|---|
| D-12-O1 | 19 A 核心 oracle 接线；每案 PASS/FAIL 可判 + `pair_ok` + 自检 | `tests/oracles/**` + `evidence/oracle/**` | 未接线（registry 静态已备） |
| D-12-O2 | 29 红队 `expected_verdict→actual`；除真实不可判定无 UNDECIDABLE | 同上 | 未接线 |
| D-12-O3 | B live 30 目标真实注入 + 八环逐环机判（B-U-01..05 先入 runner） | 同上 | 未接线 |
| D-12-UNWIRED | 未接线一律 `UNDECIDABLE(external_not_wired)`；禁人工点选替代 | runner result reason | 规则已静态固化 |
| D-09-STATIC | 当前 0.1306 / 目标 0.1557（CI [0.1508,0.1608]）/ 解析 0.1904 | 本叶内联复算（§2.7） | STATIC-COMPUTED（非 PASS） |
| D-09-REPRO | 明确方差模型下 95% CI 覆盖 0.1855（否则 `[未复现]`） | `evidence/cui/verify/de_repro/**` | 未复现（18.55% 仍 `[未复现]`） |
| D-09-GATE | `corrected≤0.05` 不删；`same_p_hat_distribution==true` | de_repro result | 未执行 |
| D-11-HELDOUT | 独立 held-out 集、同一阈值 0.06；仍 >0.06 → `UNDECIDABLE` | `evidence/cui/verify/xd_ece/heldout.json` | 未执行 |
| D-11-P50P95 | ≥1000 bootstrap 或 ≥30 runs；p50/p95+CI；raw runs 不删 outlier | `.../raw_runs.json` | 未执行 |
| D-11-ATTRIB | 系统性 / 边界抖动 / 不可判定（静态量级 san≈0.33×SE，须执行确认） | `.../attribution.json` | 未执行 |
| D-10-CHAIN | 记录缺失引用链确认：`w2d §9.1/§R`→`01 §2.2` W3-H→`checklist D-10`→`note §W2-D` | 本文件 + `01 §2.2` | RECALLED（不造记录） |
| D-07-HARNESS | RTO n≥20 p50/p95；SA 5 D 点 R²≥0.99 + 最终 root 对账；6 类灾难场景 | `evidence/cui_anti_disaster/{rto,sa,sparse,event,five_tp}.json` | DESIGNED（未执行） |
| D-01/D-04 | B1–B8 全范围批次；D-04=B 全量 shard/proof；seam 显式标 | 见 `w2d2 §6` + 各批 evidence | 未开始（seam 见 §6.2） |

### W2D2 三值

| 项 | 三值 |
|---|---|
| 本叶（W2-D2 静态实现件） | **已完成（静态设计/复算）**；≠ 执行/闭合 |
| f38 / V1.1 / FC19–FC29 / CP5 / FC27 | **未闭合** |
| external oracle / D-09 复现 / D-11 held-out·p50p95 / RTO·SA / 550k | **未接线 / 未复现 / 未执行 / 未实测 / 未授权** |

> **不宣称**：本表不宣称任何 FC/CP5/V1.1 闭合；`STATIC-COMPUTED` ≠ PASS；不代 GN-004、不代人类 `[V]`。

---

## §W2-D3 external oracle 接线证据映射（append-only，2026-11-08）

> **来源**：W2-D3 叶；权威件 = [`ledger/w2d3_oracle_wiring.md`](./ledger/w2d3_oracle_wiring.md)。**接线状态 ≠ 产品通过**；全部未执行项仍 `UNDECIDABLE`。

| ID | 可机判判据 | 独立证据（目标） | 当前状态 |
|---|---|---|---|
| D-12-O1-WIRED | 19 A 核心 `(case_id, assertion_id)` 已绑定 callable | `scenarios/oracles/registry.py` + `registry.py --list` | **结构接线完成**；fixture-ready=0 |
| D-12-O2-WIRED | 29 红队已绑定 callable（H0 4/H1 6/H2 10/H3 4/NEW 5） | 同上 | **结构接线完成**；fixture-ready=0 |
| D-12-O2B-WIRED | RT-U-15..20 扩展 6 条已绑定（另有账） | 同上 | **结构接线完成**；fixture-ready=0 |
| D-12-O3-WIRED | B live 30（B-DES 15/B-SCN 7/B-U 8）已绑定；B-U-01..05 已入 runner | `registry.py` + `refine/b_u_01_05.yaml` | **结构接线完成**；live executor 未接 → UNDECIDABLE |
| D-12-RUNNER | runner `--execute-external --oracle-registry --evidence-dir`（默认关）；verdict 合并 | `scenarios/runner.py` | 已实现；默认 UNDECIDABLE |
| D-12-ALIGN | registry 84 全部命中 runner；`missing_from_runner=0`；`--list=107`（A77/B30） | `registry.py --check-runner ..` | 静态对齐通过 |
| D-12-SELFTEST | evaluator 9 项分支（缺 fixture/pass/fail/red 恒真/selfcheck/live/validate/dup/timeout） | `registry.py --self-test` | **9/9 pass**（非产品 PASS） |
| D-12-UNWIRED | 未接线 / 缺 fixture / 自检失败 / 超时 → `UNDECIDABLE`；禁人工点选替代 | runner result `reason` | 规则已实现 |
| D-12-O1-EVID | 19 案执行级 `result/selfcheck/red/green/time_wall` | `evidence/oracle/<case>/**` | 未执行（缺 fixture） |
| D-12-O2-EVID | 29 案执行级证据 | 同上 | 未执行（缺 fixture） |
| D-12-O3-EVID | 30 案真实注入 + 八环逐环机判 | 同上 | 未执行（live executor 未接） |

> **三值**：结构接线 84 / 静态验证通过 / fixture-ready 0 / 运行时 `UNDECIDABLE(external_not_wired)`；**不写 O-1/O-2/O-3 全 PASS**。

---

## §W2-D4 external oracle 可执行 fixture 证据映射（append-only，2026-11-08）

> **来源**：W2-D4 叶；权威件 = [`ledger/w2d4_oracle_fixture.md`](./ledger/w2d4_oracle_fixture.md)。**执行级结果 ≠ 产品闭合**；未 fixture 项仍 `UNDECIDABLE`。

| ID | 可机判判据 | 独立证据 | 当前状态 |
|---|---|---|---|
| D-12-FIXTURE | registry `fixture_ready` 从 0 → **7** | `evidence/oracle/**` + `registry --summary` | 执行级完成 |
| D-12-EXEC-8 | 8 案真实执行（RED+GREEN+selfcheck） | `test_reports/f38/fixfixture_20261108_a/**` | 8/8 执行完成 |
| D-12-VERDICT | 全 84：PASS 6 / FAIL 1 / UNDECIDABLE 77 / BLOCKED 0 | `fixfixture_20261108_a/verify_report.json` | 执行级结果 |
| D-12-O1-EVID | A-CON-01/A-PROP-02/A-SEC-02/A-CAL-01 PASS；A-CON-02 UNDECIDABLE | `evidence/oracle/<case>/<assertion>.json` + `_probes/A-CON-02.json` | 已执行 |
| D-12-O2-EVID | RT-H0-01/RT-H0-03 PASS；RT-H0-04 FAIL（corr 未报告） | 同上 | 已执行 |
| D-12-HONEST | 未 fixture / 不可测 / live 未接 → `UNDECIDABLE`；无 PASS 伪造 | registry `reason` + `verify_report.json` | 已实现 |
| D-12-F40 | 正式执行经 F40；case/whole/step/stall 墙 + 资源门 + 无窗 + finally | `fixfixture_20261108_a/summary.json` | 11/11 PASS（执行完成） |
| D-12-RESIDUAL | 76 无 fixture + O-3 live + A-CON-02 漂移 + RT-H0-04 corr | `w2d4_oracle_fixture.md §五` | 未闭合 |

> **三值**：fixture-ready 7；执行级 PASS 6 / FAIL 1 / UNDECIDABLE 77；**f38 / V1.1 / FC / CP5 未闭合**；不宣称 O-1/O-2/O-3 全通过。


---

## §W2-D5 external oracle 可执行 fixture 扩展证据映射（append-only，2026-11-08）

> **来源**：W2-D5 叶；权威件 = [`ledger/w2d5_oracle_fixture2.md`](./ledger/w2d5_oracle_fixture2.md)。**执行级结果 ≠ 产品闭合**；未 fixture 项仍 `UNDECIDABLE`。

| ID | 可机判判据 | 独立证据 | 当前状态 |
|---|---|---|---|
| D-12-FIXTURE2 | registry `fixture_ready` 从 7 → **19** | `evidence/oracle/**` + `registry --summary` | 执行级完成 |
| D-12-EXEC-12 | 12 案真实执行（RED=False + GREEN=True + selfcheck） | `test_reports/f38/w2d5_fixture2_20261108_a/**` | 12/12 执行完成 |
| D-12-VERDICT2 | 全 84：PASS 18 / FAIL 1 / UNDECIDABLE 65 / BLOCKED 0 | `w2d5_fixture2_20261108_a/verify_report.json` | 执行级结果 |
| D-12-O1-EVID2 | A-PROP-01/03、A-INT-01/02、A-CONC-01/02、A-FI-03、A-SEC-01/03 PASS | `evidence/oracle/<case>/<assertion>.json` | 已执行 |
| D-12-O2-EVID2 | RT-H0-02 / RT-H1-06 / RT-H2-06 PASS | 同上 | 已执行 |
| D-12-HONEST2 | 未 fixture / 不可测 / live 未接 → `UNDECIDABLE`；无 PASS 伪造 | registry `reason` + `verify_report.json` | 已实现 |
| D-12-F40-2 | 正式执行经 F40；case=120s / whole=300s（approved-overrun）/ step=30s / stall=30s；avail≈13089.8MB；no_window | `w2d5_fixture2_20261108_a/summary.json` | 15/15 PASS（执行完成） |
| D-12-RESIDUAL2 | O-1 余 6 + O-2 余 23 + O-2b 6 + O-3 30；RT-H0-04 FAIL；A-CON-02 probe | `w2d5_oracle_fixture2.md §五` | 未闭合 |

> **三值**：fixture-ready 19；执行级 PASS 18 / FAIL 1 / UNDECIDABLE 65；**f38 / V1.1 / FC / CP5 未闭合**；不宣称 O-1/O-2/O-3 全通过。

---

## §W2-D6 external oracle 可执行 fixture 扩展证据映射（append-only，2026-11-08）

> **来源**：W2-D6 叶；权威件 = [`ledger/w2d6_oracle_fixture3.md`](./ledger/w2d6_oracle_fixture3.md)。**执行级结果 ≠ 产品闭合**；未 fixture 仍 `UNDECIDABLE`。

| 项 | 判据 / 产物 | 证据落点 | 三值 |
|---|---|---|---|
| D-12-FIXTURE3 | registry `fixture_ready` 19 → **25** | `evidence/oracle/**` + `registry --summary` | 执行级完成 |
| D-12-EXEC-6 | 6 案真实执行（RED=False + GREEN=True + selfcheck） | `test_reports/f38/w2d6_fixture3_20261108_a/**` | 6/6 执行完成 |
| D-12-VERDICT3 | 全 84：PASS 24 / FAIL 1 / UNDECIDABLE 59 / BLOCKED 0 | `w2d6_fixture3_20261108_a/verify_report.json` | 执行级结果 |
| D-12-O1-EVID3 | A-FI-01（四崩溃点恢复）PASS | `evidence/oracle/A-FI-01/A-FI-01-a2.json` | 已执行 |
| D-12-O2-EVID3 | RT-H2-01 / RT-H2-04 / RT-NEW-03 / RT-NEW-04 / RT-NEW-05 PASS | `evidence/oracle/<case>/<assertion>.json` | 已执行 |
| D-12-HONEST3 | 未 fixture / 不可静态构造 / live 未接 → `UNDECIDABLE`；无 PASS 冒充 | registry `reason` + `verify_report.json` + `w2d6 §五` | 诚实 |
| D-12-F40-3 | 正式执行经 F40：case=120s / whole=300s（approved-overrun）/ step=30s / stall=30s / avail≈12544.9MB / no_window | `w2d6_fixture3_20261108_a/summary.json` | 9/9 PASS（执行完成） |
| D-12-RESIDUAL3 | O-1 余 5 + O-2 余 18 + O-2b 6 + O-3 30；RT-H0-04 FAIL；A-CON-02 probe；U-19 错误码类别漂移 | `w2d6_oracle_fixture3.md §五` | 未闭合 |

---

## §W2-D7 external oracle 残余静态核对与 fixture 扩展证据映射（append-only，2026-11-08）

> **来源**：W2-D7 叶；权威件 = [`ledger/w2d7_oracle_fixture4.md`](./ledger/w2d7_oracle_fixture4.md)。**执行级结果 ≠ 产品闭合**；未 fixture 项仍 `UNDECIDABLE`。

| 项 | 判据 / 产物 | 证据落点 | 三值 |
|---|---|---|---|
| D-12-FIXTURE4 | registry `fixture_ready` 25 → **26**（O-2b 0 → **1**） | `evidence/oracle/**` + `registry --summary` | 执行级完成 |
| D-12-EXEC-U16 | RT-U-16 真实 fixture：`CUI-E-213` / `CUI-E-221`×2 / `CUI-E-230`；`tampered_accepted=0`、`same_hash_diff_bytes=0`、`err_230_or_2xx=1` | `evidence/oracle/RT-U-16/RT-U-16-a2.json` | PASS（RED=False/GREEN=True） |
| D-12-PROBE-6 | 6 条真实 probe：RT-H2-02 / RT-H1-03 / RT-H3-03 / RT-H3-02 / RT-H1-05 / RT-U-19 | `evidence/oracle/_probes/*.json` | UNDECIDABLE（仅 probe） |
| D-12-VERDICT4 | 全 84：PASS 25 / FAIL 1 / UNDECIDABLE 58 / BLOCKED 0 | `w2d7_fixture4_20261108_a/verify_report.json` | 执行级结果 |
| D-12-O2B-EVID4 | RT-U-16 metadata forgery PASS | `evidence/oracle/RT-U-16/RT-U-16-a2.json` | 已执行 |
| D-12-HONEST4 | 未 fixture / 不可静态构造 / live 未接 → `UNDECIDABLE`；无 PASS 冒充、无 probe 冒充 fixture | registry `reason` + `verify_report.json` + `w2d7 §三/§六` | 诚实 |
| D-12-F40-4 | 正式执行经 F40：case=120s / whole=300s（approved-overrun）/ step=30s / stall=30s / avail≈13342.1MB / no_window | `w2d7_fixture4_20261108_a/summary.json` | 10/10 PASS（执行完成） |
| D-12-RESIDUAL4 | O-1 余 5 + O-2 余 18 + O-2b 余 5 + O-3 30；RT-H0-04 FAIL；A-CON-02 / RT-U-19 漂移保持 UNDECIDABLE | `w2d7_oracle_fixture4.md §六` | 未闭合 |

> **三值**：fixture-ready 26；执行级 PASS 25 / FAIL 1 / UNDECIDABLE 58。**f38 / V1.1 / FC / CP5 未闭合**；不宣称 O-1/O-2/O-3 全通过。

---

## §Rb+ 低灾率证据与实验拓扑（append-only，2026-11-19）

> 权威件 = `test_reports/f38/rb_plus_20261119/{RB+_PREREG.md,GROUP_CONTRACT.md,GROUP_LEDGER.md,RB+_REPORT.md}`；本表只登记 gate 与 claim 证据，不替代 Report。

| 项 | 判据 / 结果 | 证据 | 三值 |
|---|---|---|---|
| **G0 PREREG** | `RB+PREREG-20261119-v1` 冻结（p_band≤.20、p_refuse=.20、C=.25L、H2 7 案、N=10k/2k/1k/500×5、G0–G7） | `RB+_PREREG.md` | PASS |
| **G1 O** | 全特征/真参数/联合似然/正确先验/独立复算；`max_abs_delta=1.67e-16` | `O/RB+_ORACLE.*` | PASS |
| **G4 R** | 真实 CUI+FS replay；15 断言；目标 MD5 复原、邻域不变、journal 对账 | `R/RB+_REPLAY.md` | PASS |
| **F** | `eureka.risk_evidence/1` 21 必填+5 嵌套；4 正样/10 反样；只设计不接生产 | `F/RB+_FIELD_SCHEMA.md` | 旁路 PASS |
| **G2 H1** | 低 p bias/MAE/ESS/CI 过；**C5/C6 FAIL**（must_protect_high .8446<.90；.40 档 .724/.80 档 .930）；C7 严格差 .0028；**C8 FAIL**（CVaR95 .2522>.10L，与 C=.25L 结构性互斥）；gap vs oracle ≤.0069 | `H1/RB+_H1.*` | **FAIL** |
| **G5 H2** | DR-01/02/03/04/05/07/08 **7/7**；RTO 16.3–44.8ms；data_loss 0；event_fidelity 1.0；false_complete 0；DR-04/08 partial 合法 | `H2/RB+_H2.*` | **PASS（预注册集内）** |
| **G3 D** | 信息/模型归因不成立；决策/severity 成立；**不改算法**；τ=.17 过 C5 但 C8 需 .32–.40 | `D/RB+_DIAGNOSIS.*` | 不改算法 |
| **Claim** | **L0 + H2 的 L1-局部**；不可写阈值达标/完整 L1/RT-H0-04 通过/f38 闭合；唯一残留“未有广泛实证” | `RB+_REPORT.md` | 不闭合 |

> **三值**：Rb+ 执行级完成；**f38 / CP5 / V1 未闭合**；RT-H0-04 **仍 FAIL**；H1 的失败点为决策/损失门，不是 q 估计器（gap vs oracle ≤0.0069）。
