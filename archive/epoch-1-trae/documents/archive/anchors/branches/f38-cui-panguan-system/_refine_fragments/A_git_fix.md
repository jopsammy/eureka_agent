# A 叶 · Git 兼容修复 · 严格 patch 清单（GL-FIX-FULL）

> **用途**：GL 合并用。每个 fragment 标注**目标文件 + 节/锚 + 旧片段（引文）+ 新片段（完整可粘贴）**；纯追加块给“追加到节末/文末 + 标题”。
> **来源**：`16A_Git兼容修复方案.md`（A 叶）。**本文件不写目标文件本体**；只提供片段。
> **三值**：未闭合 / 当前不可判定；未实测标 `[计划]` / `[未实测]`。
> **纪律**：append-only；不删除旧 FC/旧表述；旧表述以引文保留；不宣称 V1.1。

---

## 〇、Patch 索引（先看表，再看全文块）

| # | 目标文件 | 节/锚 | 旧片段（引文） | 新片段（见块） | 理由 | oracle |
|---|---|---|---|---|---|---|
| F1 | `_contract.md` | 文末（§14.8 后） | （无；§14.8 结束） | **FRAG-A-CONTRACT15** 全文 | H1/H2/H3/H4 完整契约 | 静态：`§15` 存在 + 15.1–15.12 |
| F2 | `_contract.md` | `§14.1` 适配器表 + 活性协议表 | `\| 适配器 \| ... \`cui.adapters.git\`（可选） ... \|`；`\| 活性协议 \| ... \|` | FRAG-A-CONTRACT14-1 | H1 命名/端口归属 | `git_port_in_core_ports==0` |
| F3 | `_contract.md` | `§14.5` 错误码增量 | `- \`CUI-E-9xx\` 新增：... \`913 hash_alg_unavailable\`。` | FRAG-A-CONTRACT14-5 | H1/H2 新码 | `914/915/916` 各 1 次 |
| F4 | `_contract.md` | `§13.2` 旧 `06 §A/§B` 行后 | `- **旧 \`06 §A\`（Track A）/ \`§B\`（Track B）**：降级为...` | FRAG-A-CONTRACT13-2 | H5 点名 `05` | 含 `05_双轨工程.md` |
| F5 | `11_统一底座_架构与存储.md` | `§2.1` 目录树 | `    git/         __init__.py  plumbing.py          # 可选` | FRAG-A-11-2-1 | H1 目录 | 含 `export.py`/`index.py`/`fsck.py` |
| F6 | `11_统一底座_架构与存储.md` | `§1.4` 旧引文区末 | （§1.4 现有旧引文 4 条） | FRAG-A-11-1-4 | H5 旧引文留痕 | 含“05 旧引文” |
| F7 | `11_统一底座_架构与存储.md` | `§4.13` 后、`§5` 前 | （无 §4.14） | **FRAG-A-11-4-14** 全文 | H2 root↔git | 含“两套不同 Merkle 承诺”/`CUI-E-915` |
| F8 | `12_统一底座_运行时与适配器.md` | `§4.2` 表“零基线”行（:490） | `\| 零基线 \| \`sha256_tree(opencode/)\` 前后相等；\`git status --porcelain\` 为空或被显式排除；不改内核源码 \|` | FRAG-A-12-4-2 | H6 | 含“主判据”“不阻断”“partial” |
| F9 | `12_统一底座_运行时与适配器.md` | `§6.2` `cui[git]` 行（:672） | `\| \`pip install cui[git]\` \| git 适配器可选依赖 \| git 只读导出；不是核心必需 \|` | FRAG-A-12-6-2 | H1 | 含 `_contract §15` |
| F10 | `12_统一底座_运行时与适配器.md` | `§6.3` 第 7 条后 | `7. **不默认提权**：服务账户最小权限；不以管理员运行；不写系统目录。` | FRAG-A-12-6-3 | H3/H4 硬化/互操作/capability | 含 8/9/10/11 条 |
| F11 | `12_统一底座_运行时与适配器.md` | `§7.7` M6 行（:877） | `\| M6 \| **root 格式** \| ... \`checkpoint_ref\` 载荷不变 \|` | FRAG-A-12-7 | H2/H5 迁移 | 含 `git-tree-oid`/`CUI-E-915` |
| F12 | `06_工程规格.md` | `§U.1` 取代关系 | `- **取代**：... 旧 \`trackA\`/\`djct\`/\`tree\` 只读。` | FRAG-A-06-U1 | H5 点名 `05` | 含 `05_双轨工程.md` |
| F13 | `06_工程规格.md` | `§U.15` 开源解耦与迁移入口 | `- **可选依赖**：... 核心只依赖标准库。` | FRAG-A-06-U15 | H1/H3/H4 | 含 git 适配器条目 |
| F14 | `06_工程规格.md` | `§A` 节头（:553） | `## §A Track A 深规格（eureka 当前工程最低兜底）` | FRAG-A-06-A-HEAD | H5 历史 banner | 节头下含“历史/被吸收” |
| F15 | `06_工程规格.md` | `§A.3`（历史节） | `### A.3 存储布局（Track A 实现）`（节首） | FRAG-A-06-A3 | H6 更正 banner | 含“sha256_tree 主判据” |
| F16 | `13_统一底座_IDE时间线.md` | `§2`（:108 硬边界后） | `**“不做 git diff”的硬边界**：... 出现在非 IDE 路径。` | FRAG-A-13-2 | H3 互操作政策 | 含“git log 不适用”/禁令 |
| F17 | `04_测试与红队.md` | `§10.1.3` `A-ADP-04` 行（:581） | `\| \`A-ADP-04\` \| 零基线+生命周期 \| 前后 tree hash 等；3 生命周期事件 \| 违规=0 \| ...` | FRAG-A-04-ADP04 | H6 | 含 `skipped_unavailable` |
| F18 | `14_统一底座_验证与红队.md` | `§5.3` `A-ADP-04` 行（:354） | `\| \`A-ADP-04\` \| 零基线 + 生命周期 \| 运行前后 tree hash \| \`hash_before==hash_after\`；3 生命周期事件 \| ...` | FRAG-A-14-ADP04 | H6 | 含 `failed_nonblocking` |
| F19 | `05_双轨工程.md` | 头部（:1–:6 后） | `> **证据等级**：...`（:6） | FRAG-A-05-HEAD | H5 banner | 含“历史/被吸收” |
| F20 | `05_双轨工程.md` | `§A` 前（:25 前） | `## §A Track A（eureka 当前工程最低兜底）` | FRAG-A-05-A | H5 banner | §A 前含 banner |
| F21 | `05_双轨工程.md` | `§B` 前（:230 前） | `## §B Track B（eureka 最终北极星崔判官系统）` | FRAG-A-05-B | H5 banner | §B 前含 banner |
| F22 | `05_双轨工程.md` | :60 / :112 / :126 / :138 | 见 F22 表 | FRAG-A-05-LINES | H5 就地限定 | 每行含“历史设计” |
| F23 | `spec.md` | `§十六` 末（可选） | （§16.7 末） | FRAG-A-SPEC-OPT | 登记 Git 契约/测试 | 含 `_contract §15` |
| F24 | `checklist.md` | `§十` 末（可选） | （§10.8 末） | FRAG-A-CHECK-OPT | 登记 Git 契约/测试 | 含 `A-GIT-01..08` |
| F25 | `tasks.md` / `topology.md` | 文末（可选） | （文末） | FRAG-A-TASKS-OPT | 登记计划态 | 含 `[计划]` |

