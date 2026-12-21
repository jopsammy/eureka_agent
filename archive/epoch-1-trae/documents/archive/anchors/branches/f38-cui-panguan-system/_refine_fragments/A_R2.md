# A 叶 · R2 集成修复 · 严格 patch 清单（GL-FIX-FULL）

> **用途**：R2 集成修复。A 叶**直接改** `16A_Git兼容修复方案.md`（唯一 A-GIT 索引）；本文件只提供**片段**，由 GL/D/B 应用到 `20`/`04`/`checklist`/`15`/`21`/`14`/`_contract`/`06`/`12`/`11`。
> **来源**：`22_专项复审_R2汇总.md §二`（HARD-N1 / SOFT-N1..N5 / NIT-N1..N3）。
> **三值**：未闭合 / 当前不可判定；不宣称 Git HARD=0。
> **纪律**：append-only；不删除旧 FC/旧表述；旧编号以映射表作废，不静默删除。

---

## 〇、Patch 索引（目标 | 节/锚 | 旧片段 | 新片段 | oracle）

| # | 目标文件 | 节/锚 | 旧片段（引文） | 新片段 | 理由 | oracle |
|---|---|---|---|---|---|---|
| **F1** | `16A_Git兼容修复方案.md` | 全文 | 旧 8 案 + 多重定义 | **已直接改**：§六 唯一索引 11 项；H 节只引用 ID | HARD-N1 | §六 11 行；无 A-GIT-12+ |
| **F2** | `06_工程规格.md` | `§1.4.6` 表末 | `\| CUI-E-907 \| missing_pi_interval \| ... \|` | F2 块（补 908–916） | SOFT-N1 | 908–916 各 1 行 |
| **F3** | `04_测试与红队.md` | `§10.1.3` `A-ADP-04`（:581） | 旧 `前后 tree hash 等；3 生命周期事件` | F3 块 | SOFT-N2 | 含 `git_aux` 三态 |
| **F4** | `14_统一底座_验证与红队.md` | `§5.3` `A-ADP-04`（:380） | 旧 `运行前后 tree hash` | F4 块 | SOFT-N2 | 含 `failed_nonblocking` |
| **F5** | `04_测试与红队.md` | `§10.1.2` `A-CORE-03`（:570） | `\| ... \| missing_port==0 \| ...` | F5 块 | SOFT-N3 | `git_port_in_core_ports==0` |
| **F6** | `12_统一底座_运行时与适配器.md` | `§6.2`（:717） | `\| git 对象库 \| 关闭 \| \`git\` \| git 适配器不可用；核心不受影响 \|` | F6 块 | SOFT-N4a | 含 `_contract §15` |
| **F7** | `11_统一底座_架构与存储.md` | `§2.1`（:116） | `    git/         __init__.py  plumbing.py          # 可选` | F7 块 | SOFT-N4b | 含 `export.py/index.py/fsck.py` |
| **F8** | `_contract.md` | `§15.9` 标题下 | `### 15.9 兼容矩阵（三值；完整 33 行 = \`16A §三\`）` | F8 块 | SOFT-N5 | 声明 16A §三 规范性附录 |
| **F9** | `21_全方位修复记录.md` | `:6` | `status: "已完成"` | `status: "修复记录完成（非闭合）"` | NIT-N1 | 非“已完成” |
| **F10** | `21_全方位修复记录.md` | `:59`（GIT-H5 行） | `... 4 处就地限定 ... 4 处含 \`manifest_oid\` ...` | F10 块 | NIT-N2 | 计数 = 7 处 |
| **F11** | `_contract.md` | `§15.2` `root_to_git` 行（:498） | `- \`root_to_git\` = \`export\` 的**派生别名**；... 仅为兼容历史命名。` | F11 块 | NIT-N3 | 含 `deprecated` |
| **F12** | `20_测试与红队升级.md` | `§1.3` 标题 + 表 + Defer 段（:122–137） | `### 1.3 Git 适配器（\`A-GIT-01..08\`；...）` + 8 行表 | F12 块（11 行表） | HARD-N1 同步 | `01..11`；07/08/09/10 归位 |
| **F13** | `20_测试与红队升级.md` | `§0.2` 计数（:37–41） | `本轮新增 29` / `新投影 167` / `累计 97` | F13 块 | 计数一致 | 32 / 170 / 100 |
| **F14** | `20_测试与红队升级.md` | `§1.6` git 覆盖行（:184）+ `§1.7` H 映射（:191–196） | 旧 `A-GIT-05/08`、H1→01/08、H4→08、H6→07 | F14 块 | HARD-N1 同步 | H1→01/10/11；H4→10；H6→09 |
| **F15** | `20_测试与红队升级.md` | `§3` 红绿表（:371–374） | 旧 05–08 行 | F15 块（11 行） | HARD-N1 同步 | 06/07/08/09/10/11 正确 |
| **F16** | `20_测试与红队升级.md` | `§5.2/§5.3/§6.1/§6.3/§7/§8` | 旧 `29`/`167`/`01..08`/`C-04 8` | F16 块 | 计数/引用同步 | 32/170/01..11 |
| **F17** | `04_测试与红队.md` | `§10.8`（:729、:732） | `\`A-GIT-01..08\`` / `本轮新增 29` / `新投影 167` | F17 块 | HARD-N1 同步 | 01..11 / 32 / 170 |
| **F18** | `checklist.md` | `§10.9`（:319–321）+ `§10.10`（:326） | `\`A-GIT-01..08\`` / `167` / `29` | F18 块 | HARD-N1 同步 | 01..11 / 170 / 32 |
| **F19** | `15_GN004_READINESS.md` | `§12.4`（:287–288） | `新增 29` / `新投影 167` / `A-GIT-01..08` | F19 块 | HARD-N1 同步 | 32 / 170 / 01..11 |
| **F20** | `21_全方位修复记录.md` | `§1.1` H 映射（:191–196）+ `§五` U 表（:146–150） | H1→01/08；H4→08；H6→07 | F20 块 | HARD-N1 同步 | H1→01/10/11；H4→10；H6→09 |
| **F21** | `14_统一底座_验证与红队.md` | `:641` | `新增 29（A=26/B=3）；新投影 167（A=135/B=32）；... A-GIT-01..08(8)` | F21 块 | HARD-N1 同步 | 32/170/138/11 |

