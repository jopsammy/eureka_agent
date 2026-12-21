# f38-cui-panguan-system · GN-004 T1' 就绪包（细化轮 v3）

> **性质**：**就绪自检 + 输入清单**，供主线程拉起 GN-004 T1' / R2。**不代 GN-004 裁决**；**不宣称闭合**。
> **权威**：`_contract §13/§14`；`spec.md §十六`；`topology.md §十七`；`tasks.md §九`；`checklist.md §十`。
> **T1' 结论（2026-11-04）**：**BLOCK**，HARD **7**（H-01..H-07）。**已逐条修复**。
> **R2 结论（2026-11-04）**：仍 **BLOCK**，残留 **H-03-R / H-07-R**；已做 R3 最小修正；**待 GN-004 R3**；**未自称 HARD 清零**。
> **三值**：**未闭合**。
> **主要关键信息节点**：`.trae/documents/20261103_模块14_WP2_root后端决策说明.md`（§20 讨论 / §21 裁决）。

---

## §0 元信息

| 字段 | 值 |
|---|---|
| 任务 | `f38-cui-panguan-system`（F38）· L2 |
| 版本 | `v1.3`（细化轮，2026-11-04） |
| 方向 | **统一底座 `cui.core` + 双适配**（取代活性 Track A/B 双轨） |
| 根 | `GL-REFINE`（主线程 / 合并者） |
| 四叶 | A 架构/存储/root · B 运行时/适配器 · C IDE 时间线 · D 验证/红队 |
| 审查类型 | **T1'（细化后独立审查）**；非 T3；不代人类 [V] |
| T1' 结论 | **BLOCK（2026-11-04）**：HARD **7**（H-01..H-07） |
| R2 结论 | **仍 BLOCK（2026-11-04）**：残留 **H-03-R / H-07-R**；已做 R3 修正（见 §11.1） |
| R3 状态 | **待 GN-004 R3**；**不自称 HARD 清零** |
| 三值 | **未闭合** |

## §1 产物清单与存在性断言

| # | 产物 | 路径 | 存在 | 角色 |
|---|---|---|---|---|
| 1 | 组级契约 | `_contract.md` §14 | ✅ | 命名/FC/WP/错误码/吸收映射单点 |
| 2 | 定形面 | `spec.md` §十六 | ✅ | 统一底座/双适配/FC19–FC26/三段交接 |
| 3 | 结构面 | `topology.md` §十七 | ✅ | v3 工作图/矩阵/冲突图/MIS/波次/owner/台账 |
| 4 | 执行面 | `tasks.md` §九 | ✅ | T7.1–T7.13 + P7 + 台账 + 双通道 |
| 5 | 证据面 | `checklist.md` §十 | ✅ | FC19–FC26→WP→证据 + CP4 |
| 6 | 架构/存储 | `11_统一底座_架构与存储.md` | ✅ | 分层 root/存储/core/ports/迁移 |
| 7 | 运行时/适配器 | `12_统一底座_运行时与适配器.md` | ✅ | runtime/双适配/Python-Rust/开源/迁移 |
| 8 | IDE 时间线 | `13_统一底座_IDE时间线.md` | ✅ | `cui.timeline`/归因/coverage/Monaco/回退 |
| 9 | 验证/红队 | `14_统一底座_验证与红队.md` | ✅ | FC19–FC26/WP7–WP13/A/B/RT-U |
| 10 | 工程规格 | `06_工程规格.md` §U | ✅ | 可施工摘要 + `SA-U-*` |
| 11 | 测试体系 | `04_测试与红队.md` §10 | ✅ | A 七面 + B-U + RT-U + 自检 |
| 12 | 剧本落盘 | `scenarios/refine/*.yaml`（6 文件 / 32 case） | ✅ | 已注册 runner；`--list` 实测 102；旧 68 计划仍未落盘 |
| 13 | 叶片段 | `_refine_fragments/{A,B,C,D}_*.md` | ✅ | append-ready（GL 合并源） |
| 14 | 决策说明 | `.trae/documents/20261103_模块14_WP2_root后端决策说明.md` | ✅（只读） | 设计意图正本 |

> **缺任一 → T1' 输入不完整，判 `当前不可判定`**（组织不可评定）。

## §2 FC19–FC26 逐条就绪自检（自检口径，非裁决）