> **F23–F25 为可选登记**；若 GL 只做“活性 spec 最小修复”，可跳过，不构成 HARD 未修。

---

## F1 · `_contract §15` 全文（新节；GL 可直接合并）

> **插入位置**：`_contract.md` 文末（`§14.8` 之后）。**append-only**；不重开 §2/§4/§5/§11/§12/§13/§14。
> **标题**：`## §15 Git 适配器契约（cui.adapters.git/1.0.0 · append-only，2026-11-04）`

<!-- ===== BEGIN §15 全文（复制以下内容到 _contract 文末） ===== -->
## §15 Git 适配器契约（cui.adapters.git/1.0.0 · append-only，2026-11-04）

> **性质**：人类 2026-11-04 裁决「Git 6 HARD 全范围修完、不 Defer/Narrow」后的**活性契约**；对 §14.1/§14.2/§14.6 的补充，不重开既有裁决。
> **前提不变**：git 不参与 root 身份、不是 IDE 主源、不是 checkpoint 关键路径；`cui.adapters.git` 默认关闭、可选实现。
> **三值**：本节 = **未闭合 / 当前不可判定**；无实现、无实测；不得计入 FC24 证据。

### 15.1 定位与端口归属

- `cui.adapters.git` = **可选只读导出适配器**；协议 = `cui.adapters.git/1.0.0`（**适配器本地协议**，不是 core 协议）。
- `GitExportPort` = **适配器本地协作接口**（方法见 §15.2）；**不计入 core 13 端口**，不是第 14 个 core port；`cui.core` 不依赖它，`cui.ports` 不新增端口。
- 组合根 `cui.cli` / `cui.api` 可消费 `GitExportPort`；`cui.adapters.git` 不得反向 import `cui.core` 语义实现（仅可依赖 `cui.ports` 契约与标准库/宿主）。
- 默认关闭：`cui[git]` 只声明可选依赖；**安装 `cui[git]` ≠ 系统存在 `git` 二进制**；缺失时适配器 `unavailable`，核心不受影响。

### 15.2 协议版本与方法签名

**协议版本**：`cui.adapters.git/1.0.0`。删方法/改签名/改语义 = MAJOR；新增可选方法/字段 = MINOR；未知版本 → `CUI-E-108`。

```python
class GitExportPort(Protocol):
    def export(self, root_hash: str, scope: "GitExportScope",
               object_format: Literal["sha1", "sha256"], *,
               options: "ExportOptions | None" = None) -> "ExportResult": ...
    def root_to_git(self, root_hash: str, scope: "GitExportScope",
                    object_format: Literal["sha1", "sha256"], *,
                    options: "ExportOptions | None" = None) -> "ExportResult": ...
    def verify_export(self, export_ref: str) -> "VerifyReport": ...
    def list_exports(self, *, root_hash: str | None = None) -> list["ExportIndexRow"]: ...
    def gc_exports(self, *, older_than_s: int = 86400, dry_run: bool = True) -> "GcExportReport": ...
    def capabilities(self) -> "GitCapabilities": ...
```

- `root_to_git` = `export` 的**派生别名**；语义、确定性、丢失矩阵、错误码完全一致；返回 `authoritative=false`；**不构成第二真相源**；推荐不使用，仅为兼容历史命名。
- `export` 的输入 `root_hash` 必须是 CUI `global_root_hash`（64 hex SHA-256）；**不得**传 git tree OID。

**CLI（组合根）**：

```text
cui export-git --root <root_hash> --scope <path>... --object-format sha1|sha256 [--out <dir>] [--verify] [--capability <cap>]
cui root-to-git --root <root_hash> --scope <path>... --object-format sha1|sha256
cui show <root_hash>
```

- `cui show` 输出 CUI 清单/树（不是 git）；`cui export-git` 输出 `ExportResult`；`cui root-to-git` 输出派生结果并打印 `authoritative=false` 警告。

### 15.3 数据模型

```jsonc
// GitExportScope
{
  "paths": ["src/", "docs/a.md"],        // CUI canonical 相对路径；文件或目录前缀
  "mode": "explicit",                    // v1 只允许 explicit；不按 .gitignore 过滤
  "exclude_hard": [".git/**", "public/**", ".eureka/**", "**/*.pem", "**/id_rsa*", "**/.env*", "**/credentials*", "**/*.key"]
}

// ExportOptions
{
  "allow_linked_worktree": false,        // 默认 false → linked worktree undecidable
  "verify_after": true,                  // 导出后只读 fsck
  "max_files": 550000,
  "max_bytes": null,                     // 由环境配置；null = 使用默认
  "deadline_ms": 300000                  // 单次 export ≤300s；单次 git 调用 ≤120s
}

// ExportResult
{
  "git_tree_oid": "<40|64 hex|null>",    // 部分导出可为 null
  "git_object_format": "sha1|sha256",
  "loss_matrix": [ {"path":"...", "kind":"file|symlink|dir|unknown", "reason":"lfs_pointer|submodule_gitlink|empty_dir|mode_unsupported|nfd_collision|non_utf8|long_path|junction|deadline|budget|unsupported|alternative_store|shallow_missing|dirty_worktree|other", "disposition":"dropped|degraded|undecidable"} ],
  "export_schema_version": "cui.adapters.git/1.0.0",
  "export_ref": "<export_id>",
  "export_index_key": {"root_hash":"...", "scope_hash":"...", "object_format":"sha1|sha256", "export_schema_version":"cui.adapters.git/1.0.0"},
  "coverage": "complete|partial|undecidable",
  "authoritative": false,
  "warnings": ["..."]
}

// ExportIndexRow（派生索引；可重建）
{
  "export_id": "sha256(\"cui.git.export\\0\" || root_hash || scope_hash || object_format || export_schema_version)",
  "root_hash": "...", "scope_hash": "...",
  "object_format": "sha1|sha256",
  "export_schema_version": "cui.adapters.git/1.0.0",
  "git_tree_oid": "...|null",
  "exported_at": "RFC3339",
  "tool_version": "...",
  "loss_count": 0,
  "coverage": "complete|partial|undecidable",
  "status": "temp|verified|failed",
  "temp_dir_hint": "<relative; non-authoritative>"
}

// VerifyReport
{
  "ok": true, "fsck_exit": 0,
  "checked_tree_oid": "...",
  "git_object_format": "sha1|sha256",
  "missing_objects": [], "dangling_ignored": 0,
  "readonly": true
}

// GcExportReport
{ "dry_run": true, "candidates": ["<export_id>"], "deleted": [], "skipped": [] }

// GitCapabilities
{ "git_binary": "present|absent", "git_version": "...|null",
  "object_formats": ["sha1","sha256"], "plumbing": ["hash-object","mktree","update-index","write-tree","cat-file","ls-tree","fsck"],
  "linked_worktree": false, "lfs": false, "submodule": false }
```

