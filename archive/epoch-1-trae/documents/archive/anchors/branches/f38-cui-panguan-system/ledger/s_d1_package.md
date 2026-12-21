# S-D1 · f38 崔判官系统 · V1.1 呈裁包 / Track 计划 / external oracle 接线 / RTO·SA 设计

> **叶身份**：S-D1（f38 崔判官静态准备叶）。
> **性质**：**静态设计 / 裁决包**。不跑 live、不改产品码、不启动 550k、不调用 `question`、不宣称 f38 或 V1 闭合。
> **写面**：本文件（`ledger/**`）+ `note.md` append。未写 `current-note.md` / `public/**` / 产品码 / rules / 根 `AGENTS.md`。
> **三值**：**未闭合**；本包只是“V1.1 通过后可直接执行”的准备件。
> **资源与时间**：静态只读 + 文档写入；开工资源门 `avail=10930MB`（≥6144MB）；单轮静态操作 ≤5min；无子进程测试、无 live、无 550k。

---

## 〇、四锚已读与事实基线

- **四锚已读（原文）**：`spec.md` / `topology.md` / `tasks.md` / `checklist.md`；同族 `note.md`（2026-11-07T02:40Z，逐份读原文，非摘要）。
- **规划原文已读**：`00_思想锚点.md` / `01_理论推导.md` / `02_关键验证.md` / `03_实验预注册.md` / `05_双轨工程.md` / `06_工程规格.md`（结构与关键节）/ `04_测试与红队.md` / `scenarios/**`（runner / schema / 代表 case）/ `07_GN004_SELFCHECK.md` / `08_GN004_T1_20261103.md` / `09_GN004_T1_R2_20261103.md`；`_contract.md §2/§4/§5/§11–§19`；`15`/`16`/`17`/`18`/`18A`/`19`/`20`/`21`/`22`；`test_reports/f38/**`；`s5-finalization/ledger/branch_gap_audit.md` f38 段。
- **事实基线（只引用，不重开）**：
  - V1（2026-11-03）**已由人类批准**：`spec v1.2` 冻结、写面 = `modules/模块14_崔判官系统/**`、550k 不接受单轮 >5min 豁免（`_contract §12`）。
  - 统一底座细化（v1.3–v1.5）与全方位修复（v1.4）**仍未闭合**；`V1.1`（统一底座/扩展 spec 冻结）**待人类裁决**（`_contract §13/§14/§17/§19`、`note §4.3`）。
  - GN-004 状态：T1（`08`）CAUTION-PASS；R2/R3/R4/R5 无 HARD；**T1' R5 = CAUTION-PASS，无 HARD**（`_contract §19`、`15 §12`）。**GN-004 通过 ≠ 人类 [V] ≠ f38 闭合。**
  - 当前 `runner.py --list = 102（A=77/B=25）、load_errors=[]`；**external/live 未执行** ⇒ 带 external 的 case 一律 `UNDECIDABLE`（`04 §5.7/§10`、`20 §0`）。
  - Track A/B 为**历史术语**；活性架构 = `cui.core` + 双适配（`_contract §13.2/§14.1`）。

> **术语校正（重要）**：`branch_gap_audit` 第 19 行把 “V1 spec 冻结” 记为待裁，与 `_contract §12` 的 “V1 已批准（2026-11-03）” 并存。本包按以下口径处理，**不静默改史**：
> - `V1` = 2026-11-03 已批准的**原始冻结**（历史事实）；
> - `V1.1` = 统一底座细化后的**活性冻结门**（当前真正待人类裁决者）；
> - 若人类/台账把 branch ledger 的 “V1” 指 V1.1，则本包即其呈裁包。

---

## 一、V1 冻结：V1.1 裁决点呈裁包

### 1.1 呈裁总览（人类只需对 D-01～D-15 逐项选 A/B/C）

| # | 裁决点 | 推荐 | 是否阻断 V1.1 |
|---|---|---|---|
| D-01 | V1 / V1.1 范围与阶段化 | **A：V1 只做抗灾最小安全网；平台/IDE/开源/native 后置 V1.1/V2** | 是 |
| D-02 | FC22 拆分（FC22a / FC22b） | **A：FC22a 为 V1 门；FC22b native 后置 V1.1** | 是 |
| D-03 | root 身份与后端 | **A：`manifest_oid`/分层 root 为唯一身份；git tree OID 不作 root** | 是 |
| D-04 | shard / proof 的 V1 范围 | **A：V1 只留 seam（`shard_count=1`，split/merge 显式拒绝）** | 是 |
| D-05 | Git 适配器范围 | **A：只读 export，默认关闭，非 root 权威** | 否（可后置） |
| D-06 | 550k 硬门与授权口径 | **A：V1 硬门 ≤600s/≤150MB/≤1GB；单轮/分片 ≤300s；超 300s 逐轮授权** | 是（FC19/FC27 证据） |
| D-07 | RTO/SA（FC27-A/B）未实测 | **A：V1 [V] 前必须实测；否则只能标未闭合** | 是 |
| D-08 | 性能阈值单点 | **A：10/50/300ms 为门；20/100/500 仅告警** | 是 |
| D-09 | DE 校正口径 | **A：corrected≤0.05 为主判据；18.55% 标 `[未复现]/[推导]`** | 否 |
| D-10 | 9.9 定位 | **A：`NINE_NINE=9.912` 为口径命名常数；独立测 `α_ret` 前不谈恒等式** | 否 |
| D-11 | 跨域 ECE 0.061 | **A：阈值不放宽；held-out 重测；仍 >0.06 该域 `UNDECIDABLE`** | 否 |
| D-12 | external oracle 接线 | **A：先接 19 个 A 核心 oracle，再 29 红队，再 B live** | 是（测试证据） |
| D-13 | Track A/B 术语 | **A：冻结为历史；活性只写 `cui.core` + 双适配** | 是（文档一致性） |
| D-14 | V1.1 证据等级（CP5） | **A：V1.1 只认执行级证据；文档齐备不算闭合** | 是 |
| D-15 | 模块14 / 相邻面边界 | **A：产品码只落模块14；f28/模块8/U6 只经接口** | 是 |

### 1.2 逐条裁决点（现状 / 选项 / 推荐 / 影响面）