| FC | 承载 WP | 判据落点 | 证据形态 | 就绪 |
|---|---|---|---|---|
| **FC19** | WP8 | `06 §U.4` + `11 §4` | `SA-U-01..12` + `A-ROOT-01..12` + `evidence/wp8_root*.json` | 设计就绪；**实现未开始** |
| **FC20** | WP7 | `06 §U.2/§U.3` + `11 §2–§3` + `12 §2/§3` | `check_imports` 四项 0 + `A-CORE-01..05` + `evidence/wp7_core.json` | 设计就绪；**实现未开始** |
| **FC21** | WP9 | `06 §U.13` + `12 §4` | 差异表 + `A-ADP-01..09` + `evidence/wp9_adapters.json` | 设计就绪；**实现未开始** |
| **FC22** | WP10 | `12 §5` | `A-NAT-01..07` + `evidence/wp10_native.json`（`byte_identical` 或 `python_only_pass`） | 设计就绪；**native 未实现** |
| **FC23** | WP11 | `06 §U.14` + `13` | `A-IDE-01..07` + `B-U-03/04` + `RT-U-06/07` | 设计就绪；**API 未实现** |
| **FC24** | WP12 | `12 §6` | `A-OSS-01..06` + 文档/许可证 | 设计就绪；**许可证未定** |
| **FC25** | WP13 | `04 §10` + `14` | `RT-U-01..20` + 红先证/自检 + 覆盖矩阵 | 设计就绪；**case 未入 runner** |
| **FC26** | WP12 | `11 §9` + `12 §7` | `A-MIG-01..03` + `migration_test_map.json` | 设计就绪；**迁移未实施** |
| **FC27** | WP14 | `14 §1 FC27` + `14 §15.2` | `A-ANTI-01..05` + `B-ANTI-01..05` + `evidence/cui_anti_disaster/*` | 设计就绪；**RTO/SA/稀疏/事件/五时点未实测** |
| **FC28** | WP13 | `20` + `04 §10.8` | 通道 A 新 surface + `B-U-01..08` + `RT-U-01..20` + 红先证/自检 | 设计就绪；**未入 runner** |
| **FC29** | WP13 | `19` + `03 §2.8/§10` | 假设/阈值/样本/warmup/null/停止/红先证 | 设计就绪；**未实测** |

**旧 FC 吸收标注（不删除）**：FC5 = **部分吸收**（机制 FC20+FC21；抗灾面 FC27-C）；FC6→FC21；FC7→FC19；FC8 = **部分吸收**（机制 FC19+FC20；SA/R(D) FC27-B）；FC9→FC19；FC10→FC20+FC21。FC1–FC4/FC11–FC14 不变；FC15–FC18 扩展（`06 §U` / `04 §10` / `topology §十七` / 本文件）。**禁止再写「FC19+FC20 完整吸收 FC8」「FC20+FC21 完整吸收 FC5」。**

> **T1' BLOCK 注（2026-11-04）**：上表为**修复前**的自检口径；T1' 发现 H-01..H-07，已按 §11 修复。**本表不再作为「无 HARD」证据**。

## §3 术语一致性（对账 `_contract §4` + §11.3 + §14.1）

| 术语 | 唯一拼写 | 检查 |
|---|---|---|
| 统一底座 | `cui.core` | 06/11/12/13/14 一致 |
| 双适配 | `cui.adapters.opencode` / `cui.adapters.eurekaagent` | 同上 |
| 分层 root | `cui.root/1.0.0`；`FANOUT=32`；`MAX_DEPTH=13` | 06 §U.4 + 11 §4 一致 |
| Python/Rust | `cui.native` + 纯 Python 回退 | 12 §5 一致 |
| IDE 时间线 | `cui.timeline/1.0.0`；8 方法 + `get_content` | 13 + 06 §U.14 一致 |
| coverage | `complete / partial / undecidable` | 全部一致 |
| Cap | `full / partial / none`（8 位） | 06 §B.7.3 保留 |
| `cui.control` | `checkpoint_ref() / issue_capability(req) / verify_capability(cap) / healthz() / get_settings() / put_settings(req)` | 逐字一致；无别名 |
| `checkpoint_ref()` 载荷 | `{root, seq, manifest_oid, coverage}`；f28/f37 仅 `{root, seq}` 投影 | 单点 |
| 错误码分段 | `1xx/2xx/3xx/4xx/5xx/9xx` | `06 §1.4` 唯一权威 |
| 旧协议 | `cui.trackA/1.0.0` / `cui.djct/1.0.0` / `cui.tree/1.0.0` | 标历史/只读 |

> 差异 = 0；若发现第二定义 → 该 FC 判 `当前不可判定`，回 `_contract §14.1` 重写。

## §4 证据等级纪律自检

- **9.9**：口径命名常数 `NINE_NINE=9.912`（`R%·D_exp = α_ret·H·100/2`，H=90d）；历史称恒等式，**仅在独立测 `α_ret` 并给区间时可讨论**；非拟合、非普适定律。
- **D**：小时；`D = D_exp = gap/2`；四口径 `D_rpo / D_gap / D_q / D_exp` 单点。
- **`p*` / `λ` / `T*` / `π` / `a,b` / `D*`**：条件值/样本，不点估计、不外推。
- **O(Δ) 6.4 / 18.6–37.9 / 253.7ms**：前序 `[实证]`（参照 Northstar，非本实现实测）。
- **550k 586s / 122MB**：前序 `[实证]`；分层 root 冷建 ≤300s 为 `[预算/未实测]`。
- **HAMT 参数**：`FANOUT=32`/`MAX_DEPTH=13` 为 `[推导]`，未 benchmark。
- **Rust/PyO3 对拍**：`[未实现]`，不得写成已通过。
- **IDE 性能阈值**：`[待实测]`，标定前不得作为通过证据。
- **新 case**：旧 68 仍 `[计划]`；本轮 **32 已落盘并注册**（`scenarios/refine/*.yaml`，含 `A-GIT-01..11`）；`--list` 实测 **102（A=77/B=25，load_errors=0）**；旧 138/167 未落盘。

## §5 双通道就绪自检