**`scope_hash`** = `sha256(canonical(sorted(normalized paths) || exclude_policy_version))`；`exclude_policy_version` 是硬排除清单的版本号（清单变更 → 新版本 → 新 hash）。

**journal 导出事件**（审计）：

```jsonc
{
  "event": "git.export",
  "root": "<global_root_hash>",
  "git_tree_oid": "<...|null>",
  "git_object_format": "sha1|sha256",
  "scope_hash": "...",
  "export_schema_version": "cui.adapters.git/1.0.0",
  "cmd_digest": "sha256(normalized_cmd_args)[:32]",
  "exit_code": 0,
  "operator": "human|agent|system"
}
```

- **不记录**文件内容、绝对路径、密钥；路径只记 `path_hash`。

### 15.4 确定性、映射与可逆性

- **两套承诺**：`global_root_hash`（64 hex SHA-256、域分离 HAMT/Merkle，见 `11 §4.2`）与 git tree OID（SHA-1 40 / SHA-256 64、git 对象格式）是**不同 Merkle 承诺**；**禁止** `sha256(git_tree_oid)`、**禁止**仅凭 64 hex 判等、**禁止**把 git tree OID 当 `global_root_hash`。
- **唯一映射**：`export(root_hash, scope, object_format)` 从 CUI CAS 重物化 blob/tree 后 `write-tree`；同一输入必须同输出。
- **确定性条件**：CUI canonical path（UTF-8 NFC、`/`、保留大小写）；git tree 排序（目录按 `name/`）；mode 归一（100644/100755/120000）；内容为 CAS 原始字节；`--no-filters`；`core.autocrlf=false`；`core.quotePath=false`；`-z`/raw；固定 `object_format`；不写入时间/作者/commit。
- **可逆性边界**：`git_tree_oid → global_root_hash` 只能重新 ingest 回 CUI CAS 后重算；**当前不实现 import**，故不承诺 round-trip。仅当路径集/mode/kind/内容完整且无丢失维度时才可能相等；否则 `undecidable`。
- **不落权威表**：`export_index` 是**可重建派生索引**；键 `(root_hash, scope_hash, object_format, export_schema_version)`；`global_root_hash` 唯一权威；索引缺失/损坏 → 重新导出重建，**不得**用索引行反推 root。
- `git_tree_oid` **不入** `checkpoint_ref.root`、`ROOT`、rollback 依据、迁移主键。
- `root_format` 活性 = `{manifest-v0, hamt-merkle-v1}`；**保留值 `git-tree-oid` = never-produced**；迁移只走 `manifest-v0 → hamt-merkle-v1`；外部 git-tree 形态 → `CUI-E-915`（若兼旧 flat root → `CUI-E-911`）。

### 15.5 生命周期、并发与锁

状态机：`unavailable → ready → exporting → verified|degraded → closed`。

- `unavailable`：`git` 二进制缺失或版本不支持；`capabilities()` 返回 `git_binary=absent`；调用 `export` → `CUI-E-506`；核心不受影响。
- `ready`：探测到 `git` 与所需 plumbing；未开始导出。
- `exporting`：每个 `export_id` 独立临时目录 `<cui-data>/exports/<export_id>/`；`<export_id>/export.lock` 串行同一键；不同键可并行（受资源门约束）。
- `verified`：`verify_export` 通过（read-only `fsck`）。
- `degraded`：失败/超时/不支持面；保留 `ExportResult` + `loss_matrix`；不自动重试无限循环。
- `closed`：释放临时资源；临时仓按 `gc_exports` 清理。

**隔离目录**：`GIT_DIR=<export_id>/repo.git`；`GIT_WORK_TREE=<export_id>/work`（或 none）；`GIT_INDEX_FILE=<export_id>/index`。**不碰用户 `.git`/index/lock**。

**并发规则**：同 `export_id` 串行；不同 `export_id` 并行度受 `§4.15/§4.16` 资源门约束；不争用户 index；`GIT_OPTIONAL_LOCKS=0`。

### 15.6 安全硬化与互操作政策

**只 invoke plumbing**：`hash-object --no-filters`、`mktree`、`update-index --add --cacheinfo`、`write-tree`、`cat-file`、`ls-tree`、`fsck`（只读）。禁 `add -A`/`commit`/`checkout`/`restore`/`reset`/`clean`/`gc`/`prune`/`push`。

**执行级环境**：

```text
GIT_CONFIG_NOSYSTEM=1
GIT_CONFIG_GLOBAL=<空文件>
GIT_TERMINAL_PROMPT=0
GIT_ASKPASS=
GIT_OPTIONAL_LOCKS=0
GIT_DIR=<temp>/repo.git
GIT_WORK_TREE=<temp>/work
GIT_INDEX_FILE=<temp>/index
```

**执行级配置**：`core.hooksPath=<空目录>`、`core.fsmonitor=false`、`core.autocrlf=false`、`core.quotePath=false`、`core.longpaths` 显式、`core.symlinks` 显式、`protocol.*.allow=never`、`filter.*` 不定义、`alias.*` 不定义。拒绝环境覆盖；检测到注入/逃逸 → `CUI-E-916`。

**deadline/无窗**：单次 git 调用 ≤120s；单次 export ≤300s（≤5min）；无可见窗；超时杀进程树；失败不阻断 checkpoint（`CUI-E-504/506/914`）。

**互操作政策（CUI 为主、git 只读为辅）**：

- 主入口：`cui status` / `cui show <root>` / `cui rollback --dry-run|--apply` / `cui verify`；恢复一律 `cui rollback`。
- git 只读：仅在 `cui export-git` 的隔离临时仓内 `cat-file -t|-p`、`ls-tree -r`、`show <tree_oid>:<path>`、`fsck`。
- `git log` **不适用**（CUI checkpoint 无 commit；导出仓无 commit 历史）；`git restore` **不得作回滚**；`git reflog` 不作真相源。
- **禁止**：`reset --hard`、`clean -fdx`、`checkout .`、`restore .`、`push --force`、`add -A`、无确认 `gc/prune`、对用户仓 `gc/prune`。LLM 不得自由拼 git；如暴露工具，只给只读 allowlist schema。

### 15.7 capability / scope / audit