#### D-01 V1 / V1.1 范围与阶段化
- **现状**：`18A §五` / `18 §4.5.3` 已给“V1 重心 = FC27 抗灾 + 最小安全网（WP7+WP8+WP9(opencode)+WP14）；Rust/IDE/开源/cluster/eurekaagent 后置”。但 spec 正文仍保留全范围 FC19–FC29，未由人类正式钉死。
- **选项**：
  - A（推荐）：V1 = WP7 + WP8 + WP9(opencode) + WP14（FC27-A..E）；V1.1 = native/IDE/OSS/eurekaagent/cluster/迁移收口；V2 = 集群/跨会话/外部产品化。
  - B：全范围一次性冻结（FC19–FC29 全做）——会把 Rust/IDE/开源拖入 V1 门，复现“机制全绿但抗灾未达”的漂移。
  - C：进一步收敛为“只做 FC27 + 最小 core”，删除 HAMT/分片/proof/IDE/开源——与“全范围保留、分阶段交付”人类裁决冲突。
- **推荐**：**A**。
- **影响面**：决定 WP10/WP11/WP12 是否阻断 V1 [V]；决定 `tasks T7.7–T7.11` 的优先级；决定 `15 §12` gate 与 `18A §五` 的活性口径。

#### D-02 FC22 拆分（FC22a / FC22b）
- **现状**：`18 §4.3/§4.5` 与 `18A §五` 建议拆为 FC22a（V1：纯 Python + C 库，无 native）与 FC22b（V1.1：native 对拍/fuzz/三平台）；当前 `_contract §14.3` 仍是一条 FC22。
- **选项**：
  - A（推荐）：正式拆 a/b；V1 以 FC22a 为门，FC22b 后置。
  - B：保持单条 FC22 为 V1 门——原生未安装/三平台 CI 会直接阻断 V1。
  - C：删除 native 面——与“全范围保留”裁决冲突。
- **推荐**：**A**。
- **影响面**：`tasks T7.7/T7.8`、`12 §5`、`checklist §10.1`、`19` native 指标。

#### D-03 root 身份与后端
- **现状**：人类已裁“自建分层 root”；`_contract §13.2` 明确 git tree OID 不作 root；旧 `manifest_oid` 为迁移输入。`16A` 已给 Git 只读 export 契约。
- **选项**：
  - A（推荐）：`global_root_hash`/分层 Merkle 为唯一 root 身份；`manifest_oid` 仅旧数据迁移；git tree OID 只读导出，不作 checkpoint 身份。
  - B：回到 git tree OID 作 root（已被人类否决，且与“零基线、自建底座”冲突）。
  - C：双 root 并存（会造成双源漂移，违反单点）。
- **推荐**：**A**。
- **影响面**：WP8 root/存储、WP12 迁移、FC19/FC26；任何与此冲突的实现不得进入 V1.1。

#### D-04 shard / proof 的 V1 范围
- **现状**：`18A §五` 与 `18 §4.5` 建议 V1 只做“最小分层目录树 Merkle / O(Δ) + 子树复用 + 确定性 root”；HAMT 位图/冲突桶/`MAX_DEPTH=13`/64KiB proof/`split/merge` 为 seam 或 V1.1/V2。`19 §2.1` 要求 V1 对 split/merge 显式拒绝 `CUI-E-224/225`。
- **选项**：
  - A（推荐）：V1 固定 `shard_count=1`；split/merge 拒绝并登记；proof 作为可选/后置；不把 proof/shard 作为 V1 通过门。
  - B：V1 全量 proof + shard split/merge——审计已判“O(1)/O(Δ) 不成立/单 shard 风险”，会引入未闭合算法。
  - C：删除 shard/proof——与“全范围保留”冲突。
- **推荐**：**A**。
- **影响面**：FC19 的 V1 判据收窄；`14 FC19` item 7/8 必须标 seam，不得作 V1 门；`19 H-ROOT-S256` 的 550k 单目录只作告警/后置。

#### D-05 Git 适配器范围
- **现状**：`_contract §15` 已定义 `cui.adapters.git/1.0.0`；人类裁“全范围修完、不 Defer/Narrow”。审计建议“只读 export”。当前无实现、无实测。
- **选项**：
  - A（推荐）：V1 只保留只读 export 契约与 seam；默认关闭；不参与 root、不参与 IDE 主源、不进 checkpoint 关键路径；实现可后置 V1.1。
  - B：V1 实现完整 import/export——会把外部 git 行为引入 V1 抗灾门。
  - C：删除 Git 面——与人类“全范围保留”冲突。
- **推荐**：**A**。
- **影响面**：FC24/FC29 Git 指标、`19 §2.7`；不阻断 FC27。

#### D-06 550k 硬门与授权口径
- **现状**：人类裁“550k 不接受超时”；`_contract §12.3` 要求单轮 ≤5min（目标 ≤300s），可分片并双口径报告；`18A §5.3` / `19 §2.2` 定 V1 硬门 ≤600s normalized、≤150MB merge、≤1GB RSS，单分片 ≤300s。
- **选项**：
  - A（推荐）：接受 V1 硬门 600s/150MB/1GB；单轮/单分片 ≤300s；超 300s 的特定轮次必须逐轮人类授权并留 `approval_ref`；同时报告“分片执行 / 规范化全量”两口径。
  - B：把 300s 作为 V1 硬门——当前无 Rust/无证据，V1 会被性能门阻断。
  - C：把 550k 后置——FC19/FC22/FC27-B 的 550k 证据缺失，不得宣称平台达标。
- **推荐**：**A**。
- **影响面**：WP8/WP10/WP14；`19 H-550K`；所有 550k 轮次需 F40 适配器 + 资源门 + 授权引用。

#### D-07 RTO/SA（FC27-A/B）未实测
- **现状**：`14 FC27` / `19 §2.3` 明确规定：RTO/SA 在按当前分层 root 重测前一律 `[未实测]`；`note` P3.2 只提供 FC27-C 补充证据；FC27-A/B 仍为 `null`。
- **选项**：
  - A（推荐）：V1 [V] 前必须完成 RTO（n≥20，p95/p50）与 SA（5 个 D 点、R2≥0.99、最终 root 对账）；未测则 V1 抗灾**不成立**。
  - B：允许以 spec + 旧证据签 V1，RTO/SA 后置——会把“机制正确”冒充“抗灾达成”。
  - C：删除 FC27-A/B——与 CUI first-class 目标冲突。
- **推荐**：**A**。
- **影响面**：这是 V1 与 V1.1 的**核心分界**；决定 `T7.14` 是否必须先于 V1 [V]；决定 `checklist CP5` 与 `15 §12` gate。