| 通道 | 就绪项 | 状态 |
|---|---|---|
| **A 过饱和机械化** | 十面（root/core/adapter/native/ide/oss/migration/algorithm/git/fix）case 矩阵 + oracle + 阈值 + 证据路径；本轮 32 已落盘 `scenarios/refine/*.yaml` | 已注册；external 执行仍 `UNDECIDABLE` |
| **B MDLT** | `B-U-01..08` + `B-ANTI-01..05` + 10 环逐环机判 + 陷阱清单 | 设计就绪；live 注入执行器未接线 |
| **红队** | `RT-U-01..20` + `case_id→expected→baseline→evidence` | 设计就绪；未执行 |
| **器械自检** | 八类观测模板（benchmark/注入/进程端口/DOM/reload/文档静态/段账本/日志） | 模板就绪 |
| **红先证** | 每条新/改判据 RED=`AssertionError` ∧ GREEN=通过 | 模板就绪；未执行 |
| **runner** | 落盘前 70；本轮落盘 32（6 YAML）；落盘后 `--list` 102（A=77/B=25） | **102 实测，load_errors=0**；`--dry-run` 77 案 SKIP；旧 138/167 未落盘 |

> **剧本齐备 ≠ 产品通过**；未落地 ⇒ `UNDECIDABLE`；不得以静态断言冒充 live。

## §6 写面 / 红线自检

- 细化轮写面 = `.trae/specs/f38-cui-panguan-system/**`；本轮实际新增/修改：`_contract §14`、`spec §十六`、`topology §十七`、`tasks §九`、`checklist §十`、`06 §U`、`04 §10`、`scenarios/README §5`、`scenarios/refine_unified_plan.md`、`11`–`14`、`_refine_fragments/*`、本文件、`README`/`note` 追加。
- **f38 细化轮未写**：`modules/**`（细化轮不写产品代码）、`test_reports/**`、`opencode/**`、`public/**`、`.eureka/**`、根 `AGENTS.md`、`.trae/documents/**`（决策文档只读）。**窗口内其他文件 mtime 归属当前不可判定（无 git 提交）**；本断言不覆盖他路文件。
- **未做**：kill 进程、重启共享核 4096 / 桥 8770、调用 `question`、写产品代码、跑产品测试、调用 GN-004。
- 旧文/旧 FC 以引文保留；同文件后写未覆盖先写（叶文件隔离 + GL 单点合并）。

## §7 未判定 Top 5（显式登记，禁止沉默）

| # | 项 | 状态 | 取证入口 |
|---|---|---|---|
| **U-1** | 分层 root 的 `FANOUT=32`/`MAX_DEPTH=13`/canonical CBOR/分片键是否在 70k/550k 下最优 | `[推导/未实测]` | WP8 `A-ROOT-11` + `evidence/wp8_root_bench.json` |
| **U-2** | Python/Rust 逐字节对拍（root/OID/proof） | `[未实现]` | WP10 `A-NAT-01..03` + `evidence/wp10_native.json` |
| **U-3** | IDE 时间线 API 精确字段/归因阈值/Monaco 性能 | `[设计/待实测]` | WP11 `A-IDE-*` + `B-U-03` |
| **U-4** | 开源许可证选择 + 可选依赖矩阵 + 三平台 wheel | `[未定]` | WP12 `A-OSS-02/04` |
| **U-5** | 旧 WP1/WP2/WP3 全文件迁移可行性与 18 个 legacy 测试保持绿 | `[未验证]` | WP12 `A-MIG-01..03` + `legacy_tests.json` |
| U-6 | 550k 在分层 root 下 ≤5min/≤256MB | `[预算/未实测]` | WP8 `A-ROOT-11` |
| U-7 | out-of-band 事件归因（直连核注入无渲染映射）稳定性 | `[未实测]` | WP9 `A-ADP-01` + `RT-U-14` |
| U-8 | eurekaagent 产品 θ→强制 checkpoint 真实绑定 | `[未实测]` | WP9 `A-ADP-05` + `B-U-02` |
| U-9 | 20 项 RT-U 在真实实现上的防御成立性 | `[设计]` | WP13 `RT-U-01..20` |
| U-10 | live 注入执行器（CDP/WS）未接线 | `[未实现]` | WP13 / `04 §2.1` |
| U-11 | 本轮 32 case 已落盘注册，但 external/live oracle 未执行 | `[未实测]` | `scenarios/refine/*.yaml`；`20 §6.3` |

## §8 自检结论（**不代 GN-004 裁决**）

- **产物齐备**：14 项（§1）存在；四件套 + `06 §U` + `04 §10` + `11`–`14` + `15` 落盘。
- **FC/WP 双向覆盖**：FC19–FC26 ↔ WP7–WP13 无漏无余（`checklist §十`）；旧 FC 吸收标签齐（§2）。
- **术语一致**：`_contract §4/§11.3/§14.1` 对账差异 0（§3）。
- **证据等级**：全部按级标注；未把 `[推导]/[待实测]/[未实现]` 写成 `[实证]`（§4）。
- **双通道**：A 十面 + 本轮 32 已落盘注册 + B `B-U-01..08` + RT-U-01..20 + 自检/红先证模板在案（§5）；runner `--list` 实测 102（旧 138/167 未落盘）。
- **写面**：未越界（§6）。
- **结论**：**T1' = BLOCK（HARD 7：H-01..H-07），已逐条修复；本文件不自称 HARD 清零 / 不宣称通过**；**待 GN-004 R2 独立复审**；未判定 Top 5 已显式登记；**不宣称闭合、不代裁决**。

## §9 复算命令（只读；不连 4096/8770）