- **capability**：`export-git` 需**单次** capability，绑定 `{root, paths, ttl}`；过期/已用/越界 → `CUI-E-401/406`。
- **scope**：路径必须在 CUI scope 内且非保护面；**硬排除** `.git/**`、`public/**`、`.eureka/**`、密钥/凭据（`*.pem`/`id_rsa*`/`.env*`/`credentials*`/`*.key` 等，清单可配置）；越界 → `CUI-E-403`（scope_breach）/`CUI-E-404`（protected_path）。
- **audit**：落 journal 事件 `git.export`，字段见 §15.3；**不记录内容/绝对路径**；审计失败 → `partial`，不得 `complete`。
- **导入**：v1 **不实现 import/回写 worktree**；未来若启用，必须只写 CUI CAS、不写 worktree，并另行契约化。

### 15.8 错误码映射（新增 914/915/916；其余复用既有）

| 场景 | 码 |
|---|---|
| 参数/schema/版本无效 | `CUI-E-100` / `CUI-E-108` / `CUI-E-912` |
| CUI OID 长度/格式无效 | `CUI-E-109`（**注意**：git tree OID 不走此校验；40/64 hex 合法） |
| scope 越界 | `CUI-E-403` |
| 保护面/密钥 | `CUI-E-404` |
| capability 无效/过期/越界 | `CUI-E-401` / `CUI-E-406` |
| 磁盘/内存/队列/服务 | `CUI-E-208` / `CUI-E-500` / `CUI-E-501` / `CUI-E-505` / `CUI-E-506` |
| deadline | `CUI-E-504` |
| 对象格式/仓库能力/特性不支持 | **`CUI-E-914 git_export_unsupported`** |
| 外部/历史 root 呈 git-tree 形态、不可映射 | **`CUI-E-915 git_tree_root_undecidable`** |
| 硬化违规/不可信仓库 | **`CUI-E-916 git_export_hardening_abort`** |

> `914/915/916` 为 A 叶保留编号；GL 合并时若与 17/18 号修复冲突，优先保留本节定义并让冲突方换号（见 `16A §八`）。

### 15.9 兼容矩阵（三值；权威表 = `16A §三`，此处为契约摘要）

| 维度 | 判定 | 错误码/丢失项 |
|---|---|---|
| SHA-1 仓（40 hex） | 支持 | — |
| SHA-256 仓（64 hex） | 支持；禁止与 `global_root_hash` 判等 | — |
| bare / non-bare / worktree | 支持（只读） | — |
| linked worktree | 不可判定（默认） | `CUI-E-914` |
| submodule（gitlink） | 不可判定 | `loss: submodule_gitlink` |
| LFS | 不可判定（原始 pointer 可按文件导出；解析内容不承诺） | `loss: lfs_pointer` |
| `.gitignore`/ignored/untracked | 支持（CUI 树为准；禁 `add -A`） | — |
| packfile / loose | 支持 | — |
| `index.lock` | 支持（隔离 `GIT_INDEX_FILE`） | — |
| `gc` / `prune` | 拒绝（用户仓）；仅临时导出仓可清 | 策略拒绝 |
| reflog | 拒绝作真相源 | — |
| hooks / filters / aliases / fsmonitor | 拒绝执行 | `CUI-E-916`（若触发） |
| `GIT_DIR`/`GIT_WORK_TREE`/`GIT_INDEX_FILE` | 支持（隔离）；拒覆盖 | `CUI-E-916` |
| `GIT_CONFIG_SYSTEM`/`GLOBAL` | 拒绝读取 | — |
| `safe.directory` | 支持（隔离）/不可判定 | `CUI-E-914` |
| shallow / partial | 不可判定 | `CUI-E-914` |
| alternates / replace / grafts | 不可判定 | `CUI-E-914` |
| 空目录 | 不可判定 | `loss: empty_dir` |
| mode（exec/symlink/gitlink） | exec/symlink 支持；gitlink/特殊 不可判定 | `CUI-E-914` |
| 并发 / 多 worktree | 支持（只读隔离；不同 export_id 可并行） | — |
| CRLF/autocrlf/eol | 拒绝配置影响；原始字节支持 | `CUI-E-916`（配置注入） |
| quotePath | 拒绝（`-z`/raw） | — |
| precomposeunicode / NFD | 拒绝重写；NFD 不可判定 | `CUI-E-914` |
| ignorecase | 拒绝重写；碰撞 `CUI-E-106` | `CUI-E-106` |
| longpaths | 支持（可用时）/不可判定（不截断） | `CUI-E-111/112/914` |
| symlink / junction | symlink 支持；junction 不可判定 | `CUI-E-103/914` |
| UNC / ADS | 拒绝 | `CUI-E-104/105` |
| 路径排序 | 支持（git 规则，不影响 CUI root） | — |

> 完整 33 行（含行为/条件）见 `16A_Git兼容修复方案.md §三`。

### 15.10 性能与降级

- export **异步/离线**，**不进入 checkpoint 关键路径**。
- 单次 git 调用 deadline ≤120s；单次 export 总 deadline ≤300s；超时杀进程树。
- 预算：`MAX_EXPORT_FILES=550000`、`EXPORT_BATCH_FILES=10000`、`MAX_EXPORT_BYTES` 按环境；超限 → `partial` + `loss_matrix` + 原因。
- 内存目标 ≤256MB、硬 ≤1GB（`CUI-E-505`）；磁盘 `CUI-E-208/500`。
- 部分导出：`coverage=partial/undecidable`；`git_tree_oid` 可为 null；**不得**标 `complete`。
- 不承诺“与文件数无关”；复杂度 `O(N)` + git 对象库性能。

### 15.11 迁移与 root_format

- 旧 Track A 的 `root = git tree OID` = **设计文本，不是实际落盘数据**；实际落盘 = `manifest_oid`（CAS JSON）。
- 迁移只走 `manifest-v0 → hamt-merkle-v1`（M6）；`root_format` 增 `git-tree-oid` **保留值（never-produced）**。
- 外部/历史证据呈 git-tree 形态 → `CUI-E-915`；兼旧 flat root → `CUI-E-911`；**禁止**当 `global_root_hash` 迁移。
- 旧 `05_双轨工程.md`/`06 §A/§B` = 历史设计输入；活性以 `06 §U` + `11`/`12` 为准。

### 15.12 三值

- 本节 = **未闭合 / 当前不可判定**；无实现、无实测；`A-GIT-01..08` 全部 `[计划]`；不得计入 FC24 证据；不代 GN-004、不代人类 [V]。
<!-- ===== END §15 全文 ===== -->

---

## F2 · `_contract §14.1` 适配器表 + 活性协议表

**旧片段（引文）**：

```markdown
| 适配器 | `cui.adapters.opencode` / `cui.adapters.eurekaagent` / `cui.adapters.fs` / `cui.adapters.sqlite` / `cui.adapters.git`（可选） / `cui.adapters.memory` / `cui.adapters.test` / `cui.adapters.cluster`（可选集群协调；发行包别名 `cui[cluster]`） |
```

