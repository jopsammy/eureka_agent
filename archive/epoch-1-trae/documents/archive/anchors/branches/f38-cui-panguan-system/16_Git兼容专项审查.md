# 16 · Git 兼容专项审查（F38 · 统一底座 + 双适配）

> **审查定位**：F38 细化轮**专项审查件**（只读 + 只写本文件）。审查对象不是“git 好不好”，而是：在“自建统一底座 `cui.core` + 双适配、git 退为可选适配器”的现行裁决下，**git 相关兼容问题是否被活性 spec 覆盖到位**。
> **审查者**：general（专项审查叶）。
> **日期**：2026-11-04。
> **三值状态**：**未闭合 / 当前不可判定**。本文件不代 GN-004 T1'、不代人类 [V]、不宣称任何 FC 闭合。
> **写面**：仅本文件。未改其他 spec 文件、`modules/**`、`test_reports/**`、`opencode/**`、`public/**`、`.eureka/**`、`.trae/documents/**`。
> **纪律**：不调用 `question`；不 spawn 长进程；无可见窗；单次 ≤5min。

---

## 〇、结论摘要（先给答案）

**方向正确，但“兼容到位”只到一半。**

- **已经到位的部分（应保留）**：git 不是 root 身份；IDE diff 数据源是 CUI 时间线、**不做 git diff**；`cui.adapters.git` 标注为可选；安全默认已写“不执行 hooks/filters、路径校验、capability、审计、不默认联网/删除/提权”；`cui[git]` 为可选 extra；`cui.trackA`/`cui.djct`/`cui.tree` 只读兼容。
- **没有到位的部分（本次核心发现）**：
  1. **有名字、无契约**：`cui.adapters.git` 在活性 spec 中只有“（可选）”“`export-git`/只读互操作”一两句；没有职责、签名、输入输出、错误码、生命周期、端口、CLI 定义。`cui root-to-git` 在活性 spec 中**完全不存在**（只在历史决策文档里）。
  2. **root ↔ git tree OID 映射未定义**：`global_root_hash` 是 64 hex SHA-256、domain-separated HAMT/Merkle 根；git tree OID 是 SHA-1 40 hex 或 SHA-256 64 hex、git 对象格式。二者**不是同一哈希**，不能靠长度或简单换算法映射；活性 spec 未给映射、可逆性、审计、是否落表。
  3. **破坏性 git 命令禁令不在活性 spec**：`reset --hard`/`clean -fdx`/`checkout .`/`push --force` 等禁令只出现在历史决策文档 `20261103_模块14_WP2_root后端决策说明.md §14.3`；活性 `12 §6.3`/`06 §U.15` 未承接。
  4. **`05_双轨工程.md` 有活性残留**：其 §A 仍写 `root = git tree OID`（`05:60/112/126/138`），文件头**未标历史/被吸收**；`_contract §13.2` 只点名 `06 §A/§B`，未点名 `05`。实现者读 `05` 可能直接实现 git tree OID root。
  5. **零基线判据隐含 git 依赖**：`adapters.opencode` 的零基线用 `git status --porcelain` 作为 oracle（`12:490`，`06 §A-3`），但未写“git 不可用/非 git 仓库时如何降级”；这是**活性判据里的隐性 git 必需**，正是“可选依赖变隐性必需”的实例。
- **需求正当性结论**：**Defer（主）/ Narrow（次）**。当前没有具体消费者；建议把 `cui.adapters.git` 明确为“保留名，v1 不实现、不在 FC19–FC26 范围”，并把 `cui[git]` 降为空占位或不列出；若未来启用，**Narrow 到只读 export**（不做 import/回写/`root-to-git` 身份）。

---

## 一、审查范围与证据基线

### 1.1 读过的活性面

| 面 | 文件 | 本次核对点 |
|---|---|---|
| 裁决/术语 | `_contract.md` §13/§14 | `cui.adapters.git` 命名、FC24 可选依赖、IDE 不做 git diff、迁移纪律 |
| 架构/存储 | `11_统一底座_架构与存储.md` | root 字段、`global_root_hash`、`git` 目录、`export-git` 提及、路径规范化 |
| 运行时/适配 | `12_统一底座_运行时与适配器.md` | `cui[git]`、安全默认、hooks/filters、capability/审计、迁移 M6 |
| IDE 时间线 | `13_统一底座_IDE时间线.md` | “不做 git diff”硬边界、`export-git` 仅可选 |
| 验证/红队 | `14_统一底座_验证与红队.md` | 可选依赖测试、`git_calls==0` |
| 施工正本 | `06_工程规格.md` §U | `§U.1` 取代 git tree OID、`§U.15` 可选依赖 |
| 测试 | `04_测试与红队.md` §10 | `A-OSS-02/03`、`A-IDE-04` |
| 四件套 | `spec.md §十六`、`topology.md §十七`、`tasks.md §九`、`checklist.md §十` | 活性语义是否覆盖 git |
| 历史输入 | `05_双轨工程.md`、`06 §A/§B`、`20261103_模块14_WP2_root后端决策说明.md §14/§17/§20/§21` | 是否有活性残留 |
| 真实基线 | `cherry-studio-v1.9/src/main/services/idepanel/sessionBaseline.ts`、`modules/模块8_IDE协同面/src/IdeDiffView.tsx` | 确认 IDE diff 不是 git |

### 1.2 关键证据（逐条可复核）

- `sessionBaseline.ts:8` 源码头注：“**不假设工作区有 git（哈希清单自造，工作区无关）**”；`sessionBaseline.ts:68/81/97/98` 常量 2MiB / 2000 文件 / 256KB / 32MB。
- `IdeDiffView.tsx:29-30` 输入 `original: string` / `modified: string`；`IdeDiffView.tsx:124` `monaco.editor.createDiffEditor`；无 git 调用。
- `track_a/tree.py:10` `def manifest_oid(cas, index)`；`track_a/runtime.py:419` `manifest_oid=self.parent_root`；`evidence/` 无 `tree_oid`/`git_tree` 字段（grep 0 命中）。**实际 WP2 落盘是 flat manifest + CAS，不是 git tree OID。**
- `05_双轨工程.md:60` “root（git tree OID）”；`:112` `"root": "<git tree OID>"`；`:126` `from_root: "<tree OID>"`；`:138` `"root": "<tree OID>"`；文件头 `:1-6` 未标历史。
- `_contract.md:390` 适配器列表含 `cui.adapters.git`（可选）；`:411` FC24 可选依赖含 `cui[git]`；`:445` IDE “不做 git diff”；`:446` 安全默认“不执行 hooks/filters…”。
- `11:19` 适配器列表；`:69` 旧引文“`git` 仅保留为可选互操作适配器 `cui.adapters.git`（`cui export-git`）”；`:387` `global_root_hash` bytes32；`:392` `RootRef.root_oid`；`:1279` `cui.adapters.git` “`export-git`/只读互操作 / 不参与 root 身份 / 禁用 hooks/filters”。
- `12:672` `pip install cui[git]`；`:715` “git 对象库 | 关闭 | `git` | git 适配器不可用；核心不受影响”；`:722` 只用 plumbing、禁 `core.hooksPath`/`filter.*`/`core.fsmonitor`/别名；`:724-725` capability + 审计清单（**清单不含 export**）。
- `13:20` “git diff / git commit per action：不做”；`:108` “`cui.timeline` 不得由 `git diff`/`git log` 产生；root 是 64 hex 分层 Merkle，不是 git tree OID；git 仅可选导出（`cui export-git`）”。
- `04:607` `A-IDE-04` `git_calls==0`；`:617` `A-OSS-02` 可选依赖；`:618` `A-OSS-03` `hooks_exec==0`。
- `06:2497` §U 为活性施工正本，`§A/§B` 为历史；`:2504` 取代 `06 §A.4.2` 的 git tree OID root；`:2752-2753` 可选依赖 + 安全默认。
- 历史决策文档：`20261103_...:490-491` 建议 `cui export-git` / `cui root-to-git`；`:503` 破坏性命令禁令；`:509-511` 人类/LLM 互操作；`:610-613` B2 映射；`:626-627` A/A+/B/B2 对比。

