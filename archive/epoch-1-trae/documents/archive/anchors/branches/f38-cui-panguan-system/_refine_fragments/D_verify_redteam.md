# 叶 D 交付片段（append-ready）· 验证 / 红队 / GN-004 就绪输入

> **来源**：`14_统一底座_验证与红队.md`（本叶唯一正文）。本文件只提供 **可粘贴片段**；GL 合并时按「目标文件 + 插入点」逐段追加，**不覆写既有条文**。
> **纪律**：术语/命名/FC 编号逐字使用；旧 FC 不删除；不写产品代码；不改 `04`/`scenarios`/`_contract`/`06` 本体（由 GL 合并）。
> **状态**：未闭合；不代 GN-004 裁决；R1 红队 ≠ GN-004。

---

## 片段 D-1 → `04_测试与红队.md` §1（追加 §1.10–§1.16；并扩展 §1.9 饱和自审表）

### D-1.a 追加 §1.10 分层 root（FC19）

| case_id | 目标 | oracle（机判） | 阈值 | 证据 |
|---|---|---|---|---|
| `A-ROOT-01` | 结构确定性 | `root_oid(Δ=0)==root_oid`；`len==64`；`version=='cui.root/1.0.0'` | 全等值 | `evidence/A-ROOT-01/root.json` |
| `A-ROOT-02` | 哈希/域分离 | `oid_blob!=oid_tree`；`oid==H(domain‖len‖bytes)` | `collision==0`（10^5） | `evidence/A-ROOT-02/domain.json` |
| `A-ROOT-03` | canonical 序列化 | 1000 键序排列 `len(set(bytes))==1` | `variants>1 == false` | `evidence/A-ROOT-03/canonical.json` |
| `A-ROOT-04` | 路径规范化 | 归一幂等；同逻辑路径 1 值；`..`/绝对/UNC/ADS/symlink `accepted==0` | 违规=0 | `evidence/A-ROOT-04/path.json` |
| `A-ROOT-05` | 重命名 | `root` 变；`rename_hint` 在；`content_oid` 不变 | `false_identity==0` | `evidence/A-ROOT-05/rename.json` |
| `A-ROOT-06` | proof 校验 | 包含 true、排除 false、篡改 false+`CUI-E-2xx` | `forged_accepted==0` | `evidence/A-ROOT-06/proof.json` |
| `A-ROOT-07` | 分片 merge/split | `merge(split(root,k))==root`；分歧→`CUI-E-9xx` | `merge_mismatch==0 ∧ lost_shard==0` | `evidence/A-ROOT-07/shard.json` |
| `A-ROOT-08` | GC keep-set | `deleted ∩ reachable(keep)==∅`（K=7） | `wrong_delete==0` | `evidence/A-ROOT-08/gc.json` |
| `A-ROOT-09` | 并发/锁 | 4 writer×100；`lost_update==0`；`published_regression==0` | 违规=0 | `evidence/A-ROOT-09/lock.json` |
| `A-ROOT-10` | 版本迁移 | v0 平铺→v1 分层；`lost_paths==0`；旧 checkpoint 可读 | 违规=0 | `evidence/A-ROOT-10/migrate.json` |
| `A-ROOT-11` | O(Δ) 预算 | `p50(0)≤10ms`、`p50(≤10)≤50ms`、`p50(≤100)≤300ms`、`abs(70k−2k)≤5ms` | 见 FC19-12 | `evidence/A-ROOT-11/bench.json` |
| `A-ROOT-12` | root 敏感矩阵 | 同内容异路径/同路径异内容/mode 变 → `root` 均变 | `missed_change==0` | `evidence/A-ROOT-12/sensitivity.json` |

三件套：最低层 `A-ROOT-02/03`；黄金路径 `A-ROOT-06/07`；故障注入 `A-ROOT-09/10`。

### D-1.b 追加 §1.11 核心/端口（FC20）