#### D-08 性能阈值单点
- **现状**：`19 §2.0` 已冻结 10/50/300 为门、20/100/500 为告警线；但历史文本仍并存两套数字。
- **选项**：
  - A（推荐）：冻结 10/50/300 为唯一 V1 门；20/100/500 仅告警；RTO p95 n≥20，n<20 只报 p50 `[小样本]`。
  - B：以 20/100/500 为门（会放水且与 FC19 冲突）。
  - C：每 case 自定阈值（违反单点）。
- **推荐**：**A**。
- **影响面**：FC19/FC27/FC29 判据、`19` 全表、`04 A-PERF-01/02`。

#### D-09 DE 校正口径
- **现状**：`02 V4.14`：corrected≤0.05 为主判据；18.55% 未复现（当前实现 ≈0.129，口径不同），标 `[未复现]`；DE 解析 ≈0.190 `[推导]`。
- **选项**：
  - A（推荐）：保留 corrected≤0.05 主判据；18.55% 不作门、标 `[未复现]/[推导]`；DE 只作解释性校正。
  - B：要求 18.55% 复现才签 V1.1——当前证据不足，会无限期阻断。
  - C：删除 DE——会把 σ 预算解释性缺口静默掉。
- **推荐**：**A**。
- **影响面**：FC4/FC11/FC13；WP1 验证库与 host 集成。

#### D-10 9.9 定位
- **现状**：`_contract §4` / R7 / J3：`NINE_NINE=9.912` 为口径命名常数；历史“模型恒等式”仅在独立测 `α_ret` 并给区间时可讨论；`02 V7` 与 `19 ID-99-CONST` 只验常数未被改动。
- **选项**：
  - A（推荐）：保持常数定位；不写成拟合/定律；不在未测 `α_ret` 前宣称恒等式。
  - B：现在就宣称恒等式——审计已判“9.9 循环”，会污染预算外推。
  - C：删除 9.9——与 R7 冻结裁决冲突。
- **推荐**：**A**。
- **影响面**：FC11、`00/01/03/06` 口径；任何引用必须带“口径命名常数”标签。

#### D-11 跨域 ECE 0.061
- **现状**：`02 V5.3` 实测 0.028–0.061；预注册阈值 ≤0.06；`03 RK-1` 规定不得事后放宽，held-out 重测；仍 >0.06 该域 `UNDECIDABLE`。
- **选项**：
  - A（推荐）：阈值保持 0.06；0.061 域 held-out 重测；仍超则标 `UNDECIDABLE`，不判全局通过。
  - B：放宽到 0.061——事后改阈值，违反预注册纪律。
  - C：直接排除该域——掩盖跨域缺口。
- **推荐**：**A**。
- **影响面**：FC13、`02 §5`、`03 §2.5`、`04 A-CAL-02`。

#### D-12 external oracle 接线
- **现状**：`04 §5.2/§5.7/§5.8`：runner 只做 builtin；`external` 只记录 oracle，不判绿；A execute 48/48 `UNDECIDABLE`；B live 只做端口自检。
- **选项**：
  - A（推荐）：分三阶段接线：① A 八类本体 19 个核心 oracle；② 红队 29；③ B live 注入。每阶段都带红先证 + 自检 + 证据；未接线的 case 继续 `UNDECIDABLE`。
  - B：继续只跑 builtin——V1.1 无法取得执行级证据。
  - C：用人工点选替代——违反“行为系统必须提示词注入”红线。
- **推荐**：**A**。
- **影响面**：FC16/FC25/FC28；决定 48/48（现 A=77）能否转为 PASS/FAIL；决定 CP5。

#### D-13 Track A/B 术语
- **现状**：`_contract §13/§14.1` 已把 Track A/B 降为历史；但 `branch_gap_audit`、部分 tasks 仍写“Track A/B 未实现”。
- **选项**：
  - A（推荐）：文档与执行统一写“统一底座 `cui.core` + 双适配”；Track A/B 仅作历史引文/迁移输入。
  - B：保留双轨活性表述——会造成两套语义与重复实现。
  - C：删除历史段——会切断证据链。
- **推荐**：**A**。
- **影响面**：全局文档一致性、FC17/FC18；不影响已冻结 R1–R10。

#### D-14 V1.1 证据等级（CP5）
- **现状**：`checklist §11.3`：单元/CP4/CP5 未闭合；`15 §12`：ready for GN-004 R5，not ready for V1.1；A 口径证据 ≠ 全量闭合。
- **选项**：
  - A（推荐）：V1.1 只认**执行级证据**（module14/evidence + oracle result + 自检 + 红先证）；文档齐备只能判“就绪”。
  - B：允许文档齐备 + GN-004 无 HARD 即签 V1.1——会重演“剧本齐备 = 产品通过”的假闭合。
  - C：允许 A 口径证据直接替代 CP5——会把“确定性闭环”扩大成全量。
- **推荐**：**A**。
- **影响面**：V1.1 [V] 的入口判据；`checklist §11.1/§11.2/§11.3`；`15 §12`。

#### D-15 模块14 / 相邻面边界
- **现状**：`_contract §12.2`：执行期唯一产品写面 = `modules/模块14_崔判官系统/**`；f28/模块8/U6 只经接口/弱边。
- **选项**：
  - A（推荐）：产品码/测试/证据只落模块14；f28/模块8/U6 只读接口；新增公共契约走 s0601。
  - B：允许 f38 直接写 f28/模块8/U6——越界。
  - C：把 CUI 拆回 cherry 主进程——违反模块归属裁决。
- **推荐**：**A**。
- **影响面**：所有执行批写面；`AGENTS §4.2` / `_contract §7/§12.2`。

### 1.3 V2–V4 未裁项（当前不可判定）

| 门 | 状态 | 未裁内容 | 触发条件 / 需要的证据 |
|---|---|---|---|
| **V2**（Track A 上线前 / 统一底座 opencode 适配 + 抗灾运行时） | **未开始** | sidecar 事件保真、逆向补丁、只回滚受影响路径、零基线、共存、G8；统一底座下对应 WP9(opencode)+WP14 | 真实 sidecar/live、MD5 前后对账、`opencode/` hash 不变、共存探针、G8 回退日志；GN-004 + 人类 |
| **V3**（Track B 交付前 / 统一底座产品面） | **未开始** | DJCT O(Δ)、`R(D)=a/D+b`、SA、CAS 去重、256-bit OID、滑块三档 + 钳位 + 只写 θ + I-G7；对应 WP8/WP10/WP11/WP12 | benchmark JSON、曲线复算、去重率/OID 长度、host 集成 + 减点反例；GN-004 + 人类 |
| **V4**（人类最终 [V]） | **未开始** | 双轨差异清单、技术报告章节、GN-004 T3、最终签收 | 差异表 + 报告 + T3 通过/警示放行 + 人类 [V] |