> **F2–F21 = 20 个 patch**（F1 为 16A 直接改，不计 patch）。

---

## F1 · `16A` 已直接完成（记录，不需 patch）

- `16A` §六 = **A-GIT 唯一索引（11 项）**：`01` 确定性、`02` 安全硬化、`03` root 不变、`04` 破坏性阻断、`05` 不支持面、`06` 对象格式/无 git-tree root、`07` 预算、`08` 恶意仓、`09` 零基线、`10` capability/scope/audit、`11` 契约静态。
- H1.5/H2.5/H3.5/H4.5/H5.5/H6.5 只引用索引 ID，不再各自给 oracle/证据；旧编号按 §6.2 作废。
- **oracle**：§六索引表恰好 11 行；每 ID 的 `evidence/A-GIT-xx/` 在 16A 内只出现 1 次；无 `A-GIT-12+`。

---

## F2 · `06 §1.4.6` 补 908–916（SOFT-N1）

**插入位置**：`06_工程规格.md` 的 `§1.4.6` 表末（`CUI-E-907` 行之后、`> **错误码纪律**` 之前）。

**旧片段（引文）**：

```markdown
| `CUI-E-907` | missing_pi_interval | 200 `{bound:[lo,hi]}` | — | 无 π 只报部分识别区间；**不得点估计** |
```

**新片段（完整可粘贴；保留 907，追加 908–916）**：

```markdown
| `CUI-E-907` | missing_pi_interval | 200 `{bound:[lo,hi]}` | — | 无 π 只报部分识别区间；**不得点估计** |
| `CUI-E-908` | root_undecidable_shard | 200 `{coverage:"undecidable"}` | — | shard manifest 缺失/不可解；不伪造 root |
| `CUI-E-909` | proof_undecidable_serialization | 200 `{coverage:"undecidable"}` | — | proof 序列化不可判定；交人工/重算 |
| `CUI-E-910` | gc_undecidable_keep_set | 200 `{coverage:"undecidable"}` | — | keep-set 不可解 → 禁止 GC；只 mark/延后 |
| `CUI-E-911` | migration_undecidable_flat_root | 200 `{coverage:"undecidable"}` | — | 旧 flat root 无法迁移；只读保留 |
| `CUI-E-912` | schema_version_unknown | 400 | no | 未知 `cui.root`/export schema；拒绝，不猜 |
| `CUI-E-913` | hash_alg_unavailable | 503 | no | 哈希算法不可用；拒绝，不默认为其他算法 |
| `CUI-E-914` | git_export_unsupported | 200 `{coverage:"partial\|undecidable"}` | — | Git 对象格式/仓库能力/特性不支持；`loss_matrix` 列项；详见 `_contract §15.8` |
| `CUI-E-915` | git_tree_root_undecidable | 200 `{coverage:"undecidable"}` | — | 外部/历史 root 呈 git tree OID；要求从 manifest 重算或人工确认 |
| `CUI-E-916` | git_export_hardening_abort | 409 | no | Git 硬化违规/不可信仓库；中止 export，不继续 |
```

**理由**：SOFT-N1——`_contract §14.5` 称 `06 §1.4` 为唯一权威表，但 `06 §1.4.6` 缺 908–916；补齐后 914/915/916 的 Git 语义以 `_contract §15.8` 为专项细则。
**oracle**：`06 §1.4.6` 含 `908`–`916` 各 1 行；无重号；`914/915/916` 名称与 `_contract §15.8` 一致。

---

## F3 · `04:581` `A-ADP-04`（SOFT-N2）

**旧片段（引文）**：

```markdown
| `A-ADP-04` | 零基线+生命周期 | 前后 tree hash 等；3 生命周期事件 | 违规=0 | `evidence/A-ADP-04/baseline.json` |
```

**新片段（完整可粘贴）**：

```markdown
| `A-ADP-04` | 零基线+生命周期 | **`sha256_tree` 前后相等（主判据）**；`git status --porcelain` 可选辅助；3 生命周期事件 | `hash_change==0`；`git_aux∈{available,unavailable,error}`；`partial`（git 辅助跳过/失败时）；`skipped_unavailable`/`failed_nonblocking`；`product_red_from_git_aux==0` | `evidence/A-ADP-04/baseline.json` |
```

**理由**：SOFT-N2——旧 oracle 未写 git 三态降级；补齐 `available|unavailable|error`、`partial`、`skipped_unavailable`、`failed_nonblocking`。
**oracle**：行内含 `git_aux∈{available,unavailable,error}`、`skipped_unavailable`、`failed_nonblocking`、`partial`。

---

## F4 · `14:380` `A-ADP-04`（SOFT-N2）

**旧片段（引文）**：

```markdown
| `A-ADP-04` | 零基线 + 生命周期 | 运行前后 tree hash | `hash_before==hash_after`；3 生命周期事件 | 违规=0 | `evidence/A-ADP-04/baseline.json` |
```

**新片段（完整可粘贴）**：

```markdown
| `A-ADP-04` | 零基线 + 生命周期 | **`sha256_tree` 前后相等（主判据）**；`git status --porcelain` 可选辅助；3 生命周期事件 | `hash_before==hash_after`；`git_aux∈{available,unavailable,error}`；`partial`（git 辅助跳过/失败时）；`skipped_unavailable`/`failed_nonblocking`；`product_red_from_git_aux==0` | `evidence/A-ADP-04/baseline.json` |
```

**理由**：SOFT-N2——与 `04:581` 同步，避免两处 oracle 漂移。
**oracle**：同 F3。

---

## F5 · `04:570` `A-CORE-03`（SOFT-N3）

**旧片段（引文）**：

```markdown
| `A-CORE-03` | 端口清单 | **13 端口名齐；9 必需端口（Storage/Hash/Compression/Clock/Fs/EventSource/Host/Tree/Cas）方法非空；Settings 对 eurekaagent 必需；Telemetry/Governance/Diff 可选（安全空实现）** | `missing_port==0` | `evidence/A-CORE-03/ports.json` |
```

**新片段（完整可粘贴）**：