```markdown
| 活性协议 | `cui.core/1.0.0` / `cui.root/1.0.0` / `cui.signals/1.0.0` / `cui.timeline/1.0.0` / `cui.control/1.0.0` / `cui.adapters.opencode/1.0.0` / `cui.adapters.eurekaagent/1.0.0` / `cui.native/1.0.0` |
```

**新片段（完整可粘贴）**：

```markdown
| 适配器 | `cui.adapters.opencode` / `cui.adapters.eurekaagent` / `cui.adapters.fs` / `cui.adapters.sqlite` / `cui.adapters.git`（**可选；契约 = §15**） / `cui.adapters.memory` / `cui.adapters.test` / `cui.adapters.cluster`（可选集群协调；发行包别名 `cui[cluster]`） |
| 适配器本地接口 | `GitExportPort`（`cui.adapters.git` 本地协作接口；**不计入 core 13 端口**，不是第 14 个 core port） |
```

```markdown
| 活性协议 | `cui.core/1.0.0` / `cui.root/1.0.0` / `cui.signals/1.0.0` / `cui.timeline/1.0.0` / `cui.control/1.0.0` / `cui.adapters.opencode/1.0.0` / `cui.adapters.eurekaagent/1.0.0` / `cui.native/1.0.0` / `cui.adapters.git/1.0.0`（可选适配器协议；详见 §15） |
```

**理由**：H1 命名/端口归属；保留可选性。
**oracle**：`grep "GitExportPort"` ≥1；`grep "cui.adapters.git/1.0.0"` ≥1；`A-CORE-03` 仍 13。

---

## F3 · `_contract §14.5` 错误码增量

**旧片段（引文）**：

```markdown
- `CUI-E-9xx` 新增：`908 root_undecidable_shard` / `909 proof_undecidable_serialization` / `910 gc_undecidable_keep_set` / `911 migration_undecidable_flat_root` / `912 schema_version_unknown` / `913 hash_alg_unavailable`。
```

**新片段（完整可粘贴）**：

```markdown
- `CUI-E-9xx` 新增：`908 root_undecidable_shard` / `909 proof_undecidable_serialization` / `910 gc_undecidable_keep_set` / `911 migration_undecidable_flat_root` / `912 schema_version_unknown` / `913 hash_alg_unavailable`。
- `CUI-E-9xx` Git 适配器新增（A 叶保留）：`914 git_export_unsupported` / `915 git_tree_root_undecidable` / `916 git_export_hardening_abort`。
```

**理由**：H1/H2 新码；不重定义旧码。
**oracle**：`914/915/916` 各出现 ≥1；无与既有 900–913 重号。

---

## F4 · `_contract §13.2` 点名 `05`

**旧片段（引文）**：

```markdown
- **旧 `06 §A`（Track A）/ `§B`（Track B）**：降级为**历史设计输入/迁移参考**，不再是两个并行交付物；其能力由 `cui.core` + 两个适配器吸收。
```

**新片段（完整可粘贴）**：

```markdown
- **旧 `06 §A`（Track A）/ `§B`（Track B）**：降级为**历史设计输入/迁移参考**，不再是两个并行交付物；其能力由 `cui.core` + 两个适配器吸收。
- **旧 `05_双轨工程.md` §A/§B**：同为**历史设计输入**；其 `root = git tree OID` 与 git plumbing 段落 = 设计文本，不是实际落盘数据；活性以 `06 §U` + `11`/`12` 为准；迁移只走 `manifest-v0 → hamt-merkle-v1`；外部 git-tree 形态 → `CUI-E-915`（兼旧 flat root → `CUI-E-911`）。
```

**理由**：H5 明确点名 `05`，闭合“只点名 06”的缺口。
**oracle**：`_contract §13.2` 含 `05_双轨工程.md`。

---

## F5 · `11 §2.1` 目录树（git/ 行）

**旧片段（引文）**：

```text
    git/         __init__.py  plumbing.py          # 可选
```

**新片段（完整可粘贴）**：

```text
    git/         __init__.py  plumbing.py  export.py  index.py  fsck.py   # 可选；契约 = _contract §15
```

**理由**：H1 目录可施工化；`export.py`/`index.py`/`fsck.py` 对应 §15 方法。
**oracle**：`11 §2.1` 含 `export.py`/`index.py`/`fsck.py`。

---

## F6 · `11 §1.4` 追加“05 旧引文”

**旧片段**：§1.4 末（旧引文 4 之后，`---` 之前）。

**新片段（完整可粘贴，追加到 §1.4 末）**：

```markdown
> **旧引文 5（`05_双轨工程.md` 原文；历史引文，非活性）**：「`root`（git tree OID）」「`"root": "<git tree OID>"`」。
> **取代**：旧 Track A 的 `root = git tree OID` 是设计文本，不是实际落盘数据；实际落盘 = `manifest_oid`（CAS JSON）；活性 root = `cui.root/1.0.0` 的 `global_root_hash`。迁移只走 `manifest-v0 → hamt-merkle-v1`；外部 git-tree 形态 → `CUI-E-915`。
```

**理由**：H5 旧引文留痕（append-only，不静默删除）。
**oracle**：`11 §1.4` 含“05_双轨工程.md”与“旧引文 5”。

---

## F7 · `11 §4.14` 新节（root ↔ git tree OID）

**插入位置**：`11_统一底座_架构与存储.md` 的 `### 4.13 ...` 之后、`## 五、数据模型` 之前。
**旧片段**：（无 §4.14）
**新片段（完整可粘贴）**：