> **V2/V3 的关系**：D-01 若选 A，V2/V3 的旧“Track A/B”语义按统一底座重写；不得用旧 Track A/B 证据冒充新适配器证据。

### 1.4 V1.1 通过后的可执行门（人类批准即照此跑）

1. **范围门**：按 D-01/D-02/D-04/D-05 冻结 V1 必做与后置清单。
2. **证据门**：FC27-A..E 全部 `pass`（不得 `undecidable`）；FC19–FC26 机制证据齐备；CP5 执行级证据齐备。
3. **测试门**：external oracle 至少 19 个 A 核心 case 已接线；红队 29 已接线或有明确后置登记；每案红先证 `pair_ok` + 自检。
4. **性能门**：10/50/300ms；550k 600s/150MB/1GB（分片双口径）；RTO n≥20。
5. **审查门**：GN-004 T3/T1' 无 HARD；写面合规；不越级宣称闭合。
6. **人类门**：V1.1 [V] 显式批准；V2/V3/V4 仍未发生。

---

## 二、Track A/B 实现计划（统一底座映射）

> **口径**：Track A/B 是历史术语（D-13 推荐 A）。本节把它们映射到活性 `cui.core` + 双适配，给出模块/文件/依赖/串并行/回退，供 V1.1 通过后直接执行。
> **现状**：`modules/模块14_崔判官系统/**` 已有 WP1/WP2/WP3 + URSL P1/P2b/P3.2 代码与测试（历史基线/迁移输入），本包不重新实施，只给 T7.x 收敛计划。

### 2.1 映射表

| 历史轨 | 活性归属 | 核心交付 | 证据 |
|---|---|---|---|
| **Track A**（最低兜底） | `cui.core` + `cui.root` + `cui.adapters.opencode` + `WP14` | journal/checkpoint/rollback/coverage/retention/policy；分层 root/CAS；opencode 事件源/scope/五时点/零基线/共存/G8；FC27 抗灾 | `evidence/wp7_core.json` / `wp8_root*.json` / `wp9_adapters.json` / `cui_anti_disaster/*` |
| **Track B**（北极星） | `cui.root` + `cui.adapters.eurekaagent` + `cui.native` + `cui.timeline` + `WP12` | DJCT/保留/R(D)/σ/CAS/OID/滑块；native；IDE 时间线；开源/迁移 | `evidence/wp10_native.json` / `wp11_ide.json` / `wp12_*.json` |
| **共同底座** | `cui.ports` + `cui.api` + `cui.cli` + `cui.compat` | 13 端口（9 必需）、组合根、兼容 shim、迁移 | `evidence/cui/core/import_boundary.json` |

### 2.2 模块 / 文件清单（目标态，非本包新建）

| 层 | 文件/目录（目标） | 说明 | 依赖 |
|---|---|---|---|
| core | `cui/core/{journal,checkpoint,rollback,coverage,retention,policy,runtime,residue,lock}.py` | 语义单点；不 import 适配器/宿主 | `cui/ports.py` |
| ports | `cui/ports.py`（13 端口）+ `cui/types.py` / `errors.py` / `constants.py` | 端口与错误码 | 标准库 |
| root | `cui/root/{tree,nodes,hashes,normalize}.py` | 分层 root/CAS/路径规范化 | core ports |
| runtime | `cui/api.py` / `cui/cli.py` / `cui/compat.py` / `cui/lock.py` / `cui/session_leg.py` | 组合根、控制面、兼容、锁、session 腿 | core + adapters（仅组合根） |
| adapters.opencode | `cui/adapters/opencode/{events,host,settings}.py` | SSE/db 回放、OOB、工程仓 scope、五时点、零基线、共存、G8 | core ports |
| adapters.eurekaagent | `cui/adapters/eurekaagent/{events,governance,host,settings}.py` | U1、产品运行时、设置页三档/钳位/只写 θ/I-G7、U6 | core ports |
| adapters.fs/sqlite/memory/test | `cui/adapters/{fs,sqlite,memory,test}/**` | 存储/时钟/事件源/遥测替身 | core ports |
| adapters.git（可选） | `cui/adapters/git/{adapter,plumbing,index,scope,errors}.py` | 只读 export；默认关闭；非 root 权威 | core ports（本地协议） |
| native（V1.1） | `cui/native/**` | PyO3 10 函数 + 纯 Python 回退 | root/ports |
| timeline（V1.1） | `cui/timeline/service.py` | `cui.timeline/1.0.0` 8 方法 + `get_content` | core/root |
| tools | `cui/tools/check_imports.py` | `cycle/adapter_to_core/host_leak/core_io` 四零 | 静态 |
| tests | `tests/**` + `tests/oracles/**`（目标） | 单测/契约/对抗/红先证/外部 oracle | 全部 |
| evidence | `evidence/**` | 按 §12.2 落模块内；不写 `test_reports/**` | — |

### 2.3 依赖与串并行

- **前置**：`T7.1` core+ports → `T7.3` root/storage；`T7.1/T7.3` → `T7.5` opencode / `T7.6` eurekaagent。
- **V1 关键路径（D-01=A）**：`T7.1 → T7.3 → T7.5 → T7.14`；`T7.2`（runtime/control）与 `T7.4`（存储适配）并行于 core/root；`T7.13` 收口自检后置。
- **V1.1/V2 后置**：`T7.6`（eurekaagent）、`T7.7/T7.8`（native）、`T7.9`（IDE）、`T7.10`（OSS）、`T7.11`（迁移收口）。
- **并行组**（依据 `tasks §9.2`）：
  - `P7-CORE`：T7.1/T7.2
  - `P7-ROOT`：T7.3/T7.4
  - `P7-ADP`：T7.5/T7.6
  - `P7-NATIVE`：T7.7→T7.8（先纯 Python）
  - `P7-IDE`：T7.9
  - `P7-OSS`：T7.10
  - `P7-MIG`：T7.11
  - `P7-ANTI`：T7.14（只依赖 T7.1/T7.3/T7.5；不被 native/IDE/OSS/eurekaagent 阻塞）
  - `P7-VERIFY`：T7.12/T7.13（严格后置）
