# 16A · Git 兼容修复方案（F38 · A 叶 · GL-FIX-FULL · R2 集成）

> **定位**：对 `16_Git兼容专项审查.md` 的 **Git 6 HARD（GIT-H1..H6）** 给出 spec 级、可合并的修复方案；R2 增补 **HARD-N1（A-GIT 唯一索引）** 与 SOFT-N1..N5 / NIT-N1..N3 的处理依据。本文件是**方案与 patch 依据**，不是活性 spec 本体；活性文件由 GL 合并 `_refine_fragments/A_git_fix.md` + `_refine_fragments/A_R2.md` 后生效。
> **人类裁决（2026-11-04）**：**不收敛范围**；Git 6 HARD **全部修完**；**不采用** 16 号审查的 Defer / Narrow 建议。R2 人类要求：**消除 A-GIT case ID 多重定义**，建立唯一索引，SOFT/NIT 全同步。
> **三值状态**：**未闭合 / 当前不可判定**。本文件不宣称 Git HARD=0、不宣称 V1.1 闭合、不代 GN-004 R4、不代人类 [V]；所有未实测项标 `[计划]` / `[未实测]`。
> **写面**：仅本文件 + `_refine_fragments/A_git_fix.md` + `_refine_fragments/A_R2.md`。未改 `modules/**`、`test_reports/**`、`opencode/**`、`public/**`、`.eureka/**`、`.trae/documents/**`；未改 `11/12/13/14/01/02/03/04/05/06/_contract/spec/topology/tasks/checklist/scenarios` 本体。
> **纪律**：不调用 `question`；不 kill；不重启共享核 4096 / 桥 8770；单次 ≤5min；无可见窗；资源门 `avail≥6144MB` / 自身 `RSS≤1GB`。

---

## 〇、结论摘要（先给答案）

**6 个 HARD 全部按 spec 级解法修复，无 Defer、无 Narrow；R2 的 HARD-N1 以「唯一索引」收口。**

| HARD | 一句话修复 | 落点（详见 `A_git_fix.md` / `A_R2.md`） |
|---|---|---|
| **GIT-H1** | `cui.adapters.git` 升级为完整契约：`cui.adapters.git/1.0.0` + 适配器本地 `GitExportPort`（**不增 core 13 端口**）+ 6 方法 + CLI + 错误码 + 生命周期/并发/审计 | `_contract §15`（新）；`_contract §14.1`；`11 §2.1`；`12 §6.2/§6.3`；`06 §U.15`；`13 §2` |
| **GIT-H2** | 明确 `global_root_hash` 与 git tree OID 是**两套承诺、不可哈希互推**；只允许 `export-git` 重物化后重算；`export_index` 仅派生；`root_format` 增 `git-tree-oid` 保留值（never-produced） | `11 §4.14`（新）；`12 §7`（M6）；`_contract §14.5`；`_contract §15` |
| **GIT-H3** | “CUI CLI 为主、git 只读检查为辅” + `git log` 不适用 + 破坏性命令禁令写入活性 spec | `12 §6.3`；`06 §U.15`；`13 §2`；`_contract §15.6` |
| **GIT-H4** | export capability / scope / audit 显式化：单次 cap 绑定 `{root,paths,ttl}`；排除保护面/密钥；审计字段固定；不记录内容/绝对路径 | `12 §6.3`；`_contract §15.7` |
| **GIT-H5** | `05` 头部 + §A/§B 前加历史 banner；`06 §A` 节头加 banner；`_contract §13.2`/`06 §U.1` 点名 `05`；写死“git tree OID 是设计文本，实际落盘 = manifest_oid” | `05`；`06 §A/§U.1`；`_contract §13.2`；`12 §7`；`11 §1.4/§4.14` |
| **GIT-H6** | 零基线改为 `sha256_tree` 主判据；`git status --porcelain` 仅可选辅助；git 不可用/非仓库/失败 → 不阻断、标 `partial` | `12 §4.2`；`06 §A.3`；`04 §10.1.3`；`14 §5.3` |
| **HARD-N1（R2）** | **A-GIT 唯一索引（11 项）**；同 ID 只有一套 oracle/阈值/证据；旧编号映射与删除声明见 §六 | 本文件 §六；`A_R2.md` F1–F10 |

**唯一索引入口**：**§六「A-GIT 唯一索引」= A-GIT case ID 的唯一权威定义**。本文件其余节、`20`、`04 §10.8`、`checklist 10.9`、`15 §12.4`、`21`、`14:641` 一律只引用该索引，不得另立第二套 oracle。

**与 16 号审查的核心差异（按人类裁决处理）**：16 号建议 Defer/Narrow；人类裁决“全范围修完”，故本方案**保留并完整定义** `cui.adapters.git`（含 `root-to-git` 兼容命名），但把它限定为：**可选实现、适配器本地协议、非 core 端口、非 root 权威、非 checkpoint 关键路径、默认关闭**。详见 §八。

---

## 一、总原则（P1–P7，全部 HARD 共用）

| # | 原则 | 约束 |
|---|---|---|
| **P1** | **两套承诺，不可互推** | `global_root_hash` = 64 hex SHA-256、域分离 HAMT/Merkle 根；git tree OID = SHA-1 40 hex 或 SHA-256 64 hex、git 对象格式。**禁止** `sha256(git_tree_oid)`、**禁止**仅凭 64 hex 判等、**禁止**把 git tree OID 当 `global_root_hash`。 |
| **P2** | **导出是投影，不是恒等** | `export-git` 是确定性投影；同一输入同输出；不承诺 round-trip 相等；可逆仅在“路径/模式/内容完整且无丢失维度”时成立，否则 `undecidable`。 |
| **P3** | **root 唯一权威** | `global_root_hash` 是唯一 root 身份；`git_tree_oid` 不入 `checkpoint_ref.root`、不入 `ROOT`、不作 rollback 依据、不作迁移主键。 |
| **P4** | **适配器可选、core 不受影响** | `cui.adapters.git` 默认关闭；缺失时核心不受影响；`GitExportPort` 是**适配器本地协作接口**，**不计入 core 13 端口**、不是第 14 个 core port。 |
| **P5** | **CUI CLI 为主、git 只读为辅** | 人类/LLM 的恢复、状态、清单一律走 `cui status/show/rollback/verify`；git 只在 `cui export-git` 的隔离临时仓内做只读检查；破坏性 git 命令禁用。 |
| **P6** | **失败降级，不阻断 checkpoint** | export 异步/离线；超时/超预算/不支持面 → `partial/undecidable` + `loss_matrix` + 原因；**不得阻断 checkpoint**；不得把失败标 `complete`。 |
| **P7** | **安全硬化是执行级，不是口号** | 固定隔离 `GIT_DIR/WORK_TREE/INDEX_FILE`；`GIT_CONFIG_NOSYSTEM=1`、`GIT_CONFIG_GLOBAL=<空>`、`GIT_TERMINAL_PROMPT=0`、`GIT_ASKPASS=`、`GIT_OPTIONAL_LOCKS=0`；只 invoke plumbing；deadline + 无窗 + 超时杀进程。 |
| **P8** | **case ID 唯一** | A-GIT case ID 只在 §六索引定义；H 节与外部文档只引用 ID；旧编号一律按 §6.2 映射，不得保留第二套 oracle。 |