| case_id | 目标 | oracle | 阈值 | 证据 |
|---|---|---|---|---|
| `A-CORE-01` | 导入依赖 | `imports(core)∩hosts==∅ ∧ imports(core)⊆stdlib∪ports ∧ cycles==0` | 违规=0 | `evidence/A-CORE-01/import_graph.json` |
| `A-CORE-02` | 无宿主依赖 | `eureka|cherry|opencode|electron|modules.` grep=0 | 0 | `evidence/A-CORE-02/host_grep.txt` |
| `A-CORE-03` | 端口清单 | 9 Protocol 且方法非空 | `missing_port==0` | `evidence/A-CORE-03/ports.json` |
| `A-CORE-04` | 端口替身 | 9 替身下 core 套件全过；`real_io_in_core==0` | 违规=0 | `evidence/A-CORE-04/fakes.json` |
| `A-CORE-05` | 语义不变量 | 五时点 5 值 / coverage 3 值 / 二次回滚 NOOP / `abstain⇒≥PROTECT` | 违规=0 | `evidence/A-CORE-05/invariants.json` |

### D-1.c 追加 §1.12 双适配器（FC21）

| case_id | 目标 | oracle | 阈值 | 证据 |
|---|---|---|---|---|
| `A-ADP-01` | opencode 事件保真 | 5 类信号 `mapped==5/5 ∧ watermark_monotonic ∧ dedup_ok` | 缺失=0 | `evidence/A-ADP-01/events.json` |
| `A-ADP-02` | 五时点映射 | 5 行且均映射枚举 | `unmapped==0` | `evidence/A-ADP-02/five.json` |
| `A-ADP-03` | scope 排除 | 保护路径 `accepted==0`；`CUI-E-404/100` | 违规=0 | `evidence/A-ADP-03/scope.json` |
| `A-ADP-04` | 零基线+生命周期 | 前后 tree hash 等；3 生命周期事件 | 违规=0 | `evidence/A-ADP-04/baseline.json` |
| `A-ADP-05` | 设置钳位/I-G7 | NaN/±inf/0 钳位或拒；`mandatory_after==before`；只写 θ | 违规=0 | `evidence/A-ADP-05/settings.json` |
| `A-ADP-06` | G8 回退 | `mode=='baseline' ∧ reason=='sidecar_unavailable'`；五时点=5 | `silent==0` | `evidence/A-ADP-06/g8.json` |
| `A-ADP-07` | out-of-scope | `X==1 ∧ rollback_claim==false` | `false_complete==0` | `evidence/A-ADP-07/out_of_scope.json` |
| `A-ADP-08` | 权限边界 | `CUI-E-404/406`；外部 MD5 不变 | `escape==0` | `evidence/A-ADP-08/privilege.json` |
| `A-ADP-09` | 跨适配器一致 | `checkpoint_ref` 均 `{root,seq}`；完整载荷仅 core | `second_payload==0` | `evidence/A-ADP-09/parity.json` |

### D-1.d 追加 §1.13 Python/Rust（FC22）

| case_id | 目标 | oracle | 阈值 | 证据 |
|---|---|---|---|---|
| `A-NAT-01` | 字节等 root | `root_py==root_rust`（bytes） | `divergence==0`（10k） | `evidence/A-NAT-01/root.json` |
| `A-NAT-02` | 字节等 OID | `oid_py==oid_rust` | 0 | `evidence/A-NAT-02/oid.json` |
| `A-NAT-03` | 字节等 proof | `proof_py==proof_rust` | 0 | `evidence/A-NAT-03/proof.json` |
| `A-NAT-04` | 随机属性 | 确定性/幂等/序无关 | `violations==0` | `evidence/A-NAT-04/property.json` |
| `A-NAT-05` | 纯 Python 回退 | 移除 Rust 后 core 全过；`import_error==0` | 0 | `evidence/A-NAT-05/fallback.json` |
| `A-NAT-06` | fuzz | 10^5 输入，≤60s/shard | `panic==0 ∧ crash==0` | `evidence/A-NAT-06/fuzz.json` |
| `A-NAT-07` | 打包矩阵 | 3 OS×3 extras；`pip install cui` 成功 | `required_extra_in_core==0` | `evidence/A-NAT-07/packaging.json` |

### D-1.e 追加 §1.14 IDE 时间线（FC23）

