# O1 · F702 残差 3-03（F37 残差）语义与代码归属 · 只读调研

> 角色：面-E 只读调研叶（G0 元纪律已召回）。**只调查、只报告；不做裁决、不写产品/核心。**
> 写面：仅本文件。未改 `.eureka/specs/**`、未碰 `test_reports/f702/residual/**`、未写任何产品代码、未 spawn/未连端口/未跑任何测试。
> 时间：2026-11-26；来源均来自仓库原文（路径见下表）。

---

## 一、3-03 一句话语义

> **3-03（编程代号「F37 残差」）签收的不是 F37 的「锚点契约信号系统」本体，而是 `f37-anchor-discovery`（锚点发现机制）遗留在 CUI（崔判官/索引系统）里的四类执行期残差——生命周期 `8 态` 状态机、`G-7`（ROOT↔journal digest 交叉校验）、`GC`（保留/垃圾回收）、`R4`（跨片 2PC 残差）——外加被「后置」的全 UI 通道 B（MDLT）活测。它的判据原文 = `f37-anchor-discovery/tasks.md` WP-08 残余行「8 态/G-7/GC/R4」+「通道 B 全 UI 后置」。**

判据来源实证：
- `f37-anchor-discovery/tasks.md:358`：`| WP-08 | P0 当前码 20/0/1 … | A-B07；8态/G-7/GC/R4 |`
- `f37-anchor-discovery/tasks.md:360`：`| 通道 B | 最小 MDLT PASS | 全 UI 组后置 |`
- `f37-anchor-discovery/tasks.md:212`（BLK-3）：`WP-08 C-AD-14/8态/G-7/GC/R4`
- F702 把它原样搬进判据：`zhongda/process/P1_原子表.md:48`、`zhongda/05-acceptance-release/face-topology.md:29` 均写 `FC11：8 态/G-7/GC/R4 + 通道 B 全 UI`。

> 关键：`8 态/G-7/GC/R4` 在 **f37-homura-s-gun**（模块13 那支）四锚里**检索不到**（该支用 `C-HSG-*` 判据）；它实测只出现在 **f37-anchor-discovery**。所以「F37 残差」的实体是 anchor-discovery，而非 Homura's Gun 契约信号本体。

---

## 二、F37 各支线分别住哪个模块（实证）

| F37 支线 | 语义 | 权威写面 / 实体落点 | 证据文件 |
|---|---|---|---|
| `f37-homura-s-gun` | Homura's Gun **锚点契约与信号系统**（claim 契约、Merkle/range、五视图/星座、push/pull signal API） | **模块13**：`modules/模块13_Homura-s-gun锚点契约/{core,extractors,validators,adapters,views,signal_api,ui}`（含 `ui/` 星座可视化） | `f37-homura-s-gun/spec.md:104,395-406`；`topology.md:74-83`；`tasks.md:87-164` |
| `f37-anchor-discovery` | **锚点发现机制**：D1 变更源 / D2 claim 抽取 / D3 陈旧、8 态生命周期、G-7、GC、对账 | **模块14/CUI**：`modules/模块14_崔判官系统/cui/**`（`cui/api.py`/`cui/core/**`/`cui/root/**`/`cui/adapters/**`）；HTM1 抽取面在 `modules/模块0_核适配层/u0_hsg_signal.py` 后继索引模块 | `spec.md:264-268`；`topology.md:22,57,87,92`；`lifecycle-plan.md:69` |
| `f37-b7-reconcile-overhaul` | 前身（B7 对账/性能/拓扑），已冻结为 predecessor | **模块0/1/2**：`u0_*`（桥/consumer/worker）、`u1_governance_ledger.py`、`u2_upgrade_reconcile.py` | `spec.md:19,161`；`topology.md:107-119`；`tasks.md:362` |
| `f37-drift-repair` | f37 机械头漂移修复（anchor-header / AH 码表 / 迁移） | **模块13**（`core/header_policy.py`/`retired_carriers.py`/`extractors`/`validators`）+ 模块0（`u0_hsg_signal.py`）+ 模块2（Homura prompt）；本批为规划批、写面在 `test_reports/` | `spec.md:231-242`；`topology.md:75-96`；`tasks.md:81-125` |