```powershell
# 产物存在性
$d="D:\eureka_agent\.trae\specs\f38-cui-panguan-system"
"11","12","13","14","15_GN004_READINESS.md" | % { "$_ = $(Test-Path -LiteralPath (Join-Path $d $_))" }

# FC19–FC26 与 WP7–WP13 双向覆盖（文本计数）
Select-String -LiteralPath "$d\checklist.md" -Pattern "FC(19|2[0-6]).*WP(7|8|9|10|11|12|13)" | Measure-Object

# 分层 root 参数
Select-String -LiteralPath "$d\06_工程规格.md" -Pattern "FANOUT.*32|MAX_DEPTH.*13"

# 旧 FC 吸收标注
Select-String -LiteralPath "$d\_contract.md" -Pattern "已被新 FC 吸收" | Measure-Object

# 剧本基线（当前实测 102）
python "$d\scenarios\runner.py" --list

# 术语对账（关键 8 项）
Select-String -LiteralPath "$d\_contract.md" -Pattern "cui\.core|cui\.adapters\.opencode|cui\.adapters\.eurekaagent|cui\.timeline|cui\.native|FANOUT|MAX_DEPTH|已经被新 FC 吸收"

# H-01：活性参数唯一（16/8 只应出现在“历史引文”上下文）
Select-String -LiteralPath "$d\06_工程规格.md","$d\11_统一底座_架构与存储.md","$d\12_统一底座_运行时与适配器.md" -Pattern "FANOUT.*32|MAX_DEPTH.*13|4-bit|depth 8|fanout.*16"

# H-02：FC19 状态身份用 global_root_hash + 锁码 216/217/232
Select-String -LiteralPath "$d\14_统一底座_验证与红队.md" -Pattern "global_root_hash|root_oid\(Δ=0\)|CUI-E-216"

# H-03：13 端口 / 9 必需
Select-String -LiteralPath "$d\14_统一底座_验证与红队.md" -Pattern "13 个|9 个必需"

# H-04：8 方法 + get_content / 回退 12 行 / 2MiB·8MiB
Select-String -LiteralPath "$d\14_统一底座_验证与红队.md","$d\04_测试与红队.md" -Pattern "8 个方法|get_content|12 行|2MiB|8MiB"

# H-05：MIS 4/1 + D 无严格前置
Select-String -LiteralPath "$d\topology.md" -Pattern "MIS-R1 = \{ A, B, C, D \}|D 无严格前置|4/1"

# H-06：18/18 legacy + 仅改 import target
Select-String -LiteralPath "$d\14_统一底座_验证与红队.md","$d\12_统一底座_运行时与适配器.md","$d\11_统一底座_架构与存储.md" -Pattern "18 个测试文件|18/18|仅改 import target"

# H-07：adapter_to_core=0 / cui.api.compat
Select-String -LiteralPath "$d\_contract.md","$d\11_统一底座_架构与存储.md","$d\12_统一底座_运行时与适配器.md","$d\14_统一底座_验证与红队.md" -Pattern "cui\.api\.compat|cui\.compat|adapter_to_core"
```

## §10 声明

- 本文件为 **GL-REFINE 自审 + T1'/R2 输入清单**，**不是 GN-004 执行记录**。
- **T1' 结论 = BLOCK（HARD 7）**；H-01..H-07 已按 §11 修复；**本文件不自称 HARD 清零、不宣称通过**。
- **R1 红队 ≠ GN-004**；R2 仍须独立拉起。
- 三值 = **未闭合**；WP7–WP13 未开始；人类裁决（V1.1/深化冻结）未发生。
- 若 GN-004 工具位不可用：按「如实登记当前不可判定 + 主线程告知人类 + 人工 checklist 替代」降级，**不得伪装通过**。

---

## §11 T1' BLOCK 记录与 H-01..H-07 修复登记（append-only，2026-11-04）

> **来源**：主线程转达的 T1' HARD 清单（7 项）。**本节只登记修复位置与状态；不代 GN-004 复审、不宣称 HARD 清零。**