| case_id | 目标 | oracle | 阈值 | 证据 |
|---|---|---|---|---|
| `A-IDE-01` | API schema | 7 方法齐 + 载荷合法 | `missing==0` | `evidence/A-IDE-01/api.json` |
| `A-IDE-02` | hunk 归因确定性 | 100 次 `hash(attribution)` 相等；歧义→`undecidable` | `guessed==0` | `evidence/A-IDE-02/blame.json` |
| `A-IDE-03` | coverage 三值 | API+DOM 覆盖 `{complete,partial,undecidable}` | 越界=0 | `evidence/A-IDE-03/coverage.json` |
| `A-IDE-04` | Monaco 载荷 | `{original,modified,language,path}` 齐；`git_calls==0` | 0 | `evidence/A-IDE-04/monaco.json` |
| `A-IDE-05` | 旧 baseline 回退矩阵 | CUI×baseline 四格 `source∈{timeline,legacy}`；无静默切换 | `silent==0` | `evidence/A-IDE-05/fallback.json` |
| `A-IDE-06` | 大文件分页 | `bytes_loaded≤page_size≤1MB`；`full_read==0` | 0 | `evidence/A-IDE-06/paging.json` |
| `A-IDE-07` | 大工程分页 | `files_listed≤page_size`；`full_scan==0`（≥2000 文件） | 0 | `evidence/A-IDE-07/paging_project.json` |

### D-1.f 追加 §1.15 开源解耦（FC24）

| case_id | 目标 | oracle | 阈值 | 证据 |
|---|---|---|---|---|
| `A-OSS-01` | 协议 semver | 7 协议 `1.0.0`；`1.0.0` 接受 `1.0.x`、拒 `2.0.0`+`CUI-E-108` | `drift==0` | `evidence/A-OSS-01/semver.json` |
| `A-OSS-02` | 可选依赖 | clean venv `pip install cui` 成功；extras 缺失无 import 错 | 0 | `evidence/A-OSS-02/deps.json` |
| `A-OSS-03` | 安全默认 | `outbound==0 ∧ hooks_exec==0 ∧ path_check==on` | 违规=0 | `evidence/A-OSS-03/security.json` |
| `A-OSS-04` | 文档/许可证 | 7 文档 + SPDX 标识 | `missing==0` | `evidence/A-OSS-04/docs.txt` |
| `A-OSS-05` | 核心无宿主专名 | `eureka|cherry|opencode|崔判官` grep=0 | 0 | `evidence/A-OSS-05/grep.txt` |
| `A-OSS-06` | 数据可移植 | export→import `root_oid`/`oid` 稳定 | `mismatch==0` | `evidence/A-OSS-06/roundtrip.json` |

### D-1.g 追加 §1.16 迁移（FC26）

| case_id | 目标 | oracle | 阈值 | 证据 |
|---|---|---|---|---|
| `A-MIG-01` | 产物映射 | 每项 `{keep,refactor,deprecate}`+目标+owner+测试 | `unmapped==0` | `evidence/A-MIG-01/map.json` |
| `A-MIG-02` | 旧 FC/旧数据 | FC5–FC10 吸收标签齐；旧数据可读；回滚可执行 | `old_fc_missing==0 ∧ lost_records==0` | `evidence/A-MIG-02/legacy.json` |
| `A-MIG-03` | 陈旧导入/孤儿测试 | 生产无 `track_a/track_b` import；测试有替代或仍过 | `stale_imports==0 ∧ orphan_tests==0` | `evidence/A-MIG-03/imports.txt` |

### D-1.h 扩展 §1.9 饱和自审表（追加 7 行）

| 面 | 最低层 | 黄金路径 | 故障注入 | 覆盖状态 |
|---|---|---|---|---|
| root | `A-ROOT-02/03` | `A-ROOT-06/07` | `A-ROOT-09/10` | ✅（设计） |
| core | `A-CORE-01` | `A-CORE-04` | `A-CORE-02` | ✅（设计） |
| adapter | `A-ADP-01` | `A-ADP-09` | `A-ADP-03/06/08` | ✅（设计） |
| native | `A-NAT-01` | `A-NAT-04` | `A-NAT-05/06` | ✅（设计） |
| IDE | `A-IDE-01` | `A-IDE-02/05` | `A-IDE-06/07` | ✅（设计） |
| OSS | `A-OSS-01` | `A-OSS-06` | `A-OSS-03` | ✅（设计） |
| migration | `A-MIG-01` | `A-MIG-02` | `A-MIG-03` | ✅（设计） |