```markdown
### 4.14 root ↔ git tree OID（仅导出投影；append-only）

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

**理由**：H2 的权威落点；与 `_contract §15.4` 同源。
**oracle**：`11 §4.14` 存在；含“两套不同 Merkle 承诺”“never-produced”“CUI-E-915”；`12 §7` 含 `git-tree-oid`。

---

## F8 · `12 §4.2` 零基线行（H6）

**旧片段（引文）**：

```markdown
| 零基线 | `sha256_tree(opencode/)` 前后相等；`git status --porcelain` 为空或被显式排除；不改内核源码 |
```

**新片段（完整可粘贴）**：

```markdown
| 零基线 | **主判据**：`sha256_tree(opencode/)` 前后相等；不改内核源码。**可选辅助**：`git status --porcelain`（仅当 git 可用且为 git 仓库）。git 不可用/非 git 仓库/命令失败 → 不阻断，仅以 `sha256_tree` 判定，标 `partial` + 原因（`git_unavailable`/`not_a_repo`/`git_status_failed`）；禁止把辅助失败当 `complete` 或产品红 |
```

**理由**：H6 去除隐性 git 必需。
**oracle**：含“主判据”“不阻断”“partial”“产品红”；`A-ADP-04` 三态记录。

---

## F9 · `12 §6.2` `cui[git]` 行（H1）

**旧片段（引文）**：

```markdown
| `pip install cui[git]` | git 适配器可选依赖 | git 只读导出；不是核心必需 |
```

**新片段（完整可粘贴）**：

```markdown
| `pip install cui[git]` | git 适配器可选依赖（契约 = `_contract §15`） | 安装 ≠ 系统有 `git` 二进制；运行期探测；缺失时适配器 `unavailable`，核心不受影响；只读导出；不是核心必需 |
```

**理由**：H1 可选性/契约化；避免“安装即承诺”。
**oracle**：含 `_contract §15` 与“运行期探测”。

---

## F10 · `12 §6.3` 追加第 8–11 条（H3/H4）

**旧片段（引文）**：

```markdown
7. **不默认提权**：服务账户最小权限；不以管理员运行；不写系统目录。
```

**新片段（完整可粘贴；保留第 7 条，追加 8–11）**：

```markdown
7. **不默认提权**：服务账户最小权限；不以管理员运行；不写系统目录。
8. **git 子进程硬化（仅当启用 `export-git`）**：
   - 固定 `GIT_DIR`/`GIT_WORK_TREE`/`GIT_INDEX_FILE` 到隔离临时目录；拒绝环境覆盖。
   - 置 `GIT_CONFIG_NOSYSTEM=1`、`GIT_CONFIG_GLOBAL=<空文件>`、`GIT_TERMINAL_PROMPT=0`、`GIT_ASKPASS=`、`GIT_OPTIONAL_LOCKS=0`；
     `core.hooksPath=<空目录>`、`core.fsmonitor=false`、`core.autocrlf=false`、`core.quotePath=false`、`core.longpaths`/`core.symlinks` 显式、`protocol.*.allow=never`；不定义 `filter.*`/`alias.*`。
   - 只 invoke plumbing：`hash-object --no-filters` / `mktree` / `update-index --add --cacheinfo` / `write-tree` / `cat-file` / `ls-tree` / `fsck`（只读）；
     禁 `add -A` / `commit` / `checkout` / `restore` / `reset` / `clean` / `gc` / `prune` / `push`。
   - 每次调用带 deadline（单批 ≤120s，单次 ≤5min）+ 无可见窗 + 超时杀进程 + `CUI-E-504`。
   - 导出仓为隔离临时仓；不碰用户 `.git`/index/lock；失败不阻断 checkpoint，标 `partial/undecidable`；检测到注入/逃逸 → `CUI-E-916`。
9. **export capability / scope / audit**：
   - `export-git` 需**单次** capability，绑定 `{root, paths, ttl}`；过期/已用/越界 → `CUI-E-401/406`。
   - 路径必须在 CUI scope 内且非保护面；**硬排除** `.git/**`、`public/**`、`.eureka/**`、密钥/凭据（`*.pem`/`id_rsa*`/`.env*`/`credentials*`/`*.key` 等，清单可配置）；越界 → `CUI-E-403` / `CUI-E-404`。
   - 审计事件落 journal：`{root, git_tree_oid?, git_object_format, scope_hash, export_schema_version, cmd_digest, exit_code, operator}`；**不记录文件内容、不记录绝对路径**（路径只记 `path_hash`）；审计失败 → `partial`。
10. **不支持面**：LFS/submodule/空目录/mode 非 exec/gitlink/NFD/大小写碰撞/超长路径/非 UTF-8/linked worktree/shallow/partial/alternates → `undecidable` + `loss_matrix`；禁止静默丢弃或伪造 `complete`；错误码 `CUI-E-914`。
11. **人类/LLM 互操作政策（CUI 为主、git 只读为辅）**：
    - 主入口：`cui status` / `cui show <root>` / `cui rollback --dry-run|--apply` / `cui verify`；恢复一律走 `cui rollback`。
    - git 只读辅助：仅在 `cui export-git` 的隔离临时仓内使用 `git cat-file -t|-p`、`git ls-tree -r`、`git show <tree_oid>:<path>`、`git fsck`（只读）。
    - `git log` **不适用**于 CUI checkpoint（CUI 不按动作建 commit；导出仓无 commit 历史）；`git restore` 写 worktree，**不得作回滚**；`git reflog` 不作真相源。
    - **禁止**：`reset --hard`、`clean -fdx`、`checkout .`、`restore .`、`push --force`、`add -A`、无确认 `gc/prune`、对用户仓 `gc/prune`。LLM 不得自由拼 git；如暴露工具，只给只读 allowlist schema。
```

**理由**：H3 互操作/禁令 + H4 capability/scope/audit + H1 硬化。
**oracle**：含 8–11 条；`hooks_exec==0`；审计字段齐；破坏性命令 `executed==0`。

---

## F11 · `12 §7.7` M6 行（H2/H5）

**旧片段（引文）**：

```markdown
| M6 | **root 格式** | 平铺 manifest vs HAMT Merkle | `checkpoint.root_format ∈ {manifest-v0, hamt-merkle-v1}`；新写 `hamt-merkle-v1`；`root` 只在同格式内比较；`manifest_oid` 指向格式描述；`checkpoint_ref` 载荷不变 |
```

**新片段（完整可粘贴）**：

```markdown
| M6 | **root 格式** | 平铺 manifest vs HAMT Merkle | `checkpoint.root_format ∈ {manifest-v0, hamt-merkle-v1}`；**保留值 `git-tree-oid` = never-produced**（仅识别外部/历史文本，不写新记录）；新写 `hamt-merkle-v1`；`root` 只在同格式内比较；`manifest_oid` 指向格式描述；`checkpoint_ref` 载荷不变；外部 git-tree 形态 → `CUI-E-915`（兼旧 flat root → `CUI-E-911`） |
```

**理由**：H2 迁移口径 + `root_format` 保留值。
**oracle**：含 `git-tree-oid`/`CUI-E-915`。

---

## F12 · `06 §U.1` 点名 `05`（H5）

**旧片段（引文）**：

```markdown
- **取代**：`06 §A.4.2` 的 git tree OID root 后端、`track_b/tree.py` 的旧 16 路/8 层 HAMT（历史；活性 = `FANOUT=32`/`MAX_DEPTH=13`/`BUCKET_MAX=64`）、`track_a/runtime.py` 的 flat manifest root。旧 `trackA`/`djct`/`tree` 只读。
```

**新片段（完整可粘贴）**：

```markdown
- **取代**：`06 §A.4.2` 的 git tree OID root 后端、`track_b/tree.py` 的旧 16 路/8 层 HAMT（历史；活性 = `FANOUT=32`/`MAX_DEPTH=13`/`BUCKET_MAX=64`）、`track_a/runtime.py` 的 flat manifest root。旧 `trackA`/`djct`/`tree` 只读。
- **历史残留收口**：旧 `05_双轨工程.md` 的 `root = git tree OID` 是**设计文本，不是实际落盘数据**；实际落盘 = `manifest_oid`（CAS JSON）。迁移只走 `manifest-v0 → hamt-merkle-v1`；外部 git-tree 形态 → `CUI-E-915`。不得据此实现 git tree OID root。
```

**理由**：H5 点名 `05` + 写死实际落盘。
**oracle**：含 `05_双轨工程.md` 与“manifest_oid”。

---

## F13 · `06 §U.15` 追加 git 适配器条目（H1/H3/H4）

**旧片段（引文）**：

```markdown
- **可选依赖**：`pip install cui` = 纯 Python；`cui[native]`/`cui[git]`/`cui[zstd]`/`cui[cluster]` 可选；核心只依赖标准库。
```

**新片段（完整可粘贴；保留原三条，追加 git 条目）**：

```markdown
- **可选依赖**：`pip install cui` = 纯 Python；`cui[native]`/`cui[git]`/`cui[zstd]`/`cui[cluster]` 可选；核心只依赖标准库。
- **git 适配器（可选只读导出）**：契约 = `_contract §15`；协议 `cui.adapters.git/1.0.0`；`GitExportPort` **不计入 core 13 端口**；默认关闭；安装 `cui[git]` ≠ 有 `git` 二进制。CLI = `cui export-git` / `cui root-to-git` / `cui show <root>`。
- **root 权威**：`global_root_hash` 唯一权威；`git_tree_oid` 不入 `checkpoint_ref`/`ROOT`/rollback/迁移主键；`root_format` 保留 `git-tree-oid` = never-produced。
- **互操作**：CUI CLI 为主；git 仅只读（`cat-file`/`ls-tree`/`show`/`fsck`）且在 `cui export-git` 隔离临时仓内；`git log` 不适用；`git restore` 不得作回滚；破坏性命令禁令见 `12 §6.3` 第 11 条。
```

**理由**：H1/H3/H4 在施工正本 `06 §U` 有落点（16 号指出 `06 §U` 完全无 git 条目）。
**oracle**：`06 §U.15` 含 `_contract §15`、`GitExportPort`、`git log` 不适用。

---

## F14 · `06 §A` 节头 banner（H5）

**旧片段（引文）**：

```markdown
## §A Track A 深规格（eureka 当前工程最低兜底）
```

**新片段（完整可粘贴）**：

```markdown
## §A Track A 深规格（eureka 当前工程最低兜底）

