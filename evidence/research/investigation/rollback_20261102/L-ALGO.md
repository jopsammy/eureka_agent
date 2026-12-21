# L-ALGO：把「每步全树枚举」压到 O(Δ)/O(1) 的可行路径评估

> 叶：L-ALGO（算法与工具突破）｜纯只读研究 + 方案设计｜日期 2026-11-02
> **不做最终取舍**（组级契约由 GL-RB 持有）；本件只给复杂度推导、工程代价、崩溃一致性、恢复保真度、Windows 可行性与「是否需改 opencode 基线」。

## 0. 基线事实复核 + 本叶实测口径

源码复核（只读，`opencode/packages/opencode/src/snapshot/index.ts`，807 行）：

| 事实 | 位置 | 复杂度含义 |
|---|---|---|
| `track: () => Effect<string\|undefined>` —— **无 paths 参数** | `:39`，实现 `:318-347` | 工具级路径捕获**必须改接口** |
| 每次 `track()` 都跑 `add()` | `:340` | |
| `add()` = `diff-files --name-only` ∥ `ls-files --others --exclude-standard` | `:239-244` | **O(F) lstat + O(D) 遍历 + O(U) 未跟踪** |
| 仅对候选集 `Δ` 做 `stat`(大文件) / `check-ignore` / `add --sparse --pathspec-from-file` | `:277-297`、`:146-160` | 这一段**已经是 O(Δ)** |
| `write-tree` 后**未检查 exit code** | `:341-344` | 失败会被静默当作 hash 返回 |
| `patch()` 也调 `add()` | `:352` | 显示 diff 再付一次全枚举 |
| `restore()` = `read-tree <tree>` + `checkout-index -a -f`（全量） | `:386-388` | **回滚是 O(F) 文件写**，不是 O(Δ) |
| `revert()` 逐文件 `checkout` / 删除 | `:408-524` | O(Δ)，但不清理空目录 |
| 失败吞掉 | `:156`（add 警告）、`:341`（rc 未判）、`:399-403`（restore 只 log） | 静默失败面 |
| `core.fsmonitor=false` 硬编码 | `:331` | 唯一能消掉 O(F) lstat 的开关被关死 |
| `core.untrackedCache=true` | `:336` | 基线给定 1.0–1.2×，不足 |
| 快照树**无 ref 保持**（`write-tree` 产出 dangling tree） | `:341` + `cleanup` `gc --prune=7.days` `:305` | >7 天的旧步快照可被 gc 回收 → 恢复保真度存在**时间窗** |

调用链（`session/processor.ts`）：`create()` 预捕获 `:111`；`step-start` 若空再捕获 `:434`；`step-finish` 捕获 `:445` + `patch()` `:467`；`cleanup` 兜底 `:550`。**三个快照点全部无路径入参**。

工具路径可得性：`edit`（`filePath`）、`write`（`filePath`）、`apply_patch`（`hunk.path` 逐个，`:73`）均**可直接取路径**；`shell`（bash）只有 `command` 字符串（`:612-634`），**不可静态解析**。工具侧当前**完全不调 Snapshot**（全仓仅 `edit.ts:217` 引用 `Snapshot.FileDiff` 类型）——路径必须经 tool 结果元数据上送。