| ID | 问题 | 修复落点 | 状态 |
|---|---|---|---|
| **H-01** | 旧 16/8 参数残留；`track_b/tree.py` 迁移决策 KEEP/REFACTOR 冲突 | `12 §5.2/§7.3/§7.4/§9 U-4` 统一为 `FANOUT=32`/`MAX_DEPTH=13`/`BUCKET_MAX=64`；`track_b/tree.py` = **REFACTOR**；`11 §9.1`/`12 §7.4`/`06 §U.8` 迁移表统一（Track B 除 `aggregate` 外均 REFACTOR） | **已修** |
| **H-02** | FC19 用错误 RootNode 字段/`root_oid` 判状态/v1 测 merge-split/锁码 3xx-4xx | `14 FC19` 改用 `06 §U.4.1` RootNode 字段集；Δ=0 用 `global_root_hash`；v1 断言 `CUI-E-224/225` 拒绝；锁码 `216/217/232`；`14 §5.1` A-ROOT-01/07/09 与 `04 §10.1.1` 同步 | **已修** |
| **H-03** | FC20 端口集 9 个且漏 Tree/Cas、Telemetry 当必需 | `14 FC20` 改 **13 端口、9 必需**（Storage/Hash/Compression/Clock/Fs/EventSource/Host/Tree/Cas；Settings eurekaagent 必需；Telemetry/Governance/Diff 可选）；`14 WP7` 同步；`04 A-CORE-03` 已为 13/9 | **FC 判据已修；case 矩阵 R3 修正后待复审** |
| **H-04** | FC23 7 方法含 `page_content`、回退 4 格、大文件 256KB | `14 FC23` 改 **8 方法 + `get_content`**（含 `subtree_root`/`action_before_after`）；回退 **12 行**；阈值 **2MiB/8MiB**；`14 WP11`、`14 §5.4` A-IDE-01/05/06、`04 A-IDE-05/06` 同步 | **已修** |
| **H-05** | 拓扑 D 依赖矛盾（R-E3 严格 vs 四路并行/MIS=3） | 删除 **D 的严格前置**（R-E3 仅 A→B 迁移）；`topology §17.4` MIS-R1 = **{A,B,C,D}（4）**、MIS-R2 = {GL}；§17.10 重算 **4/1**；`tasks §9.3`/`note §8.3` 明写 D 独立起草 | **已修** |
| **H-06** | FC26 允许“替代测试”弱化 legacy | `14 FC26` 改 **18/18 legacy tests 100% 通过（仅改 import target）**；补充测试只能新增；`12 §7.5`、`11 §9.3`、`_contract §14.7` 同步 | **已修** |
| **H-07** | `TrackARuntime` 作为 adapter 门面 → adapter 反向 import core | 兼容门面移至 **`cui.api.compat`**（组合根）；`11 §9.1/§2.2/§2.3`、`12 §7.3/§7.5`、`_contract §14.2`、`06 §U.2` 同步；FC20/FC21/FC26 + `04 A-CORE-01`/`A-ADP-09` 增 `adapter_to_core==0`/`host_leak==0` | **FC 判据已修；case 矩阵 R3 修正后待复审** |

**一并修的 SOFT**：

| ID | 修复落点 | 状态 |
|---|---|---|
| S-01 | `_contract §1`、`spec §〇/§1.1/J6/J8` 加“历史/迁移术语”注 | 已修 |
| S-02 | `14 FC16` 的 `04 §1.10–§1.16/§2.6/§3.5` → `04 §10`（10.1.1–10.1.7/10.2/10.3） | 已修 |
| S-03 | `checklist §1.1` 追加 FC15–FC18 扩展载体（`06 §U`/`04 §10`/`topology §十七`/`15`） | 已修 |
| S-05 | `12 §7.4` 与 `11 §9.2`/`06 §U.8` 统一：Track B 除 `aggregate` 外均 REFACTOR | 已修 |
| S-07 | `14 FC22` 增 “PyO3 函数数 = 10 / fallback 同名 10”，与 `12 §5.3` 对齐 | 已修 |
| S-08 | `14 FC21` + `04 A-ADP-09` 增 `adapter_to_core==0`/`host_leak==0` | 已修 |
| S-09 | 本节 + §0/§8/§10：T1' BLOCK 记录；删除“HARD 自检为零”作为就绪证据 | 已修 |
| S-11 | `_contract §14.1` 增 `cui.adapters.cluster`（可选；`cui[cluster]`） | 已修 |
| S-12 | `checklist §1.1` 明写 FC17 原 WP6 保留 + 扩展承载 = `topology §十七`/`tasks §九` | 已修 |

> **声明**：以上为**修复登记**；**不代 R2 裁决**；是否仍有 HARD 由 GN-004 R2 判定。

### §11.1 R2 残留（H-03-R / H-07-R）与 R3 修复（append-only，2026-11-04）

> **R2 结论**：仍 **BLOCK**，残留 **H-03-R / H-07-R**；另有可直接消除的 **S-13 / S-15 / S-01-R / S-10**。

| ID | R2 残留 | R3 修复位置 | 状态 |
|---|---|---|---|
| **H-03-R** | `14 §5.2 A-CORE-03` 仍写“9 Protocol 且方法非空”，与 `14 FC20`/`04 A-CORE-03` 的 13/9 冲突 | `14 §5.2 A-CORE-03` 改为 **13 端口/9 必需**（含 Settings 条件必需、Telemetry/Governance/Diff 可选安全空实现）；`A-CORE-04` 保留 **9 必需替身**；`04 A-CORE-03/04` 同 case ID oracle 同步 | **已修（待 R3 复审）** |
| **H-07-R** | `14 §5.2 A-CORE-01` 只测 core→hosts；`14 §5.3 A-ADP-09` 只测 `checkpoint_ref`；缺 `adapter_to_core`/`host_leak` | `A-CORE-01` oracle 增 `adapter_to_core==0 ∧ host_leak==0`（允许 `cui.api`/`cui.compat` 组合根白名单）；`A-ADP-09` 增同两项并保留 `checkpoint_ref`；`04 A-CORE-01`/`A-ADP-09` 同步 | **已修（待 R3 复审）** |
| **S-13** | `14 FC26`/`A-MIG-01` 仍写 `{keep,refactor,deprecate}` + “替代测试” | 统一 `{KEEP, REFACTOR, RETIRE}` + **补充测试**；`14 FC26`/`A-MIG-01`、`04 A-MIG-01`、`12 §7.5`、`11 §9.3`、`_contract §14.7` 同步 | **已修** |
| **S-15** | `15 §11` 把 H-03/H-07 标“已修”不实 | H-03/H-07 状态改为 **“FC 判据已修；case 矩阵 R3 修正后待复审”**；本节记录 R2 残留 | **已修** |
| **S-01-R** | `spec §1.2` L39/L41 仍以当前语义写 Track A/B 价值判据 | `spec §1.2` 增历史注：第 1/3 条为**历史价值判据**；活性 = 统一底座 + 双适配（§十六） | **已修** |
| **S-10** | `15 §6` 绝对断言“未写 `.trae/documents/**`/`test_reports/**`” | 改为“**f38 细化轮未写**；窗口内其他文件 mtime 归属**当前不可判定**（无 git 提交）” | **已修** |