- **同文件串行**：`cui/api.py`、`cui/cli.py`、`cui/core/runtime.py` 被多任务触碰时取令牌后串行；禁止后写覆盖先写。
- **装置**：RTO/SA 可用进程内 harness（≤300s/轮）；550k 必须 F40 适配器 + 资源门 + 授权；不连共享核 4096 / 桥 8770。

### 2.4 回退

| 触发 | 回退 |
|---|---|
| core/ports 边界不成立（`check_imports` 非四零） | 回 T7.1 端口/依赖规则；不进入 root/adapters |
| root 身份或迁移不一致 | 回 `manifest_oid` 迁移输入；禁止双 root |
| opencode 适配器零基线/共存失败 | 关 sidecar/`snapshot:false`；回最近绿检查点；不 kill/不重启共享核 |
| eurekaagent 设置页/滑块失败 | 回默认 D=4h；只写 θ；不删除强制五时点 |
| native 对拍失败 | `CUI_NATIVE=off`；纯 Python 回退；V1.1 不签 |
| 550k 超门/超时 | 分片 ≤300s + 双口径报告；RSS>1GB 立即停手；不静默改阈值 |
| FC27 任一项 `UNDECIDABLE` | WP14 不闭合；V1 抗灾不成立；回 T7.14 重跑 |
| 资源告警 | 减宽/串行/缩分片；不得删语义层；上报 |

### 2.5 550k 授权 vs 小样本（先小后大）

| 面 | 可先用小样本（无需 550k 授权） | 需 550k / 需逐轮授权 |
|---|---|---|
| root/O(Δ) | F-1K / F-10K / F-70K；Δ=0/≤10/100 | `F-550K-UNIFORM` / `F-550K-SINGLE-DIR`；`ROOT-SHARD-MAX-*` |
| RTO/SA | 70k 树、Δ=100、n≥20；SA 5 个 D 点 | 550k SA/去重增强（可选，非 V1 首跑必需） |
| 550k 冷建 | 10k/100k 分片预演 | `K550-TIME-NORM`、`K550-MEM-MERGE`、`K550-RSS-PEAK`、`K550-SA`、`K550-BLOB` |
| Git export | 70k（≤120s/轮） | `GIT-EXP-TIME-550K`（≤600s V1 门，分片 ≤120s） |
| GC | 小 fixture + 90d keep-set | 550k + 90d keep-set |
| 事件保真 | 3,748 工具写语料 + bash V1–V14 | 不需要 550k |
| 稀疏恢复 | 小 fixture 目标/邻域/排除面 | 不需要 550k |
| 五时点 | 5 触发点 × 小 fixture | 不需要 550k |
| IDE/native（V1.1） | 小文件 / 10k | 550k 投影后置 |

> **硬纪律**：550k 单轮/单分片 ≤300s；整轮 normalized ≤600s；>300s 的特定轮次必须人类显式授权并记 `approval_ref`；所有正式执行必须经 `test_reports/_harness/test_entry_adapter.py`（F40），不得直跑 runner 产生闭合证据。

### 2.6 双通道测试计划（V1 范围）

| WP | 通道 A（过饱和机械化） | 通道 B（提示词注入 → 逐环机判） | 证据 |
|---|---|---|---|
| WP7 | 端口清单/导入图/替身/不变量 `A-CORE-01..05` | `B-U-01` checkpoint/rollback 环 | `evidence/wp7_core.json` |
| WP8 | root/OID/proof/merge/gc/迁移/O(Δ) `A-ROOT-01..12`；V1 只开 V1 项 | `B-U-01` root/coverage 环 | `evidence/wp8_root*.json` |
| WP9(opencode) | 事件映射/scope/零基线/G8/共存 `A-ADP-01..09` | `B-U-01/02/04/05`（含 live 注入） | `evidence/wp9_adapters.json` |
| WP14 | `A-ANTI-01..05`（RTO/SA/稀疏/事件/五时点） | `B-ANTI-01..05`（灾难注入） | `evidence/cui_anti_disaster/*` |

---

## 三、external oracle 接线（48/48 UNDECIDABLE 的根因与最小方案）

### 3.1 当前 48/48 UNDECIDABLE 的原因（根因链）

1. **runner 设计**：`scenarios/runner.py` 只执行 builtin check；`check == "external"`（或未知 check）只把 assertion 记成 `status=external`，并累计 `external_count`（`runner.py:647-657`）。
2. **verdict 规则**：非 dry-run、非 B 通道时，`elif external_count:` → `verdict=UNDECIDABLE`，`reason=external_oracles_not_executed:<n>`（`runner.py:708-710`）。因此**任何带 external oracle 的 case 永远不可能 PASS**，即使 builtin 全绿。
3. **case 覆盖**：通道 A 基线 48 案（八类本体 19 + 红队 29）全部含 external oracle；执行时 48/48 → `UNDECIDABLE`（`04 §5.7`）。**这不是产品红/绿，而是“执行器未接线”**。
4. **红先证缺口**：external assertion 的 `_run_redgreen` 直接返回 `not_run / external_or_unknown`（`runner.py:496-497`）；`red_first_status` 默认 `pending_harness`（`04 §5.7`、`15 §12.9`）。**没有 external 红先证，就不能判“判据非恒真”**。
5. **live 缺口**：B 通道 `--live` 只做 `9333+offset` TCP 可达性自检，不注入 prompt（`runner.py:686-703`）；真实注入执行器未接线（`04 §7 R-07`）。
6. **计数口径**：当前 `--list=102（A=77/B=25）`；48/48 是**基线 A 通道**的历史统计（新增 29 案落盘后 A=77）。当前带 external 的 A 案更多，未接线面比 48 更大。

> **结论**：48/48 的根因是**执行器缺 external oracle + 红先证 + 自检**，不是产品失败。必须显式接线，禁止把 `UNDECIDABLE` 写成 `PASS`，也禁止用 builtin `schema_valid` 冒充产品判据。

### 3.2 最小接线方案（目标态；本包不实现）

**架构**：runner（spec 剧本） → external oracle registry（测试侧） → module14 真实实现 / 临时 FS / 受控子进程 → 证据 JSON。