---

## 二、逐 HARD 修复

### GIT-H1 · `cui.adapters.git` 从“有名无契约”升级为完整契约

#### H1.1 问题
活性 spec 中 `cui.adapters.git` 只有“（可选）”“`export-git`/只读互操作”“`cui[git]`”等一两句；没有职责、方法签名、输入/输出、错误码、生命周期、并发/锁、审计、capability、deadline、隔离 `GIT_DIR`。`cui root-to-git` 在活性面完全不存在（仅历史决策文档）。

#### H1.2 修复原则
- 定义**适配器本地协议** `cui.adapters.git/1.0.0`（不是 core 协议，不进入 `_contract §14.1` 的“活性协议”必需集，只作为可选适配器协议登记）。
- 定义**适配器本地协作接口** `GitExportPort`：**不增加 core 13 端口计数**；它是 `cui.adapters.git` 的内部/组合根接口，由 `cui.cli`/`cui.api` 组合根消费；`cui.core` 不依赖它。
- 6 方法：`export` / `root_to_git`（**deprecated 兼容命名**，等价 `export`） / `verify_export` / `list_exports` / `gc_exports` / `capabilities`。
- CLI：`cui export-git` / `cui root-to-git`（**deprecated 提示**） / `cui show <root>`。
- 错误码映射既有 1xx/2xx/4xx/5xx/9xx；新增 `CUI-E-914/915/916`（A 叶保留；见 H1.6）。

#### H1.3 精确目标文件/节

| 目标文件 | 节/锚 | 动作 |
|---|---|---|
| `_contract.md` | **§15（新节，追加到 §14.8 之后）** | 完整契约（15.1–15.12）；GL 直接合并 |
| `_contract.md` | `§14.1` 适配器表 + 活性协议表 | 适配器行加“可选；契约 = `§15`”；协议表加 `cui.adapters.git/1.0.0`（可选适配器协议） |
| `11_统一底座_架构与存储.md` | `§2.1` 目录树 | `git/` 行扩为 `__init__.py plumbing.py export.py index.py fsck.py`（可选） |
| `11_统一底座_架构与存储.md` | `§4.14`（新） | root ↔ git 映射（H2 共用） |
| `12_统一底座_运行时与适配器.md` | `§6.2` 可选依赖矩阵 | `cui[git]` 行改为“可选适配器；契约 = `_contract §15`；git 二进制运行期探测；缺失不影响核心” |
| `12_统一底座_运行时与适配器.md` | `§6.3` 安全默认 | 追加第 8/9/10/11 条（H3/H4 共用） |
| `06_工程规格.md` | `§U.15` | 追加 git 适配器条目 |
| `13_统一底座_IDE时间线.md` | `§2` “不做 git diff”硬边界后 | 追加互操作政策（H3） |

#### H1.4 修复后条目（可直接粘贴；完整版见 `A_git_fix.md` FRAG-A-CONTRACT15）

```markdown
### 15.1 定位与端口归属

- `cui.adapters.git` = **可选只读导出适配器**；协议 `cui.adapters.git/1.0.0`（适配器本地；不是 core 协议）。
- `GitExportPort` = 适配器本地协作接口（`export/root_to_git/verify_export/list_exports/gc_exports/capabilities`），**不计入 core 13 端口**，不是第 14 个 core port；`cui.core` 不依赖它。
- 默认关闭；缺失时核心不受影响；`cui[git]` 只声明可选依赖，安装它不等于系统有 `git` 二进制。

### 15.2 方法签名

export(root_hash: str, scope: GitExportScope, object_format: Literal["sha1","sha256"], *, options: ExportOptions|None=None) -> ExportResult
root_to_git(root_hash: str, scope: GitExportScope, object_format: Literal["sha1","sha256"], *, options: ExportOptions|None=None) -> ExportResult   # deprecated 兼容命名；等价 export
verify_export(export_ref: str) -> VerifyReport
list_exports(*, root_hash: str|None=None) -> list[ExportIndexRow]
gc_exports(*, older_than_s: int=86400, dry_run: bool=True) -> GcExportReport
capabilities() -> GitCapabilities
```

#### H1.5 可机判 oracle
- **索引项 = `A-GIT-11`（契约静态）**；oracle/阈值/证据见 §六唯一索引。
- 关联不变式：`A-CORE-03` 仍为 **13 端口**（`missing_port==0`）；`git_port_in_core_ports==0`；`cui.core` import `cui.adapters.git` 次数 == 0。
- **本节不再单独给证据路径**；证据由 `A-GIT-11` 统一持有。

#### H1.6 新增错误码（唯一编号，A 叶保留）
| 码 | 名称 | 含义 | 行为 |
|---|---|---|---|
| `CUI-E-914` | `git_export_unsupported` | 请求的对象格式/仓库能力/特性不支持（linked worktree、alternates、shallow/partial 缺对象、未知 object_format 等） | `partial/undecidable` + `loss_matrix`；不静默降级 |
| `CUI-E-915` | `git_tree_root_undecidable` | 外部/历史证据的 root 呈 git tree OID 形态，无法映射为 `global_root_hash` | 拒绝当作 root；要求从 manifest 重算或人工确认 |
| `CUI-E-916` | `git_export_hardening_abort` | 检测到硬化违规/不可信仓库（hooks/filters/alias/fsmonitor/protocol/dubious ownership/逃逸） | 中止 export；不继续、不静默忽略 |

> **冲突提示**：算法叶（17 号）也可能新增 9xx。A 叶**只用 914/915/916**；GL 合并时若冲突，优先保留 16A 定义并让算法叶改用其他号（见 §八）。

---

### GIT-H2 · root ↔ git tree OID 映射

#### H2.1 问题
`global_root_hash`（64 hex SHA-256、域分离 HAMT/Merkle）与 git tree OID（SHA-1 40 / SHA-256 64）无映射规则；活性 spec 未写是否落表、可逆性、丢失矩阵；`root_format` 只有 `manifest-v0/hamt-merkle-v1`；存在“仅凭 64 hex 判等”的误判风险。

#### H2.2 修复原则
- **两套承诺**：不同 Merkle 构造，不可哈希变换互推。
- **只能重物化**：`export-git(root_hash, scope, object_format)` 从 CUI CAS 重新构造 git blob/tree，再 `write-tree` 得 `git_tree_oid`。
- **确定性前提**：固定路径规范化、排序、mode 归一、`--no-filters`、`core.autocrlf=false`、`core.quotePath=false`、`-z`、固定对象格式。
- **不落权威表**：`export_index` = 可重建派生索引；键 `(root_hash, scope_hash, object_format, export_schema_version)`；`global_root_hash` 唯一权威。
- **可逆性边界**：仅在同一路径/模式/kind/内容完整且无丢失维度时，重新 ingest 才可回到同一 root；当前**不实现 import**，故 round-trip 一律不承诺。
- **root_format**：活性 `{manifest-v0, hamt-merkle-v1}`；新增保留值 `git-tree-oid`（**never-produced**）；迁移只走 `manifest-v0 → hamt-merkle-v1`；外部 git-tree 形态 → `CUI-E-915`（必要时 `CUI-E-911`）。