---

## 二、十问逐条结论（结论 + 证据 + 严重级）

### Q1 适配器定义：有职责/签名/输入输出/错误码/生命周期吗？

**结论：没有。只有“可选”和一两句边界，属于“有名字、无契约”。`cui export-git` 无可施工定义；`cui root-to-git` 在活性 spec 中不存在。严重级 = HARD（若保留为交付项）/ 可随 Defer 降为 N/A。**

证据：

- `_contract.md:390` 只列名：`cui.adapters.git`（可选）；`_contract.md:411` FC24 只把 `cui[git]` 当可选依赖，没有方法/签名。
- `11:1279` 只有一行：“`export-git`/只读互操作 / 不参与 root 身份 / 禁用 hooks/filters”。
- `12:672` 只有“git 适配器可选依赖”；`12:715` 只有“git 对象库默认关闭”。
- `13:20/108` 只出现 `cui export-git` 作为“可选导出”的名字，无参数/返回/错误码。
- `06 §U`（施工正本）**完全没有** git 适配器条目；`06 §U.15` 只有 `cui[git]` 可选依赖一行。
- `cui root-to-git`：活性 spec 全目录 grep **0 命中**；只出现在历史决策文档 `20261103_...:491/511`。

缺失的具体项：端口（是否实现 `CasPort`/`StoragePort`/独立 `GitPort`）、方法签名（export? verify? list?）、输入（root/scope/object_format/target_dir）、输出（tree_oid/object_format/loss_matrix）、错误码（无 git 专用码；现有 5xx/9xx 未映射）、生命周期（随 checkpoint 自动？手动？sidecar？）、并发/锁、审计事件、capability、测试用例。

**最小修复**：在 `_contract §14.1` 把 `cui.adapters.git` 标为“**保留名，v1 不实现，不在 FC19–FC26/WP7–WP13 范围**”；从 FC24 的“可选依赖交付项”里移除 `cui[git]`（或标“空占位，无依赖”）；删除/保留 `cui root-to-git` 二选一并写明；在 `12 §6.3` 保留“若未来启用只读 export”的硬化条款。若人类要求现在就保留可施工性，则补 §六 的最小契约（含 `export-git` 签名与 `A-GIT-01..05`）。

---

### Q2 root 映射：`global_root_hash` 与 git tree OID 如何映射/导出？

**结论：活性 spec 未定义，且技术上不能靠哈希变换直接映射；只能“重物化 + 重哈希”。若保留 git 适配器，这是 HARD；若 Defer，则此项应明确写“不实现、不落表”。**

证据：

- `11:387` `global_root_hash` = bytes32（`H_root`，64 hex SHA-256）；`11:392` `RootRef = {root_hash, root_oid, …}`；`11:809` 同义；`14:82-84` 断言 `global_root_hash` 匹配 `^[0-9a-f]{64}$`。
- CUI root 是 domain-separated 6 域哈希 + canonical CBOR + HAMT/shard Merkle（`11:397/440/442`）；git tree 哈希包含 git 自己的对象头、mode、排序规则（目录按 `name/` 比较）。
- 活性 spec 无 `git_object_format`、无 `git_tree_oid`、无 `root → git_tree_oid` 表；`12:877` M6 的 `root_format ∈ {manifest-v0, hamt-merkle-v1}` **没有 git-tree 值**。
- 历史 B2 方案（`20261103_...:610-613`）曾提出 `root = sha256("git-tree:" + git_tree_oid)` wrapper + `cui root-to-git` 映射；该方案**未进入活性 spec**。

技术结论：

- **不可直接映射**：同一内容在 CUI 与 git 下得到的是两套不同 Merkle 承诺；`sha256(git_tree_oid)` 也不是 CUI `global_root_hash`。
- **只能投影**：`export-git(root, scope, object_format) → {git_tree_oid, loss_matrix}`；同一输入必须同输出（确定性），但依赖固定 `core.autocrlf=false`、`--no-filters`、`core.quotePath=false`/`-z`、mode 归一、路径排序、对象格式。
- **可逆性有限**：`git_tree_oid → global_root_hash` 需要把 tree 重新 ingest 回 CUI；LFS/submodule/空目录/mode（除 exec）/symlink 目标/非 UTF-8 路径/超长路径等维度会丢失 → 必须 `undecidable` 并列出丢失项，不能声称 round-trip 相等。
- **是否落表**：**不建议持久化独立 `root → git_tree_oid` 权威表**。推荐：journal 记导出行 `{root, git_tree_oid?, git_object_format, scope_hash, export_schema_version, cmd_digest, exit_code}`；如需缓存，只做**可重建派生索引**，键含 `(root_hash, scope_hash, object_format, export_schema_version)`，`global_root_hash` 始终唯一权威。迁移/回滚只用 `root_hash`；git tree OID 只用于人类只读检查。
- **审计**：导出后可在导出仓跑 `git fsck`/`git ls-tree` 做只读核对；但**不得**用 git 作为 CUI 的真相源，也不得用 `git log` 代替 CUI journal。

---

### Q3 互操作：人类/LLM 能否用 git 检查 CUI checkpoint？是否明确“CUI 为主、git 只读”？是否禁破坏性命令？

**结论：活性 spec 未明确；且存在一个常见误解需要纠正——`git log` 不适用于 CUI checkpoint（没有 commit）。严重级 = HARD（安全边界缺失）。**

逐项：

| 操作 | 能否用于 CUI checkpoint | 说明 |
|---|---|---|
| `git cat-file -t/-p <tree_oid>` | ✅ 可以（**先 `cui export-git`**，在导出仓） | 只能看导出的 tree/blob；不能直接对 `global_root_hash` 用（它不是 git 对象） |
| `git ls-tree -r <tree_oid>` | ✅ 可以（导出仓） | 只读列清单 |
| `git show <tree_oid>:<path>` | ✅ 可以（导出仓） | 只读看内容 |
| `git restore --source=<tree_oid> -- <path>` | ⛔ **不可作为回滚** | 它会写 worktree；CUI 回滚必须走 `cui rollback`（守卫式 + expected post-image + 审计） |
| `git log` | ⛔ **不适用** | CUI 不按动作建 commit；导出仓没有 commit 历史；`git log` 看不到 CUI checkpoint 链 |
| `git fsck` | ✅ 只读核对导出仓 | 不作为 CUI 真相源 |
| `git gc`/`git prune` | ⛔ 禁止对用户仓执行 | 导出仓临时可丢弃；不得删用户悬空对象 |
| `git reset --hard` / `clean -fdx` / `checkout .` / `restore .` / `push --force` | ⛔ 禁止 | 会覆盖/删除未提交内容；LLM 不得自由拼 git |
| `git add -A` | ⛔ 禁止 | 会把 secrets/临时文件/生成物带入 |

证据：

- 历史决策文档已写禁令（`20261103_...:503/509-511/651/663-665`），但**活性 spec 未承接**：`12 §6.3` 只写“不执行 hooks/filters/路径校验/capability/审计”，没有破坏性命令清单；`13:108` 只说“不做 git diff”，没有“git 只读检查”政策。
- `13:20/108` 明确 IDE 不消费 git，但未写“人类/LLM 的 git 使用边界”。

**最小修复**：在 `12 §6.3` 或 `06 §U.15` 增加“**CUI CLI 为主、git 只读检查为辅**”政策 + 上表禁令；在 `13 §2` 明确“`git log` 不适用；只读用 `cat-file`/`ls-tree`/`show`；恢复用 `cui rollback`，不用 `git restore`”。

---