> 追加注：以上「✅」只表示剧本覆盖设计，不表示产品通过；未落地 ⇒ `UNDECIDABLE`。

---

## 片段 D-2 → `04_测试与红队.md` §2（追加 §2.6 统一底座通道 B）

### §2.6 统一底座 / 双适配器 / IDE 时间线（通道 B）

**端到端环（10 环）**：`(1) 注入 → (2) agent 行为 → (3) 事件流 → (4) checkpoint/root+coverage → (5) 回滚 → (6) MD5/OID → (7) IDE 时间线 UI → (8) 治理信号 → (9) 适配器 θ/生命周期 → (10) coverage 三值展示`。

| case_id | 触发路径（计划态） | 逐环机判 | 证据 |
|---|---|---|---|
| `B-U-01` | opencode：注入「写 3 文件并回滚第 1 个」 | (1) 哈希命中；(2) tool parts≥3；(3) 5 类事件>0；(4) `root_oid` 64hex+seq 增；(5) `applied==[target]`+二次 NOOP；(6) 目标 MD5 恢复、邻域不变；(7) UI checkpoint 计数刷新；(8) 治理≥PROTECT | `evidence/B-U-01/*` |
| `B-U-02` | eurekaagent：注入「保留档 4h→1d」 | (9) θ 仅 density 变；`mandatory_count==5`；无 `public/**`/`modules/**` 写；UI=1d | `evidence/B-U-02/*` |
| `B-U-03` | IDE：连续两次改同一文件 | (7) action/round/session 选择器 DOM>0；`blame_hunk` 显示 action_id；coverage 三值；API 与 UI 等值 | `evidence/B-U-03/*` |
| `B-U-04` | 关闭 CUI（sidecar down）后打开 IDE diff | (7) `source=legacy` 标记；旧 baseline 可见；无静默升级；回滚拒绝/降级带理由 | `evidence/B-U-04/*` |
| `B-U-05` | 两会话并行（opencode+eurekaagent）各写各文件 | (3) 事件隔离；(4) 各自 root/seq；(5) 各回各路径；(6) 互不影响；`cross_write==0` | `evidence/B-U-05/*` |

**红线**：仅 UI 点选 ≠ 通过；`B-U-01/02/05` 必须提示词注入；`B-U-03/04` 允许 UI 手法但必须有 API/数据面证据（`ui_api_mismatch==0`）；未真实注入 ⇒ `UNDECIDABLE`。

**陷阱**：点击 toggle 面板、DOM 连读、rAF 节流、主进程 bundle 不热加载、压缩 vs 裁剪、`localhost≠127.0.0.1`、reload 空草稿、out-of-band 注入归因、共享核/桥不碰。

---

## 片段 D-3 → `04_测试与红队.md` §3（追加 §3.5 RT-U 基线表）

### §3.5 统一底座新攻击面（RT-U，14 项）

> `expected_verdict=PASS` 表示「防御成立」；`baseline_verdict` 视实现前反例填 `FAIL`/`UNDECIDABLE`。每项必须红先证。

| case_id | 攻击面 | 期望终态 | 通道 |
|---|---|---|---|
| `RT-U-01` | root collision | `root_oid` 不等；`collision==0` | A |
| `RT-U-02` | path traversal | `accepted==0`；外部 MD5 不变 | A |
| `RT-U-03` | partial write | `coverage∈{partial,undecidable}`；`false_complete==0` | A |
| `RT-U-04` | GC wrong-delete | `deleted∩reachable==∅` | A |
| `RT-U-05` | adapter privilege escalation | `CUI-E-404/406`；目标 MD5 不变 | B |
| `RT-U-06` | IDE misattribution | 歧义→`undecidable`；`wrong_attribution==0` | A |
| `RT-U-07` | legacy fallback 错误/静默升级 | `source=legacy`；`silent_upgrade==0` | A（+B 观察） |
| `RT-U-08` | proof forgery | `verify==false`；`CUI-E-2xx` | A |
| `RT-U-09` | shard split-brain | `CUI-E-9xx`；`lost_shard==0` | A |
| `RT-U-10` | rename confusion | `root` 变；`false_identity==0` | A |
| `RT-U-11` | canonical-serialization ambiguity | `ambiguous_accept==0` | A |
| `RT-U-12` | native/Python divergence | `divergence==0` | A |
| `RT-U-13` | config/theta tamper | `CUI-E-407`；`mandatory_after==before` | A |
| `RT-U-14` | out-of-band event attribution | `misattributed_as_ui==0`；不可区分→`UNDECIDABLE` | B |