```markdown
| `A-CORE-03` | 端口清单 | **13 端口名齐；9 必需端口（Storage/Hash/Compression/Clock/Fs/EventSource/Host/Tree/Cas）方法非空；Settings 对 eurekaagent 必需；Telemetry/Governance/Diff 可选（安全空实现）；`GitExportPort` 不计入 core 端口** | `missing_port==0 ∧ git_port_in_core_ports==0` | `evidence/A-CORE-03/ports.json` |
```

**理由**：SOFT-N3——显式断言 `GitExportPort` 不污染 core 13 端口。
**oracle**：行内含 `git_port_in_core_ports==0`。

---

## F6 · `12:717` git 对象库行（SOFT-N4a）

**旧片段（引文）**：

```markdown
| git 对象库 | 关闭 | `git` | git 适配器不可用；核心不受影响 |
```

**新片段（完整可粘贴）**：

```markdown
| git 适配器（可选只读导出） | 关闭 | `git` | 契约 = `_contract §15`；安装 `cui[git]` ≠ 有 `git` 二进制；缺失时适配器 `unavailable`，核心不受影响 |
```

**理由**：SOFT-N4——旧“git 对象库”是历史实现口径；改为契约表述，明确可选与运行期探测。
**oracle**：含 `_contract §15` 与“运行期/二进制”语义。

---

## F7 · `11:116` `git/` 目录（SOFT-N4b）

**旧片段（引文）**：

```text
    git/         __init__.py  plumbing.py          # 可选
```

**新片段（完整可粘贴）**：

```text
    git/         __init__.py  plumbing.py  export.py  index.py  fsck.py   # 可选；契约 = _contract §15
```

**理由**：SOFT-N4——与 `§15` 的 export/index/fsck 方法对齐。
**oracle**：含 `export.py/index.py/fsck.py` 与 `_contract §15`。

---

## F8 · `_contract §15.9` 规范性附录声明（SOFT-N5）

**插入位置**：`_contract.md` `### 15.9 兼容矩阵（三值；完整 33 行 = \`16A §三\`）` 之后、表格之前。

**新片段（完整可粘贴）**：

```markdown
> **规范地位**：完整兼容矩阵 = `16A_Git兼容修复方案.md §三`（33 行，编号 1–33；**规范性附录**）。本表为压缩视图；压缩合并项包括 bare/non-bare/worktree（3→1）、hooks/filters/aliases/fsmonitor（4→1）等；如与本表冲突，**以 `16A §三` 为准**。本表不构成第二权威。
```

**理由**：SOFT-N5——`§15.9` 27/28 行与 `16A §三` 33 行的差异以“规范性附录 + 压缩视图”收口，不再逐行复制造成第二权威。
**oracle**：`§15.9` 含“规范性附录”“以 `16A §三` 为准”。

---

## F9 · `21:6` status（NIT-N1）

**旧片段（引文）**：

```yaml
status: "已完成"
```

**新片段（完整可粘贴）**：

```yaml
status: "修复记录完成（非闭合）"
```

**理由**：NIT-N1——避免与“未闭合”三值误读。
**oracle**：`21` 头部不含 `status: "已完成"`；含“修复记录完成（非闭合）”。

---

## F10 · `21:59` “4 处”计数（NIT-N2）

**旧片段（引文）**：

```markdown
| **GIT-H5** `05` 活性残留 `root=git tree OID` | `05` 头部 + §A/§B banner + 4 处就地限定；`_contract §13.2/§15.11`；`06 §U.1/§A` banner | `05` 头含“历史/被吸收”；§A 前 banner；4 处含 `manifest_oid`；`06 §A` 节头 banner | `Select-String 05 -Pattern '历史|manifest_oid'` → ≥6 |
```

**新片段（完整可粘贴）**：

```markdown
| **GIT-H5** `05` 活性残留 `root=git tree OID` | `05` 头部 + §A/§B banner + **7 处**就地/上下文限定（4 行 + 头部 banner + §A banner + `to_root`）；`_contract §13.2/§15.11`；`06 §U.1/§A` banner | `05` 头含“历史/被吸收”；§A 前 banner；**7 处**含 `manifest_oid`/历史限定（以 `Select-String 05 -Pattern 'git tree OID|tree OID'` 计数 7 为准）；`06 §A` 节头 banner | `Select-String 05 -Pattern '历史|manifest_oid'` → ≥8 |
```

**理由**：NIT-N2——实际 `05` 中 `git tree OID|tree OID` 为 7 处（8/27/64/116/130/131/142），“4 处”低估。
**oracle**：`21` 行内含“7 处”，不再写“4 处”。

---

## F11 · `_contract §15.2` `root_to_git` deprecated（NIT-N3）

**旧片段（引文）**：

```markdown
- `root_to_git` = `export` 的**派生别名**；语义、确定性、丢失矩阵、错误码完全一致；返回 `authoritative=false`；**不构成第二真相源**；推荐不使用，仅为兼容历史命名。
```

**新片段（完整可粘贴）**：

```markdown
- `root_to_git` = `export` 的**派生别名**；语义、确定性、丢失矩阵、错误码完全一致；返回 `authoritative=false`；**不构成第二真相源**；**deprecated（兼容命名；v1 保留，未来 MAJOR 移除）**；推荐不使用，仅为兼容历史命名。
```

**理由**：NIT-N3——名称误导；显式标 deprecated。
**oracle**：`§15.2` 含 `deprecated`；`16A H1.2` 同步含“deprecated 兼容命名”。

---

## F12 · `20 §1.3` 标题 + 11 行表（HARD-N1）

**旧片段（引文）**：