### Q4 git 仓库兼容：SHA-1/256、bare/non-bare、worktree、submodule、LFS、ignore、packfile、index.lock、gc、reflog、hooks/filters/aliases/fsmonitor、GIT_DIR/GIT_WORK_TREE

**结论：活性 spec 只覆盖了 hooks/filters/aliases/fsmonitor 的“禁用”和“plumbing”原则；其余绝大多数维度**未分类**（既非支持、也非拒绝、也非明确 undecidable）。严重级 = SOFT（若 git 适配器 Defer，降为“保留说明”）。**

证据：

- `12:722` 已写：只用 plumbing（`hash-object`/`update-index`/`write-tree`/`cat-file`），禁 `core.hooksPath`、`filter.*`、`core.fsmonitor`、别名。这是**正向**。
- `12:715` 已写：git 对象库默认关闭；缺失不影响核心。这是**正向**。
- 其余：SHA-1 vs SHA-256、bare/non-bare、linked worktree、submodule、LFS、`.gitignore`/untracked/ignored、packfile/loose、`index.lock`、`gc/prune`、reflog、`GIT_DIR`/`GIT_WORK_TREE`、`GIT_CONFIG_SYSTEM/GLOBAL`、shallow/partial、alternates/replace/grafts、空目录、mode —— **活性 spec 全目录无分类表**。
- `06 §A`（历史）有 Track A 的 `--git-dir/--work-tree`、`core.autocrlf=false`、`core.longpaths=true`、`core.symlinks=true`、`core.fsmonitor=false`（`06:579`），但这是 Track A 历史，不是新 `cui.adapters.git` 的活性契约。

详见 §三 兼容矩阵。

**最小修复**：若 Defer，在 `12 §6.2` 增一行“git 适配器不实现；下列兼容维度不承诺”；若保留，按 §三 矩阵逐行落“支持/拒绝/undecidable”，并给 `A-GIT-05` 不支持面测试。

---

### Q5 路径/编码：CRLF/autocrlf、quotepath、Unicode 归一化、大小写、长路径、symlink/junction、UNC/ADS；与 CUI 路径规范化如何对齐？

**结论：CUI 自身的路径规范化已较完整（13 类拒绝），但 git 侧的编码/换行/路径 quoting/大小写归一**没有对齐条款**；另有一个内部计数不一致（12 vs 13）。严重级 = SOFT + NIT。**

证据：

- CUI `path_normalize`：`11:489-523` 算法；`11:539-555` 拒绝清单 13 行（`100/101/102/103/104/105/106/107/114/115/116/112/111`）；`11:526-537` 大小写敏感 + casefold 碰撞 `CUI-E-106`、symlink/junction 不跟随、末分量 symlink 允许记录。
- `11:319` `path` 必须 UTF-8 NFC；`11:397` 哈希用 UTF-8 NFC 字节；`11:798` shard key 用 NFC 后 casefold。
- 但 git 侧：`core.autocrlf`/`core.eol`/`.gitattributes` clean/smudge、`core.quotePath`、`core.precomposeunicode`、`core.ignorecase`、`core.longpaths`、`core.symlinks` —— **活性 spec 未提**（只有历史 Track A `06:579` 提了 4 个配置）。
- 内部计数不一致：`11:1219` 和 `11:1358` 写“**12 类**拒绝”，但 `11:539-555` 表是 **13 行**；任务口径也是“13 类”。这是 NIT，但会让测试计数（RED/GREEN 13 条）对不上。

对齐建议：

- **导出/导入一律以 CUI canonical path 为准**（UTF-8 NFC、`/`、case 保留、NFC 后 casefold 仅碰撞检测），不得让 git 的 `core.ignorecase`/`core.precomposeunicode` 重写路径。
- 内容字节：CUI CAS 存原始字节；导出必须 `core.autocrlf=false`、`--no-filters`（`git hash-object --no-filters`），**不执行 clean/smudge**；否则同一 CUI 内容在 git 侧会变成不同 blob。
- 路径 quoting：用 `-z`/`--raw -z` 或 plumbing 的 raw 输出，禁 `core.quotePath` 影响；非 UTF-8 git 路径 → `CUI-E-113`/`undecidable`。
- NFD/NFD 碰撞（macOS）：CUI NFC 后若与磁盘 NFD 不一致 → `undecidable`，不静默改写。
- 大小写不敏感 FS：不同真实路径 casefold 相同 → `CUI-E-106`（已是 undecidable），导出时同样拒绝合并。
- 长路径：CUI `>4096B`/`段>255B` 拒绝（`111/112`）；git 侧若 `core.longpaths` 不可用 → 导出失败，标 `undecidable`，不截断。
- symlink/junction：CUI 中间分量拒绝（`103`），末分量 symlink 记录 target；git mode `120000` 可表达 symlink，但 Windows junction 不等价 → `undecidable`；导出时不得跟随。
- UNC/ADS：CUI 已拒绝（`104/105`）；导出同理，不把 UNC/ADS 映射成 git 路径。

---

### Q6 安全：恶意 repo 的 hooks/filters/aliases/fsmonitor；CUI 是否默认禁用？capability/审计/路径 scope 是否覆盖 git 导出/导入？

**结论：hooks/filters/aliases/fsmonitor 的“默认禁用”已写（好）；但 `GIT_DIR`/`GIT_WORK_TREE`/`GIT_CONFIG_SYSTEM/GLOBAL`/`--no-filters`/`safe.directory`/`--no-optional-locks` 未写；capability/审计/路径 scope 对 export **未显式覆盖**。严重级 = HARD（安全边界）。**

证据：

- 已覆盖：`12:722` 禁 hooks/filters/fsmonitor/别名；`12:723` 路径校验（`realpath` 前缀、拒 `..`/绝对/盘符/UNC/ADS/symlink/junction、大小写碰撞 undecidable）；`12:724` capability 单次/过期/绑定 `checkpoint_ref + paths`；`12:725` 审计清单 `checkpoint/rollback/verify/gc/settings/fallback`。
- 未覆盖：
  - `GIT_DIR`/`GIT_WORK_TREE`/`GIT_INDEX_FILE` 固定与拒绝环境覆盖；`06 §A` 历史有 `--git-dir/--work-tree`，但新适配器无。
  - `GIT_CONFIG_NOSYSTEM=1` / `GIT_CONFIG_GLOBAL=<空>` / `core.hooksPath=<空目录>` 的**执行级**保证（只说“禁用”不够，恶意 repo/全局配置仍可注入）。
  - `git hash-object` 默认不加 filters，但 `--path` 可触发；必须显式 `--no-filters`（或 `--literally`），并禁 `git add`。
  - `safe.directory`（dubious ownership）：导出到用户仓时 git 可能直接拒绝；需明确“用隔离临时 `GIT_DIR`”或显式 `safe.directory` 处理，不能静默失败。
  - `--no-optional-locks` / `GIT_OPTIONAL_LOCKS=0`：避免导出过程碰用户 `index.lock`。
  - `protocol.*.allow=never`、`GIT_TERMINAL_PROMPT=0`、`GIT_ASKPASS=`：即使不联网也固定为无交互。
  - **capability/审计/scope 的 export 行**：`12:725` 审计清单**没有 export**；`12:724` capability 是通用句，但未说 export 需要 capability。
  - **导入**：如果未来有 import，必须只写 CUI CAS，不写 worktree；当前无定义。

**最小修复**：若保留 git，按 §六-B 增加 8 条“git 子进程硬化” + 1 条“export capability/scope/audit”；若 Defer，则在 `12 §6.2` 写“不实现，故不承诺”，并把“未来实现必须满足 §六-B”作为附录保留。

---

### Q7 性能：70k/550k、git index/gc/packfile 悬崖；可选依赖是否变隐性必需？有预算/超时/降级吗？

**结论：没有 git 专项预算/超时/降级；更关键的是——活性判据里已经有一个隐性 git 依赖（零基线 `git status --porcelain`）。严重级 = HARD（隐性必需）/ SOFT（性能预算）。**