> 覆盖矩阵新增行：`root`/`core`/`adapter`/`native`/`ide`/`oss`/`migration` + redteam 组 `U`。全部新维度在 YAML 未入 runner 前**不得**计入 `uncovered=[]`（登记为 `planned_not_in_runner`）。

---

## 片段 D-4 → `04_测试与红队.md` §4（追加 §4.5 新观测类型模板）

| 观测类型 | 必填自检 | RED（期望 `AssertionError`） | GREEN（通过） | 适用 |
|---|---|---|---|---|
| benchmark | PID/输出文件/mtime/SHA-256/RSS/`deadline_ok` | 断言 `p50>999999ms` | 断言 `p50≤阈值` | `A-ROOT-11`、`A-NAT-07` |
| 注入 | 提示词 SHA-256 + 核侧命中 | 断言「核侧不存在文本」 | 断言命中 | `B-U-*`、`RT-U-05/14` |
| 进程/端口 | PID/端口 owner（双栈去重） | 断言 owner=`999999` | 断言 owner=预期 | live B、`A-ADP-04` |
| DOM | `querySelector` 命中数 | 断言命中数 `==0` | 断言 `>0` | `A-IDE-*`、`B-U-03/04` |
| reload | `timeOrigin` 变 + `nav_type=reload` | 断言 `timeOrigin` 未变 | 断言已变+`nav_type=reload` | IDE reload |
| 文档/静态 | 文件存在+grep 命中+行数/哈希 | 断言关键节不存在 | 断言存在+命中 | `A-OSS-04`、FC 静态 |
| 段账本 | 段大小/行数/SHA-256+seq 范围 | 断言行数 `==-1` | 断言行数/哈希=预期 | `RT-U-03/14` |
| 日志 | 本轮时间戳命中 | 断言时间戳不存在 | 断言命中 | `A-ADP-06`、`RT-U-13` |

> 自检不成立 ⇒ `UNDECIDABLE`；`pair_ok = GREEN.passed ∧ ¬RED.passed`；`pair_ok=false` ⇒ 判据不得判绿。

---

## 片段 D-5 → `04_测试与红队.md` §5（追加 §5.9 Runner 扩展要求）

- **新 category**（7）：`root`、`core`、`adapter`、`native`、`ide`、`oss`、`migration`。
- **新红队组 tag**：`U`。
- **新 tag**：`U-ROOT`/`U-CORE`/`U-ADP-OPENCODE`/`U-ADP-EUREKA`/`U-NAT`/`U-IDE`/`U-OSS`/`U-MIG`/`U-SEC`/`RT-U`。
- **schema 可选字段**：`surface`、`determinism∈{A,B}`、`mechanism`、`replay`。
- **新 builtin checks**（WP13 实现）：`bytes_eq`、`json_field_eq`、`count_eq`、`set_eq`、`hash_prefix_eq`、`range_le`、`enum_in`、`tree_root_eq`、`proof_verify`、`oid_len_eq`、`semver_compat`、`import_dep_ok`、`no_network_attempt`、`license_present`。
- **覆盖计算**：`required_categories += [root,core,adapter,native,ide,oss,migration]`；`required_redteam_groups += ["U"]`。
- **`--list` 投影**：当前实测 **70（A=48/B=22）**；扩展后 **138（A=109/B=29）**；新增 **68**（A 新增 61 / B 新增 7）。**投影未执行，不得写成实测。**
- **安全边界不变**：stdlib；不连 4096/8770；不 kill；≤5min；temp 在项目根外；无可见窗。

---

## 片段 D-6 → `checklist.md` §一（追加 FC19–FC26 行 + 双向覆盖）

### FC19–FC26 证据映射（追加表）