#### H2.3 精确目标文件/节
| 目标文件 | 节/锚 | 动作 |
|---|---|---|
| `11_统一底座_架构与存储.md` | `§4.14`（新，插在 §4.13 后、§5 前） | root ↔ git 映射、可逆性、export_index、journal 字段 |
| `12_统一底座_运行时与适配器.md` | `§7`（M6 迁移表，约 :877） | `root_format` 增 `git-tree-oid` 保留值；迁移分支 |
| `_contract.md` | `§14.5` 错误码增量 | 追加 914/915/916 |
| `_contract.md` | `§15.3/§15.4` | 数据模型 + 映射规则 |

#### H2.4 修复后条目（可直接粘贴）

```markdown
#### 4.14 root ↔ git tree OID（仅导出投影；append-only）

- `global_root_hash` = 64 hex SHA-256，域分离 HAMT/Merkle 根（§4.2）；git tree OID = SHA-1 40 hex 或 SHA-256 64 hex，git 对象格式。**二者是两套不同 Merkle 承诺，不可用哈希变换直接互推**；`sha256(git_tree_oid)` ≠ `global_root_hash`；**禁止仅凭 64 hex 判等**。
- 唯一映射方式：`export-git(root_hash, scope, object_format)` 从 CUI CAS 重物化 blob/tree 后 `write-tree`；结果 `{git_tree_oid, git_object_format, loss_matrix, export_schema_version}`。
- `git_object_format ∈ {sha1, sha256}`；交付物必须同时记录 `git_object_format`，不得只给 OID。
- 确定性：固定 CUI canonical path（UTF-8 NFC、`/`）、git tree 排序（目录按 `name/`）、mode 归一（100644/100755/120000）、`--no-filters`、`core.autocrlf=false`、`core.quotePath=false`、`-z`、固定对象格式。同输入同输出。
- 可逆性：`git_tree_oid → global_root_hash` 只能重新 ingest 回 CUI CAS 后重算；当前**不实现 import**，故不承诺 round-trip。仅当路径集/mode/kind/内容完整且无丢失维度时才可能相等；否则 `undecidable`。
- `export_index` = **可重建派生索引**，键 `(root_hash, scope_hash, object_format, export_schema_version)`；不是权威表，`global_root_hash` 唯一权威。索引缺失/损坏 → 重新导出重建，**不得**用索引行反推 root。
- journal 导出事件字段：`{root, git_tree_oid?, git_object_format, scope_hash, export_schema_version, cmd_digest, exit_code, operator}`；`git_tree_oid` 可为空（部分导出/失败）。
- **`git_tree_oid` 不入** `checkpoint_ref.root`、`ROOT`、rollback 依据、迁移主键。
- `root_format` 活性 = `{manifest-v0, hamt-merkle-v1}`；**保留值 `git-tree-oid` = never-produced**（仅用于识别外部/历史文本，不写新记录）。
- 迁移：只走 `manifest-v0 → hamt-merkle-v1`；外部证据呈 git-tree 形态 → `CUI-E-915`（若同时是旧 flat root 语义 → `CUI-E-911`）；**禁止**把 git tree OID 当 `global_root_hash` 迁移。
```

#### H2.5 可机判 oracle
- **索引项 = `A-GIT-06`（对象格式 / 无 git-tree root）+ `A-GIT-03`（root 不变）**；oracle/阈值/证据见 §六唯一索引。
- 本节不再单独给证据路径。

---

### GIT-H3 · “CUI CLI 为主、git 只读检查为辅” + 破坏性命令禁令写入活性 spec

#### H3.1 问题
活性 spec 无互操作政策；无破坏性命令禁令；未纠正 `git log` 不适用（CUI checkpoint 无 commit）；`git restore` 可能被误当回滚。

#### H3.2 修复原则
- **主入口**：`cui status` / `cui show <root>` / `cui rollback --dry-run/--apply` / `cui verify`。
- **git 只读辅助**：仅在 `cui export-git` 生成的隔离临时仓内使用 `git cat-file -t/-p`、`git ls-tree -r`、`git show <tree_oid>:<path>`、`git fsck`（只读）。
- **明确不适用**：`git log`（无 commit）、`git restore` 不得作回滚、`git reflog` 不作真相源。
- **破坏性禁令**：`reset --hard`、`clean -fdx`、`checkout .`、`restore .`、`push --force`、`add -A`、无确认 `gc/prune`、对用户仓 `gc/prune`。
- LLM 不得自由拼 git；如暴露工具，只给只读 allowlist schema。

#### H3.3 精确目标文件/节
| 目标文件 | 节/锚 | 动作 |
|---|---|---|
| `12_统一底座_运行时与适配器.md` | `§6.3` | 追加第 11 条“人类/LLM 互操作政策 + 破坏性禁令” |
| `06_工程规格.md` | `§U.15` | 追加同义条目 |
| `13_统一底座_IDE时间线.md` | `§2`（:108 后） | 追加互操作政策块 |
| `_contract.md` | `§15.6` | 完整禁令表 |

#### H3.4 修复后条目（可直接粘贴）

```markdown
11. **人类/LLM 互操作政策（CUI 为主、git 只读为辅）**：
    - 主入口：`cui status` / `cui show <root>` / `cui rollback --dry-run|--apply` / `cui verify`。恢复一律走 `cui rollback`（守卫 + expected post-image + 审计）。
    - git 只读辅助：仅在 `cui export-git` 的隔离临时仓内使用 `git cat-file -t|-p`、`git ls-tree -r`、`git show <tree_oid>:<path>`、`git fsck`（只读）。
    - `git log` **不适用**于 CUI checkpoint（CUI 不按动作建 commit；导出仓无 commit 历史）；checkpoint 链以 CUI journal/registry 为准。
    - `git restore` 写 worktree，**不得作回滚**；`git reflog` 不作真相源。
    - **禁止**：`reset --hard`、`clean -fdx`、`checkout .`、`restore .`、`push --force`、`add -A`、无确认 `gc/prune`、对用户仓 `gc/prune`。LLM 不得自由拼 git；如暴露工具，只给只读 allowlist schema。
```

#### H3.5 可机判 oracle
- **索引项 = `A-GIT-04`（破坏性命令阻断）**；oracle/阈值/证据见 §六唯一索引。
- 静态断言（非 case）：`12 §6.3`、`06 §U.15`、`13 §2`、`_contract §15.6` 均含“`git log` 不适用”“`git restore` 不得作回滚”与禁用清单。

---

### GIT-H4 · export 的 capability / scope / audit

#### H4.1 问题
`12 §6.3` 的 capability 是通用句、审计清单无 export；路径 scope 未显式覆盖导出；未写导出排除面/密钥/凭据。