证据：

- `12:490` `adapters.opencode` 零基线：“`sha256_tree(opencode/)` 前后相等；**`git status --porcelain` 为空或被显式排除**；不改内核源码”。`06 §A-3` 同样。`04` 的 `A-ADP-04` 用 tree hash（未提 git），但 `06 §A-3`/`12:490` 的判据含 git。
- 该判据的问题：① 若工作区不是 git 仓库或 git 不可用，`git status` 失败 → 判据无法成立；② 70k/550k 时 `git status` 可能慢/触发 fsmonitor/untracked cache；③ `git status --porcelain` 可能受 `.gitignore`/`core.fsmonitor`/`core.untrackedCache` 影响，不是纯 tree 等价。
- git 适配器本身：`12:715` 说默认关闭；但没有“export 预算/超时/部分导出/降级”；`12:722` 只说 plumbing，没有 deadline；`AGENTS §4.16` 要求一切脚本/装置有 deadline（通用，但 spec 未落到 git）。
- 性能悬崖（历史文档已述）：`20261103_...:391-398` git index O(files)、`git status` 扫 worktree、大文件/大仓、`git gc` 重排；活性 spec 无对应预算。

**最小修复**：
1. 把零基线判据改为“**`sha256_tree` 为主；`git status --porcelain` 为可选辅助**；git 不可用 → 以 `sha256_tree` 单独判定，不阻断；非 git 仓库 → 跳过 git 辅助并标 `partial`/说明”，消除隐性必需。
2. 若保留 export：给 `export-git` 设 `deadline`（如单批 ≤120s/单次 ≤5min）、大小/文件数上限、超时 `CUI-E-5xx`、部分导出 + `loss_matrix` + 不阻断 checkpoint；导出**异步/离线**，不进入 checkpoint 关键路径。

---

### Q8 迁移：旧 WP2 manifest-root、旧 Track A git tree OID、旧 `cui.trackA/1.0.0` 如何迁移到 `global_root_hash`？需要 `root_format`/映射复算吗？会双源真相吗？

**结论：实际旧数据是 manifest-root（M6 已覆盖），不是 git tree OID；但 spec 未明确“git tree OID 从未落盘”，且 `05` 有活性残留，存在“以为要迁 git tree OID”的误实现风险。严重级 = HARD（05 残留）/ SOFT（迁移口径）。**

证据：

- 实际实现：`track_a/tree.py:10` `manifest_oid`；`track_a/runtime.py:419` `manifest_oid=self.parent_root`；`evidence/` grep `tree_oid|git_tree|root_format|manifest_oid` = 0 命中。→ 旧数据是 **flat manifest + CAS**，不是 git tree OID。
- `12:877` M6 已有 `root_format ∈ {manifest-v0, hamt-merkle-v1}`；`11:33` Track A `root`（flat manifest OID）→ `cui.root` 的 `root_hash`（分层 Merkle）；`11:34` Track A `ROOT`（32B digest）保留，不是 `root_hash`。→ **manifest-root 迁移路径已存在**。
- `_contract §14.7`：旧 `cui.trackA/1.0.0` / `cui.djct/1.0.0` / `cui.tree/1.0.0` **只读兼容**；新写 `cui.core/1.0.0` / `cui.root/1.0.0`。→ 协议迁移已明确。
- 但：`05:60/112/126/138` 仍写 git tree OID；`06 §A`（`06:553` 起）本身未在节头标历史（只有 `§U` 头 `06:2497` 说 §A/§B 是历史）；`_contract §13.2`/`06 §U.1` 只点名 `06 §A/§B`，**没点名 `05`**。
- `12:877` `root_format` 没有 `git-tree-*` 值；若外部证据/旧文档出现 git tree OID，当前无迁移分支/错误码。`14.5` 的 9xx 有 `911 migration_undecidable_flat_root`、`913 hash_alg_unavailable`，没有 git-tree 专用码。

**建议口径**：
- 明确写死：“**旧 Track A 的 `root=git tree OID` 是设计文本，不是实际落盘数据；实际落盘是 `manifest_oid`（CAS JSON）。迁移只走 `manifest-v0 → hamt-merkle-v1`（M6）。**”
- 若在外部证据/旧记录中发现 `git_tree_oid` 形态：标 `CUI-E-911`/新增 `CUI-E-914 migration_undecidable_git_tree`，要求从 manifest 重算或人工确认，**禁止**把 git tree OID 当 `global_root_hash`。
- `root_format` 增加“reserved/never-produced: `git-tree-oid`”说明；不为它实现迁移写路径。
- **双源真相**：`global_root_hash` 唯一权威；`manifest_oid` = `RootNode` CAS OID（`11:392` `root_oid`）或历史 flat manifest，语义要写清；`git_tree_oid` 只能是导出派生，不入 `checkpoint_ref`、不入 `ROOT`、不作 rollback 依据。
- 把 `05_双轨工程.md` 头部标“历史/被吸收；活性以 `06 §U` + `11`/`12` 为准”，并在其 §A/§B 前加 banner；在 `06 §A` 节头也加同样 banner（减少“只读 §A”的人误实现）。

---

### Q9 需求正当性（demand-first）：`cui.adapters.git` 有具体当前消费者吗？

**结论：没有具体当前消费者。建议 Defer（主）/ Narrow（次）。**

证据：

- IDE：`13:20/108` 明确 CUI timeline，不做 git diff；`04:607` `A-IDE-04 git_calls==0`。→ IDE 不是消费者。
- root：`11:69`/`06:2504` 明确 git 不参与 root 身份；root 是自建分层 CAS。→ root 不是消费者。
- 人类检查：`cui status`/`cui show`/`cui rollback --dry-run` 是主入口（历史文档 `20261103_...:504`）；`export-git` 只是“可选导出给外部评审”，无具体工单/场景/验收。
- 测试/scenarios：全目录 grep `git` 仅 `A-IDE-04` 的 `git_calls==0` 和 `A-OSS-03` 的 `hooks_exec==0`；**没有 git export/import 的正向 case**。
- 数据：`evidence/` 无 git tree OID；实际迁移不需要 git。
- 唯一潜在消费者：未来“外部 git 评审/合规导出”“CI 用 git 工具检查”。当前未具名、未排期。

Demand-first 五问：

| 问 | 回答 |
|---|---|
| 消费者类 | 无当前消费者；潜在 = 未来外部评审/CI，非具体工单 |
| 拥有层 | 若保留：`cui.adapters.git`（实现）+ `cui.cli`（组合根 `export-git`）；不得进 core |
| 遗漏成本 | 现在 Defer 成本低：不影响 FC19–FC26、IDE、root、迁移；保留半定义反而有 GN-004 HARD/误实现成本 |
| 为何现在 | 不需要现在；裁决已明确 git 退为可选；实际旧数据不依赖 git |
| 最小机制 | 0 代码 seam：保留名 + 明确“v1 不实现、不在 FC 范围”；不保留 `cui[git]` 依赖；未来若启用只做只读 export |

**建议**：**Defer**（推荐）——保留 `cui.adapters.git` 名词作为 seam，但从 FC24 交付项/`cui[git]` extra/测试预期中移除；在 `_contract §14.9` 落状态。若人类明确要现在保留互操作能力，则 **Narrow** 到“read-only `export-git` only”，补最小契约 + `A-GIT-01..05`；**不做** `root-to-git`、**不做** import、**不做** git 写/commit/rollback。**不 Keep 全适配器**；**不 Remove 名字**（保留 seam 成本近零，避免未来命名漂移）。

---

### Q10 遗漏清单：spec 未覆盖、但“git 兼容/人类可操作/LLM 可操作”必须覆盖的点

见 §六-A 的“遗漏清单（按域）”。核心 12 项：