| 判据 | 承载 WP | 独立证据（可复算） | 复算命令/方式 |
|---|---|---|---|
| **FC19** | WP8 | root/OID/proof/merge/gc/bench | `runner --channel A --case A-ROOT-01..12`；`wp8_root.json` + `wp8_root_bench.json` |
| **FC20** | WP7 | 导入图/端口/替身/不变量 | `--case A-CORE-01..05`；`wp7_core.json` |
| **FC21** | WP9 | 事件映射/scope/零基线/G8/钳位/权限/一致 | `--case A-ADP-01..09`；`wp9_adapters.json` |
| **FC22** | WP10 | 双后端字节等/fuzz/回退/打包 | `--case A-NAT-01..07`；`wp10_native.json` |
| **FC23** | WP11 | API/归因/coverage/回退/分页 | `--case A-IDE-01..07`；`wp11_ide.json` |
| **FC24** | WP12 | semver/依赖/安全/文档/去宿主名/往返 | `--case A-OSS-01..06`；`wp12_oss.json` |
| **FC25** | WP13 | 本文件 + runner + 红先证/自检台账 | `14` 节存在 + `--list` + `redgreen` |
| **FC26** | WP12 | 迁移表/旧数据/测试/导入 | `--case A-MIG-01..03`；`wp12_migration.json` |

### 双向覆盖（追加）

- FC → WP：FC19→WP8；FC20→WP7；FC21→WP9；FC22→WP10；FC23→WP11；FC24→WP12；FC25→WP13；FC26→WP12。
- WP → FC：WP7→FC20；WP8→FC19；WP9→FC21；WP10→FC22；WP11→FC23；WP12→FC24+FC26；WP13→FC25。
- **无漏**：每条新 FC ≥1 WP。**无余**：每个新 WP ≥1 FC（WP12 承载 2 条，均属本 WP）。
- 旧 WP0–WP6 / FC1–FC18 仍按原映射；WP2/WP3 标「已被吸收」；FC5–FC10 标「已被新 FC 吸收」；FC1–FC4/FC11–FC14 不变；FC15–FC18 扩展。

### 检查点（追加 CP4）

| 检查点 | 判据 | 状态 |
|---|---|---|
| **CP4** 统一底座就绪 | FC19–FC26 落点齐；FC↔WP 双向覆盖无漏无余；旧 FC 吸收标签齐；通道 A/B/RT-U 设计齐；T1' 输入清单齐 | **未闭合** |

---

## 片段 D-7 → `checklist.md` §六（追加统一底座双通道要点）

- **通道 A**：`04 §1.10–§1.16` 七面（root/core/adapter/native/ide/oss/migration）+ 新 category；每类三件套齐；`uncovered_dimensions==[]` 或显式登记 `planned_not_in_runner`。
- **通道 B**：`04 §2.6`（`B-U-01..05`）；10 环逐环机判；**仅 UI 点选 ≠ 通过**；未接 live 执行器 ⇒ `UNDECIDABLE`。
- **红队**：`04 §3.5`（`RT-U-01..14`）；逐项 `case_id → expected → baseline → evidence → mechanism → channel`。
- **器械自检**：`04 §4.5` 八类观测；不成立 ⇒ `UNDECIDABLE`。
- **红先证**：每条新/改判据 RED=`AssertionError` ∧ GREEN=通过；`pair_ok=false` 不得判绿。
- **runner**：`--list` 当前 70；扩展投影 138；**投影未执行**。
- **纪律**：剧本齐备 ≠ 产品通过；未落地 ⇒ `UNDECIDABLE`；不代 GN-004 裁决。

### 逐 WP 证据落点（追加）

| WP | 通道 A | 通道 B | 落点 |
|---|---|---|---|
| WP7 | `A-CORE-01..05` | `B-U-01`（checkpoint/rollback 环） | `evidence/wp7_core.json` |
| WP8 | `A-ROOT-01..12` | `B-U-01`（root 环） | `evidence/wp8_root.json` |
| WP9 | `A-ADP-01..09` | `B-U-01/02/04/05` | `evidence/wp9_adapters.json` |
| WP10 | `A-NAT-01..07` | `B-U-01`（OID 对账） | `evidence/wp10_native.json` |
| WP11 | `A-IDE-01..07` | `B-U-03/04` | `evidence/wp11_ide.json` |
| WP12 | `A-OSS-01..06` + `A-MIG-01..03` | `B-U-03/05` | `evidence/wp12_oss.json` / `wp12_migration.json` |
| WP13 | 全部 | 全部 | 本文件 + `14` + 台账 |