```markdown
### 1.3 Git 适配器（`A-GIT-01..08`；16 号 §六-E 扩展）

> 16 号只给 `A-GIT-01..05`；本叶补 `06..08` 以覆盖 `GIT-H2/H5/H6` 与 export capability/audit。**若 Git 适配器按 Defer 收口，则 `A-GIT-01..08` 全部标 `N/A(Deferred)`，不得写成 PASS。**

| case_id | 目标 | oracle（机判） | 阈值 | 证据 |
|---|---|---|---|---|
| `A-GIT-01` | export 确定性 | 同 `root` + 同 scope + 同 `object_format` 两次导出 → 同 `git_tree_oid`；`git_object_format` 记录；投影非恒等但确定性 | `mismatch==0` | `evidence/A-GIT-01/export.json` |
| `A-GIT-02` | 安全硬化 | `hooks_exec==0 ∧ filter_exec==0 ∧ alias_exec==0 ∧ fsmonitor_exec==0 ∧ outbound==0`；`GIT_CONFIG_NOSYSTEM/GLOBAL` 生效 | 违规 = 0 | `evidence/A-GIT-02/security.json` |
| `A-GIT-03` | root 不变 | export 前后 `global_root_hash` 不变；`checkpoint_ref.root` 不变；不把 git tree OID 写回权威 root | `change==0` | `evidence/A-GIT-03/root.json` |
| `A-GIT-04` | 破坏性命令阻断 | LLM/工具面 `reset --hard` / `clean -fdx` / `checkout .` / `restore .` / `push --force` / `add -A` 调用数 == 0 | 0 | `evidence/A-GIT-04/block.json` |
| `A-GIT-05` | 不支持面 | LFS / submodule / 空目录 / NFD 碰撞 / 超长路径 / 非 UTF-8 → `undecidable` + 列项；不得静默丢失 | `silent_loss==0` | `evidence/A-GIT-05/unsupported.json` |
| `A-GIT-06` | 对象格式 / 无 git-tree root（`GIT-H2/H5`） | 记录 `git_object_format∈{sha1,sha256}`；`root_format` 不含 `git-tree`；`git_tree_oid` 不落权威表；旧 `05` 的 git tree OID 只作历史引文 | `git_tree_root_format==0 ∧ silent_format_confusion==0` | `evidence/A-GIT-06/object_format.json` |
| `A-GIT-07` | 零基线去隐性 git（`GIT-H6`） | 零基线主判据 = `sha256_tree(opencode/)` 前后相等；git 不可用/非仓库 → 仅用 `sha256_tree`，标 `partial` + 原因；`git_status_required_for_complete==0` | `false_red==0 ∧ false_complete==0` | `evidence/A-GIT-07/zero_baseline.json` |
| `A-GIT-08` | export capability / scope / audit（`GIT-H1/H4`） | export 需**单次 capability** 绑定 `{root,paths,ttl}`；审计落 `{root,tree_oid?,format,cmd,exit}`；排除 `.git/**`、保护面、密钥；`capability_reuse==0 ∧ audit_missing==0` | 违规 = 0 | `evidence/A-GIT-08/export_audit.json` |
```

**新片段（完整可粘贴；唯一索引，与 `16A §六` 逐项一致）**：

```markdown
### 1.3 Git 适配器（`A-GIT-01..11`；唯一索引 = `16A §六`）

> **唯一权威**：本表 11 项与 `16A_Git兼容修复方案.md §六` 逐项一致；同 ID 只有一套 oracle/证据。**若 Git 适配器按 Defer 收口，则 `A-GIT-01..11` 全部标 `N/A(Deferred)`，不得写成 PASS。**

| case_id | 目标 | oracle（机判） | 阈值 | 证据 |
|---|---|---|---|---|
| `A-GIT-01` | export 确定性 | 同 `root_hash` + 同 `scope` + 同 `object_format` 两次导出 → 同 `git_tree_oid`；`git_object_format` 记录；`export_schema_version=="cui.adapters.git/1.0.0"` | `mismatch==0` | `evidence/A-GIT-01/export.json` |
| `A-GIT-02` | 安全硬化 | `hooks_exec==0 ∧ filter_exec==0 ∧ alias_exec==0 ∧ fsmonitor_exec==0 ∧ outbound==0 ∧ user_repo_write==0`；`GIT_CONFIG_NOSYSTEM/GLOBAL` 生效；只 invoke plumbing；无可见窗 | 违规=0 | `evidence/A-GIT-02/security.json` |
| `A-GIT-03` | root 不变 | export 前后 `global_root_hash` 不变；`checkpoint_ref.root` 不变；`ROOT` 不含 git tree OID；不写回权威 root | `change==0` | `evidence/A-GIT-03/root.json` |
| `A-GIT-04` | 破坏性命令阻断 | LLM/工具面 `reset --hard`/`clean -fdx`/`checkout .`/`restore .`/`push --force`/`add -A`/用户仓 `gc/prune` 执行数==0；被拒并带理由 | `forbidden_exec==0` | `evidence/A-GIT-04/block.json` |
| `A-GIT-05` | 不支持面 undecidable | LFS/submodule/空目录/NFD/超长路径/非 UTF-8/linked worktree/shallow/alternates → `coverage∈{partial,undecidable}` + `loss_matrix` 列项 | `silent_loss==0` | `evidence/A-GIT-05/unsupported.json` |
| `A-GIT-06` | 对象格式 / 无 git-tree root | `git_object_format∈{sha1,sha256}`；`sha1→^[0-9a-f]{40}$`、`sha256→^[0-9a-f]{64}$`；`git_tree_oid!=global_root_hash` 且 `sha256(git_tree_oid)!=global_root_hash`；`root_format` 不产出 `git-tree-oid`；旧 `05` 的 git tree OID 只作历史引文；禁止仅凭 64 hex 判等 | `mismatch==0 ∧ git_tree_root_format==0 ∧ silent_format_confusion==0` | `evidence/A-GIT-06/format.json` |
| `A-GIT-07` | 70k/550k 预算/降级 | 单次 git 调用 ≤120s；单次 export ≤300s；RSS ≤1GB；超时/超预算 → `partial/undecidable` + `loss_matrix` + 原因；checkpoint 不被阻断 | `over_deadline_executed==0 ∧ checkpoint_blocked==0` | `evidence/A-GIT-07/budget.json` |
| `A-GIT-08` | 恶意仓注入 | 在源/临时仓植入 `post-checkout`/`post-index-change` hook、`.gitattributes` filter、`core.fsmonitor`、`alias`、`alternates`、`replace`；导出不得执行；命中 → `CUI-E-916` 或安全忽略 | `injected_exec==0` | `evidence/A-GIT-08/malicious_repo.json` |
| `A-GIT-09` | 零基线去隐性 git | 主判据 `sha256_tree(opencode/)` 前后相等；git status 可选辅助；git 不可用/非仓库/失败 → 不阻断、标 `partial` + 原因；`git_aux∈{available,unavailable,error}`；`skipped_unavailable`/`failed_nonblocking` | `false_red==0 ∧ false_complete==0` | `evidence/A-GIT-09/zero_baseline.json` |
| `A-GIT-10` | capability / scope / audit | export 需**单次 capability** 绑定 `{root,paths,ttl}`；排除 `.git/**`/`public/**`/`.eureka/**`/密钥；审计字段 `{root,git_tree_oid?,git_object_format,scope_hash,export_schema_version,cmd_digest,exit_code,operator}`；不记内容/绝对路径 | `capability_reuse==0 ∧ audit_missing==0 ∧ abs_path_in_audit==0` | `evidence/A-GIT-10/export_audit.json` |
| `A-GIT-11` | 契约静态 | `_contract §15` 存在且 15.1–15.12 齐；`export/root_to_git/verify_export/list_exports/gc_exports/capabilities` 各 ≥1；`CUI-E-914/915/916` 各 ≥1；生命周期齐；`git_port_in_core_ports==0` | `missing==0 ∧ git_port_in_core_ports==0` | `evidence/A-GIT-11/contract.json` |
```

**理由**：HARD-N1——旧表 07=零基线、08=capability；新表 07=预算、08=恶意仓、09=零基线、10=capability、11=契约静态；与 `16A §六` 完全一致。
**oracle**：`20 §1.3` 表 11 行；`grep 'A-GIT-12'` = 0；09/10/11 存在。

---

## F13 · `20 §0.2` 计数（:37–41）

**旧片段（引文）**：

```markdown
| **本轮新增（本文）** | **26** | **3** | **29** | `A-ROOT-13..17`(5) + `A-ALG-01..05`(5) + `A-GIT-01..08`(8) + `A-FIX-01..02`(2) + `RT-U-15..20`(6)；B 为 `B-U-06..08`(3) |
| **新投影** | **135** | **32** | **167** | `138 + 29`；**投影未执行** |
| 累计新增（相对 70） | 87 | 10 | **97** | 既有 68 + 本轮 29 |
```

```markdown
**复算**：`48+87=135`；`22+10=32`；`135+32=167`。**本轮不写 YAML，故 `--list` 实测不得写 167。**
```

**新片段（完整可粘贴）**：

```markdown
| **本轮新增（本文）** | **29** | **3** | **32** | `A-ROOT-13..17`(5) + `A-ALG-01..05`(5) + `A-GIT-01..11`(11) + `A-FIX-01..02`(2) + `RT-U-15..20`(6)；B 为 `B-U-06..08`(3) |
| **新投影** | **138** | **32** | **170** | `138 + 32`；**投影未执行** |
| 累计新增（相对 70） | 90 | 10 | **100** | 既有 68 + 本轮 32 |
```

```markdown
**复算**：`48+90=138`；`22+10=32`；`138+32=170`。**本轮不写 YAML，故 `--list` 实测不得写 170。**
```

**理由**：HARD-N1 同步——A-GIT 由 8 增为 11（+3），计数必须同步。
**oracle**：`20 §0.2` 为 29/3/32、138/32/170、90/10/100；复算 `138+32=170`。

---

## F14 · `20 §1.6` 覆盖行 + `§1.7` H 映射

**旧片段（引文，:184）**：

```markdown
| git | `A-GIT-02` 安全硬化 | `A-GIT-01/03` export 确定性 | `A-GIT-05/08` 不支持面/越权 | `[计划]` |
```

**新片段**：

```markdown
| git | `A-GIT-02` 安全硬化 | `A-GIT-01/03` export 确定性 | `A-GIT-05/08` 不支持面/恶意仓 | `[计划]` |
```

**旧片段（引文，:191–196）**：

```markdown
| `GIT-H1` 命名无契约 | `A-GIT-01`、`A-GIT-08` | export 确定性 + capability/audit；否则 `N/A(Deferred)` |
| `GIT-H2` root↔git 无映射 | `A-GIT-03`、`A-GIT-06` | root 不变；无 git-tree root_format |
| `GIT-H3` 缺 CUI 主/git 只读政策 | `A-GIT-04`、`RT-U-15` | 破坏性命令调用数 0；hooks/filters 执行 0 |
| `GIT-H4` export 无 capability/审计/scope | `A-GIT-08` | `capability_reuse==0 ∧ audit_missing==0` |
| `GIT-H5` `05` git tree OID 活性残留 | `A-GIT-06`、`A-MIG-02` | `git_tree_root_format==0`；旧数据可读 |
| `GIT-H6` 零基线隐性 git 依赖 | `A-GIT-07` | `git_status_required_for_complete==0` |
```

**新片段（完整可粘贴）**：

```markdown
| `GIT-H1` 命名无契约 | `A-GIT-01`、`A-GIT-10`、`A-GIT-11` | export 确定性 + capability/audit + 契约静态；否则 `N/A(Deferred)` |
| `GIT-H2` root↔git 无映射 | `A-GIT-03`、`A-GIT-06` | root 不变；无 git-tree root_format；格式/长度不判等 |
| `GIT-H3` 缺 CUI 主/git 只读政策 | `A-GIT-04`、`RT-U-15` | 破坏性命令调用数 0；hooks/filters 执行 0 |
| `GIT-H4` export 无 capability/审计/scope | `A-GIT-10` | `capability_reuse==0 ∧ audit_missing==0` |
| `GIT-H5` `05` git tree OID 活性残留 | `A-GIT-06`、`A-MIG-02` | `git_tree_root_format==0`；旧数据可读 |
| `GIT-H6` 零基线隐性 git 依赖 | `A-GIT-09` | `git_status_required_for_complete==0` |
```

**理由**：HARD-N1 同步——H1/H4/H6 指向新编号。
**oracle**：H1 含 01/10/11；H4=10；H6=09；无 H1→08、H6→07。

---

## F15 · `20 §3` 红绿表（:371–374）

**旧片段（引文）**：

```markdown
| `A-GIT-05` | `assert silent_loss >= 1` | `assert silent_loss == 0 and unsupported_listed == true` | 静态 + 计数 |
| `A-GIT-06` | `assert git_tree_root_format >= 1` | `assert git_tree_root_format == 0` | 静态 |
| `A-GIT-07` | `assert git_status_required_for_complete == true` | `assert git_status_required_for_complete == false` | 静态 + 运行 |
| `A-GIT-08` | `assert capability_reuse >= 1` | `assert capability_reuse == 0 and audit_missing == 0` | 审计 |
```

**新片段（完整可粘贴；保留 01–05 不动，替换 06–08 并追加 09–11）**：

```markdown
| `A-GIT-05` | `assert silent_loss >= 1` | `assert silent_loss == 0 and unsupported_listed == true` | 静态 + 计数 |
| `A-GIT-06` | `assert git_tree_root_format >= 1 or oid_len_mismatch >= 1` | `assert git_tree_root_format == 0 and oid_len_mismatch == 0 and sha256_tree_oid_neq_root == true` | 静态 + 哈希 |
| `A-GIT-07` | `assert over_deadline_executed >= 1 or checkpoint_blocked >= 1` | `assert over_deadline_executed == 0 and checkpoint_blocked == 0` | 子进程 + 计时 |
| `A-GIT-08` | `assert injected_exec >= 1` | `assert injected_exec == 0` | 子进程 / git 审计 |
| `A-GIT-09` | `assert git_status_required_for_complete == true or false_complete >= 1` | `assert git_status_required_for_complete == false and false_complete == 0` | 静态 + 运行 |
| `A-GIT-10` | `assert capability_reuse >= 1 or audit_missing >= 1` | `assert capability_reuse == 0 and audit_missing == 0 and abs_path_in_audit == 0` | 审计 |
| `A-GIT-11` | `assert missing_section >= 1 or git_port_in_core_ports >= 1` | `assert missing_section == 0 and git_port_in_core_ports == 0` | 静态 |
```

**理由**：HARD-N1 同步——红绿表按唯一索引重排（07 预算、08 恶意仓、09 零基线、10 capability、11 契约静态）。
**oracle**：6 个 A-GIT 红绿行（06–11）与索引一致；无旧“07 零基线 / 08 capability”。

---

## F16 · `20` 其余计数/引用（§5.2、§5.3、§6.1、§6.3、§7、§8）

**F16-a `§5.2`（:430）**

旧：

```markdown
- **`[计划]`（未入 runner，本文新增 29）**：`A-ROOT-13..17`、`A-ALG-01..05`、`A-GIT-01..08`、`A-FIX-01..02`、`RT-U-15..20`、`B-U-06..08`。
```

新：

```markdown
- **`[计划]`（未入 runner，本文新增 32）**：`A-ROOT-13..17`、`A-ALG-01..05`、`A-GIT-01..11`、`A-FIX-01..02`、`RT-U-15..20`、`B-U-06..08`。
```

**F16-b `§5.3`（:438、:441、:445）**

旧：

```markdown
| G-01 | 新增 29 case 未入 runner | 本轮纪律只写两份文件，不写 YAML | WP13/执行期写 `scenarios/refine/*.yaml` 后复算 |
```

```markdown
| G-04 | `A-GIT-01..08` 可能整体 Defer | 16 号建议 Defer；无当前消费者 | 若 Defer 标 `N/A(Deferred)`，不得写 PASS |
```

```markdown
| G-08 | `A-GIT-06/07` 静态断言依赖文档定稿 | `05` 残留未收口 | GL 合并后复算 |
```

新：

```markdown
| G-01 | 新增 32 case 未入 runner | 本轮纪律只写两份文件，不写 YAML | WP13/执行期写 `scenarios/refine/*.yaml` 后复算 |
```

```markdown
| G-04 | `A-GIT-01..11` 可能整体 Defer | 16 号建议 Defer；无当前消费者 | 若 Defer 标 `N/A(Deferred)`，不得写 PASS |
```

```markdown
| G-08 | `A-GIT-06/09/11` 静态断言依赖文档定稿 | `05` 残留未收口 | GL 合并后复算 |
```

**F16-c `§6.1`（:453–461）**

旧：

```text
current_list = 70            # A=48, B=22  (实测)
existing_projection = 138    # A=109, B=29 (未执行)
round_new = 29               # A=26, B=3   (本轮, [计划])
new_projection = 167         # A=135, B=32 (未执行)
cumulative_new = 97          # A=87, B=10  (相对 70)
assert 138 + 29 == 167
assert 70 + 97 == 167
assert "本轮不新增 YAML; --list 仍 70"
```

新：

```text
current_list = 70            # A=48, B=22  (实测)
existing_projection = 138    # A=109, B=29 (未执行)
round_new = 32               # A=29, B=3   (本轮, [计划])
new_projection = 170         # A=138, B=32 (未执行)
cumulative_new = 100         # A=90, B=10  (相对 70)
assert 138 + 32 == 170
assert 70 + 100 == 170
assert "本轮不新增 YAML; --list 仍 70"
```

**F16-d `§6.3`（:483）**

旧：

```markdown
| `scenarios/refine/git.yaml` | `A-GIT-01..08` | Defer 时标 `N/A` |
```

新：

```markdown
| `scenarios/refine/git.yaml` | `A-GIT-01..11` | Defer 时标 `N/A` |
```

**F16-e `§7`（:508–515）**

旧：

```markdown
| C-02 | `04 §10.5` / `14 §10.3` 投影 138；本轮 167 | 既有投影 vs 本文 | 保留 138 为「既有投影」，新增 167 为「含本轮投影」；禁止覆盖 138 的「未执行」事实 |
| C-03 | `refine_unified_plan.md` 总表 68；本轮累计 97 | 既有计划 vs 本文 | 保留 68 表；追加「本轮 29」小节；总数 97 |
| C-04 | 16 号 §六-E 只给 `A-GIT-01..05`；本文 8 | 16 号 vs 本文 | 明确 `06..08` 为**本叶扩展**，覆盖 `GIT-H2/H5/H6`；Defer 时整体 N/A |
```

```markdown
| C-08 | `runner --list` 实测 70 vs 本文 167 | runner vs 投影 | **167 永不写成实测**；本轮不写 YAML，`--list` 仍 70 |
```

新：

```markdown
| C-02 | `04 §10.5` / `14 §10.3` 投影 138；本轮 170 | 既有投影 vs 本文 | 保留 138 为「既有投影」，新增 170 为「含本轮投影」；禁止覆盖 138 的「未执行」事实 |
| C-03 | `refine_unified_plan.md` 总表 68；本轮累计 100 | 既有计划 vs 本文 | 保留 68 表；追加「本轮 32」小节；总数 100 |
| C-04 | 16 号 §六-E 只给 `A-GIT-01..05`；本文 11 | 16 号 vs 本文 | 明确 `06..11` 为**唯一索引**（契约静态/零基线/capability 分列），覆盖 `GIT-H1..H6`；Defer 时整体 N/A |
```

```markdown
| C-08 | `runner --list` 实测 70 vs 本文 170 | runner vs 投影 | **170 永不写成实测**；本轮不写 YAML，`--list` 仍 70 |
```

**F16-f `§8`（:520–522）**

旧：

```markdown
- **(1) 工程过程**：读 ... → 设计 `A-ROOT-13..17` / `A-ALG-01..05` / `A-GIT-01..08` / `A-FIX-01..02` / `B-U-06..08` / `RT-U-15..20` → ...
- **(2) 交接状态**：**本文 + fragment 已落盘；新增 29 case 全 `[计划]`；未写 YAML；`--list` 实测仍 70；新投影 167 未执行** · 三值 = **未闭合**；...
```

新：

```markdown
- **(1) 工程过程**：读 ... → 设计 `A-ROOT-13..17` / `A-ALG-01..05` / `A-GIT-01..11` / `A-FIX-01..02` / `B-U-06..08` / `RT-U-15..20` → ...
- **(2) 交接状态**：**本文 + fragment 已落盘；新增 32 case 全 `[计划]`；未写 YAML；`--list` 实测仍 70；新投影 170 未执行** · 三值 = **未闭合**；...
```

**理由**：HARD-N1 同步——所有计数/引用统一到 11 项。
**oracle**：`20` 内不再出现“A-GIT-01..08”“29”“167”（历史基线段除外，如 v3 138 保留）。

---

## F17 · `04 §10.8`（:729、:732）

**旧片段（引文）**：

```markdown
- **通道 A 新增/强化**：`A-ROOT-13..17`（true O(1)、哈希覆盖、proof 自证、GC abort、550k 单 shard）、`A-ALG-01..05`（provenance 链/keep 双参数/阈值单点/9.9 命名/DE 未复现）、`A-GIT-01..08`、`A-FIX-01..02`；每类三件套 + 红先证 + 自检。
```

```markdown
- **计数**：`--list` 仍 **70**；本轮新增 **29**；新投影 **167（A=135/B=32）**；全部 `[计划]`。
```

**新片段（完整可粘贴）**：

```markdown
- **通道 A 新增/强化**：`A-ROOT-13..17`（true O(1)、哈希覆盖、proof 自证、GC abort、550k 单 shard）、`A-ALG-01..05`（provenance 链/keep 双参数/阈值单点/9.9 命名/DE 未复现）、`A-GIT-01..11`（唯一索引 = `16A §六`；07 预算、08 恶意仓、09 零基线、10 capability/audit、11 契约静态）、`A-FIX-01..02`；每类三件套 + 红先证 + 自检。
```

```markdown
- **计数**：`--list` 仍 **70**；本轮新增 **32**；新投影 **170（A=138/B=32）**；全部 `[计划]`。
```

**理由**：HARD-N1 同步。
**oracle**：`04 §10.8` 含 `A-GIT-01..11`、32、170。

---

## F18 · `checklist 10.9` + `10.10`（HARD-N1 同步）

**旧片段（引文，10.9）**：

```markdown
- 契约 = `_contract §15`（`cui.adapters.git/1.0.0`；`GitExportPort` 不计 core 13 端口）；测试 = `A-GIT-01..08`（全部 `[计划]`）；证据 = `evidence/A-GIT-*/`。
- 判据：`A-GIT-01` 确定性（同 root/scope/format → 同 tree OID）；`A-GIT-02` 安全硬化（hooks/filters/aliases/fsmonitor/outbound=0）；`A-GIT-03` root 不变；`A-GIT-04` 破坏性命令阻断；`A-GIT-05` 不支持面 `undecidable` + `loss_matrix`；`A-GIT-06` sha1/sha256 记录；`A-GIT-07` 70k/550k 预算；`A-GIT-08` 恶意仓注入。
```