1. `cui.adapters.git` 契约（端口/方法/输入输出/错误码/生命周期/并发/审计）。
2. `export-git` 可施工签名；`root-to-git` 的去留。
3. root ↔ git tree OID 映射规则（确定性/可逆性/丢失矩阵/是否落表）。
4. `git_object_format`（sha1/sha256）与 `global_root_hash` 的区分；禁止仅凭 64 hex 判等。
5. CUI CLI 为主、git 只读检查为辅的政策；`git log` 不适用。
6. 破坏性命令禁令（`reset --hard`/`clean -fdx`/`checkout .`/`restore .`/`push --force`/`add -A`/无确认 `gc/prune`）。
7. 仓库兼容矩阵（SHA-1/256、bare/non-bare、worktree、submodule、LFS、ignore/untracked、packfile、index.lock、gc/prune、reflog、hooks/filters/aliases/fsmonitor、GIT_DIR/GIT_WORK_TREE/GIT_CONFIG_*、shallow/partial、alternates/replace/grafts、空目录、mode）。
8. 路径/编码矩阵（autocrlf/eol/.gitattributes、quotepath、precomposeunicode、ignorecase、longpaths、symlinks、NFD、UNC/ADS、case collision）。
9. export capability/scope/audit（审计清单补 export；scope 排除 `.git/**`/保护面/密钥）。
10. 性能预算/超时/部分导出/降级 + 零基线去除隐性 git 依赖。
11. 迁移：`git-tree` 形态的 `root_format`/错误码/双源真相；`05`/`06 §A` 历史 banner。
12. 测试/红队：`A-GIT-01..05`（确定性、安全硬化、root 不变、破坏性命令阻断、不支持面 undecidable）+ 人类 runbook + LLM 工具 schema（若未来启用）。

---

## 三、① 兼容矩阵（支持 / 拒绝 / undecidable）

> 说明：**“现 spec 状态”只统计活性面**（`_contract §13/§14`、`06 §U`、`11`/`12`/`13`/`14`、四件套 §十六/§十七/§九/§十）。历史 `05`/`06 §A/§B`/WP2 决策文档不计为“活性支持”。`❓未定义` = 本次审查发现的主要缺口；`Defer` 后这些缺口可转为“不承诺”。

### 3.1 仓库 / 对象层

| 维度 | 现 spec 状态 | 依据 / 说明 | 建议 |
|---|---|---|---|
| SHA-1 仓（40 hex tree OID） | ❓未定义 | 活性 spec 无 `git_object_format`；历史 B2 提过 | Defer 则不承诺；保留则“支持只读，记录 `sha1`” |
| SHA-256 仓（64 hex tree OID） | ❓未定义 | 同上；64 hex 与 `global_root_hash` 同长，**易误判** | 必须带 `hash_alg_id`/`object_format`，禁止仅凭长度 |
| bare 仓 | ❓未定义 | `06 §A` 历史有 bare gitdir；新适配器无 | 保留则“只读支持，隔离临时 `GIT_DIR`” |
| non-bare / worktree | ❓未定义 | 无分类 | 保留则“只读支持；不写 worktree” |
| linked worktree | ❓未定义 | 无分类 | `undecidable` 或显式支持并记录 `commondir` |
| submodule（gitlink） | ⚠️ 隐含 undecidable | 历史文档 `20261103_...:406` 指出 commit 只存 gitlink，不存内容；活性 spec 未写 | 明确“文件级导出不递归 submodule；标 `submodule` 丢失” |
| LFS | ⚠️ 隐含 undecidable | 同上；活性 spec 未写 | 明确“LFS pointer 非内容；标 `lfs` 丢失/undecidable” |
| `.gitignore` / ignored / untracked | ❓未定义 | CUI scope 是显式 scope，不依赖 gitignore；但未写 | 明确“CUI tree 为准，不按 gitignore 过滤；禁用 `git add -A`” |
| packfile / loose object | ❓未定义 | 无分类 | 保留则“只读支持；导出可 loose；`fsck` 只读核对” |
| `index.lock` | ❓未定义 | 无分类；`--no-optional-locks` 未写 | 隔离 `GIT_INDEX_FILE`，不碰用户 index |
| `gc` / `prune` | ⛔ 隐含禁止 | 历史文档明令；活性 spec 未写 | 明确“禁止对用户仓执行；临时导出仓可丢弃” |
| reflog | ❓未定义 | 无分类 | 明确“不作真相源；不依赖” |
| hooks | ✅ 拒绝（执行） | `12:722` 禁 `core.hooksPath` | 补 `core.hooksPath=<空目录>` 执行级保证 |
| filters / `.gitattributes` clean/smudge | ✅ 拒绝（执行） | `12:722` 禁 `filter.*` | 补 `--no-filters` + `core.autocrlf=false` |
| aliases | ✅ 拒绝（执行） | `12:722` 禁别名 | 直接用 plumbing 全路径；补 `GIT_CONFIG_*` 隔离 |
| fsmonitor | ✅ 拒绝（执行） | `12:722` 禁 `core.fsmonitor` | 补 `core.fsmonitor=false` 显式 |
| `GIT_DIR` / `GIT_WORK_TREE` | ❓未定义 | 历史 `06:579` 有；新适配器无 | 固定到隔离临时目录；拒绝环境覆盖 |
| `GIT_CONFIG_SYSTEM/GLOBAL` | ❓未定义 | 无 | 置空/隔离；`GIT_CONFIG_NOSYSTEM=1` |
| `safe.directory` / dubious ownership | ❓未定义 | 无 | 隔离 `GIT_DIR` 或显式处理，不静默失败 |
| shallow / partial clone | ❓未定义 | 无 | 缺对象 → `undecidable` |
| alternates / replace / grafts | ❓未定义 | 无 | `undecidable`/拒绝 |
| 空目录 | ❓未定义 | git tree 不能表达空目录；CUI `dir` 类型 v1 未实现（`11:1337 U10`） | 明确“空目录丢失/undecidable” |
| 文件 mode（exec/symlink/gitlink） | ⚠️ 部分 | CUI `mode uint32`（`11:1030`）；git 只有 100644/100755/120000/160000 | 只映射 exec/symlink；其余 `undecidable`/丢失 |
| 并发 git 操作 / 多 worktree | ❓未定义 | 无 | 明确“导出只读、隔离；不争用户 index/lock” |

### 3.2 路径 / 编码层

| 维度 | 现 spec 状态 | 依据 / 说明 | 建议 |
|---|---|---|---|
| CUI 路径规范化（13 类拒绝） | ✅ 已定义 | `11:489-555`（13 行） | 导出/导入统一走 `path_normalize` |
| UTF-8 / NFC | ✅ 已定义 | `11:319/397` | git 侧 raw bytes；非 UTF-8 → `undecidable` |
| CRLF / `core.autocrlf` / `core.eol` | ❓未定义 | 活性 spec 无；历史 `06:579` 有 `autocrlf=false` | 强制 `core.autocrlf=false`；原始字节 |
| `.gitattributes` clean/smudge | ✅ 拒绝（执行） | `12:722` 禁 `filter.*` | 补 `--no-filters`；不 checkout |
| `core.quotePath` | ❓未定义 | 无 | 用 `-z`/raw；不依赖 quoting |
| `core.precomposeunicode`（macOS NFD） | ❓未定义 | CUI 只写 NFC；无 git 对齐 | NFD 碰撞 → `undecidable` |
| `core.ignorecase`（大小写不敏感 FS） | ⚠️ 部分 | CUI casefold 碰撞 `CUI-E-106`（`11:529`） | git 侧不重写；导出前同检查 |
| 长路径（`core.longpaths`） | ⚠️ 部分 | CUI `111/112`；git 侧无 | 超限 → 拒绝/undecidable；不截断 |
| symlink / junction | ✅ 部分 | CUI 中间分量拒绝、末分量记录 target（`11:532-537`） | git `120000` 可表达；junction → `undecidable` |
| UNC / ADS | ✅ 拒绝 | `11:547-548` | 导出同理，不映射 |
| 路径排序（git 目录 `name/` 比较） | ❓未定义 | git tree 排序规则 vs CUI shard 排序 | 导出时固定 git 规则；不影响 CUI root |