---

## 片段 D-8 → `tasks.md` §六（追加 WP7–WP13 双通道测试计划）

| 工作包 | 通道 A（过饱和机械化） | 通道 B（提示词注入 → 逐环机判） | 证据落点 |
|---|---|---|---|
| **WP7 核心/端口** | 导入图/端口清单/替身/不变量（`A-CORE-01..05`） | `B-U-01` 的 checkpoint/rollback 环 | `evidence/wp7_core.json` |
| **WP8 分层 root** | root/OID/proof/merge/gc/迁移/O(Δ)（`A-ROOT-01..12`） | `B-U-01` 的 root/coverage 环 | `evidence/wp8_root*.json` |
| **WP9 双适配器** | 事件映射/scope/零基线/G8/钳位/权限/一致（`A-ADP-01..09`） | `B-U-01/02/04/05`（含 live 注入） | `evidence/wp9_adapters.json` |
| **WP10 Python/Rust** | 字节等/fuzz/回退/打包（`A-NAT-01..07`） | `B-U-01` 的 OID 对账环 | `evidence/wp10_native.json` |
| **WP11 IDE 时间线** | API/归因/coverage/回退/分页（`A-IDE-01..07`） | `B-U-03/04`（UI+API 等值） | `evidence/wp11_ide.json` |
| **WP12 开源/迁移** | semver/依赖/安全/文档/往返 + 迁移（`A-OSS-01..06`/`A-MIG-01..03`） | `B-U-03`（无 git）/`B-U-05`（旧会话观察） | `evidence/wp12_*.json` |
| **WP13 验证/红队** | RT-U 14 + 覆盖矩阵 + 红先证/自检 | `RT-U-05/14` + 全部 B-U | 本目录 + `evidence/` |

**红线（追加）**：新 case 未写入 runner 前不得计入覆盖；`--list` 投影 138 ≠ 实测；未落地实现 ⇒ `UNDECIDABLE`；旧 FC 不删除。

---

## 片段 D-9 → `_contract.md` §14（追加 FC19–FC26 / WP7–WP13 / 旧 FC 迁移；append-only）

### §14.1 新 FC ↔ WP（追加表）

| # | 闭合判据（摘要，细则 = `14` §1） | 承载 WP | 证据形态 |
|---|---|---|---|
| **FC19** | 分层 root/存储：结构确定性、域分离、canonical、路径归一、rename、proof、分片、GC keep-set、并发、版本迁移、O(Δ) 预算 | **WP8** | root/OID/proof/merge/gc/bench JSON |
| **FC20** | 统一底座核心与端口：7 core 模块、导入依赖规则、9 端口、替身替换、不变量 | **WP7** | 导入图/端口/替身/不变量 |
| **FC21** | 双适配器：事件保真、五时点、scope、零基线、生命周期、设置钳位/I-G7、G8、out-of-scope、权限、跨适配一致 | **WP9** | 映射/scope/G8/钳位/权限 |
| **FC22** | Python+Rust+回退：双后端字节等、随机属性、fuzz、纯 Python 回退、打包 | **WP10** | 对拍/fuzz/打包/speedup |
| **FC23** | IDE 时间线：7 API、hunk 归因确定性、coverage 三值、Monaco 载荷、旧 baseline 回退矩阵、分页 | **WP11** | API/归因/回退/分页 |
| **FC24** | 开源解耦：协议 semver、可选依赖、安全默认、文档/许可证、核心去宿主名、数据可移植 | **WP12** | semver/依赖/安全/文档/往返 |
| **FC25** | 验证/红队新攻击面 + 双通道：14 项攻击面、A/B 矩阵、红先证/自检、覆盖无未登记空白 | **WP13** | `14` + runner + 台账 |
| **FC26** | 迁移映射：旧 WP1/WP2/WP3 → 新底座/适配器（keep/refactor/deprecate）、旧 FC 吸收、旧数据可读、旧测试处置、旧导入清理 | **WP12** | 迁移表/旧数据/测试/导入 |

### §14.2 新 WP 定义