| 件 | 目标路径 | 职责 |
|---|---|---|
| oracle registry | `modules/模块14_崔判官系统/tests/oracles/registry.py` | `case_id/assertion_id → callable`；拒绝未知/重复 ID |
| oracle 实现 | `modules/模块14_崔判官系统/tests/oracles/{core,root,adapters,anti,redteam}.py` | 每 oracle 纯函数/可重入；只写临时目录/evidence |
| runner 扩展 | `scenarios/runner.py` | 新增 `--external-runner`、`--oracle-registry`、`--execute-external`、`--evidence-dir`；默认关闭 |
| YAML 扩展 | `scenarios/**/*.yaml` | assertion 增加可选 `oracle_ref`；`oracle` 自由文本保留为人类说明 |
| F40 入口 | `test_reports/_harness/test_entry_adapter.py` | 正式执行唯一入口；代码级墙、证据契约、资源门 |
| 证据 | `modules/模块14_崔判官系统/evidence/oracle/<case_id>/` | `result.json` / `selfcheck.json` / `red.json` / `green.json` / `time_wall.json` / `stdout.log` / `stderr.log` |

**最小接口契约**：

```text
oracle(case, assertion, ctx) -> {
  "passed": bool,
  "detail": str,
  "evidence": object,
  "selfcheck": object,
  "red":  {"passed": bool, "detail": str},
  "green":{"passed": bool, "detail": str}
}
```

- `ctx` 只含：临时根、实例 offset（默认 0）、`deadline_s`、`evidence_dir`；不得读取生产会话/共享核。
- oracle 必须自己产 `selfcheck`；runner 不替 oracle 编造自检。
- 未注册 `oracle_ref` / 未传 `--execute-external` → 保持 `UNDECIDABLE(external_not_wired)`；**不得降级为 PASS/FAIL**。

### 3.3 判据（verdict 合并规则）

| 条件 | verdict | reason |
|---|---|---|
| dry-run | `SKIP` | `dry_run_planned` |
| 未接线 / 无 `--execute-external` | `UNDECIDABLE` | `external_not_wired` |
| oracle 超时 / 自检不成立 | `UNDECIDABLE` | `oracle_timeout` / `selfcheck_failed` |
| oracle 已执行且任一 assertion `passed=false` | `FAIL` | `external_failed:<n>` |
| 全部 external 已执行且 pass + `pair_ok` + 自检 pass | `PASS` | `all_external_pass` |
| builtin 失败 | `FAIL` | `builtin_failed:<n>`（优先） |

- **`pair_ok = GREEN.passed ∧ ¬RED.passed`**；缺 RED 或 RED 恒真 → `pair_ok=false` → 不得判 PASS。
- **自检不成立 ⇒ `UNDECIDABLE`**（不得报产品红/绿）。
- **超时三值**：`命中 / 确认空 / 超时=当前不可判定`；禁止把超时写成 `False`/空数组。

### 3.4 红先证（每 oracle 强制）

1. **RED**：故意断言错误的期望（如 `md5_after != md5_before`、`applied != affected`）→ 必须抛 `AssertionError`。
2. **GREEN**：正确期望 → 必须通过。
3. `pair_ok = GREEN.passed ∧ ¬RED.passed`；两者同时成立才算“判据非恒真”。
4. 对确定性机制（root/CAS/rollback/scope/θ 钳位）可直接反事实断言；对含外部副作用的 oracle（live/FS）必须用受控 fixture/替身，避免 RED 造成真实破坏。
5. 红先证证据：`red.json` / `green.json` + 复算命令；不得只写“已红先证”。

### 3.5 器械自检（按观测类型）

| 观测类型 | 必填自检 |
|---|---|
| benchmark | 本次 PID、输出文件路径 + mtime + SHA-256、RSS 采样点、n、warmup、`deadline_ok` |
| 注入 | 提示词 SHA-256、核侧消息 id/文本命中、offset |
| 进程/端口 | 目标 PID、端口 owner（IPv4/IPv6 双栈全 owner 去重；禁 `Select -First 1`） |
| DOM/reload | 目标锚点 `querySelector` 命中数 >0；`timeOrigin` 已变 + `nav_type=reload` |
| 文件/MD5 | 临时根、目标 before/after MD5、邻域/排除面 MD5、fixture SHA-256 |
| 静态 | 文件存在 + 关键节 grep + 行数/哈希 |

> 自检不成立 → `UNDECIDABLE`；**锚点命中数为 0 不得报“渲染缺陷”**。

### 3.6 证据落点与执行纪律

- **主证据**：`modules/模块14_崔判官系统/evidence/oracle/<case_id>/{result,selfcheck,red,green,time_wall}.json` + `stdout.log`/`stderr.log`。
- **runner 结果**：`runner_result.json` 落系统 temp（`--temp-dir`）；不写项目目录。
- **执行入口**：`test_reports/_harness/test_entry_adapter.py`（F40）；参数默认 `case=120s / whole=300s / step=30s / stall=30s`；`>120s ≤300s` 需 `--approved-overrun --approval-ref`；`>300s` 需 `--human-approved --approval-ref`；>5min 单轮另需人类逐轮授权。
- **禁止**：直跑 runner 产生闭合证据；`PIPE` 捕获；按进程名/端口模糊清理；触碰 dev/共享核/桥/人类 Cherry。

### 3.7 分阶段接线（最小可执行）

| 阶段 | 范围 | 目标 | 通过判据 |
|---|---|---|---|
| O-1 | A 八类本体 19 | `A-CON-01/02`、`A-PROP-01/02/03`、`A-INT-01/02`、`A-PERF-01/02`、`A-FI-01/02/03`、`A-CONC-01/02`、`A-SEC-01/02/03`、`A-CAL-01/02` | 每 case `PASS/FAIL` 可判；红先证 `pair_ok`；自检 pass |
| O-2 | 红队 29 | H0 4 / H1 6 / H2 10 / H3 4 / NEW 5 | 每案 `expected_verdict → actual`；无 `UNDECIDABLE`（除真实不可判定） |
| O-3 | B live | `B-DES-01..15` / `B-SCN-01..07` / `B-U-01..08` | 真实注入 + 八环逐环机判；仅 UI 点选不算 |
| O-4 | FC27 抗灾 | `A-ANTI-01..05` / `B-ANTI-01..05` | FC27-A..E 全 pass；证据 `cui_anti_disaster/*` |

> O-1 是 V1.1 的**最小 oracle 面**；O-2/O-3/O-4 可与 WP 并行推进，但不得以“计划已登记”冒充已执行。

---