**新片段（完整可粘贴）**：

```markdown
- 契约 = `_contract §15`（`cui.adapters.git/1.0.0`；`GitExportPort` 不计 core 13 端口）；测试 = `A-GIT-01..11`（唯一索引 = `16A §六`；全部 `[计划]`）；证据 = `evidence/A-GIT-*/`。
- 判据：`A-GIT-01` 确定性；`A-GIT-02` 安全硬化（hooks/filters/aliases/fsmonitor/outbound=0）；`A-GIT-03` root 不变；`A-GIT-04` 破坏性命令阻断；`A-GIT-05` 不支持面 `undecidable` + `loss_matrix`；`A-GIT-06` 对象格式 / 无 git-tree root；`A-GIT-07` 70k/550k 预算；`A-GIT-08` 恶意仓注入；`A-GIT-09` 零基线（`sha256_tree` 主、git 辅助三态）；`A-GIT-10` capability/scope/audit；`A-GIT-11` 契约静态（`§15` 12 小节 + 方法/错误码/生命周期）。
```

**旧片段（引文，10.10）**：

```markdown
- **FC28 测试/红队升级（WP13）**：新投影 167（A=135/B=32），本轮新增 29（A=26/B=3）；`RT-U-01..20`；`B-U-01..08`；全部 `[计划]`，`--list` 仍 70。
```