本叶实测（`C:\Users\jopsa\AppData\Local\Temp\opencode\` 临时仓，700 目录 × 10 文件 = 7000 文件 / 4KB；git 2.52.0.windows.1；Win11 26200；**测完已删，`Test-Path`=False**）：

| 动作 | 墙钟(ms) | 读法 |
|---|---|---|
| 进程底噪（`git --version` ×5 均值） | **161.2** | 本机底噪远高于基线 55–65ms（沙箱/AV），故只看**相对增量** |
| `add -A` 首建 7000 文件 | 9588 | 首建含 blob 写入 |
| `write-tree`（全脏，冷） | 1678 | 全树 tree 对象写入 |
| `write-tree`（warm，无改） | 203 | ≈ 底噪 + 索引加载 |
| 改 3 文件后：`diff-files` 全量 | 179 | ≈ 底噪（7000 规模下 O(F) lstat 尚未成主项） |
| 改 3 文件后：`ls-files --others` 全量 | 272 | 目录/未跟踪枚举 |
| `add --pathspec-from-file`（3 路径） | 190 | **≈ 底噪 → O(Δ) 已实证** |
| 改 3 文件后 `write-tree` | 257 | +96ms over floor（cache-tree 局部重写） |
| `index.skipHash=true` 后 `write-tree` ×2 | 179 / 174 | **无收益（相对 178 基线）** |
| `commit-tree` + `update-ref` | 186 / 154 | ≈ 底噪 → 额外 O(1) |
| `git status --porcelain` 全量 | 317 | 对照 |
| 索引文件大小（7000 entry） | 536,674 B | 70k ≈ 5MB（推断，线性） |

元数据复核：`FSCTL_DUPLICATE_EXTENTS_TO_FILE`「Minimum supported client: **None supported**」、Windows Server 2016+ 且支持矩阵列 **ReFS/SMB3.1.1/CsvFS，不含 NTFS**（https://learn.microsoft.com/en-us/windows/win32/api/winioctl/ni-winioctl-fsctl_duplicate_extents_to_file）；Block Cloning 页明确「**available only on the ReFS file system type**」（https://learn.microsoft.com/en-us/windows/win32/fileio/block-cloning）。本机 `Get-Volume`：C:/D: 均 **NTFS**，无 Dev Drive；`IsInRole(Administrator)=False`。

---

## 1. 工具级路径捕获（declared-path snapshot）

**机制**：`track(paths?: string[])`；有 paths 时跳过 `diff-files`/`ls-files --others`，只做 `check-ignore(Δ) → stat(Δ) → add --pathspec(Δ) → write-tree`。

**复杂度推导**：`T = O(|Δ|·(check-ignore+stat+add)) + O(F) 索引解析 + O(|Δ|·d) tree 重写`。索引解析是**单块 mmap 顺序读**，7000 entry 实测 ~40ms 增量、70k entry ≈ 150–300ms（推断，未在 70k 实测）。故 3 快照/步 ≈ **0.5–0.9s**（对比 7.2s，约 8–14×），**但不是纯 O(Δ)**——索引是整体结构，无法只看 Δ。

**① bash 漏捕获**：`>`/`>>` 重定向、`sed -i`、`prettier --write`、`tsc/vite` 产物、`npm install` 改 lockfile、`git` 自身写、脚本生成文件、删除既存文件——**全部漏**。且 shell 参数是自由文本，静态解析必错（管道、`sh -c`、Python 内嵌写）。⇒ Δ 在 bash 路径上**可退化为 O(U)**，甚至漏掉而未退化（更糟：静默不完整）。
**② 基线改动点**：`Interface.track` 签名 `:39`；`processor.ts:111/434/445` 三调用点；`patch()` 需带同一 Δ；tool 层需新增「本次触达路径」通道（`tool.ts` Context 或工具返回 metadata）+ `edit/write/apply_patch` 各自填，`shell` 标 `unknown`。接口改 3 处 + 工具 4 处，**中低改动面、高测试面**（漏捕获用例爆炸）。
**③ 补偿**：每 N 步（或每次 `restore`/`revert`/commit 前强制）全量对账；加 `core.fsmonitor` 做增量检测兜底；`unknown` 工具一律落回全量。
**④ 崩溃一致性**：与现状同（`write-tree` 幂等、树内容寻址）——但「步骤树不完整」是**逻辑不一致**而非崩溃问题，且当前无 ref 保持（见 §3）。
**恢复保真度**：**有系统性缺口**（bash 未声明写）。用于「回滚」是危险的：目标树缺文件 ⇒ `restore` 全量 checkout 反而把未捕获改动覆盖成旧内容。
**Windows 可行**：可行。**需改基线：是**（接口 + 调用点 + 工具通道）。
**代价**：4–6 人日（含漏捕获对抗用例；不含 fsmonitor）。

## 2. OS 变更流

**候选与判据**：

| 通道 | 复杂度 | Windows 可行性（本机实测/文档） | 关键缺陷 |
|---|---|---|---|
| `ReadDirectoryChangesW` | O(事件)+溢出恢复 O(D) | 可行、无需管理员 | 需**逐目录** 7k 句柄（非递归 API）；内核 pool + 每句柄 buffer；burst 必 overflow |
| USN Journal | O(事件) | **需管理员**（卷句柄 `\\.\C:`）——本机非管理员，**不可用** | journal wrap 需全量重扫；记录只给 FRN+父 FRN+名字 |
| `core.fsmonitor`（`git fsmonitor--daemon`） | 状态查询 O(1)（替代 O(F) lstat） | **可用**（git 2.52 Windows 内置，实测 `fsmonitor--daemon --help` rc=0） | daemon 崩溃/重启 → 一次全量；需 `.git` 侧 token |
| watchman | O(事件) | 需额外安装/常驻 | 运维成本，非默认 |

**推导（fsmonitor 是本项最高杠杆）**：`diff-files` 的本质是**对 F 个已跟踪路径逐个 lstat**（`0.13–0.84ms/路径` 的量级即由此而来），目录遍历只是另一半。fsmonitor 把「哪些路径变了」变成 daemon 一次查询 → `diff-files` 从 O(F) 降到 O(Δ)，`ls-files --others` 亦可用 fsmonitor 跳过未变目录（git 文档：fsmonitor 与 untracked cache 协同）。基线 2.4s/track → 估 **0.3–0.6s**（推断；需实测，因 snapshot 用**独立 gitdir + --work-tree**，daemon 是否按 work-tree 正确工作要验）。
**① 句柄预算**：7k 目录的 RDCW 方案，7k 句柄 + 7k×buffer 在单进程可行但脆弱（Electron 主/渲染进程还各有配额），且每步都要消费事件 → 建议只用 fsmonitor，不自建 RDCW。
**② 溢出/丢事件**：RDCW overflow ⇒ 该目录标 dirty 并**全量重扫**（不能只补）；USN wrap ⇒ 从当前 NextUsn 重建基线 + 全量；fsmonitor 失效 ⇒ token 作废 → 全量（git 内建此回退）。
**③ 崩溃重建**：USN **可以**从 checkpoint USN 重放得到 dirty 集合（记录持久），但**不能**从 USN 重建内容/统计信息——重放后仍需对 dirty 集 lstat+hash。fsmonitor 无持久化，重启后首次命令全量。RDCW 无持久化，崩溃即丢。
**④ 复杂度**：事件通道 O(事件)；但「事件 → 可信快照」仍需 O(Δ) hash+tree 写入，所以天花板仍是 §3。
**代价**：fsmonitor 0.5–1 人日（**仅改 `:331` 一处 config + daemon 生命周期/回退**，收益最大）；自建 RDCW 3–4 人日；USN 4–6 人日且**管理员硬门槛**。
**需改基线**：fsmonitor = **可选**（改 1 行 config；更稳做法是 `git config core.fsmonitor true` + 失败回退 false）；RDCW/USN = 需新增原生代码，不建议。

## 3. git 增量原语

| 原语 | 结论 | 依据 |
|---|---|---|
| `add --pathspec-from-file`（已在用 `:149`） | **O(Δ) 已实证**（190ms ≈ 底噪） | 实测 + 源码 |
| `commit-tree` + `update-ref` | 额外 **O(1)**（186/154ms ≈ 底噪），且让树**可寻址、抗 gc** | 实测 |
| `--sparse` | 对普通仓**无性能意义**（只影响 sparse-checkout 索引语义）；当前 `add --all --sparse` 是为大仓健壮性 | 文档/源码 |
| `core.untrackedCache` | 1.0–1.2×（基线给定）——**单独不够** | 基线实测 |
| `index.skipHash` | **不能让 write-tree 变 O(1)**：它只跳过索引**尾部 hash 的计算/写入**；实测 179/174 vs 178 **无差异**。收益场景是「巨型索引频繁写盘」 | 实测 + https://git-scm.com/docs/git-config#Documentation/git-config.txt-indexskipHash |
| i-t-a（`add -N`）| 实测 `write-tree` **rc=0**，`ls-files -s` 中 i-t-a 项已显示空 blob SHA（`e69de29…`）。**tree 内容是否真的落成空文件未验证 → 当前不可判定**；若落成空文件，工具预声明路径 + 内容未写时会产生**空内容快照**，恢复即截断 | 实测（部分） |

**能到 O(Δ) 的组合**：`pathspec add(Δ)` + `write-tree`（cache-tree 局部重写）+ `commit-tree/update-ref`（O(1) 追加持久化）。残余 O(F) 仅剩**索引解析**（单次顺序读，非 syscall 风暴）。⇒ 这是「不引入新存储层」前提下**可达到的最优**。
**must-fix（与本项正交但同源）**：`:341` 未判 rc + 无 ref 保持；`restore()` 全量 `checkout-index -a -f`（`:388`）——**快照降到 O(Δ) 后，回滚仍是 O(F)**，需改为「目标树 vs 当前 index 的差异集 checkout」。
**代价**：1–2 人日（含 rc 判定、ref 保持、恢复改差异 checkout）。

## 4. 内容寻址存储 + 持久 manifest（去 git）

**复杂度**：更新 `O(Δ·(stat+hash)) + O(F) manifest 读取（顺序读 ~8MB@70k）`；回滚 `O(Δ 还原) + O(F) manifest 读`；全量还原 `O(F)`。**纯粹的 O(Δ) 更新是可达的**（manifest 按路径排序 + 定长/前缀索引可二分，甚至 mmap 直改页）。
**① 与 git 互操作**：**可以**——只要写的是**规范 loose object**（`zlib("<type> <size>\\0"+body)`，sha1/sha256），就能放进 `objects/` 并经 `objects/info/alternates` 被 git 读；现状 `seed()` `:211-225` 已在用 alternates。但这就退化成「自己实现 git 的对象层」，收益仅在索引/manifest 侧。**不建议混写**（对象格式、算法、gc 规则被 git 版本绑死）。
**② 崩溃一致性**：内容 blob 天然幂等（安全）；**manifest 是唯一风险点**。可行做法：append-only WAL（`entry,path,hash,mtime,size`，每条定长 + CRC）→ 周期 checkpoint（`tmp` 写 + `FlushFileBuffers` + `MoveFileEx(MOVEFILE_REPLACE_EXISTING)` 原子替换）→ 启动时「checkpoint + 尾部 WAL 重放 + CRC 校验」。NTFS 不保证跨文件顺序，故**不能**靠「先写 blob 再写 manifest」的隐含顺序，必须校验 blob 存在性（读时 `exists`，缺失则该条失效并回退全量）。
**③ 规模**：70k 路径 × ~120B ≈ **8MB**；1M 路径 ≈ 120MB，解析 1s+、常驻内存 200MB+ ⇒ 需分片/二进制格式/mmap（推断）。大文件不应进 manifest 内容，只存 hash+size（现状已有 2MB 上限 `:24`）。
**④ 是否仍需 git**：**可以完全脱离**，但要自己实现：ignore 语义（嵌套 .gitignore/negation）、symlink/exec 位、大小写与长路径、删除与目录清理、gc/prune、以及 `.git` 属主仓库共存。这是**主要成本**（等价于重建一个精简 VCS 索引层）。
**崩溃一致性/保真度**：设计得当可**优于现状**（现状 dangling tree + gc 7d + 静默 rc）。
**Windows 可行**：可行（纯用户态）。
**需改基线：是**（替换 snapshot 存储层，接口可保持 `track/patch/restore/revert` 语义）。
**代价**：8–12 人日（含崩溃注入测试、ignore 兼容、迁移）。**风险最高的一项**。

## 5. NTFS 块克隆 / Reflink / CoW / VSS

**① 单文件块克隆**：`FSCTL_DUPLICATE_EXTENTS_TO_FILE` 是**按文件、按字节区间**的元数据重映射，4KB（默认）粒度、单次 <4GB、需簇对齐（文档）。成本 ≈ 一次 IOCTL（微秒级）+ 元数据，**但仍是每文件一次调用** ⇒ **O(Δ 文件)**，且**不替你发现 Δ**。
**② 目录树快照**：**块克隆没有目录级原语**；VSS 是**卷级**（整卷 23.8GB 的 COW 差异），粒度太粗；ReFS 需 **Dev Drive / ReFS 卷**（格式时定簇大小），本机 C:/D: 均 NTFS（实测 `Get-Volume`）⇒ **当前不可用**。
**③ 权限**：块克隆在 ReFS 卷上**普通用户可调**；**创建 Dev Drive/ReFS 卷需管理员**；VSS 创建/挂载**需管理员 + VSS 服务**（本机非管理员）。
**④ 与「只回滚某一步的若干文件」语义匹配度**：块克隆 = **可以做**（每文件先 clone 出备份副本，回滚 = 反向 clone），语义精确、空间 O(Δ)、无内容复制；但前提是 (a) ReFS 卷、(b) 已知 Δ、(c) 备份副本自身的生命周期管理。VSS = 只能整卷回挂后**按路径拷出**（O(Δ) 实拷），且卷级 COW 会随后续写放大。
**结论**：**在本机现状（NTFS、非管理员）不可行**；作为「换 Dev Drive」的前置基建才成立，且仍不解决枚举问题。
**需改基线**：需新增原生 IOCTL 封装（Rust/N-API 或 node addon）+ 卷类型探测；不建议。
**代价**：ReFS 路线 6–10 人日（含卷规划/CI 依赖），VSS 4–6 人日且管理员门槛。

## 6. overlay / 容器上层（Windows 等价物）

**ProjFS**：用户态 provider 把后备存储**投影**为文件系统对象；进程读触发占位符水合，**写会把文件变为 full（真实落盘）**，provider 收到 `FILE_MODIFIED` 类通知（文档：ProjFS 由 provider 投影层次数据，VFS for Git 即其用例，https://learn.microsoft.com/en-us/windows/win32/projfs/projected-file-system）。⇒ 可做「**写时物化 + 脏集记账 + 丢弃即回滚**」：回滚 = 把会话内已物化（dirty）的文件恢复为占位符并丢弃其数据，**O(dirty)**；对未物化文件天然零成本。这是**语义上最接近 O(1) 回滚**的原生机制。
**代价与风险**：① 需启用 Windows 可选功能（**管理员**、可能需重启）；② 需常驻 provider 进程 + 与 git/opencode/bash 的透明兼容；③ 每次写都过 provider 回调 → **首次写延迟与 AV 叠加**风险高；④ 「丢弃」的原子性/半写状态需自己保证（进程崩溃时已物化的文件会留下）；⑤ 该机器当前**非管理员** ⇒ **当前不可判定/不可部署**。
**Windows Container layer**：镜像分层、需要 Containers/Hyper-V 隔离，**不是**宿主开发路径上的 per-step 层，语义不匹配（整层提交/丢弃，且无法与宿主工具链共享）。
**结论**：方向正确（唯一能真做「层丢弃」的原生机制），**但工程与运维代价最高、且被管理员权限卡死**。
**需改基线**：不一定要改 opencode（对路径透明），但需要**部署形态变更**（所有会话 I/O 走投影根）。
**代价**：15–25 人日 + 运维复杂度。**建议仅作长期备选**。

## 7. 每会话 worktree

**实测前置事实（决定性）**：`git -C D:\eureka_agent ls-files` → **tracked = 0**（`rev-parse --is-inside-work-tree=true`，`git-dir=.git`，`status` 显示 `.anchors/`/`.dbg/`/`.eureka/` 全为 `??`）。即**根仓库没有任何跟踪文件**，`git worktree add` 只会得到一个**空树** ⇒ 按现状**不可用**。

**若先把工作区纳入跟踪**：目录体积实测（`os.walk` 现算，排除 `.git`）：

| 目录 | 文件数 | MB |
|---|---|---|
| test_reports | 298,603 | **13,665.5** |
| opencode | 103,056 | 4,283.9 |
| modules | 230,060 | 3,055.4 |
| cherry-studio-v1.9 | 188,347 | 2,930.5 |
| .eureka-self-iteration | 47,588 | 1,333.4 |
| vscode | 17,151 | 496.0 |
| .trae | 4,842 | 215.2 |
| 其余（public/tools/tests/.opencode/sandbox…） | ~22k | ~150 |
| **合计** | **~912k** | **≈26.1 GB** |

⇒ 每会话 worktree = **checkout 全部跟踪文件**（worktree 只共享 `objects/`，**工作区文件是实拷**，NTFS 无 reflink）：
- 磁盘增量 ≈ **26GB/会话**（若把 test_reports 排除，仍 ≈12.4GB：opencode+modules+cherry）；
- 创建成本 O(F) ≈ 91 万文件（分钟级，实测 7000 文件 `add -A` 已 9.6s，含 blob；纯 checkout 估计 60–180s）；
- 回滚 = 丢 worktree：**语义 O(1)**（删指针/目录），**实际 O(F) 删除 IO**；
- 接受时合并回主 worktree = **3-way merge**：两侧都改同一文件 → 冲突需人工/自动策略；二进制/生成物（test_reports 13.7GB）合并成本极高；且 `.gitignore` 之外的产物会让每次 checkout 都变慢。
**磁盘余量**：D: 剩余 **51.8GB** ⇒ 2 个会话 worktree 即耗尽。
**Windows 可行**：技术上可行，**容量与经济性不可行**（§4.16 资源护栏下更不可行）。
**需改基线**：不需改 opencode 内部（改工作目录即可），但需**工程结构改造**（把 26GB 工作区变成可 checkout 的跟踪集）。
**代价**：改造 + 每会话运维 ≥10 人日；**不推荐**。

---

## 8. 汇总表

| 方案 | 复杂度（快照 / 回滚） | 改 opencode 基线? | 崩溃一致性 | 恢复保真度 | Windows 可行 | 工程代价 | 证据等级 |
|---|---|---|---|---|---|---|---|
| 现状（全量 track ×3 + patch） | O(D+F+U) / **O(F) 全量 checkout** | — | 中（树寻址安全，但**无 ref、gc 7d、rc 不判**） | 中（忽略 bash 外的所有改动其实都捕获；但旧快照会过期失效） | ✅ | — | 实测+源码 |
| 1 工具级路径捕获 | O(Δ)+O(F 索引读) / 仍 O(F)（除非改 restore） | **是**（接口+3 调用点+4 工具） | 中（+需判 rc） | **低**（bash 漏捕获 → 回滚会误覆盖） | ✅ | 4–6 人日 | 实测(Δ)+推断(F 读) |
| 2a `core.fsmonitor` | O(Δ)+O(F 索引读) / O(F) | 可选（1 行 config） | 中（daemon 失效→一次全量） | **高**（不改语义，只改检测） | ✅ | **0.5–1 人日** | 文档+源码+实测(daemon 存在) |
| 2b RDCW | O(事件)+溢出 O(D) / O(F) | 是（新增原生） | 低（无持久化） | 高 | ⚠️ 7k 句柄脆弱 | 3–4 人日 | 文档/推断 |
| 2c USN Journal | O(事件) / O(F) | 是（新增原生） | 中（可从 checkpoint 重放；wrap 需全量） | 高 | ❌ **需管理员** | 4–6 人日 | 文档 + 实测(非管理员) |
| 3 git 增量原语 | O(Δ)+O(F 索引读) / O(Δ)（若改 restore） | 否（内部实现改） | **高**（`update-ref` 让树抗 gc；判 rc） | 高 | ✅ | **1–2 人日** | 实测 |
| 4 CAS + manifest | **O(Δ)** / O(Δ)（全量 O(F)） | 是（换存储层） | 高（需 WAL+原子 rename，设计成本高） | 高 | ✅ | 8–12 人日 | 推断+文档 |
| 5 块克隆/Reflink | O(Δ 文件) / O(Δ) | 是（原生 IOCTL） | 高 | 高 | ❌ 需 ReFS/Dev Drive（本机 NTFS） | 6–10 人日 | **文档**（MS 明确仅 ReFS） |
| 5b VSS | O(1) 建卷影 / O(Δ 拷出) | 是（原生+VSS） | 高 | 中（卷级粒度，回拷需路径） | ❌ 需管理员+VSS | 4–6 人日 | 文档 |
| 6 ProjFS 层 | O(dirty 物化) / **O(dirty) 丢弃** | 否（但对 I/O 路径透明改造） | 中（半写/崩溃残留需自管） | 高 | ❌ 当前非管理员，需启用可选功能 | 15–25 人日 | 文档 |
| 7 每会话 worktree | O(F) 创建 / **语义 O(1)**（实际 O(F) 删除） | 否（改工程结构） | 高（文件系统原生） | 高 | ⚠️ 容量不可行（26GB/会话，余 51.8GB） | ≥10 人日 | **实测**（tracked=0、目录体积） |

## 9. 最小组合（先验，不含最终取舍）

**能到 O(Δ) 的最小组合 = 2a `core.fsmonitor` + 3 `pathspec add → write-tree → commit-tree/update-ref`（+ 判 rc）。**
先验成立理由：`add --pathspec` 已实测 O(Δ)（190ms≈底噪）；`write-tree` 的 cache-tree 只重写被触达子树（实测 +96ms）；`commit-tree/update-ref` 实测 ≈底噪（O(1)）。唯一还随 F 增长的是**索引整体解析**（单块顺序读，70k≈0.15–0.3s，推断）。剩下的 O(F) lstat 由 fsmonitor 消掉（文档机制，需在 snapshot 的独立 gitdir+work-tree 上验）。⇒ 3 快照/步由 7.2s → **约 0.5–1.2s**。**不需要改工具接口、不需要原生代码**，是「收益/风险」比最高的一档。
（若再叠加 1「工具级捕获」，可把 fsmonitor 降级为兜底，但引入 bash 漏捕获的保真度风险——这是**取舍**，留给 GL-RB。）

**能到 O(1) 回滚的最小组合 = 6 ProjFS 投影层 + 会话脏集（丢弃已物化文件）。**
先验成立理由：Windows 没有 overlayfs 等价物，唯一的「层丢弃」原语是投影/虚拟化文件系统；未物化文件零成本，回滚只需撤销本会话物化的 dirty 集 ⇒ O(dirty) 而非 O(F)。但**被管理员权限与可选功能卡死**，且引入全 I/O 路径回调。
**诚实的替代结论**：在本机约束（NTFS、非管理员、无隔层）下，**不存在低成本的 O(1) 回滚**；最近似者是 7（worktree 丢弃，语义 O(1)/实际 O(F) 且 26GB/会话），以及现状 `restore` 改成「目标树 vs 当前 index 差异 checkout」后的 **O(Δ) 回滚**——后者才是**当前可达的最小回滚成本**。

## 10. 每条的关键证据等级与出处

- **实测（本机，7000 文件临时仓，已删）**：`add --pathspec`=O(Δ)；`write-tree` 冷 1678 / warm 203 / Δ 257ms；`index.skipHash` 无收益；`commit-tree+update-ref`≈底噪；`add -N` 后 `write-tree` rc=0；`git fsmonitor--daemon` 存在（2.52）；`tracked=0`；目录体积 26.1GB；`Get-Volume`=NTFS×2；非管理员。
- **源码（opencode 基线，只读）**：`snapshot/index.ts:39/146-160/239-244/277-297/305/318-347/331/336/341/352/386-388/399-403/408-524`；`session/processor.ts:111/434/445/467/550`；`tool/edit.ts:53`、`tool/write.ts:22`、`tool/apply_patch.ts:18-19/73`、`tool/shell.ts:612-634`（路径可得性）。
- **文档（URL）**：
  - 块克隆仅 ReFS / `FSCTL_DUPLICATE_EXTENTS_TO_FILE` 客户端不支持：https://learn.microsoft.com/en-us/windows/win32/api/winioctl/ni-winioctl-fsctl_duplicate_extents_to_file ；https://learn.microsoft.com/en-us/windows/win32/fileio/block-cloning
  - `index.skipHash` 语义（仅跳过索引尾部 hash）：https://git-scm.com/docs/git-config#Documentation/git-config.txt-indexskipHash
  - ProjFS（provider 投影、VFS for Git 用例）：https://learn.microsoft.com/en-us/windows/win32/projfs/projected-file-system
  - 其余（USN journal / fsmonitor 协议 / untracked cache）为**文档级已知**，本叶未逐页取回，按「文档（未取回）」记；若需硬引，补 https://learn.microsoft.com/en-us/windows/win32/fileio/change-journal-records 与 https://git-scm.com/docs/gitformat-index 。
- **推断（未实测，需 L2 验证）**：70k 索引解析 0.15–0.3s；fsmonitor 在独立 gitdir+work-tree 下的可用性与 2.4s→0.3–0.6s；1M 路径 manifest 的内存/解析；`commit-tree` 长跑下 ref 膨胀速度。

## 11. 当前不可判定清单

1. **i-t-a 的 tree 语义**：只验证了 `write-tree` rc=0 与 `ls-files -s` 显示空 blob SHA，**未验证 tree 内该条目是否为空文件**。若为空文件，「先声明路径、后写内容」的快照会产出空内容并污染回滚（**需 1 次 ≤1min 复测：`git ls-tree HEAD-ish` 检查 blob 大小**）。
2. **fsmonitor 在 snapshot 独立 gitdir + `--work-tree` 下是否生效**（决定 2a 能否单独成为最小组合）。
3. **70k / 真实工作区规模下的索引解析与 write-tree 增量**（本叶只到 7000 文件；基线 2.4s 的量级拆分是「lstat 占多数」的推断，未拆项实测）。
4. **`track()` 失败静默的真实影响面**：`:341` 未判 rc 时 `hash` 可能为 stderr/空串；实际是否发生过、以及 `restore` 的失败率，需要日志取证（`.anchors`/事件流）而非推断。
5. **ProjFS 在本机能否启用**（非管理员，未尝试启用可选功能，也未测 provider 回调延迟）。
6. **USN 卷句柄的非管理员替代路径**（是否存在可用的非提权读取通道）——本叶未找到，标不可判定而非「不存在」。

## 12. 附：本叶未做的事（边界声明）

未改任何产品代码/基线源码；未启停 dev/核/桥、未 kill 进程；未写 `public/`、`.trae/rules/`、`AGENTS.md`；临时仓与脚本均已删除（`Test-Path` 复核 False）。