> 🕰️ **历史/被吸收（2026-11-04）**：本节为 Track A 历史设计输入；活性施工语义 = `§U` + `11`/`12`。`root = git tree OID` 是历史设计文本；实际旧数据 = `manifest_oid`（CAS JSON）；迁移只走 `manifest-v0 → hamt-merkle-v1`；外部 git-tree 形态 → `CUI-E-915`。不得据此实现 git tree OID root。
```

**理由**：H5 减少“只读 §A 误实现”。
**oracle**：`06 §A` 节头下 200 字符内含“历史/被吸收”。

---

## F15 · `06 §A.3` 更正 banner（H6）

**插入位置**：`### A.3 存储布局（Track A 实现）` 之后。
**旧片段**：

```markdown
### A.3 存储布局（Track A 实现）
```

**新片段（完整可粘贴）**：

```markdown
### A.3 存储布局（Track A 实现）

> ✏️ **更正（2026-11-04，GIT-H6）**：本节历史判据中的 `git status --porcelain` 已被 `12 §4.2` 取代——零基线**主判据 = `sha256_tree`**；git status 仅可选辅助；git 不可用/非仓库/失败不阻断，标 `partial`。本节其余历史语义保留为演进参照。
```

**理由**：H6 在历史节留更正 banner（不改历史原文断言）。
**oracle**：`06 §A.3` 含“sha256_tree 主判据”。

---

## F16 · `13 §2` 互操作政策块（H3）

**旧片段（引文）**：

```markdown
**“不做 git diff”的硬边界**：`cui.timeline/1.0.0` 的任何结果**不得**由 `git diff` / `git log` 产生；`root` 采用 `cui.core.root` 的 64 hex 分层 Merkle 根（§13.2），不是 git tree OID。git 仅可作为**可选导出适配器**（`cui export-git`）出现在非 IDE 路径。
```

**新片段（完整可粘贴；保留原文，追加政策）**：

```markdown
**“不做 git diff”的硬边界**：`cui.timeline/1.0.0` 的任何结果**不得**由 `git diff` / `git log` 产生；`root` 采用 `cui.core.root` 的 64 hex 分层 Merkle 根（§13.2），不是 git tree OID。git 仅可作为**可选导出适配器**（`cui export-git`）出现在非 IDE 路径。

- **人类/LLM 互操作政策**：CUI CLI（`cui status`/`show`/`rollback --dry-run`/`verify`）为主；git 只读检查（`git cat-file -t|-p`、`git ls-tree`、`git show`、`git fsck`）为辅，且仅在 `cui export-git` 生成的隔离临时仓内；`git log` **不适用**于 CUI checkpoint（无 commit）；`git restore` 写 worktree，**不得作回滚**；回滚一律走 `cui rollback`（守卫 + expected post-image + 审计）。LLM 不得自由拼 git；如暴露工具，只给只读 allowlist schema。
- **破坏性命令禁令**：`reset --hard`/`clean -fdx`/`checkout .`/`restore .`/`push --force`/`add -A`/无确认 `gc/prune`/对用户仓 `gc/prune` 一律禁止。
```

**理由**：H3 在 IDE 时间线硬边界后落互操作政策。
**oracle**：`13 §2` 含“git log 不适用”“不得作回滚”“破坏性命令禁令”。

---

## F17 · `04 §10.1.3` `A-ADP-04` 行（H6）

**旧片段（引文）**：

```markdown
| `A-ADP-04` | 零基线+生命周期 | 前后 tree hash 等；3 生命周期事件 | 违规=0 | `evidence/A-ADP-04/baseline.json` |
```

**新片段（完整可粘贴）**：

```markdown
| `A-ADP-04` | 零基线+生命周期 | **`sha256_tree` 前后相等（主判据）**；`git status --porcelain` 可选辅助；3 生命周期事件 | `hash_change==0`；`git_aux∈{ok,skipped_unavailable,skipped_not_repo,failed_nonblocking}`；`product_red_from_git_aux==0` | `evidence/A-ADP-04/baseline.json` |
```

**理由**：H6 判据去隐性 git；与 `12 §4.2` 一致。
**oracle**：含 `skipped_unavailable`/`failed_nonblocking`。

---

## F18 · `14 §5.3` `A-ADP-04` 行（H6）

**旧片段（引文）**：

```markdown
| `A-ADP-04` | 零基线 + 生命周期 | 运行前后 tree hash | `hash_before==hash_after`；3 生命周期事件 | 违规=0 | `evidence/A-ADP-04/baseline.json` |
```

**新片段（完整可粘贴）**：