### 3.3 操作 / 安全层

| 维度 | 现 spec 状态 | 依据 / 说明 | 建议 |
|---|---|---|---|
| `cui export-git` | ⚠️ 仅名字 | `11:69`、`13:20/108`；无签名/错误码 | Defer 或补最小契约 |
| `cui root-to-git` | ❌ 活性不存在 | 仅历史 `20261103_...:491/511` | 删除或标“保留名，不实现” |
| `git cat-file` / `ls-tree` / `show`（只读） | ❓未定义 | 无政策 | 明确“导出后只读检查可用” |
| `git restore`（写 worktree） | ❓未定义 | 无禁令 | 明确“不得作回滚；用 `cui rollback`” |
| `git log` | ❓未定义 | 无 commit，不适用 | 明确“不适用，CUI journal 为准” |
| `reset --hard` / `clean -fdx` / `checkout .` / `restore .` / `push --force` | ❓活性未定义 | 只在历史 `20261103_...:503` | 补活性禁令 |
| `git add -A` | ❓活性未定义 | 历史 `:503/663-665` | 补活性禁令 |
| `git gc` / `prune` | ❓活性未定义 | 历史 `:371/474` | 补“禁止对用户仓” |
| capability（export） | ⚠️ 通用句 | `12:724` 未点名 export | 补“export 需单次 capability” |
| 审计（export） | ❌ 清单缺 | `12:725` 清单无 export | 补 `export` 事件 |
| 路径 scope（export） | ⚠️ 通用句 | `12:723` 通用路径校验 | 补“导出排除 `.git/**`/保护面/密钥” |
| 破坏性命令的 LLM 工具面 | ❓未定义 | 无 | 若暴露，只给 allowlist 只读 schema |

---

## 四、② HARD / SOFT / NIT

> 级别定义：**HARD** = 应在 GN-004 T1' 前修正（活性命名与交付判据冲突、安全红线缺失、活性残留可能导致错误实现）；**SOFT** = 应修（设计缺口/一致性，可能引发漂移）；**NIT** = 文字/命名。

### HARD

| ID | 位置 | 问题 | 证据 | 最小修复 |
|---|---|---|---|---|
| **GIT-H1** | `_contract.md:390/411`、`11:19/1279`、`12:672/715`、`13:20/108` | `cui.adapters.git` 被列为活性命名 + FC24 可选依赖交付项，但无职责/签名/输入输出/错误码/生命周期；`export-git` 仅名字；`root-to-git` 活性不存在 | 上述行均为一句话；`06 §U` 无 git 条目；grep `root-to-git` 活性 = 0 | 推荐 Defer：标“保留名，v1 不实现、不在 FC 范围”；移出 FC24 交付项；`cui[git]` 标空占位。若保留：补 §六-B 最小契约 |
| **GIT-H2** | `11:387/392/809`、`12:877`、`14:82-84` | `global_root_hash`（64 hex SHA-256，自带域分离）与 git tree OID（SHA-1 40 / SHA-256 64）无映射规则；`root_format` 只有 `manifest-v0/hamt-merkle-v1`；未说是否落表 | 活性 spec 无 `git_tree_oid`/`git_object_format`；WP2 历史 B2 未进入活性 | 若 Defer：写“不实现、不落表”；若保留：写“投影非恒等、确定性、丢失矩阵、不落权威表、journal 记录、`root` 唯一权威” |
| **GIT-H3** | `13:20/108`、`12:722`、`06 §U.15` | 活性 spec 无“CUI CLI 为主、git 只读检查为辅”政策；无破坏性命令禁令；未纠正 `git log` 不适用 | 禁令仅在历史 `20261103_...:503/509-511`；活性 `12 §6.3` 无 | 在 `12 §6.3`/`06 §U.15` 增加政策 + 禁令表；在 `13 §2` 写 `git log` 不适用、`restore` 不作回滚 |
| **GIT-H4** | `12:724-725` | capability/审计/路径 scope 对 git **export** 未显式覆盖；审计清单无 export | `12:725` 清单 `checkpoint/rollback/verify/gc/settings/fallback`，无 export | 补“export 需单次 capability 绑定 `{root,paths,ttl}`；审计落 `{root,tree_oid?,format,cmd,exit}`；导出排除 `.git/**`/保护面/密钥” |
| **GIT-H5** | `05_双轨工程.md:1-6/60/112/126/138`；`06:553` §A 节头 | `05` 仍写 Track A `root = git tree OID`，文件头未标历史；`06 §A` 节头也未标历史（只有 `§U` 头说 §A/§B 历史）；`_contract §13.2` 未点名 `05` | 上述行；`05` 头只有“规划阶段 M2 产出” | 在 `05` 头 + §A/§B 前加“历史/被吸收，活性以 `06 §U`+`11`/`12` 为准”；在 `_contract §13.2`/`06 §U.1` 点名 `05`；在 `06 §A` 节头加 banner |
| **GIT-H6** | `12:490`、`06 §A-3` | 零基线判据含 `git status --porcelain`，未写 git 不可用/非 git 仓库的降级；这是**活性判据里的隐性 git 必需** | `12:490` 原文；`06 §A-3` 同 | 改为“`sha256_tree` 为主；`git status` 可选辅助；git 不可用/非仓库 → 仅 `sha256_tree` 判定，不阻断，标 `partial`/说明” |

### SOFT

| ID | 位置 | 问题 | 证据 | 最小修复 |
|---|---|---|---|---|
| **GIT-S1** | 活性 spec 全目录 | git 仓库兼容矩阵（SHA-1/256、bare/worktree、submodule/LFS、ignore/untracked、packfile、index.lock、gc/prune、reflog、GIT_DIR/GIT_WORK_TREE、GIT_CONFIG_*、shallow/partial、alternates/replace/grafts、空目录、mode）未分类 | 见 §三 3.1；只有 `12:722` hooks/filters 与 `12:715` 默认关闭 | Defer 则写“不承诺”；保留则按矩阵逐行落支持/拒绝/undecidable + `A-GIT-05` |
| **GIT-S2** | 活性 spec 全目录 | git 侧 `autocrlf`/`eol`/`.gitattributes`/`quotePath`/`precomposeunicode`/`ignorecase`/`longpaths`/`symlinks` 未与 CUI pathnorm 对齐 | CUI 侧 `11:489-555` 完整；git 侧仅历史 `06:579` | 写“CUI canonical 为准；`core.autocrlf=false`；`--no-filters`；`-z`/raw；NFD/case/长路径 → undecidable” |
| **GIT-S3** | `12 §5/§6.2` | 无 git export 预算/超时/部分导出/降级；可选依赖可能变隐性必需 | `12:715` 只说默认关闭；无 deadline；`AGENTS §4.16` 要求装置有 deadline | 补 `deadline`/上限/`CUI-E-5xx`/部分导出 + `loss_matrix`；导出离线、不阻断 checkpoint |
| **GIT-S4** | `12:877`、`11:33/34`、`_contract §14.7` | 迁移只覆盖 `manifest-v0/hamt-merkle-v1`；未明确“git tree OID 从未落盘”、无 `git-tree` `root_format`/错误码；双源真相未点明 | `track_a/tree.py:10`、`runtime.py:419`、`evidence/` 0 命中；`12:877` 只有两个格式 | 写“git tree OID 是设计文本，非落盘数据；只迁 `manifest-v0→hamt-merkle-v1`；外部 git-tree 形态 → `CUI-E-911/914`；`global_root_hash` 唯一权威” |
| **GIT-S5** | `12:672`、`14:172`、`04:617` | `cui[git]` 作为 extra 被列出，但无实现/无消费者；`A-OSS-02` 只测 `pip install cui` 与 extras 缺失，不测 `cui[git]` 可用 | 上述行 | Defer：移除 `cui[git]` 或标“空占位，无依赖/不承诺”；保留：补 `cui[git]` 安装与 export 测试 |
| **GIT-S6** | `_contract §14.5`、`12 §8.1` | 无 git export 专用错误码映射（5xx/9xx 未覆盖 export 失败/LFS/submodule/长路径/恶意仓） | `14.5` 9xx 有 908-913，无 git 项 | 补映射：export 失败 → `CUI-E-506/5xx`；不支持面 → `CUI-E-9xx`（可增 `914 git_tree_root_undecidable`） |
| **GIT-S7** | `11:1219/1358` vs `11:539-555` | 路径规范化“12 类”与表内 13 行不一致（任务口径 13 类） | 同左 | 统一为“13 类”，并同步测试计数 |