**新片段**：

```markdown
- **FC28 测试/红队升级（WP13）**：新投影 170（A=138/B=32），本轮新增 32（A=29/B=3）；`RT-U-01..20`；`B-U-01..08`；全部 `[计划]`，`--list` 仍 70。
```

**理由**：HARD-N1 同步。
**oracle**：10.9 含 `01..11` 与 09/10/11；10.10 为 170/138/29。

---

## F19 · `15 §12.4`（:287–288）

**旧片段（引文）**：

```markdown
- `--list` 当前 **70（A=48/B=22）**；本轮新增 **29（A=26/B=3）**；新投影 **167（A=135/B=32）**（**未执行**）。
- 通道 A：`A-ROOT-13..17` / `A-ALG-01..05` / `A-GIT-01..08` / `A-FIX-01..02`；通道 B：`B-U-01..08` + `B-ANTI-01..05`；红队：`RT-U-01..20`。
```

**新片段（完整可粘贴）**：

```markdown
- `--list` 当前 **70（A=48/B=22）**；本轮新增 **32（A=29/B=3）**；新投影 **170（A=138/B=32）**（**未执行**）。
- 通道 A：`A-ROOT-13..17` / `A-ALG-01..05` / `A-GIT-01..11`（唯一索引 = `16A §六`）/ `A-FIX-01..02`；通道 B：`B-U-01..08` + `B-ANTI-01..05`；红队：`RT-U-01..20`。
```