**结论**：`F37` 是一个跨模块的支线族——契约信号本体在**模块13**，发现机制/生命周期在**模块14/CUI**，B7 前身在**模块0/1/2**。**模块12（集群树可视化）在四条 F37 支线里一次都没有出现。**

---

## 三、3-03 判据 → 实现实际所在模块（实证）

| 判据 | 含义 | 实际实现模块 | 代表路径 |
|---|---|---|---|
| **8 态** | CUI 变更源生命周期状态机：`FRESH/STALE/DEGRADED/UNKNOWN` + `INITIALIZING/REBUILDING/QUARANTINED/DRAINING`，40 合法/16 非法迁移 | **模块14** | `modules/模块14_崔判官系统/cui/core/freshness.py`（文件头：“Change-source freshness state machine (cui.core/2.0.0, **f37 WP-05**)…explicit eight-state lifecycle”）；测试 `tests/test_cui_freshness_lifecycle.py`；spec `f37-anchor-discovery/spec.md §13.3` / `lifecycle-plan.md §2.1` |
| **G-7** | registry 缺失 + ROOT 被篡改时 ROOT↔journal digest 交叉校验 → 非 ready / 显式 stale | **模块14** | `modules/模块14_崔判官系统/cui/adapters/sqlite/storage.py`（`_root_binding_digest` / `root_binding` 表 / 注释多处“G-7”）；`f37-anchor-discovery/spec.md:487,524`；`lifecycle-plan.md:69`（引 `storage.py:106-107`） |
| **GC** | CAS/索引 mark-sweep、retention、lease/grace、分区延迟回收 | **模块14** | `modules/模块14_崔判官系统/cui/adapters/{memory,fs,sqlite}/cas.py`、`.../storage.py`（GC grace/lease）；测试 `test_wp3_retention.py`、`test_cui_root.py`(TestGC)、`test_wp3_cluster.py`(TestDistributedGC)；`f37-anchor-discovery/tasks.md:358` |
| **R4** | WP-07 `C-AD-19` 遗留的**跨片 2PC**残差（不承诺真实多写者） | **模块14**（CUI sqlite 事务/锁 + HTM1 `apply_changes` 版本列）〔口径见注〕 | `f37-anchor-discovery/tasks.md:357`（`WP-07 C-AD-19 PASS；R4 … R4 2PC`）；`topology.md:485-492` |
| **通道 B 全 UI** | 全 UI 组的 MDLT 活测被「后置」；当前只跑通「最小 MDLT」 | **跨 HTM1/UI 消费面**（非模块12） | `f37-anchor-discovery/tasks.md:354,360`；HTM1 写面 = `modules/模块0_核适配层/u0_hsg_signal.py 后继索引模块`(spec:265)；Homura's Gun 星座 UI = 模块13 `ui/` |

> 注（R4 口径，中等置信）：WP-08 残余行把 `R4` 与 `8态/G-7/GC` 并列，WP-07 行标 `C-AD-19 PASS；R4 / …/R4 2PC`，故最合理读法是「WP-07 遗留的跨片 2PC 残差」，实物仍在模块14/CUI + HTM1 写路径。不排除它另指某个 gate 编号，需支线 owner 复核。

**模块12 实证排除**：`modules/模块12_集群树可视化/src/**` 全文只含 `cluster/f27` 语义（clusterTree / clusterIso / clusterActivity / 六桶统计等），`grep F37|8态|G-7|GC|R4|Homura|anchor` **零命中**。模块12 = f27 集群树可视化（`R0_CONTRACT.md` 明确迁移自 cherry F27；`f37-b7-reconcile-overhaul/spec.md:161` 也把 f27/模块12 与 B7 划清）。模块12 与 3-03 的 8 态/G-7/GC/R4 **无实现关系**。

---

## 四、为什么计划写的是「模块12」（诊断，不裁决）