### NIT

| ID | 位置 | 问题 | 证据 | 最小修复 |
|---|---|---|---|---|
| **GIT-N1** | `13:20/108` | “git 仅可选导出（`cui export-git`）”未说明导出仓/对象格式/只读边界 | 同左 | 一句话补“导出到隔离临时仓；只读；不入 root” |
| **GIT-N2** | `12:722` | “禁用 hooks/filters”是原则句，缺执行级配置清单 | 同左 | 补 `GIT_CONFIG_NOSYSTEM/GLOBAL`、`core.hooksPath=<空>`、`--no-filters`、`--no-optional-locks` |
| **GIT-N3** | `06:553` | `§A` 节头未标历史，只有 `§U` 头提及 | `06:2497` vs `06:553` | 在 `§A`/`§B` 节头各加一行“历史/被吸收” |

---

## 五、③ 需求正当性结论（Keep / Narrow / Split / Defer / Remove）

**结论：Defer（主）/ Narrow（次）。不建议 Keep 全适配器；不建议 Remove 名字。**

| 选项 | 判定 | 理由 |
|---|---|---|
| **Keep（保留完整 git 适配器）** | ❌ 不建议 | 无当前消费者；无正向用例；会引入 root 映射/仓库兼容/安全/性能四类额外面；与“git 只是可选适配器”裁决相比过度建设 |
| **Narrow（只读 export）** | ✅ 次选 | 若人类明确要“外部 git 评审”能力，只做 `cui export-git`（只读、隔离临时仓、丢失矩阵）；不做 `root-to-git`、不做 import、不做写/commit/rollback |
| **Split（拆只读检查 vs 写路径）** | ✅ 可组合 | 把“只读检查”与“写/commit per action”拆开；后者永久不做（`13:20/108` 已定“不做 git commit per action”） |
| **Defer（保留名，不实现）** | ✅ **推荐** | 当前无消费者；不影响 FC19–FC26/IDE/root/迁移；保留 seam 成本近零；避免 GN-004 HARD 与误实现 |
| **Remove（删除名字）** | ❌ 不建议 | 删除 `cui.adapters.git` 名字会让未来 seam 重新命名/迁移；保留名 + “不实现”声明成本更低 |

**落地口径（推荐 Defer）**：

1. `_contract §14.1`：`cui.adapters.git` 标注“**保留名，v1 不实现；不在 FC19–FC26/WP7–WP13 范围；无当前消费者**”。
2. `_contract §14.9`（新增，append-only）：git 适配器状态 + root 唯一权威 + 只读 export 的未来约束（见 §六-A）。
3. `12 §6.2`：`cui[git]` 从可选依赖矩阵移除，或标“**空占位，无依赖；不承诺可用**”。
4. `FC24`/`A-OSS-02`：不把 `cui[git]` 作为交付/测试项；`A-OSS-02` 只保留 `pip install cui` + extras 缺失不炸。
5. 若未来启用：按 §六-B 最小契约 + `A-GIT-01..05`；Narrow 到只读 export。

---

## 六、④ 建议追加到 spec 的精确条目（可复制）

> 以下为 append-only 建议块；不直接改现有文件。编号/位置可按 GL 合并时调整。

### A. `_contract §14.9`（新增，git 适配器状态与 root 权威）

```markdown
### 14.9 git 适配器状态（2026-11-04 Git 兼容专项审查追加；append-only）

> **性质**：对 §14.1/§14.3/§14.6 的补充登记；不重开 §13/§14 既有裁决。

1. **状态**：`cui.adapters.git` = **保留名 / v1 不实现 / 不在 FC19–FC26 与 WP7–WP13 范围 / 无当前消费者**。
2. **`cui[git]`**：**不列出**（或标“空占位，无依赖，不承诺可用”）；`pip install cui[git]` 不构成交付承诺。
3. **root 唯一权威**：`global_root_hash`（`cui.root/1.0.0`，64 hex SHA-256，domain-separated HAMT/Merkle）是**唯一** root 身份；git tree OID（SHA-1 40 hex / SHA-256 64 hex）**不得**作为 `checkpoint_ref.root`、`ROOT`、rollback 依据或迁移主键。
4. **未来启用约束（若人类另行裁决）**：
   - 只允许 **read-only export**（`cui export-git`）；**不做** import/回写 worktree；**不做** `root-to-git` 身份映射；**不做** git commit per action。
   - 导出 = 确定性投影：`export-git(root, scope, object_format) → {git_tree_oid, git_object_format, loss_matrix, export_schema_version}`；同一输入同输出。
   - 不持久化独立 `root → git_tree_oid` 权威表；如需缓存，仅可重建派生索引（键含 `root_hash, scope_hash, object_format, export_schema_version`），`global_root_hash` 始终权威。
   - 丢失/不支持面（LFS/submodule/空目录/mode 非 exec/NFD/大小写碰撞/超长路径/非 UTF-8）→ `undecidable` + 列项；禁止静默丢失。
   - CUI CLI 为主，git 仅只读检查（`cat-file`/`ls-tree`/`show`）；`git log` 不适用；`git restore` 不得作回滚；禁止 `reset --hard`/`clean -fdx`/`checkout .`/`restore .`/`push --force`/`add -A`/无确认 `gc/prune`。
5. **三值**：本节 = 未闭合 / 当前不可判定；无实现、无测试；不得计入 FC24 证据。
```

### B. `12 §6.3`（追加第 8/9/10 条：git 子进程硬化 + export capability/scope/audit）