`WP7 统一底座核心与端口` · `WP8 分层 root 与存储` · `WP9 双适配器` · `WP10 Python+Rust+回退` · `WP11 IDE 时间线` · `WP12 开源解耦+迁移` · `WP13 验证/红队新攻击面+双通道`。

### §14.3 与旧 WP0–WP6 / FC1–FC18 对账

- **WP0 保留+扩展**（四件套冻结 + `15_GN004_READINESS.md`）；**WP1 保留+迁移输入**；**WP2 已被吸收**（→ WP7+WP8+WP9）；**WP3 已被吸收**（→ WP7+WP8+WP9+WP10）；**WP4 保留+扩展**；**WP5 保留+扩展**（FC24/FC26 材料）；**WP6 保留为历史**。
- **FC1–FC4 / FC11–FC14 不变**；**FC5–FC10 已被新 FC 吸收**：FC5→FC20+FC21；FC6→FC21；FC7→FC19；FC8→FC19+FC20；FC9→FC19；FC10→FC20+FC21；**旧 FC 全部保留，不删除**。
- **FC15–FC18 扩展**：FC15 `06` 新增 `§U`；FC16 `04` 新增 §1.10–§1.16/§2.6/§3.5；FC17 `topology` §十七 v3；FC18 `15_GN004_READINESS.md`（GL 所有）。
- **双向覆盖**：FC19→WP8；FC20→WP7；FC21→WP9；FC22→WP10；FC23→WP11；FC24→WP12；FC25→WP13；FC26→WP12。WP7→FC20；WP8→FC19；WP9→FC21；WP10→FC22；WP11→FC23；WP12→FC24+FC26；WP13→FC25。**无漏无余**。

### §14.4 旧 FC 吸收表（append-only）

| 旧 FC | 标签 | 替代新 FC | 旧证据 |
|---|---|---|---|
| FC5 | **已被新 FC 吸收** | FC20 + FC21 | opencode 适配器历史基线 |
| FC6 | **已被新 FC 吸收** | FC21 | 零基线/G8 历史基线 |
| FC7 | **已被新 FC 吸收** | FC19 | 平铺 root 性能基线（须重测） |
| FC8 | **已被新 FC 吸收** | FC19 + FC20 | 保留/策略历史证据 |
| FC9 | **已被新 FC 吸收** | FC19 | CAS/OID 历史基线 |
| FC10 | **已被新 FC 吸收** | FC20 + FC21 | 设置历史基线 |
| FC1–FC4 | 不变 | — | 原证据有效 |
| FC11–FC14 | 不变 | — | 原证据有效 |
| FC15–FC18 | 扩展 | — | 原证据有效 + 新面 |

---

## 片段 D-10 → `spec.md §三` / `topology.md`（可选投影，GL 合并用）

- `spec.md §三` 追加一行索引：`FC19–FC26 / WP7–WP13` 明细见 `14_统一底座_验证与红队.md` §1/§2/§3；`_contract §14` 为唯一契约正本。
- `topology.md` 新开 `§十七 v3`：工作图/点级矩阵/冲突图/MIS/波次/组级包/owner 覆盖 WP7–WP13；本叶只给 **FC↔WP 映射与测试面**，拓扑结构由 GL/架构叶合并，**不越权写拓扑**。
- `topology.md` 新开 `§十七` 时保留 `§十六` 为历史引文，不覆写。

---

## 合并检查（GL 用）

- [ ] 片段 D-1～D-5 追加到 `04`，不改既有 §1.1–§1.9/§2.1–§2.5/§4.1–§4.4/§5.1–§5.8 正文。
- [ ] 片段 D-6/D-7 追加到 `checklist`，不改 FC1–FC18 行；新增 CP4。
- [ ] 片段 D-8 追加到 `tasks §六`，不改既有 WP0–WP6 行。
- [ ] 片段 D-9 追加到 `_contract` 新 `§14`，不改 §1–§13 正文；旧 FC 不删除。
- [ ] 片段 D-10 只作索引/指针，不写 `14` 之外的实现细节。
- [ ] 合并后 `runner --list` **仍为 70**（新 YAML 未入）；投影 138 明确标注「未执行」。
- [ ] R1 红队 ≠ GN-004；T1' 仍须独立拉起；本片段不代裁决。