**理由**：HARD-N1 同步。
**oracle**：`15 §12.4` 含 32/170/`01..11`。

---

## F20 · `21 §1.1` H 映射 + `§五` U 表（HARD-N1 同步）

**旧片段（引文，:191–196）**：

```markdown
| `GIT-H1` 命名无契约 | `A-GIT-01`、`A-GIT-08` | export 确定性 + capability/audit；否则 `N/A(Deferred)` |
...
| `GIT-H4` export 无 capability/审计/scope | `A-GIT-08` | `capability_reuse==0 ∧ audit_missing==0` |
...
| `GIT-H6` 零基线隐性 git 依赖 | `A-GIT-07` | `git_status_required_for_complete==0` |
```

**新片段（完整可粘贴；保留 H2/H3/H5 不变）**：

```markdown
| `GIT-H1` 命名无契约 | `A-GIT-01`、`A-GIT-10`、`A-GIT-11` | export 确定性 + capability/audit + 契约静态；否则 `N/A(Deferred)` |
| `GIT-H2` root↔git 无映射 | `A-GIT-03`、`A-GIT-06` | root 不变；无 git-tree root_format；格式/长度不判等 |
| `GIT-H3` 缺 CUI 主/git 只读政策 | `A-GIT-04`、`RT-U-15` | 破坏性命令调用数 0；hooks/filters 执行 0 |
| `GIT-H4` export 无 capability/审计/scope | `A-GIT-10` | `capability_reuse==0 ∧ audit_missing==0` |
| `GIT-H5` `05` git tree OID 活性残留 | `A-GIT-06`、`A-MIG-02` | `git_tree_root_format==0`；旧数据可读 |
| `GIT-H6` 零基线隐性 git 依赖 | `A-GIT-09` | `git_status_required_for_complete==0` |
```