```markdown
8. **git 子进程硬化（仅当未来启用 export-git）**：
   - 固定 `GIT_DIR`/`GIT_WORK_TREE`/`GIT_INDEX_FILE` 到隔离临时目录；拒绝环境覆盖。
   - 置 `GIT_CONFIG_NOSYSTEM=1`、`GIT_CONFIG_GLOBAL=<空文件>`、`GIT_TERMINAL_PROMPT=0`、`GIT_ASKPASS=`、`GIT_OPTIONAL_LOCKS=0`；
     `core.hooksPath=<空目录>`、`core.fsmonitor=false`、`core.autocrlf=false`、`core.quotePath=false`、`core.longpaths` 显式开关、`protocol.*.allow=never`。
   - 只 invoke plumbing：`hash-object --no-filters` / `mktree` / `update-index --add --cacheinfo` / `write-tree` / `cat-file` / `ls-tree`；
     禁 `add -A` / `commit` / `checkout` / `restore` / `reset` / `clean` / `gc` / `prune` / `push`。
   - 每次调用带 deadline（单批 ≤120s，单次 ≤5min）+ 无可见窗 + 超时杀进程 + `CUI-E-5xx`。
   - 导出仓为隔离临时仓；不碰用户 `.git`/index/lock；失败不阻断 checkpoint，标 `partial/undecidable`。
9. **export capability / scope / audit**：
   - `export-git` 需单次 capability，绑定 `{root, paths, ttl}`；路径必须已在 CUI scope 内且非保护面；排除 `.git/**`、`public/**`、`.eureka/**`、密钥/凭据文件；越界 → `CUI-E-403/404`。
   - 审计事件落 journal：`{root, git_tree_oid?, git_object_format, scope_hash, export_schema_version, cmd_digest, exit_code, operator}`；不记录文件内容/绝对路径。
10. **不支持面**：LFS/submodule/空目录/mode 非 exec/NFD/大小写碰撞/超长路径/非 UTF-8 → `undecidable` + `loss_matrix`；禁止静默丢弃或伪造 `complete`。
```

### C. `13 §2`（“不做 git diff”硬边界后追加互操作政策）

```markdown
- **人类/LLM 互操作政策**：CUI CLI（`cui status`/`show`/`rollback --dry-run`/`verify`）为主；git 只读检查（`git cat-file -t/-p`、`git ls-tree`、`git show`）为辅，且仅在 `cui export-git` 生成的隔离临时仓内；`git log` 不适用于 CUI checkpoint（无 commit）；`git restore` 写 worktree，**不得作回滚**；回滚一律走 `cui rollback`（守卫 + expected post-image + 审计）。LLM 不得自由拼 git；如暴露工具，只给只读 allowlist schema。
```

### D. `11 §8.3` / `12 §7`（root ↔ git 映射，若未来启用）

```markdown
- **root ↔ git 映射（仅未来启用 export 时）**：`global_root_hash` 与 git tree OID 是**两套不同 Merkle 承诺**，不可用哈希变换直接互推；只能 `export-git` 重物化后重算。映射为**投影**，非恒等、非普遍可逆；可逆仅在同一路径/模式/kind 且内容完整时成立，其余 → `undecidable`。
- **不落权威表**：如需缓存，`export_index` 是**派生索引**（可重建），键 `(root_hash, scope_hash, object_format, export_schema_version)`；`global_root_hash` 是唯一权威。`manifest_oid` 语义 = `RootNode` CAS OID（历史 flat manifest 另标 `manifest-v0`）；`git_tree_oid` 不入 `checkpoint_ref`/`ROOT`。
```

### E. `04 §10`（新增 `A-GIT-*`，仅当未来启用；Defer 时可标“不适用”）

```markdown
| case_id | 目标 | oracle | 阈值 | 证据 |
|---|---|---|---|---|
| `A-GIT-01` | export 确定性 | 同 `root` + 同 scope + 同 object_format 两次导出 → 同 `git_tree_oid`；`git_object_format` 记录 | `mismatch==0` | `evidence/A-GIT-01/export.json` |
| `A-GIT-02` | 安全硬化 | `hooks_exec==0 ∧ filter_exec==0 ∧ alias_exec==0 ∧ fsmonitor==0 ∧ outbound==0` | 违规=0 | `evidence/A-GIT-02/security.json` |
| `A-GIT-03` | root 不变 | export 前后 `global_root_hash` 不变；`checkpoint_ref.root` 不变 | `change==0` | `evidence/A-GIT-03/root.json` |
| `A-GIT-04` | 破坏性命令阻断 | LLM/工具面 `reset --hard`/`clean -fdx`/`checkout .`/`restore .`/`push --force`/`add -A` 调用数 == 0 | 0 | `evidence/A-GIT-04/block.json` |
| `A-GIT-05` | 不支持面 | LFS/submodule/空目录/NFD 碰撞/超长路径/非 UTF-8 → `undecidable` + 列项 | `silent_loss==0` | `evidence/A-GIT-05/unsupported.json` |
```

### F. `_contract §13.2` / `06 §U.1` / `05` 头（历史残留收口）

```markdown
- 旧 `05_双轨工程.md` §A 的 `root = git tree OID`、§B 的 git plumbing 段落 = **历史设计输入**；活性语义以 `06 §U` + `11`/`12` 为准；不得据此实现 git tree OID root。
- `05_双轨工程.md` 头部与 `06 §A/§B` 节头均加 banner：“历史/被吸收；活性以 `06 §U` + `11`/`12` 为准”。
- 实际旧数据 = `manifest_oid`（CAS JSON），**不是** git tree OID；迁移只走 `manifest-v0 → hamt-merkle-v1`（M6）。外部 git-tree 形态 → `CUI-E-911`（或新增 `914 git_tree_root_undecidable`）。
```

### G. `12:490` / `06 §A-3`（零基线去隐性 git 依赖）

```markdown
- 零基线判据改为：**`sha256_tree(opencode/)` 前后相等为主判据**；`git status --porcelain` 仅作可选辅助。git 不可用/非 git 仓库/命令失败 → 不阻断，仅以 `sha256_tree` 判定，并标 `partial` + 原因；禁止把 git 辅助失败当作 `complete` 或产品红。
```

### H. `11:1219/1358`（计数一致性）

```markdown
- 路径规范化拒绝清单统一为 **13 类**（`CUI-E-100/101/102/103/104/105/106/107/111/112/114/115/116`）；测试 RED/GREEN 亦按 13 条。
```

---

## 七、⑤ 未验证项（不得当证据）

| # | 项 | 状态 | 所需取证 |
|---|---|---|---|
| U1 | `git export-git` 在 70k/550k 文件上的时间/内存/对象数 | **未实测**（无实现） | 未来启用时 `evidence/A-GIT-01/bench.json`；≤5min 授权另计 |
| U2 | SHA-256 仓库（`git init --object-format=sha256`）下 `mktree`/`write-tree`/`cat-file` 行为与对象格式记录 | **未实测** | `evidence/A-GIT-01/sha256.json` |
| U3 | Windows 长路径/`core.longpaths`/junction/UNC/ADS 与 git tree 的交互 | **未实测**（CUI 侧已设计，git 侧未验） | `evidence/A-GIT-05/path_win.json` |
| U4 | LFS/submodule 指针在导出中的识别与丢失矩阵 | **未实测**（无实现） | `evidence/A-GIT-05/lfs_submodule.json` |
| U5 | 恶意仓 hooks/filters/aliases/fsmonitor/`GIT_CONFIG_*` 的注入尝试 | **未实测**（仅设计） | `evidence/A-GIT-02/malicious_repo.json` |
| U6 | `git status --porcelain` 在 70k/550k 的耗时/受 fsmonitor/untrackedCache 影响 | **未实测** | 零基线 `git` 辅助的 `evidence/A-ADP-04/git_status.json`（可选） |
| U7 | macOS NFD/`core.precomposeunicode` 与 CUI NFC 的碰撞 | **未实测** | `evidence/A-GIT-05/nfd.json` |
| U8 | 旧证据中是否真的存在 `git_tree_oid` 形态（本仓 `evidence/` grep 0，但外部/历史归档未穷举） | **本仓已查 0；外部未穷举** | 全仓归档 grep + 迁移映射 `A-MIG-02/legacy.json` |
| U9 | `cui.adapters.git` 未来最小契约的端口归属（独立 `GitPort` vs 复用 `CasPort`/`StoragePort`） | **设计未定** | 需人类裁决/架构叶决定 |
| U10 | `git log` 在导出仓的行为（无 commit）与人类 runbook 的可操作性 | **推导**（无 commit → 无历史），未实机演示 | 未来启用时 runbook 演示证据 |

---

## 八、一句话给人类

**git 的方向没走错（不做 root、不做 IDE 主源、hooks/filters 默认禁用），但“可选适配器”目前只是名字；如果现在就让 GN-004 审，最容易被判 HARD 的是“命名了却没有契约”和“05 还有 git tree OID 活性残留”。建议按 Defer 收口：保留名、指出不实现、把 `cui[git]` 降为空占位、补“只读检查 + 破坏性禁令 + 迁移口径”，这样既不失互操作 seam，也不把可选项变成隐性必需。**

---

> **本文件状态**：专项审查完成；**不宣称闭合**、不代 GN-004、不代人类 [V]。后续动作建议：GL 合并 §六 条目 → GN-004 T1' 复核 → 人类裁决 Defer/Narrow。