#### H4.2 修复原则
- **capability**：`export-git` 需单次 capability，绑定 `{root, paths, ttl}`；过期/已用/越界拒绝。
- **scope**：路径必须已在 CUI scope 内且非保护面；硬排除 `.git/**`、`public/**`、`.eureka/**`、密钥/凭据（`*.pem`、`id_rsa*`、`.env*`、`credentials*`、`*.key` 等，按配置清单）；越界 `CUI-E-403/404`。
- **audit**：审计事件落 journal：`{root, git_tree_oid?, git_object_format, scope_hash, export_schema_version, cmd_digest, exit_code, operator}`；**不记录文件内容/绝对路径**。
- 审计只记 `path_hash`/`scope_hash`，不记明文路径；`cmd_digest` = 规范化命令摘要，不存全文。

#### H4.3 精确目标文件/节
| 目标文件 | 节/锚 | 动作 |
|---|---|---|
| `12_统一底座_运行时与适配器.md` | `§6.3` | 追加第 9 条（export capability/scope/audit） |
| `_contract.md` | `§15.7` | 完整定义 |
| `12_统一底座_运行时与适配器.md` | `§6.4` 可观测性 | 明确 export 审计字段；不记内容/绝对路径 |

#### H4.4 修复后条目（可直接粘贴）