> **R3 状态**：以上修复完成；**本文件不自称 HARD 清零、不宣称通过/闭合**；是否仍有 HARD 由 **GN-004 R3** 独立判定。

### §11.2 R3 复核结果（append-only，2026-11-04）

- **GN-004 T1' 独立审查**（同一会话 `ses_e5dce4acaffeQ8cRuxxIOpqrvz`）：
  - T1'：**BLOCK**，7 HARD（H-01..H-07）。
  - R2：**BLOCK**，残留 H-03-R / H-07-R（`14 §5` case 矩阵 oracle 未同步）。
  - R3：**CAUTION-PASS（无 HARD）**；H-03-R / H-07-R **已消除**；无新增 HARD。
- **仍非阻断的 SOFT/NIT**：S-04（keep-set/K=7 测试子集、O(Δ) 阈值二选一、迁移 root 比较口径）、S-06（JournalFrame 字段位置）、S-16（`checklist` FC21 证据行缺 `host_leak=0`）及 NIT（版本/README/计数/拼写等）；执行期修正，不阻断 V1.1 裁决。
- **结论**：GN-004 T1' **无硬阻断**；可进入人类裁决（V1.1 / 深化冻结）。**仍不宣称闭合；WP7–WP13 未开始；不代人类 [V]。**
- **未独立验证项**：T1' 只判断规格自洽，未验证 FC19–FC26 实现、Rust/PyO3 对拍、IDE API、迁移、产品实测；这些仍 `[未实现]/[未实测]`。

---

## §12 全方位修复（v4 · append-only，2026-11-04 · GL-FIX-FULL）

> **性质**：对 16/17/18 三份专项审查 20 HARD 的**修复登记**；**不代 Git/算法专项复审、不代 GN-004 R4、不代人类 [V]**。**不得写 HARD=0**。

### 12.1 新增产物

| 产物 | 路径 | 角色 |
|---|---|---|
| Git 修复方案 | `16A_Git兼容修复方案.md` | Git 6 HARD 全范围修法（契约/矩阵/case） |
| 算法修复方案 | `17A_算法HARD修复方案.md` | 算法 13 HARD 修法/oracle |
| 意图/FC27 修复方案 | `18A_意图与FC27修复方案.md` | H-01 / FC27 / 假吸收 / core 下移 |
| 性能预注册 | `19_性能预注册专项.md` | FC29 / `PREREG-CHG-04..08` |
| 测试与红队升级 | `20_测试与红队升级.md` | FC28 / 通道 A/B/RT 升级 |
| 全方位修复记录 | `21_全方位修复记录.md` | HARD↔修复↔oracle 总表 |

### 12.2 20 HARD 修复状态（**不写 HARD=0**）

| 专项 | HARD | 修复位置（活性） | 状态 |
|---|---|---|---|
| Git | GIT-H1..H6 | `_contract §15`；`11 §4.14`；`12 §6.3/§4.2`；`06 §U.1/§U.15`；`13 §2`；`05` banner；`14 §15` | **已修（spec 级）；待 Git 专项复审** |
| 算法 | H-ALG-01..13 | `_contract §16`；`11 §十三`；`12 §11.4`；`13 §5.4`；`06 §U.17`；`14 §15.5`；`01/02/03` | **已修（spec 级）；待算法专项复审** |
| 意图 | H-01 | `_contract §17`；`14 §1 FC27`；`spec §1.2/§16`；`checklist §10` | **已修（spec 级）；待意图/GN-004 R4** |

> **结论**：20 HARD 均有 **spec 级修法 + 可机判 oracle**（逐条见 `21_全方位修复记录.md`）；但 **未经过 Git/算法专项复审、未经过 GN-004 R4**，因此 **不得写 HARD=0、不得宣称 V1.1 闭合/通过**。

### 12.3 FC/WP 增补

- **FC27 抗灾不变量 → WP14**；**FC28 测试/红队升级 → WP13**；**FC29 性能预注册 → WP13**。
- 双向覆盖：FC27↔WP14；FC28/FC29↔WP13；WP13→FC25+FC28+FC29。
- 旧 FC5/FC8 = **部分吸收**（FC5 抗灾面→FC27-C；FC8 SA→FC27-B）；禁止再写「完整吸收」。

### 12.4 测试/计数

- `--list` 落盘前 **70（A=48/B=22）**；本轮落盘 **32（A=29/B=3；6 YAML）**；落盘后实测 **102（A=77/B=25，load_errors=0）**；旧 138/167 未落盘。
- 通道 A：`A-ROOT-13..17` / `A-ALG-01..05` / `A-GIT-01..11` / `A-FIX-01..02`；通道 B：`B-U-01..08` + `B-ANTI-01..05`；红队：`RT-U-01..20`。
- 本轮 32 已落盘注册；external/live 未执行 ⇒ `UNDECIDABLE`；不得写成 PASS。