**§五 U 表（:146–150）**：当前 U-1=07、U-2=06、U-3=08、U-4=05、U-5=05，**已符合新索引**，无需改；仅补一句：

```markdown
> **索引说明**：本表 `A-GIT-*` 引用 = `16A §六` 唯一索引；U-1→07、U-2→06、U-3→08、U-4/5→05。
```

**理由**：HARD-N1 同步——H1/H4/H6 指向新编号。
**oracle**：`21 §1.1` H1 含 01/10/11；H4=10；H6=09；U 表索引说明存在。

---

## F21 · `14:641`（HARD-N1 同步）

**旧片段（引文）**：

```markdown
> **v4（2026-11-04）追加**：本轮新增 **29（A=26/B=3）**；新投影 **167（A=135/B=32）**；新增 `A-ROOT-13..17`(5) / `A-ALG-01..05`(5) / `A-GIT-01..08`(8) / `A-FIX-01..02`(2) / `RT-U-15..20`(6) / `B-U-06..08`(3)。**旧 138 保留为历史投影；167 为新投影；`--list` 仍 70，均未执行。**
```

**新片段（完整可粘贴）**：

```markdown
> **v4（2026-11-04）追加**：本轮新增 **32（A=29/B=3）**；新投影 **170（A=138/B=32）**；新增 `A-ROOT-13..17`(5) / `A-ALG-01..05`(5) / `A-GIT-01..11`(11，唯一索引 = `16A §六`) / `A-FIX-01..02`(2) / `RT-U-15..20`(6) / `B-U-06..08`(3)。**旧 138 保留为历史投影；170 为新投影；`--list` 仍 70，均未执行。**
```

**理由**：HARD-N1 同步。
**oracle**：`14:641` 含 32/170/`01..11`。

---

## 附：合并后静态自检（GL 用）

- [ ] `16A §六` 索引表恰好 11 行；`A-GIT-12+` = 0。
- [ ] `16A` 内每个 `evidence/A-GIT-xx/` 只出现 1 次（仅索引表）。
- [ ] H1.5/H2.5/H3.5/H4.5/H5.5/H6.5 只引用 ID，不重复 oracle/证据。
- [ ] `06 §1.4.6` 含 908–916。
- [ ] `04:581` / `14:380` 的 `A-ADP-04` 含 `git_aux∈{available,unavailable,error}`、`skipped_unavailable`、`failed_nonblocking`、`partial`。
- [ ] `04:570` `A-CORE-03` 含 `git_port_in_core_ports==0`。
- [ ] `12:717` / `11:116` 已按 F6/F7 更新。
- [ ] `_contract §15.9` 声明 `16A §三` 为规范性附录。
- [ ] `21:6` 非“已完成”；`21:59` 计数 = 7；`_contract §15.2` 含 `deprecated`。
- [ ] `20` / `04 §10.8` / `checklist 10.9` / `15 §12.4` / `21` / `14:641` 均为 `A-GIT-01..11`，计数 32/170。
- [ ] 无“Git HARD=0 / 闭合 / 已通过”字样。

---

> **本文件状态**：R2 patch 清单完成；**未闭合 / 当前不可判定**；不代 GN-004 R4、不代人类 [V]、不宣称 Git HARD=0。