- F702 的 `module12` 是 5 个**写面族**之一（`P1_原子表.md:8`：“写面族 = bridge / adapter / cherry-renderer / module12 / public-schema”），且 3-03 分到 `RB`（renderer-browser）装置；计划把 3-03 归到 `module12`，更像是**按“需要一个前端活测面”做的写面族分类**（面-E 唯一非 cherry 的 React 前端就是模块12），而不是依据「残差代码实体在哪个模块」。
- 该分类**与实体证据不符**：8 态/G-7/GC/R4 的实现在模块14/CUI（Python），模块12 无对应代码；「全 UI」消费面在 HTM1（模块0 后继）/ 星座 UI（模块13），同样不是模块12。
- 附带风险：`R15（同 module12）`/`RB` 的措辞把「模块12 是前端测试载体」与「残差实体在此」混为一谈，易误导收口时去改一个与残差无关的模块。

---

## 五、结论候选（供人类裁决；本叶不替裁）

**候选 A（高置信，主推）：3-03 正确写面 = `modules/模块14_崔判官系统/cui/**`（模块14 / CUI），而非模块12。**
- 依据：`f37-anchor-discovery/spec.md:264` + `topology.md:22/57/87/92` 明定该支线写面=`模块14/cui/**`；`8 态`在 `cui/core/freshness.py`（文件头自标 f37 WP-05）、`G-7`在 `cui/adapters/sqlite/storage.py`、`GC`/`R4` 同在模块14/CUI；模块12 零相关实现。
- 其中「通道 B 全 UI」是**行为活测**部分，其 UI 消费面涉及 HTM1（模块0 后继）/ 星座 UI（模块13），但**不落在模块12**；这一支可能是只读活测 + 少量接线，需支线 owner 进一步钉文件。

**候选 B（中低置信，需核）：3-03 收口写面 = 模块14（核心）+ 模块13/ui（星座 UI 活测）+ 模块0（HTM1/u0_hsg_signal）的**跨模块集合**，无单一目录。**
- 适用于「8 态/G-7/GC/R4 在模块14、而‘全 UI’真正需要动 module13/ui 或 module0 的 HTM1 消费」的情形。

**候选 C（低置信，基本可排除）：3-03 = 模块12。**
- 找不到任何 F37 支线把 8 态/G-7/GC/R4 的实现写面放在模块12 的原文；`module12` 仅出现在 F702 计划侧的写面族分类里。除非「全 UI」被重新定义为「集群树展示 anchor 状态」，否则不成立——但这本身是一个**新需求**，需人类裁定，不能默认。

**关键不确定点（3–5 条）**：
1. **R4 的确切所指**未在单一原文钉死（跨片 2PC 残差 vs 某 gate 编号），需 f37-anchor-discovery WP-07/08 owner 复核。
2. **「全 UI 组」的具体 UI 载体**未标明：是模块13 的 HSG 星座 UI，还是 HTM1（模块0）侧某消费面，抑或一个尚未定义的 UI 组；三次检索仅见「全 UI 组后置」，未给出目录 → 收口时此段「动哪个目录」仍不足以断定，缺「全 UI 组」的 UI 落点定义。
3. **模块14 的 README 自称 `f38-cui-panguan-system`**，未提 f37；但目录内 `cui/core/freshness.py` 文件头明确写 `f37 WP-05`——说明模块14/CUI 同时承载 f38 基线与 f37-anchor-discovery 的叠加改动，README 为 WP1 期快照、已滞后。收口“改模块14”时须区分 f38 区段与 f37 残差区段，避免写面越界。
4. **F37 纳入 F702 本身标注为 `[推断]`**（`spec.md:250,286`；`note.md:134`），且 3-03 同时挂着「9-02 F37 降级条件」——即在某些前提下 F37 可「降级」出 V1（`spec.md:260`）。这意味着 3-03 的“到底收什么、要不要全收”本身可能是可裁的口径，而非既定的固定目录。
5. **是否允许把「通道 B 全 UI」与「8 态/G-7/GC/R4 后端残差」拆成两个原子**（后者走 STATIC 后端、前者才用 RB/前端）值得评估——现计划把它们压在一个 module12/RB 行上，可能是“装置-写面错配”的根因。

> 本报告不对以上候选做裁决；仅供面-E leader / 人类据此定向复核与定裁。