### 12.5 阈值单点

- FC19 门 = **10/50/300ms**；20/100/500ms = 内部告警线（非门）。
- 550k 门 = **600s/150MB/1GB**；300s/256MB = 设计目标（非门）。
- keep = `keep_last_n_roots=256` + `keep_versions_per_path=7`。
- 9.9 = 命名常数；18.55% = `[未复现]`；判据 `corrected ≤0.05`。

### 12.6 复算命令（只读；不连 4096/8770）

```powershell
$d="D:\eureka_agent\.trae\specs\f38-cui-panguan-system"
# 新产物存在性
"16A_Git兼容修复方案.md","17A_算法HARD修复方案.md","18A_意图与FC27修复方案.md","19_性能预注册专项.md","20_测试与红队升级.md","21_全方位修复记录.md" | % { "$_ = $(Test-Path -LiteralPath (Join-Path $d $_))" }
# FC27–FC29 / WP14
Select-String -LiteralPath "$d\_contract.md" -Pattern "FC27|FC28|FC29|WP14" | Measure-Object
# 阈值单点
Select-String -LiteralPath "$d\03_实验预注册.md","$d\11_统一底座_架构与存储.md","$d\06_工程规格.md" -Pattern "10/50/300|20/100/500|600s|150MB"
# runner 基线
python "$d\scenarios\runner.py" --list
```

### 12.7 三值 / 门

- **三值 = 未闭合**；FC19–FC29 全部 `未闭合`；WP7–WP14 未开始。
- **门**：① **Git HARD=0**（R2 CAUTION-PASS）；② **算法 R4 残留**（NH-07/08/09 + H-ALG-10-R / H-ALG-01-04-R）**待 R5**；③ **意图 R4 残留**（H-INT-01-R / H-INT-02-R）**待 R5**；④ 性能预注册可复算；⑤ **GN-004 R5 无 HARD**；之后才提呈 V1.1。
- **当前结论**：**ready for GN-004 R5**；**not ready for V1.1 闭合/通过**。

### 12.9 R3 精修状态（append-only，2026-11-04）

> 承 R2 复审：Git/意图 CAUTION-PASS（无 HARD）；算法 BLOCK（NH-07/08/09）。本轮只改必要处。

| R3 项 | 状态 | 位置 |
|---|---|---|
| **NH-07** 空 shard/空子树 implicit | **已修（spec 级）** | `11 §4.2/§4.9.1/§4.11.3`；`06 §U.4.2`；`14 FC19-9` |
| **NH-08** JSON fallback 根域标签 | **已修** | `11 §4.4.2` 单点 `"cui.root\0"+u8(serialization_version)`；无 `"cui.root.json"` |
| **NH-09** 03 9.9 恒等式 | **已修（R4 全链同步；待 R5 复审）** | `03 §1 H-RD/§7-3/§9 RK-6` + `PREREG-CHG-10`；`_contract §2/§4/§6` + `06 §0.2/§1.5` + `02` + `spec` + `15` 单点 |
| **Git SOFT-R2-1** | **已修** | `_contract:726` `A-GIT-01..11` |
| **Git SOFT-R2-2 / 计数** | **已修** | `spec/checklist/README/note/03/21` → 102（A=77/B=25）/ `nodes_read≤10`；`checklist 10.9` 补 09/10/11 |
| **意图 S-R5** | **已修** | `_contract §17.1` n≥20；`14/19/15` 同步 |
| **意图 S-R4** external red_first | **部分修（未执行）** | 32 YAML `red_first.status=pending_harness`；runner `--json` 输出 `red_first_status`；**未真实执行** |
| **算法 SOFT** | **已修** | `11` proof 2c `proof.shard_key==sha256(expected_path)[0]`；`RootRef` 加 `shard_count/shard_merkle_root`；`21` R3 |
| **N-R2** | **已修** | `18 §四` 原表 + §4.5（R2 已做，本轮复核） |

**实际 oracle**：见 `21 §7.2`（R2）+ `21 §8.2`（R3）；`--list` = **102（A=77/B=25），load_errors=[]**；`red_first_status=pending_harness`（32 case，未执行）。
**仍未达成**：R3 三路复审未执行；GN-004 R4 未执行；人类 [V] 未发生；WP7–WP14 未开始；RTO/SA/稀疏/事件/五时点/550k/native/Git 仍 `[未实测]`；external red_first `pending_harness`。
**三值**：未闭合；**不得写 HARD=0 / V1.1 通过**。

### 12.10 R4 同步状态（append-only，2026-11-04）

> **R4 输入**：GN-004 T1' R4 = **BLOCK**，4 个残留 HARD 均为「方案已写、活性正文未同步」：**H-ALG-10-R** / **H-ALG-01-04-R** / **H-INT-01-R** / **H-INT-02-R**。