```markdown
| `A-ADP-04` | 零基线 + 生命周期 | **`sha256_tree` 前后相等（主判据）**；`git status --porcelain` 可选辅助；3 生命周期事件 | `hash_before==hash_after`；`git_aux∈{ok,skipped_unavailable,skipped_not_repo,failed_nonblocking}`；`product_red_from_git_aux==0` | `evidence/A-ADP-04/baseline.json` |
```

**理由**：H6 与 `04 §10.1.3` 同步。
**oracle**：含 `git_aux` 三态。

---

## F19 · `05` 头部 banner（H5）

**插入位置**：`05_双轨工程.md` 第 6 行（`> **证据等级**...`）之后、`---` 之前。

**新片段（完整可粘贴）**：

```markdown
> 🕰️ **历史/被吸收（2026-11-04，F38 细化轮）**：本文件是**规划阶段 M2 的历史设计输入**，不是活性施工正本。活性语义 = `06 §U` + `11`/`12`/`13`；`_contract §13.2`/`§15` 为准。**旧 Track A 的 `root = git tree OID` 是设计文本，不是实际落盘数据；实际落盘 = `manifest_oid`（CAS JSON）。迁移只走 `manifest-v0 → hamt-merkle-v1`（M6）；外部 git-tree 形态 → `CUI-E-915`。不得据此实现 git tree OID root。**
```

**理由**：H5 文件头标历史。
**oracle**：`05` 头部含“历史/被吸收”与“manifest_oid”。

---

## F20 · `05` §A 前 banner（H5）

**插入位置**：`## §A Track A（eureka 当前工程最低兜底）` 之前。

**新片段（完整可粘贴）**：

```markdown
> 🕰️ **历史 banner**：以下 §A 为历史设计输入，已被 `cui.core` + 双适配吸收；活性以 `06 §U` + `11`/`12` 为准。文中 `root = git tree OID` 一律按历史设计文本理解，不是落盘数据。
```

**理由**：H5 §A 前 banner。
**oracle**：§A 前含“历史 banner”。

---

## F21 · `05` §B 前 banner（H5）

**插入位置**：`## §B Track B（eureka 最终北极星崔判官系统）` 之前。

**新片段（完整可粘贴）**：

```markdown
> 🕰️ **历史 banner**：以下 §B 为历史设计输入，已被 `cui.core` + 双适配吸收；活性以 `06 §U` + `11`/`12` 为准。文中 `root = git tree OID` 一律按历史设计文本理解，不是落盘数据。
```

**理由**：H5 §B 前 banner。
**oracle**：§B 前含“历史 banner”。

---

## F22 · `05` 四处就地限定（H5）

| 行 | 旧片段（引文） | 新片段（完整可粘贴） |
|---|---|---|
| :60 | `root（git tree OID）` | `root（历史设计：git tree OID；实际落盘 = manifest_oid / hamt-merkle-v1 root_hash）` |
| :112 | `"root": "<git tree OID>",` | `"root": "<历史设计：git tree OID；实际 = global_root_hash(64hex) / manifest_oid>",` |
| :126 | `"from_root": "<tree OID>",` | `"from_root": "<历史设计：tree OID；活性 = root_hash>",` |
| :138 | `"root": "<tree OID>",` | `"root": "<历史设计：tree OID；活性 = root_hash>",` |

**理由**：H5 保留原文 + 就地限定，避免“读 05 即实现 git tree OID root”。
**oracle**：`grep -n "git tree OID\|tree OID" 05` 每行 200 字符内含“历史”或“实际”。

---

## F23 · `spec.md §十六` 可选登记（追加到 §16.7 末）

```markdown
> **Git 适配器登记（2026-11-04，A 叶）**：`cui.adapters.git` 契约 = `_contract §15`（协议 `cui.adapters.git/1.0.0`；`GitExportPort` 不计入 core 13 端口）；root 权威仍 = `global_root_hash`；`git_tree_oid` 仅导出派生；A-GIT-01..08 为 `[计划]` 测试，未实测。三值 = 未闭合 / 当前不可判定。
```

**oracle**：`spec §十六` 含 `_contract §15` 与 `A-GIT-01..08`。

---

## F24 · `checklist.md §十` 可选登记（追加到 §10.8 末）

```markdown
### 10.9 Git 适配器（v3 追加，2026-11-04）

| 项 | 判据 | 三值 | 证据 |
|---|---|---|---|
| Git 契约 | `_contract §15` 存在；`GitExportPort` 不计入 13 端口；`git_tree_oid` 不入 root | **未闭合** | `evidence/A-GIT-01/contract.json` |
| Git 测试 | `A-GIT-01..08` 设计齐；全部 `[计划]`；未实测不当通过 | **未闭合** | `16A §六` |

> 未实测 ⇒ `当前不可判定`；不得把“方案齐备”写成“已通过”。
```

**oracle**：§10.9 存在；含 8 案。

---

## F25 · `tasks.md` / `topology.md` 可选登记（追加到文末）

```markdown
## Git 适配器修复（A 叶 · 计划态，2026-11-04）

- 交付：`16A_Git兼容修复方案.md` + `_refine_fragments/A_git_fix.md`。
- 待 GL 合并：`_contract §15` + `11 §4.14` + `12 §4.2/§6.2/§6.3/§7` + `06 §U.1/§U.15/§A/§A.3` + `13 §2` + `04 §10.1.3` + `14 §5.3` + `05`。
- 测试：`A-GIT-01..08` = `[计划]`；未实测。
- 三值：未闭合 / 当前不可判定。
```

**oracle**：文末含 `A-GIT-01..08` 与 `[计划]`。

---

## 附：合并后静态自检清单（GL 用）

- [ ] `_contract §15` 存在，含 15.1–15.12。
- [ ] `GitExportPort` 出现，且 `A-CORE-03` 仍为 13 端口。
- [ ] `cui.adapters.git/1.0.0` 出现 ≥1。
- [ ] `global_root_hash` 与 git tree OID 的“两套承诺/不可互推/禁止 64 hex 判等”表述存在。
- [ ] `git_tree_oid` **未**出现于 `checkpoint_ref`/`ROOT`/rollback 依据。
- [ ] `root_format` 含 `git-tree-oid`（never-produced）与 `CUI-E-915`。
- [ ] `12 §6.3` 含 8–11 条；`06 §U.15` 含 git 条目；`13 §2` 含互操作政策。
- [ ] `05` 头部/§A/§B banner 齐；四处就地限定齐。
- [ ] `12 §4.2`、`04 §10.1.3`、`14 §5.3` 的零基线判据均以 `sha256_tree` 为主。
- [ ] `914/915/916` 无与既有 900–913 重号；与 17 号算法叶的号段无冲突（如有，按 `16A §八` 处理）。
- [ ] 全部 `A-GIT` 标 `[计划]`；无“已通过/已闭合”字样。

---

> **本文件状态**：patch 清单完成；**未闭合 / 当前不可判定**；不代 GN-004、不代人类 [V]、不宣称 V1.1。