## 四、RTO / SA（FC27）测试设计（只设计，不执行）

### 4.1 FC27-A RTO

**目标**：单路径 `rto_k=7` 热恢复 p95 ≤10ms；整断面 Δ=100 热恢复 p50 ≤500ms。

**设计**：

1. **Fixture**：`F-70K`（70,000 文件，`dir{i%512}`；`fixture_sha256` 入库）；每路径预置 7 个版本；整断面对照 Δ=100。
2. **样本量**：单路径 n≥20；整断面 n≥20；warmup 1 次；p50/p95 用全部 raw runs；**不得删 outlier**（删必须登记理由）。
3. **测量**：`time.monotonic_ns()` 包住 `runtime.restore(path, checkpoint_ref)`；只计恢复墙钟，不计 fixture 生成；记录 `pid / start / end / root / seq / n / raw_ms[]`。
4. **判据**：`p95(wall_ms) ≤ 10`（单路径）；`p50(wall_ms) ≤ 500`（Δ=100）；n<20 只能报 p50 `[小样本]`，**不得判 p95 门**。
5. **冷缓存/掉电/多写者**：**不在本阈值内**；单独标 `[未实测]`，不得当承诺（`19 N-RTO-COLD`）。
6. **红先证**：RED = 反事实 `p95 > 10` 或 `p50 > 500` 必须失败；GREEN = 正常阈值通过。
7. **自检**：PID、fixture SHA-256、checkpoint root/seq、raw runs 长度、RSS 峰值、`deadline_ok`。
8. **证据**：`evidence/cui_anti_disaster/rto.json`（含 `single` / `full` 两段 + raw runs + selfcheck）。

### 4.2 FC27-B SA

**目标**：`R(D)=a/D+b` 可复算；SA 按最终 root 净变更实测并与 100% 对账。

**设计**：

1. **数据**：≥5 个 D 点（90d/45d/…；单位小时，`D=D_exp=gap/2`）；每点记录 `(D_i, R_i)`。
2. **拟合**：`a=(R1-R2)/(1/D1-1/D2)`，`b=R1-a/D1`；`R2≥0.99`；残差 ≤ε 显式登记；bootstrap 1000 次给 `a,b` CI。
3. **SA 口径**：`retained_bytes(reachable(final_root)) / working_set_bytes`；**按最终 root 净变更**，不得用发射量/中间 root；与 100% 对账（reachable/unique）。
4. **P5**：记录 `retained_bytes/total_written_bytes`；`>1%` 只作告警（RK-7 `[推导]`），不作 V1 门。
5. **判据**：`SA-FIT-R2 ≥0.99`；`SA-FINAL-RECON == 100%`；`a,b,D*` 标条件值。
6. **红先证**：RED = 用中间 root/发射量冒充 → 复算必须失败；GREEN = 最终 root 对账通过。
7. **自检**：D 点清单、raw `(D,R)`、bootstrap 种子、最终 root、reachable 集合哈希、`retained/working` 字节数。
8. **证据**：`evidence/cui_anti_disaster/sa.json`。

### 4.3 FC27-C/D/E（同批设计）

| 子项 | 设计 | 判据 | 证据 |
|---|---|---|---|
| **C 稀疏恢复** | 小 fixture：目标 + 邻域 N（≥5）+ 排除/保护 E（≥3）；写→checkpoint→改目标→rollback | 目标 MD5 复原；N/E 逐项不变；`applied==affected`；`applied∩(N∪E)==∅`；`unexpected_writes==0` | `sparse_recovery.json` |
| **D 事件保真** | 3,748 工具写语料 + bash V1–V14 | 工具写 `reconstructable/actual ≥99.9%`；`bash ∧ complete == 0`；记录实际/可重建/bash total/partial | `event_fidelity.json` |
| **E 五时点** | 5 个宿主触发点（opencode 适配器映射为不透明 `trigger_id`）各注入 1 次崩溃/截断 | 恢复后 `checkpoint_ref={root,seq,manifest_oid,coverage}` 可解释；`unclassified_actions==0`；`coverage∈{complete,partial,undecidable}`；`false_complete==0`；`unattributed_missing==0` | `five_timepoint_coverage.json` |

- **C/D/E 的红先证**：分别用“全量回滚/邻域改动”“bash 判 complete/漏写”“触发器缺失未归因”作 RED；正常路径作 GREEN。
- **C/D/E 的自检**：目标/邻域 MD5 清单、事件语料 SHA-256、5 个 trigger_id 的实际出现次数、checkpoint_ref 读取记录。

### 4.4 资源、授权与执行入口

- 单案 ≤120s；整轮 ≤300s（F40 默认）；单步 ≤30s；stall ≤30s；RSS >1GB 或 avail <6144MB 立即停手。
- 550k 不进入 RTO/SA 首跑；若要做 550k SA/去重增强，按 D-06 授权 + 分片 ≤300s + 双口径。
- 所有正式执行经 `test_entry_adapter.py`；证据落 `evidence/cui_anti_disaster/`。
- 不 kill、不重启共享核 4096 / 桥 8770；不碰 dev 实例/人类 Cherry。

### 4.5 未实测声明

- 当前 `rto_ms=null` / `sa=null`（`note` URSL T2 回修口径）；本包**不产生**任何 RTO/SA 实测值；`FC27 = 未闭合`。
- 未测项一律 `[未实测]` / `UNDECIDABLE`；不得把“设计完成”写成“抗灾达成”。

---

## 五、550k 依赖与授权清单

| 项 | 是否需 550k | 是否需逐轮授权 | 说明 |
|---|---|---|---|
| F-550K-UNIFORM / F-550K-SINGLE-DIR 生成 | 是 | 是（数据生成耗时/磁盘） | `D:` 需 ≥40GB；avail≥6144MB；`fixture_sha256` |
| K550-TIME-NORM / TARGET | 是 | 是（单轮可 >300s） | V1 门 ≤600s；目标 ≤300s 非门；分片 ≤300s |
| K550-MEM-MERGE / RSS | 是 | 是 | ≤150MB / ≤1GB；>1GB 停手 |
| K550-SA / BLOB | 是 | 是（若 >300s） | 最终 root 对账；去重 100% |
| ROOT-SHARD-MAX-E/B | 是 | 是 | single-dir 550k 最坏；v1 只 record/alarm |
| GIT-EXP-TIME-550K | 是 | 是 | ≤600s V1 门；分片 ≤120s |
| GC-550k | 是 | 是 | keep-set 边界 |
| RTO / SA（70k） | 否 | 否（≤300s） | 先行；n≥20 |
| 稀疏/事件/五时点 | 否 | 否 | 小 fixture；事件语料 3,748 |
| IDE/native（V1.1） | 否（小样本） | 否 | 小文件 / 10k；550k 投影后置 |
| F-1K / F-10K / F-70K | 否 | 否 | 先行验证；≤300s |