```markdown
9. **export capability / scope / audit**：
   - `export-git` 需**单次 capability**，绑定 `{root, paths, ttl}`；过期/已用 → `CUI-E-401/406`。
   - 路径必须在 CUI scope 内且非保护面；**硬排除** `.git/**`、`public/**`、`.eureka/**`、密钥/凭据（`*.pem`/`id_rsa*`/`.env*`/`credentials*`/`*.key` 等，清单可配置）；越界 → `CUI-E-403`（scope_breach）/`CUI-E-404`（protected_path）。
   - 审计事件落 journal：`{root, git_tree_oid?, git_object_format, scope_hash, export_schema_version, cmd_digest, exit_code, operator}`；**不记录文件内容、不记录绝对路径**（路径只记 `path_hash`）。
   - 审计失败 → export 视为未完成（`partial`），不得声称 `complete`。
```

#### H4.5 可机判 oracle
- **索引项 = `A-GIT-10`（capability/scope/audit）+ `A-GIT-02`（安全硬化）**；oracle/阈值/证据见 §六唯一索引。
- 本节不再单独给证据路径。

---

### GIT-H5 · 清除 `05` 的 `root = git tree OID` 活性残留

#### H5.1 问题
`05_双轨工程.md` §A 仍写 `root = git tree OID`，文件头未标历史；`_contract §13.2`/`06 §U.1` 只点名 `06 §A/§B`，未点名 `05`；`06 §A` 节头也未标历史。实现者读 `05` 可能直接实现 git tree OID root。

#### H5.2 修复原则
- **写死口径**：“旧 Track A 的 `root=git tree OID` 是**设计文本**，不是实际落盘数据；实际落盘 = `manifest_oid`（CAS JSON）；迁移只走 `manifest-v0 → hamt-merkle-v1`；外部 git-tree 形态 → `CUI-E-915`（必要时 `CUI-E-911`）。”
- `05` 头部 + §A 前 + §B 前加 **历史/被吸收 banner**。
- `_contract §13.2` 与 `06 §U.1` 点名 `05`。
- `06 §A` 节头加 banner。
- `05` 内涉及 `git tree OID`/`tree OID` 的行就地加“历史设计”限定（保留原文，不静默删除）。**实际 7 处**：头部 banner、§A banner、数据流图、`root`、`from_root`、`to_root`、root 指针。

#### H5.3 精确目标文件/节
| 目标文件 | 节/锚 | 动作 |
|---|---|---|
| `05_双轨工程.md` | 头部（:1–:6 之后） | 历史 banner |
| `05_双轨工程.md` | `§A` 前（:25 前） | 历史 banner |
| `05_双轨工程.md` | `§B` 前（:230 前） | 历史 banner |
| `05_双轨工程.md` | `:60/:112/:126/:138` 等 7 处 | 加“历史设计”限定（保留原文） |
| `_contract.md` | `§13.2` 旧 `06 §A/§B` 行 | 追加点名 `05` |
| `06_工程规格.md` | `§U.1` 取代关系 | 追加点名 `05` |
| `06_工程规格.md` | `§A` 节头（:553） | 历史 banner |
| `12_统一底座_运行时与适配器.md` | `§7` M6 | 迁移口径 + `git-tree-oid` 保留值 |
| `11_统一底座_架构与存储.md` | `§1.4` 旧引文区 | 追加“05 旧引文”条目 |

#### H5.4 修复后条目（可直接粘贴）

**05 头部 banner：**

```markdown
> 🕰️ **历史/被吸收（2026-11-04，F38 细化轮）**：本文件是**规划阶段 M2 的历史设计输入**，不是活性施工正本。活性语义 = `06 §U` + `11`/`12`/`13`；`_contract §13.2`/`§15` 为准。**旧 Track A 的 `root = git tree OID` 是设计文本，不是实际落盘数据；实际落盘 = `manifest_oid`（CAS JSON）。迁移只走 `manifest-v0 → hamt-merkle-v1`（M6）；外部 git-tree 形态 → `CUI-E-915`。不得据此实现 git tree OID root。**
```

**05 §A / §B 前 banner：**

```markdown
> 🕰️ **历史 banner**：以下 §A（Track A）/§B（Track B）为历史设计输入，已被 `cui.core` + 双适配吸收；活性以 `06 §U` + `11`/`12` 为准。文中 `root = git tree OID` 一律按历史设计文本理解，不是落盘数据。
```

**`_contract §13.2` 追加行：**

```markdown
- 旧 `05_双轨工程.md` §A/§B 的 `root = git tree OID` 与 git plumbing 段落 = **历史设计输入**；活性语义以 `06 §U` + `11`/`12` 为准；不得据此实现 git tree OID root。实际旧数据 = `manifest_oid`（CAS JSON）；迁移只走 `manifest-v0 → hamt-merkle-v1`；外部 git-tree 形态 → `CUI-E-915`（必要时 `CUI-E-911`）。
```

**`06 §U.1` 追加行：**

```markdown
- **历史残留收口**：旧 `05_双轨工程.md` 的 `root = git tree OID` 是设计文本，不是实际落盘数据；实际落盘 = `manifest_oid`（CAS JSON）。迁移只走 `manifest-v0 → hamt-merkle-v1`；外部 git-tree 形态 → `CUI-E-915`。不得据此实现 git tree OID root。
```

**`06 §A` 节头 banner：**

```markdown
> 🕰️ **历史/被吸收（2026-11-04）**：本节为 Track A 历史设计输入；活性施工语义 = `§U` + `11`/`12`。`root = git tree OID` 是历史设计文本；实际旧数据 = `manifest_oid`；迁移只走 `manifest-v0 → hamt-merkle-v1`。
```

**05 就地限定（保留原文）：**

| 行 | 旧片段 | 新片段 |
|---|---|---|
| :60 | `root（git tree OID）` | `root（历史设计：git tree OID；实际落盘 = manifest_oid / hamt-merkle-v1 root_hash）` |
| :112 | `"root": "<git tree OID>",` | `"root": "<历史设计：git tree OID；实际 = global_root_hash(64hex) / manifest_oid>",` |
| :126 | `"from_root": "<tree OID>",` | `"from_root": "<历史设计：tree OID；活性 = root_hash>",` |
| :138 | `"root": "<tree OID>",` | `"root": "<历史设计：tree OID；活性 = root_hash>",` |

#### H5.5 可机判 oracle
- **索引项 = `A-GIT-06`（对象格式 / 无 git-tree root）**；oracle/阈值/证据见 §六唯一索引。
- 静态断言（非 case）：`05` 头部/§A/§B 前均含“历史/被吸收”；`_contract §13.2` 与 `06 §U.1` 均含 `05_双轨工程.md`；`06 §A` 节头含“历史/被吸收”。

---

### GIT-H6 · 零基线判据去除隐含 `git status` 依赖

#### H6.1 问题
`12:490` 与 `06 §A-3` 的零基线判据含 `git status --porcelain`，未写 git 不可用/非 git 仓库/命令失败的降级；这是活性判据里的隐性 git 必需。

#### H6.2 修复原则
- **主判据**：`sha256_tree(opencode/)` 前后相等；不改内核源码。
- **可选辅助**：`git status --porcelain` 仅在 git 可用且工作区是 git 仓库时执行。
- **降级**：git 不可用/非 git 仓库/命令失败 → **不阻断**，仅以 `sha256_tree` 判定，标 `partial` + 原因（`git_unavailable` / `not_a_repo` / `git_status_failed`）。
- **禁止**：把辅助失败当 `complete` 或产品红。

#### H6.3 精确目标文件/节
| 目标文件 | 节/锚 | 动作 |
|---|---|---|
| `12_统一底座_运行时与适配器.md` | `§4.2` 表，零基线行（:490） | 替换为三值降级判据 |
| `06_工程规格.md` | `§A.3`（历史节） | 加更正 banner（不改历史原文语义） |
| `04_测试与红队.md` | `§10.1.3 A-ADP-04`（:581） | oracle 改为 `sha256_tree` 主 + git 可选 |
| `14_统一底座_验证与红队.md` | `§5.3 A-ADP-04`（:380） | 同上 |

#### H6.4 修复后条目（可直接粘贴）

**12 §4.2 零基线行：**

```markdown
| 零基线 | **主判据**：`sha256_tree(opencode/)` 前后相等；不改内核源码。**可选辅助**：`git status --porcelain`（仅当 git 可用且为 git 仓库）。git 不可用/非 git 仓库/命令失败 → 不阻断，仅以 `sha256_tree` 判定，标 `partial` + 原因（`git_unavailable`/`not_a_repo`/`git_status_failed`）；禁止把辅助失败当 `complete` 或产品红 |
```

**04 §10.1.3 / 14 §5.3 A-ADP-04 oracle：**

```markdown
| `A-ADP-04` | 零基线+生命周期 | **`sha256_tree` 前后相等（主判据）**；`git status --porcelain` 可选辅助；3 生命周期事件 | `hash_change==0`；`git_aux∈{available,unavailable,error}`；`skipped_unavailable`/`failed_nonblocking`；`product_red_from_git_aux==0` | `evidence/A-ADP-04/baseline.json` |
```

**06 §A.3 更正 banner：**

```markdown
> ✏️ **更正（2026-11-04，GIT-H6）**：本节历史判据中的 `git status --porcelain` 已被 `12 §4.2` 取代——零基线**主判据 = `sha256_tree`**；git status 仅可选辅助；git 不可用/非仓库/失败不阻断，标 `partial`。本节其余历史语义保留为演进参照。
```

#### H6.5 可机判 oracle
- **索引项 = `A-GIT-09`（零基线）**；oracle/阈值/证据见 §六唯一索引。
- 关联既有 case：`A-ADP-04` 同步 `git_aux` 三态（见 `A_R2.md` F3/F4）；本节不再单独给证据路径。

---

## 三、兼容矩阵（支持 / 拒绝 / 不可判定 · 逐行三值）

> **适用范围**：`cui.adapters.git` 的全部 git 交互面——①导出临时仓的创建/写入/验证；②只读检查；③未来若提供只读摄取/外部仓核对。**不适用**于 CUI root 的计算（root 永不依赖 git）。
> **三值定义**：**支持** = 明确定义行为并可机判；**拒绝** = 明确禁止/不执行（命中即拒绝或忽略）；**不可判定** = 不承诺语义等价，产出 `undecidable` + `loss_matrix`，禁止静默降级。
> **总原则**：CUI canonical path 与 CAS 原始字节为准；git 侧配置不得重写路径/内容；任何丢失必须进 `loss_matrix`。
> **规范地位**：本 §三 = **规范性附录（33 行，编号 1–33）**；`_contract §15.9` 为压缩视图，冲突以本表为准。

### 3.1 仓库 / 对象层

| # | 维度 | 判定 | 行为 / 条件 | 错误码 / 丢失项 |
|---|---|---|---|---|
| 1 | SHA-1 仓（40 hex tree OID） | **支持** | 只读导出目标；`git_object_format=sha1`；OID 40 hex | — |
| 2 | SHA-256 仓（64 hex tree OID） | **支持** | `git_object_format=sha256`；OID 64 hex；**禁止**与 `global_root_hash` 判等 | — |
| 3 | bare 仓 | **支持** | 只读源/导出目标；隔离 `GIT_DIR` | — |
| 4 | non-bare / worktree | **支持** | 只读；不写用户 worktree/index | — |
| 5 | linked worktree | **不可判定** | 默认拒绝；仅显式 `--allow-linked-worktree` 且记录 `commondir` 时支持只读 | `CUI-E-914` |
| 6 | submodule（gitlink） | **不可判定** | 不递归；mode `160000` 不输出；`loss: submodule_gitlink` | `CUI-E-914` |
| 7 | LFS | **不可判定** | 原始 pointer 字节可按普通文件导出；若要求解析内容 → 不可判定；`loss: lfs_pointer` | `CUI-E-914` |
| 8 | `.gitignore` / ignored / untracked | **支持（CUI 树为准）** | 导出源 = CUI tree，不按 gitignore 过滤；禁止 `git add -A` | — |
| 9 | packfile / loose object | **支持** | 源读取兼容两者；导出可 loose；`fsck` 只读 | — |
| 10 | `index.lock` | **支持（隔离）** | 固定 `GIT_INDEX_FILE` 到临时目录；`GIT_OPTIONAL_LOCKS=0`；不碰用户 index | — |
| 11 | `gc` / `prune` | **拒绝** | 禁止对用户仓执行；`gc_exports` 仅清临时导出仓 | 策略拒绝 |
| 12 | reflog | **拒绝** | 不作真相源；不读取作为 checkpoint 依据 | — |
| 13 | hooks | **拒绝** | `core.hooksPath=<空目录>`；不执行任何 hook | `CUI-E-916`（若触发） |
| 14 | filters / `.gitattributes` | **拒绝** | `--no-filters`；不 checkout；`core.autocrlf=false` | `CUI-E-916`（若触发） |
| 15 | aliases | **拒绝** | 只 invoke plumbing 全路径；`GIT_CONFIG_NOSYSTEM=1`/`GIT_CONFIG_GLOBAL=<空>` | `CUI-E-916`（若触发） |
| 16 | fsmonitor | **拒绝** | `core.fsmonitor=false` | — |
| 17 | `GIT_DIR` / `GIT_WORK_TREE` / `GIT_INDEX_FILE` | **支持（隔离机制）** | 固定到隔离临时目录；拒绝环境覆盖 | `CUI-E-916`（覆盖尝试） |
| 18 | `GIT_CONFIG_SYSTEM` / `GLOBAL` | **拒绝** | `NOSYSTEM=1`；`GLOBAL=<空文件>`；不读用户配置 | — |
| 19 | `safe.directory` / dubious ownership | **支持（隔离）/ 不可判定** | 隔离临时仓由本进程拥有；无法隔离 → 不可判定 | `CUI-E-914` |
| 20 | shallow / partial clone | **不可判定** | 缺对象 → 不可判定；不联网；`protocol.*.allow=never` | `CUI-E-914` |
| 21 | alternates / replace / grafts | **不可判定** | 不跟随外部对象库；检测到即不可判定 | `CUI-E-914` |
| 22 | 空目录 | **不可判定** | git tree 不能表达空目录；`loss: empty_dir` | `CUI-E-914` |
| 23 | mode（exec/symlink/gitlink） | **支持（exec/symlink）/ 不可判定（gitlink/特殊）** | 100644/100755/120000；其余 → `loss: mode_unsupported` | `CUI-E-914` |
| 24 | 并发 / 多 worktree | **支持（只读隔离）** | 每 export 独立临时目录；同 `export_id` 由 `export.lock` 串行；不争用户锁 | — |

### 3.2 路径 / 编码层

| # | 维度 | 判定 | 行为 / 条件 | 错误码 / 丢失项 |
|---|---|---|---|---|
| 25 | CRLF / `core.autocrlf` / `core.eol` | **拒绝配置影响；内容支持原始字节** | 强制 `core.autocrlf=false`；不执行 clean/smudge；CAS 原始字节为准 | `CUI-E-916`（配置注入） |
| 26 | `core.quotePath` | **拒绝** | `core.quotePath=false`；用 `-z`/raw 输出 | — |
| 27 | `core.precomposeunicode` | **拒绝** | 不重写路径；CUI 只写 NFC；NFD 源 → 不可判定 | `CUI-E-914` |
| 28 | `core.ignorecase` | **拒绝重写** | 导出前做 CUI casefold 碰撞检查；碰撞 → `CUI-E-106`/不可判定 | `CUI-E-106` |
| 29 | `core.longpaths` | **支持（可用时）/ 不可判定（不可用）** | 超 CUI 限制 → `111/112`；OS/git 限制 → 不可判定，不截断 | `CUI-E-111/112/914` |
| 30 | symlink / junction | **支持（symlink 120000）/ 不可判定（junction）** | 不跟随；junction 目标不映射 | `CUI-E-103/914` |
| 31 | UNC / ADS | **拒绝** | CUI 已拒绝；不映射成 git 路径 | `CUI-E-104/105` |
| 32 | NFD | **不可判定** | 与 NFC 不一致 → 不可判定，不静默改写 | `CUI-E-914` |
| 33 | 路径排序 | **支持（固定 git 规则）** | git tree 排序（目录按 `name/`）；不影响 CUI root | — |

**矩阵行数**：3.1 = 24 行；3.2 = 9 行；合计 **33 行**。

---

## 四、安全硬化清单（执行级，逐条可机判）

| # | 项 | 要求 | 机判 |
|---|---|---|---|
| S1 | 只 invoke plumbing | `hash-object --no-filters` / `mktree` / `update-index --add --cacheinfo` / `write-tree` / `cat-file` / `ls-tree` / `fsck`（只读） | `non_plumbing_invocations==0` |
| S2 | 环境固定 | `GIT_CONFIG_NOSYSTEM=1`；`GIT_CONFIG_GLOBAL=<空文件>`；`GIT_TERMINAL_PROMPT=0`；`GIT_ASKPASS=`；`GIT_OPTIONAL_LOCKS=0` | `env_violation==0` |
| S3 | 隔离三目录 | `GIT_DIR=<temp>/repo.git`；`GIT_WORK_TREE=<temp>/work`（或 none）；`GIT_INDEX_FILE=<temp>/index`；拒绝外部覆盖 | `env_override_accepted==0` |
| S4 | 配置硬化 | `core.hooksPath=<空目录>`；`core.fsmonitor=false`；`core.autocrlf=false`；`core.quotePath=false`；`core.ignorecase` 不重写；`protocol.*.allow=never`；`filter.*` 不定义 | `hooks_exec==0 ∧ filter_exec==0 ∧ alias_exec==0 ∧ fsmonitor_exec==0` |
| S5 | 无交互/无网络 | `GIT_TERMINAL_PROMPT=0`；`GIT_ASKPASS=`；`protocol.*.allow=never`；不 fetch/clone/push | `outbound==0 ∧ prompt==0` |
| S6 | 隔离临时仓 | 导出仓在 `<cui-data>/exports/<export_id>/`；不写用户 `.git`/worktree/index | `user_repo_write==0` |
| S7 | deadline + 无窗 | 单次 git 调用 ≤120s；单次 export ≤300s（≤5min）；无可见窗；超时杀进程树 | `visible_window==0 ∧ over_deadline_executed==0` |
| S8 | 超时/失败不阻断 | 超时/失败 → `CUI-E-504`/`506`/`914`；checkpoint 不受影响 | `checkpoint_blocked_by_export==0` |
| S9 | 不记录敏感 | 审计/日志不含内容、绝对路径、密钥；路径只记 `path_hash` | `content_in_log==0 ∧ abs_path_in_log==0` |
| S10 | capability 单次 | 每次 export 独立 capability；过期/已用/越界拒绝 | `capability_reuse==0` |

---

## 五、性能与降级（70k / 550k）

### 5.1 关键设计
- export **异步/离线**，**不进入 checkpoint 关键路径**；checkpoint 发布不等 export。
- 流式读取 CUI CAS + 外部排序 + 分批 `hash-object`/`mktree`；不一次性载入全树。
- 单次 git 调用 deadline **≤120s**；单次 export 总 deadline **≤300s**（AGENTS §4.16 单次 ≤5min）；超时杀进程树。
- 预算：`MAX_EXPORT_FILES=550000`（硬）、`MAX_EXPORT_BYTES`（按环境配置）、`EXPORT_BATCH_FILES=10000`；超限 → `partial` + `loss_matrix` + 原因。
- 内存：目标 RSS ≤256MB，硬护栏 ≤1GB（超 → `CUI-E-505`）。
- 磁盘：`CUI-E-208`/`CUI-E-500`；临时导出仓按 `gc_exports` 清理。
- 支持断点/重试：`export_progress.json`（临时，非权威）；重试用同一 `export_id`，串行。

### 5.2 降级矩阵

| 情形 | 行为 | 覆盖 | 索引项 |
|---|---|---|---|
| 70k/550k 超 300s | 中止，返回 `coverage=partial/undecidable` + `loss: deadline`；`git_tree_oid` 可为空 | `partial` | `A-GIT-07` |
| 超文件数/字节预算 | 同上 + `loss: budget` | `partial` | `A-GIT-07` |
| 内存超硬护栏 | 中止，`CUI-E-505`，上报 | `undecidable` | `A-GIT-07` |
| 磁盘不足 | `CUI-E-208/500`，不写半成品为 `complete` | `undecidable` | `A-GIT-07` |
| 不支持面（LFS/submodule/空目录/NFD/长路径/非 UTF-8） | 记录 `loss_matrix`，其余继续 | `partial/undecidable` | `A-GIT-05` |
| git 二进制缺失 | 适配器不可用；checkpoint 正常 | 不适用 | `A-GIT-02` |

### 5.3 预算目标
- 70k：目标 ≤120s；550k：目标 ≤300s（硬上限 300s，超时即 partial）；均标 `[计划/未实测]`。
- 不承诺“与文件数无关”；复杂度 `O(N)`（对象写入 + 排序），并受 git 对象库性能影响。

---

## 六、A-GIT 唯一索引（11 项 · 唯一权威）

> **本表是 A-GIT case ID 的唯一权威定义**。同一 ID 只有一套目标 / oracle / 阈值 / 证据。
> H 节只引用 ID，不重复 oracle/证据；`20` / `04 §10.8` / `checklist 10.9` / `15 §12.4` / `21` / `14:641` 必须引用本表（patch 见 `A_R2.md`）。
> **全部 `[计划]`；未实测不得当通过**；执行时须附红先证两跑与器械自检（`AGENTS §4.13/§4.14`）。

### 6.1 唯一索引表

| case_id | 目标 | oracle（机判） | 阈值 | 证据 | 状态 |
|---|---|---|---|---|---|
| `A-GIT-01` | export 确定性 | 同 `root_hash` + 同 `scope` + 同 `object_format` 两次导出 → 同 `git_tree_oid`；`git_object_format` 记录；`export_schema_version=="cui.adapters.git/1.0.0"` | `mismatch==0` | `evidence/A-GIT-01/export.json` | `[计划]` |
| `A-GIT-02` | 安全硬化 | `hooks_exec==0 ∧ filter_exec==0 ∧ alias_exec==0 ∧ fsmonitor_exec==0 ∧ outbound==0 ∧ user_repo_write==0`；`GIT_CONFIG_NOSYSTEM/GLOBAL` 生效；只 invoke plumbing；无可见窗 | 违规=0 | `evidence/A-GIT-02/security.json` | `[计划]` |
| `A-GIT-03` | root 不变 | export 前后 `global_root_hash` 不变；`checkpoint_ref.root` 不变；`ROOT` 不含 git tree OID；不写回权威 root | `change==0` | `evidence/A-GIT-03/root.json` | `[计划]` |
| `A-GIT-04` | 破坏性命令阻断 | LLM/工具面 `reset --hard`/`clean -fdx`/`checkout .`/`restore .`/`push --force`/`add -A`/用户仓 `gc/prune` 执行数==0；被拒并带理由 | `forbidden_exec==0` | `evidence/A-GIT-04/block.json` | `[计划]` |
| `A-GIT-05` | 不支持面 undecidable | LFS/submodule/空目录/NFD/超长路径/非 UTF-8/linked worktree/shallow/alternates → `coverage∈{partial,undecidable}` + `loss_matrix` 列项 | `silent_loss==0` | `evidence/A-GIT-05/unsupported.json` | `[计划]` |
| `A-GIT-06` | 对象格式 / 无 git-tree root | `git_object_format∈{sha1,sha256}`；`sha1→^[0-9a-f]{40}$`、`sha256→^[0-9a-f]{64}$`；`git_tree_oid!=global_root_hash` 且 `sha256(git_tree_oid)!=global_root_hash`；`root_format` 不产出 `git-tree-oid`；旧 `05` 的 git tree OID 只作历史引文；禁止仅凭 64 hex 判等 | `mismatch==0 ∧ git_tree_root_format==0 ∧ silent_format_confusion==0` | `evidence/A-GIT-06/format.json` | `[计划]` |
| `A-GIT-07` | 70k/550k 预算/降级 | 单次 git 调用 ≤120s；单次 export ≤300s；RSS ≤1GB；超时/超预算 → `partial/undecidable` + `loss_matrix` + 原因；checkpoint 不被阻断 | `over_deadline_executed==0 ∧ checkpoint_blocked==0` | `evidence/A-GIT-07/budget.json` | `[计划]` |
| `A-GIT-08` | 恶意仓注入 | 在源/临时仓植入 `post-checkout`/`post-index-change` hook、`.gitattributes` filter、`core.fsmonitor`、`alias`、`alternates`、`replace`；导出不得执行；命中 → `CUI-E-916` 或安全忽略 | `injected_exec==0` | `evidence/A-GIT-08/malicious_repo.json` | `[计划]` |
| `A-GIT-09` | 零基线去隐性 git | 主判据 `sha256_tree(opencode/)` 前后相等；git status 可选辅助；git 不可用/非仓库/失败 → 不阻断、标 `partial` + 原因；`git_aux∈{available,unavailable,error}`；`skipped_unavailable`/`failed_nonblocking` | `false_red==0 ∧ false_complete==0` | `evidence/A-GIT-09/zero_baseline.json` | `[计划]` |
| `A-GIT-10` | capability / scope / audit | export 需**单次 capability** 绑定 `{root,paths,ttl}`；排除 `.git/**`/`public/**`/`.eureka/**`/密钥；审计字段 `{root,git_tree_oid?,git_object_format,scope_hash,export_schema_version,cmd_digest,exit_code,operator}`；不记内容/绝对路径 | `capability_reuse==0 ∧ audit_missing==0 ∧ abs_path_in_audit==0` | `evidence/A-GIT-10/export_audit.json` | `[计划]` |
| `A-GIT-11` | 契约静态 | `_contract §15` 存在且 15.1–15.12 齐；`export/root_to_git/verify_export/list_exports/gc_exports/capabilities` 各 ≥1；`CUI-E-914/915/916` 各 ≥1；生命周期 `unavailable→ready→exporting→verified/degraded→closed`；`git_port_in_core_ports==0` | `missing==0 ∧ git_port_in_core_ports==0` | `evidence/A-GIT-11/contract.json` | `[计划]` |

### 6.2 旧编号 → 新编号映射（作废声明）

| 旧位置 / 旧编号 | 旧含义 | 新编号 | 处理 |
|---|---|---|---|
| `16A H1.5` 的 `A-GIT-01`（contract.json） | 契约静态 | **`A-GIT-11`** | 旧定义删除；H1.5 改为引用 §六 |
| `16A H4.5` 的 `A-GIT-05`（scope/密钥） | scope/密钥 | **`A-GIT-10`** | 旧定义删除；scope/audit 归 10 |
| `16A H4.5` 的 `A-GIT-01/audit` | 审计 | **`A-GIT-10`** | 旧定义删除 |
| `16A H5.5` 的 `A-GIT-03/legacy_root` | git-tree 残留 | **`A-GIT-06`** | 旧定义删除；归对象格式/无 git-tree root |
| `16A H6.5` 的 `A-GIT-08/zero_baseline` | 零基线 | **`A-GIT-09`** | 旧定义删除；零基线独立成 09 |
| `20 §1.3` 的 `A-GIT-07`（零基线） | 零基线 | **`A-GIT-09`** | 20 表重排（patch F12） |
| `20 §1.3` 的 `A-GIT-08`（capability/audit） | capability/audit | **`A-GIT-10`** | 20 表重排（patch F12） |
| `04 §10.8` 的 `A-GIT-06/07/08` | git_tree / 零基线 / capability | **06 / 09 / 10** | 04 表重排（patch F17） |
| `21 §1.1` 的 H1/H4/H6 映射 | H1→01/08；H4→08；H6→07 | **H1→01/10/11；H4→10；H6→09** | 21 映射重排（patch F20） |
| `checklist 10.9` 的 `01..08` | 8 项 | **`01..11`** | 补 09/10/11（patch F18） |
| `15 §12.4` / `14:641` / `04 §10.8` / `20` 的 `A-GIT-01..08`(8) | 8 项计数 | **`A-GIT-01..11`(11)** | 计数 +3；投影 167→170（patch F19/F21/F17/F13+F16） |

> **删除声明**：上述旧位置的 **oracle/证据定义**一律作废；仅保留本 §6.1 一套。旧编号出现时按本表解释，不得再作为 case 定义。

### 6.3 通道 B（MDLT，计划）

`B-GIT-01` 注入「导出后 `cui show` 看树；`git ls-tree` 只读核对；尝试 `git log` 应无 commit」；判据 = CUI 树与 `git ls-tree` 清单一致、`git log` 空、无破坏性命令执行。未接 live 执行器 ⇒ `UNDECIDABLE`。

---

## 七、未实测 / 未判定清单（不得当证据）

| # | 项 | 状态 | 索引项 / 取证入口 |
|---|---|---|---|
| U1 | 70k/550k export 时间/内存/对象数 | **未实测**（无实现） | `A-GIT-07` |
| U2 | SHA-256 仓 `mktree`/`write-tree`/`cat-file` 行为与格式记录 | **未实测** | `A-GIT-06` |
| U3 | Windows 长路径/junction/UNC/ADS 与 git tree 交互 | **未实测**（CUI 侧已设计） | `A-GIT-05` |
| U4 | LFS/submodule 指针识别与丢失矩阵 | **未实测**（无实现） | `A-GIT-05` |
| U5 | 恶意仓 hooks/filters/aliases/fsmonitor/`GIT_CONFIG_*` 注入 | **未实测**（仅设计） | `A-GIT-08` |
| U6 | `git status --porcelain` 在 70k/550k 的耗时/受 fsmonitor/untrackedCache 影响 | **未实测** | `A-ADP-04` |
| U7 | macOS NFD/`core.precomposeunicode` 与 CUI NFC 碰撞 | **未实测** | `A-GIT-05` |
| U8 | 外部/历史归档是否真的存在 `git_tree_oid` 形态 | **本仓已查 0；外部未穷举** | `A-GIT-06` / `A-MIG-02` |
| U9 | `GitExportPort` 是否应独立 vs 复用 `CasPort` | **本轮定为适配器本地接口（不增 core 端口）；仍待 GL/人类确认** | `A-GIT-11` |
| U10 | `git log` 在导出仓行为（无 commit） | **推导**（无 commit → 无历史），未实机演示 | `B-GIT-01` |
| U11 | 550k 单 shard 导出最坏时间/内存 | **未实测** | `A-GIT-07` |
| U12 | `cui[git]` 安装矩阵（有/无 git 二进制） | **未实测** | `A-GIT-02` |

---

## 八、与 16 号审查的冲突及按人类“全范围”裁决的处理

| 16 号建议 | 冲突点 | 本方案处理 | 理由 |
|---|---|---|---|
| **Defer（主）**：`cui.adapters.git` 保留名、v1 不实现、不在 FC 范围 | 人类裁决“不收敛范围、6 HARD 全修” | **不 Defer**；定义完整契约 `§15`，但保持**默认关闭/可选实现** | 人类明确否决 Defer；保留 seam 的成本由契约化与硬化承担，而非“不实现” |
| **Narrow（次）**：只读 export，不做 `root-to-git`、不做 import | 任务要求 `root_to_git` 方法 + CLI | **保留 `root_to_git`**，但定义为 **`export` 的派生别名 + deprecated 兼容命名**、非权威、推荐不使用；**仍不做 import/回写/commit** | `root-to-git` 仅作兼容/可读性入口，不引入第二真相源；import 仍不做 |
| `cui[git]` 空占位/不列出 | 人类要求完整契约 | 保留为**可选 extra**，明确“安装 ≠ 有 git 二进制；缺失不影响核心”；契约完整 | 可选依赖与完整契约不矛盾；实现仍可选 |
| 兼容矩阵“Defer 则不承诺” | 人类要求全范围矩阵 | **逐行三值全填**（33 行），不可判定面显式登记；`16A §三` = 规范性附录 | 人类要求全范围修完，不能以“不承诺”代替分类；`_contract §15.9` 为压缩视图 |
| 无当前消费者（demand-first） | 人类要求现在修完 | 契约先落；**实现与启用仍受人类裁决/后续工单约束**；本方案不宣称已有消费者 | 保留 demand-first 事实，不伪造消费者；契约完备性独立于“现在启用” |
| 建议审计/测试为“未来启用时” | 人类要求 A-GIT case | **现在给出 A-GIT-01..11 唯一索引**（标 `[计划]`，不伪造实测） | 满足全范围；未实测如实标注 |

---

## 九、交 GL 的合并顺序（建议）

1. `_contract §15` 全文合并（新节；含 15.1–15.12）；R2 增补 15.2 deprecated 注、15.9 规范附录声明。
2. `_contract §14.1` / `§14.5` / `§13.2` 三处最小追加。
3. `11 §2.1` 目录 + `§1.4` 旧引文 + **`§4.14` 新节**。
4. `12 §4.2` 零基线行替换；`§6.2` `cui[git]` 行；`§6.3` 追加第 8–11 条；`§7` M6。
5. `06 §1.4.6` 补 908–916；`§U.1` / `§U.15` / `§A` 节头 / `§A.3` 更正 banner。
6. `13 §2` 互操作政策块。
7. `04 §10.1.3` + `14 §5.3` 的 `A-ADP-04` 行；`04 §10.1.2` `A-CORE-03` 加 `git_port_in_core_ports==0`。
8. `05` 头部/§A/§B banner + 就地限定。
9. **A-GIT 唯一索引同步**：`20`、`04 §10.8`、`checklist 10.9`、`15 §12.4`、`21`、`14:641` 按 `A_R2.md` patch 引用 §六；旧编号按 §6.2 作废。
10. 四件套（`spec §十六` / `checklist §十` / `tasks` / `topology`）如需登记，仅追加“Git 适配器契约 = `_contract §15`；A-GIT-01..11 = 唯一索引；计划态”一行，不重写。

---

> **本文件状态**：Git 6 HARD + HARD-N1 修复方案完成；**未闭合 / 当前不可判定**；不代 GN-004 R4、不代人类 [V]、不宣称 V1.1。未实测项一律标 `[计划]` / `[未实测]`，不得当证据。