| R4 项 | 状态 | 活性位置 |
|---|---|---|
| **H-ALG-10-R** 9.9 双定义 | **R4/R5 全链同步；待 R5** | `_contract §2 R7/§4/§6`；`06 §0.2/§1.5/§B.8`；`02`；`spec §1.2/J3/R7/§三/§六`；`topology`；`checklist §一`；`README`；`15 §4`；`01/03` 单点 |
| **H-ALG-01/04-R** `trusted_root.shards` | **已修；待 R5** | `20 §1.1 A-ROOT-15` 改 `shard_leaf_count==shard_count==SHARD_COUNT_FIXED==256`；`trusted_root.shard_count`/`shard_merkle_root`；无 `trusted_root.shards` |
| **H-INT-01-R** core 下移未落地 | **已修；待 R5** | `14 FC20 item 5`；`11 §3.2/§3.3/§5.4`；`12 §3.3/§4.4`；`_contract §17.3`；`06 §U.3` |
| **H-INT-02-R** FC5/FC8 假吸收 | **已修；待 R5** | `12 §10.2`；`spec §3/§16.2`；`checklist §1/§10.2`；`14 §4.1`；`_contract §14.4` |

**实际 oracle**：见 `21 §9.2`（R4）。关键：`_contract/06/02/spec/15` 无 9.9 正向恒等式；`20` 无 `trusted_root.shards`；core 字段无 `five_timepoint`；`12 §10.2`/`spec §3`/`checklist §1` 无“完整吸收”。
**仍未达成**：**R5 未执行**；GN-004 R5 未执行；人类 [V] 未发生；WP7–WP14 未开始；RTO/SA/稀疏/事件/五时点/550k/native/Git 仍 `[未实测]`。
**三值**：未闭合；**不得写 HARD=0 / V1.1 通过**。

### 12.11 R5 最后同步（append-only，2026-11-04）

> **R5 输入**：GN-004 R5 仅剩 **H-ALG-10-R**——`topology`/`checklist`/`README` 仍有正向“9.9 = 恒等式/模型恒等式”。

| R5 项 | 状态 | 位置 |
|---|---|---|
| **H-ALG-10-R** | **R5 已同步；待 R5 复审** | `topology L145/L446/L513/L655`；`checklist L179`；`README L85/L86`；三份锚点正向=0 |
| **S-06** | 已修 | `12 §2.3` 顶层 `root/coverage/paths`（与 `11 §5.6` 一致） |
| **N-01/N-02/N-03/N-04** | 已修 | `05 A-3` 历史标注；`12 §4.4 HostPort.trigger_id`；`11` 13 类；`15` 旧拼写已改（命中 0） |
| **N-05** | 当前基线 | `tasks T7=14 / total=61`；`--list=102（A=77/B=25）` |

**实际 oracle**：`topology/checklist/README` 正向“9.9 = 恒等式/模型恒等式”=0；`12 §2.3` 顶层命中；`05 A-3` 历史标注命中；`15` 旧拼写命中 0；`11` 13 类命中；17A 7/7；`--list=102`；`tasks T7=14/61`。
**仍未达成**：**R5 复审未执行**；GN-004 R5 未执行；人类 [V] 未发生；WP7–WP14 未开始；RTO/SA/稀疏/事件/五时点/550k/native/Git 仍 `[未实测]`。
**三值**：未闭合；**不得写 HARD=0 / V1.1 通过**。

### 12.8 R2 集成修复状态（append-only，2026-11-04）

> 承 `22_专项复审_R2汇总.md`。R1 复审三路 BLOCK；本轮已做**就地合并**（非摘要）+ YAML 落盘。**仍不得写 HARD=0。**

| R2 项 | 状态 | 证据/位置 |
|---|---|---|
| **HARD-N1** A-GIT 多重定义 | **已消除（spec 级）** | `16A §六` 唯一索引 01..11；`20/04/checklist/15/21/14` 同步；`A-GIT-12+`=0 |
| **SOFT-N1..N5** | **已修** | `06 §1.4.6` 908–916；`04/14 A-ADP-04` git_aux；`04 A-CORE-03`；`12/11` git 行；`_contract §15.9` 规范性附录 |
| **H-ALG-01/02/03/04/05/08/10/11/13 + NH-01..06** | **已就地合并（spec 级）** | `11 §4/§5/§7/§12`、`06 §U.4/§U.7`、`12 §5`、`13 §5`、`14 FC19/FC22`、`01/02/03`；17A §二 oracle **7/7 通过** |
| **NH-03** 版本化 | **已修** | `root_struct_version=2` / `proof_version=2` / legacy 校验器 |
| **H-R1** YAML/runner | **已落盘 + 注册** | 6 YAML / 32 case；`--list` 实测 **102（A=77/B=25），load_errors=[]** |
| **S-R1/S-R2/S-R3** | **已修** | `tasks T7.14` 依赖 T7.1/T7.3/T7.5；`12 §3.3` retention_policy；`06 §U.3` 注入口径；`checklist CP5` |
| **N-R1/N-R2/NH-04** | **已修** | `19` shard_key 第一字节、ROOT-READ-D0≤10、RTO n≥20；`18 §四` 原表 + §4.5 |

**实际 oracle（逐字）**：见 `21 §7.2`。关键：`11` flat `shards`=0；`H_shardnode/EMPTY_SHARD_LEAF`=21；`ShardRoot` owner/fencing=0；`01` 无 9.9 正向恒等式；`13` unique/min=0；`12` `test_oid_bytes_equal`=0；`runner total=102`。

**仍未达成**：R2 三路复审未执行；GN-004 R4 未执行；人类 [V] 未发生；WP7–WP14 实现未开始；RTO/SA/稀疏/事件/五时点/550k/native/Git 仍 `[未实测]`；旧 68 计划未落盘。
**三值**：未闭合；**不得写 HARD=0 / V1.1 通过**。