> **硬约束**：550k 不改变 `§4.16` 单次测试 ≤5min；不得以“550k 特殊”为由无墙挂跑；所有 >300s 轮次必须 `--human-approved --approval-ref`；>5min 单轮另需人类逐轮授权。

---

## 六、风险与未闭合项（显式登记，不静默）

1. **V1.1 未裁**：D-01～D-15 未由人类拍板；本包不代 [V]。
2. **RTO/SA 未实测**：FC27-A/B 无实测值；FC27/CP5 未闭合。
3. **external oracle 未接线**：A 通道带 external 的 case 仍 `UNDECIDABLE`；B live 未接线。
4. **550k 未授权**：550k 冷建/去重/SA/shard/Git/GC 均未跑；无证据。
5. **native/IDE/OSS/eurekaagent 未实现**（或仅基线）：V1.1/V2 面不可签。
6. **DE 18.55% 未复现**：标 `[未复现]/[推导]`；corrected≤0.05 主判据成立，但解释性缺口未闭合。
7. **跨域 0.061 域**：held-out 未重测；不得放宽阈值。
8. **文件级隔离/令牌**：执行期同文件多任务需令牌；本包不产生执行写面。
9. **测试装置风险**：必须 F40 适配器 + 代码级墙 + 自检 + 红先证；不得直跑/无墙/按名杀。

---

## 七、三段交接（强制）

### (1) 工程过程
1. 逐份读 f38 四锚原文 + note（记录“四锚已读”）；
2. 读规划 00/01/02/03/05/06/04/scenarios/07/08/09 + `_contract §2/§4/§5/§11–§19` + `15`/`16`/`17`/`18`/`18A`/`19`/`20`/`21`/`22` + `branch_gap_audit` f38 段 + `test_reports/f38/**`；
3. 静态核对 V1/V1.1 术语、范围、阈值、证据状态；
4. 产出本包：V1.1 呈裁表（D-01～D-15）、V2–V4 未裁项、Track A/B→统一底座实施计划、external oracle 最小接线、RTO/SA（FC27）测试设计、550k 授权清单；
5. 未执行 live、未改产品码、未启动 550k、未写 `current-note`/`public`/rules/根 AGENTS。

### (2) 交接状态
- **本叶（S-D1）**：**已完成静态准备包**；三值 = **未闭合**（准备件完成 ≠ V1.1 通过）。
- **单元（f38）**：**未闭合**。
- **V1.1**：**待人类裁决**；`V2/V3/V4`：**未开始**。
- **WP7–WP14**：**未开始 / 未闭合**（module14 仅有历史基线实现，不等于新底座全量）。
- **external oracle**：**未接线**；A 通道带 external 的 case 仍 `UNDECIDABLE`。
- **FC27-A/B**：**未实测**（`rto_ms=null` / `sa=null`）。
- **550k**：**未授权 / 未执行**。
- **未闭合项**：D-01～D-15 未裁；RTO/SA 未测；oracle 未接；550k 未授权；native/IDE/OSS/eurekaagent 未实现；DE/ECE 解释性缺口；V2/V3/V4 未发生。

### (3) 最终结果
- **产出**：本文件 `.trae/specs/f38-cui-panguan-system/ledger/s_d1_package.md`；`note.md` 最小 append。
- **可复算输入**：`runner.py --list = 102（A=77/B=25）`；`04 §5.7` 的 48/48 是基线 A 统计；`FC27-A/B` 见 `14 FC27` / `19 §2.3`；550k 见 `_contract §12.3` / `19 §2.2`。
- **未产出**：任何产品实现、live 证据、RTO/SA 数值、550k 数值、GN-004 新结论、人类 [V]。
- **接续入口**：
  1. 人类对 D-01～D-15 呈裁；
  2. V1.1 通过后：T7.1/T7.3 → T7.5 → T7.14（V1 最小安全网）；
  3. 同步启动 O-1（19 个 A 核心 oracle 接线）；
  4. RTO/SA 测试设计按 §四执行；
  5. 550k 按 §五逐轮授权后执行；
  6. 任何正式执行先过 `test_entry_adapter.py`（F40）。

---

## 八、复算命令与 wall

```powershell
# 四锚存在性与关键节
Get-Item ".trae\specs\f38-cui-panguan-system\{spec,topology,tasks,checklist,note}.md"

# runner 计数（当前实测，不是产品通过）
python ".trae\specs\f38-cui-panguan-system\scenarios\runner.py" --list

# 外部 oracle 根因定位
Select-String -Path ".trae\specs\f38-cui-panguan-system\scenarios\runner.py" -Pattern "external_oracles_not_executed|external_or_unknown|injection_executor_not_wired"

# FC27 / 550k 关键条文
Select-String -Path ".trae\specs\f38-cui-panguan-system\_contract.md" -Pattern "FC27|600s|150MB|RTO-FULL|SA-FINAL"
Select-String -Path ".trae\specs\f38-cui-panguan-system\19_性能预注册专项.md" -Pattern "RTO-SINGLE|RTO-FULL|SA-FIT|K550-TIME"
```

- **wall（本叶）**：静态只读 + 文档写入，开工 `2026-11-07T02:40:27Z`；结束时间见下方落款；单轮 ≤5min；未 spawn 子进程/未跑测试/未碰 550k。
- **资源门**：`avail=10930MB`（≥6144MB），满足；无新增重负载。

---

## 九、声明

- 本包**不宣称** f38 / V1 / V1.1 / FC27 / CP5 闭合。
- 本包**不代** GN-004 裁决、**不代**人类 [V]、**不调用** `question`、**不写** `current-note.md` / `public/**` / 产品码 / rules / 根 `AGENTS.md`。
- 所有 `[未实测]` / `UNDECIDABLE` 均按三值登记；未把“设计完成”写成“产品通过”。
- 落款：S-D1 · 开工 `2026-11-07T02:40:27Z`；结束 `2026-11-07T02:42:28Z`；静态 wall ≈ **121.1s**（≤5min，符合 §4.16 / F40）。
