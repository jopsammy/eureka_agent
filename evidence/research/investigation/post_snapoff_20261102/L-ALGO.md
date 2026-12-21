# L-ALGO · O(Δ) 算法实测报告（post_snapoff_20261102）

> 执行者：L-ALGO（GL-TRIG 组级 lead 下属叶，只读研究）
> 机器：Windows 10.0.26200 / NTFS / D: 盘（本地固定盘，非管理员）/ git 2.52.0.windows.1 / Python 3.13.5
> 实验仓全部建于 `test_reports/investigation/post_snapoff_20261102/_tmp_algo/`，单次实验 ≤5min，结束已清理（见 §七）。
> **时延数字为负载敏感量**（同机 `git --version` 中位数在不同时段 105–259ms 浮动），下表按“同一会话内 baseline 与操作同批测量”呈现；不能跨会话直接相减。

---

## ① 结论摘要

| # | 结论 | 证据等级 | 关键原始数字 |
|---|---|---|---|
| 1 | 目标组合 `add --pathspec-from-file → write-tree → commit-tree → update-ref` **不是 O(Δ) 最小组合**：它在 70k 文件下单次 **1432–1539ms**，10k 下 **646ms**，**达不到 <0.3s** | 实测（强） | 70k：add 210 / write-tree(after add) 1122 / commit-tree 127 / update-ref 129ms；合计 1432ms（n=3，同一会话 baseline 128.6ms） |
| 2 | 该组合的真正瓶颈**不是进程底噪，而是 `git write-tree` 紧接 `git add` 后的 cache-tree 全量重建（O(F)）** | 实测（强，perf trace 直证） | `cache-tree.c:491` 区段 1293.6ms / 总 1456ms（70k）；write-tree 冷后=1122ms vs warm=164ms |
| 3 | 更巧且实测更快的算法 = **一次性 `git fast-import`：`commit` + `from <parent>` + 仅 `M inline <变更路径>`**，单进程完成 O(Δ) 树编辑 + 对象写入 + ref 更新 | 实测（强） | 70k/7k dirs：**232.6ms**（1 文件，n=5）、**217.3ms**（3 文件，n=5）、264.4ms（D+A+M）→ 均 **<0.3s** |
| 4 | 7k/70k 规模 **<0.3s 可达（fast-import 路径）**；同一规模用目标组合 **不可达（约 1.4–1.6s）** | 实测（强） | 见上 |
| 5 | 55 万文件：fast-import **推断 0.24–0.38s（取决于根树宽度）**，**不保证 <0.3s**；目标组合**推断 ~8.5–9.5s**（不可达） | 推断（基于 70k 与 55k-dir 实测线性/宽度斜率） | 55k dirs/55k files 实测 342–360ms（根宽 55k）；7k dirs 实测 217–233ms |
| 6 | `core.fsmonitor` **在三种形态下都真实生效**（普通 `.git`、`--separate-git-dir`、纯 `--git-dir/--work-tree`），能消掉 tracked 文件的 O(F) lstat | 实测（强，`GIT_TRACE_FSMONITOR` + 计时） | 70k `status -uno` 473→160ms；`diff --name-only` 470→140ms；`diff-files` 同源 O(F) 亦受益 |
| 7 | 但 fsmonitor **不加速 untracked 目录枚举（O(D)）**，且对完整 `git status` 是**净负收益**；对 fast-import 路径**完全无关** | 实测（强） | 70k 完整 `status`：OFF 490–578ms → ON **1415ms（慢 2.4×）**；`ls-files --others` OFF 1127–1521ms → ON 1480ms（无收益） |
| 8 | 目标组合可挂/需改/需旁路：fsmonitor=**1 行基线改动**；fast-import=**需改基线（或新增旁路 + 消费点小改）** | 代码定位（opencode 源） | `packages/opencode/src/snapshot/index.ts:331/340-341/349-380`；`packages/core/src/git.ts:386/530-545` |

**一句话**：目标组合的“最小”约 1.4s@70k；把 4 次 git 调用换成一个 **`git fast-import` 单进程**后，70k 可到 **0.22s**，7k/70k 的 <0.3s 成立；55 万文件处于 0.3s 边缘（宽根 0.36s），需“常驻 fast-import 侧车”才能稳定压进 0.3s（推断）。

---

## ② 实测表（命令 / 规模 / n / ms）

### 2.1 规模阶梯与建仓

| 仓 | 结构 | tracked 文件 | 建仓（生成） | 首次 `git add -A` | 首次 commit |
|---|---|---|---|---|---|
| A_1k_10k | 1000 dirs × 10 + 143 nested | 10,143 | 10.20s | 10.33s | 3.05s |
| B_7k_70k | 7000 dirs × 10 + 1000 nested | 71,000 | 65.63s | 84.97s | 19.96s |
| bare_7k_70k（fast-import 建） | 7000 dirs × 10 | 70,000 | 4.55s（fast-import 初始流） | — | — |
| bare_55k_55k（fast-import 建） | 55000 dirs × 1 | 55,000 | 27.61s | — | — |

> 70k 首次 `add -A` 85s、commit 20s —— 再次印证“首建成本”与“单次增量成本”必须分开看。

### 2.2 目标组合（B = 70k，7k dirs；同一会话，baseline `git --version` median **128.6ms**，n=5）

| 操作 | 命令（cwd=仓根） | n | ms（样本） | median | warm? |
|---|---|---|---|---|---|
| 进程底噪 | `git --version` | 5 | 136.6,129.2,128.6,125.5,122.5 | **128.6** | — |
| `diff-files`（O(F) lstat） | `git diff-files --name-only` | 3 | 429.3,436.1,458.7 | **436.1** | warm |
| `ls-files --others`（O(D) 枚举） | `git ls-files --others --exclude-standard` | 3 | 1097.5,1547.7,1126.8 | **1126.8** | warm |
| `status --porcelain`（完整） | `git status --porcelain` | 3 | 489.5,541.2,468.4 | **489.5** | warm |
| `add` 1 路径 | `git add --pathspec-from-file=.pf` | 3 | 216.6,210.3,189.8 | **210.3** | warm |
| `write-tree`（**紧接 add 后**） | `git write-tree` | 3 | 1169.2,1121.8,1015.8 | **1121.8** | 冷（cache-tree 失效） |
| `write-tree`（无 add，warm） | `git write-tree` | 3 | 164.5,150.2,172.1 | **164.5** | warm |
| `commit-tree` | `git commit-tree <tree> -p HEAD -m x` | 3 | 127.0,134.2,111.7 | **127.0** | warm |
| `update-ref` | `git update-ref HEAD <commit>` | 3 | 123.6,139.8,128.6 | **128.6** | warm |
| **四段合计（单次实测）** | add→write-tree→commit-tree→update-ref | 3 | 1734.6,1416.7,1431.8 | **1431.8** | — |

### 2.3 目标组合（A = 10k，1k dirs；同一会话）

| 操作 | n | ms（样本） | median |
|---|---|---|---|
| `git --version` | 5 | 366.3,265.9,246.9,221.8,186.0 | **246.9**（该轮负载偏高） |
| `add` 1 路径 | 3 | 227.0,185.1,189.2 | **189.2** |
| `write-tree` 紧接 add 后 | 3 | ~334–478 | **≈400** |
| `write-tree` warm | 3 | 204.0,193.6,182.4 | **193.6** |
| `commit-tree` / `update-ref` | 3/3 | ~170–190 / ~175 | **≈180 / ≈177** |
| 四段合计 | 5 | 855.8,601.8,625.4,656.2,646.0 | **646.0** |
| 冷 `ls-files --others`（全 untracked） | 1 | 444.3 | **444.3** |
| warm `ls-files --others` | 3 | 291.2,299.5,378.6 | **299.5** |

### 2.4 fast-import 单进程（实测）

| 仓 / 结构 | 变更集 | n | ms（样本） | median | <0.3s? |
|---|---|---|---|---|---|
| bare 7k dirs / 70k files | 1 文件 `M inline` | 5 | 223.9,231.6,232.6,239.7,237.9 | **232.6** | ✅ |
| bare 7k dirs / 70k files | 3 文件 | 5 | 214.2,218.0,254.4,217.3,205.2 | **217.3** | ✅ |
| B_7k_70k（有 worktree/gitdir） | 1–3 文件 | 5 | — | **222.3** | ✅ |
| B_7k_70k | 1 删 + 1 新增目录 + 1 改 | 1 | 264.4 | **264.4** | ✅ |
| bare 55k dirs / 55k files | 1 文件 | 5 | 322.7,338.9,395.4,360.4,433.2 | **360.4** | ❌（边缘） |
| bare 55k dirs / 55k files | 3 文件 | 5 | 241.4,342.1,284.8,382.9,378.9 | **342.1** | ❌（边缘） |

**正确性验证**（B 仓，一次 D+A(新目录)+M）：
`git diff --name-status <父> <子>` → `D d00000/f0001.txt` / `M d00001/f0002.txt` / `A d99999/brand/new.txt`；新目录自动创建，删除生效，内容逐字节正确（`git show HEAD:...` 校验）。rc=0。

### 2.5 冷/热 `ls-files --others`（对照 O(F+U)）

| 仓 | 状态 | n | median |
|---|---|---|---|
| A 10k | 冷（无 index，全 untracked） | 1 | **444.3ms** |
| A 10k | 热（index 齐全，0–2 untracked） | 3 | **299.5ms** |
| B 70k | 冷（无 index，7 万 untracked） | 1 | **2752.4ms** |
| B 70k | 热（index 齐全，少量 untracked） | 3 | **1126.8–1520.8ms** |

> 结论：`ls-files --others` 即使“热”仍是 **O(D) 目录枚举**（7k dirs 下 ~1.1–1.5s），不是 O(Δ)；冷态是 O(F+U)（70k 全扫 2.75s）。

---

## ③ fsmonitor 结论

**结论：真实生效（机制级），且三种 gitdir 形态都生效；但收益只在“tracked-only 变更检测”，完整 `status` 反而变慢。**

### 3.1 机制证据（`GIT_TRACE_FSMONITOR=1`）

```
fsmonitor.c:103   read fsmonitor extension successful 'builtin:0.29892.20261101T205204.578253Z:1'
fsmonitor.c:534   refresh fsmonitor
fsmonitor.c:441   fsmonitor_refresh_callback 'd00005/f0001.txt' (pos 52)
fsmonitor.c:464   fsmonitor_refresh_callback CNT: 1
compat/fsmonitor/fsm-path-utils-win32.c:105 DriveType 'D:/...' (3)   # DRIVE_FIXED
```
`git fsmonitor--daemon status` → `fsmonitor-daemon is watching 'D:/...'`。无需管理员（git 内置 daemon，非 Watchman）。

### 3.2 效能实测（B = 70k，7k dirs）

| 命令 | fsmonitor OFF | fsmonitor ON | 变化 |
|---|---|---|---|
| `git status -uno --porcelain` | 473–665ms | **153–168ms** | **≈3× 快** ✅ |
| `git diff --name-only` | 461–479ms | **131–177ms** | **≈3.3× 快** ✅ |
| `git diff-index --name-only HEAD` | 474–518ms | 883–982ms | 变慢 ❌（异常，未能解释，标“推断为未走 fsmonitor 快路径”） |
| `git status --porcelain`（含 untracked） | 490–578ms | **1242–1739ms（median 1415）** | **净负收益** ❌ |
| `git ls-files --others --exclude-standard` | 1127–1521ms | 1480ms | 无收益 ❌（O(D) 枚举不受 fsmonitor 管） |

### 3.3 独立 gitdir + `--work-tree` 形态（任务指定）

| 形态 | daemon | trace | status ON | status OFF |
|---|---|---|---|---|
| 普通 `.git`（A 10k） | watching | extension read ✅ | 276–323ms | 191–231ms |
| `git init --separate-git-dir=<gd> <wt>`（C 10k） | watching | extension read ✅ | 276–323ms | 191–231ms |
| 纯 `--git-dir=<gd> --work-tree=<wt>`（C2 10k） | watching | extension read ✅ | 260–305ms | 196–221ms |

> 三种形态机制均“生效”；10k 规模下 ON 反而慢 ~60–100ms（启动/IPC 开销 > lstat 节省）。**“独立 gitdir 下不生效”的旧疑点：不成立——生效。** 但“生效”≠“有收益”：收益取决于规模（70k tracked-only 检测有 3× 收益）与是否含 untracked 枚举（含则被 O(D) 淹没）。

**对目标组合的意义**：fsmonitor 只替代 `diff-files`/`status -uno` 的 O(F) lstat；它**不能**加速 `ls-files --others`（O(D)），也**不能**加速 `write-tree` 的 cache-tree 重建（O(F)，见 §④）。fast-import 路径完全不读 index，与 fsmonitor 正交。

---

## ④ <0.3s 裁决（含成本拆分与外推）

### 4.1 目标组合（add→write-tree→commit-tree→update-ref）

| 成本项 | 10k | 70k | 备注 |
|---|---|---|---|
| 进程底噪 ×4 | ~4×160–250 ≈ 640–1000ms | ~4×115–130 ≈ 460–520ms | Windows 进程启动 ~100–250ms/次（负载敏感） |
| 索引解析 / Δ add | add ≈160–210ms（底噪+~50–90） | add ≈210ms（底噪+~90） | pathspec 只碰 Δ，索引 mmap 解析 |
| **write-tree（cache-tree 重建，O(F)）** | **≈334–478ms**（warm 193ms） | **≈1016–1227ms（median 1122）**（warm 164ms） | **瓶颈**；perf trace: `cache-tree.c:491` = 1293.6ms/1456ms |
| commit-tree / update-ref | ≈180 / ≈177ms | 127 / 129ms | 基本=进程底噪 |
| **单次合计（实测）** | **646ms** | **1432–1539ms** | — |

**裁决**：
- **10k：不可达 <0.3s（实测 0.65s，2.2× 超标）**。瓶颈是 cache-tree 重建（~0.4s）+ 4 次进程启动。
- **70k：不可达 <0.3s（实测 1.43–1.54s，4.8–5.1× 超标）**。即使把 4 次进程合成 1 次（理论省 ~0.4s），**cache-tree O(F) ~1.1s 仍在**，仍 >0.3s。→ **该组合的瓶颈是算法（write-tree 重建全树 cache-tree），不是进程数。**
- **55 万：推断 ~8.5–9.5s**（`write-tree` ≈1.0s × 550/70 ≈ 7.9s + add ~0.2s + commit/ref ~0.25s + 底噪）。**不可达**。证据等级=推断（10k→70k 斜率近似线性，7× 文件→~4× 重建耗时）。

> 为什么 `git add` 会触发全量 cache-tree 重建：`git add` 只失效变更路径的 cache-tree 节点，但随后的 `git write-tree` 走 `cache_tree_update` 时按索引全表遍历（71k entries），实测 1.1–1.3s；第二次 `write-tree`（cache-tree 已完整有效）回落到 ~150ms。写出的新对象只有 2 个（改文件所在 subtree + root），**开销在遍历/校验，不在写对象**（loose 对象计数实证：add +1、write-tree +2）。

### 4.2 fast-import 单进程（真正 O(Δ)）

| 规模 | 变更集 | 实测/推断 | <0.3s? |
|---|---|---|---|
| 10k（1k dirs） | 1–3 文件 | **208.8ms**（实测, n=5） | ✅ |
| 70k（7k dirs） | 1–3 文件 | **217–233ms**（实测, n=5） | ✅ |
| 70k | 1 删+1 新目录+1 改 | **264.4ms**（实测） | ✅ |
| 55k 文件（55k dirs，宽根） | 1–3 文件 | **342–360ms**（实测, n=5） | ❌ 边缘 |
| **55 万（55k dirs ×10）** | 1–3 文件 | **推断 ≈0.36–0.38s** | ❌（推断） |
| **55 万（窄根，如 7k dirs ×78）** | 1–3 文件 | **推断 ≈0.24–0.26s** | ✅（推断） |

**成本拆分（70k，median）**：进程底噪 ~115ms + 父 commit/root 树读取 + 新 root/subtree 写入 + 小包/loose 对象 + ref 更新 ≈ 217–233ms。**文件总数几乎不影响**（10k 208.8 vs 70k 222.3，+60k 文件仅 +13ms）；**影响项是根树宽度**（7k dirs→55k dirs 增加 ~128ms，≈2.7µs/dir）。

**裁决**：
- **7k/70k：<0.3s 成立（实测 0.22s）**。
- **55 万：不保证 <0.3s**。取决于目录树形状：根宽 55k → ~0.36s（实测 55k-dir 根 + 文件数外推）；根宽约 7k → ~0.25s。**宽平根是主要风险**。
- **若要 55 万稳定 <0.3s：常驻 `git fast-import` 侧车（省去 ~115ms 进程启动）→ 推断 ~0.24s @55k-dir 根，~0.11s @7k-dir 根。**（推断，未实测常驻形态）

---

## ⑤ 落地步骤（不改 opencode 基线的可行路径）

### 5.1 opencode 现状（只读核对）

- 快照用**独立 gitdir + worktree**，存的是 **tree hash**（不是 commit）：
  - `opencode/packages/opencode/src/snapshot/index.ts:70-75`（`gitdir = <data>/snapshot/<project>/<hash>`；`args()` 固定 `--git-dir --work-tree`）
  - `snapshot/index.ts:235-261`：`add()` 已先用 `diff-files` + `ls-files --others` 求 Δ
  - `snapshot/index.ts:146-160`：`stage()` = `git add --all --sparse --pathspec-from-file=- --pathspec-file-nul`（已是 pathspec 增量）
  - `snapshot/index.ts:318-347`：`track()` = `add()` → `git write-tree`（**正是 O(F) 瓶颈点，line 340-341**）
  - `snapshot/index.ts:349-380`：`patch()` = `add()` → `diff --cached --name-only <hash>`
  - `snapshot/index.ts:382-399`：`restore()` = `read-tree <tree>` + `checkout-index -a -f`
  - `snapshot/index.ts:331`：初始化时显式 `core.fsmonitor=false`；同一文件 line 25-27 的 `core/cfg` 数组**不含** fsmonitor 的 `-c`
  - `opencode/packages/core/src/git.ts:386`：另一条 create 路径同样写 `core.fsmonitor=false`；`git.ts:530-545` 是 core 层 `writeTree`/`captureTree`

### 5.2 三档判定

| 档 | 项 | 判定 | 最小改动点 / 说明 |
|---|---|---|---|
| **可挂（不改基线）** | fsmonitor 开启 | **部分可挂（不持久）** | 对**已存在**的快照 gitdir 执行 `git --git-dir=<snapshot gitdir> config core.fsmonitor true`；后续 `snapshot/index.ts` 的 git 调用不传 `-c core.fsmonitor=false`，会继承该配置。但**新项目首次 init 仍写 false**（line 331）→ 不持久、不可作为正式方案。 |
| 同上 | 外部只读采集器跑 `add/write-tree/commit-tree/update-ref` | **可挂（但输出无人消费）** | 可对旁路自建 gitdir 跑该组合，不触碰基线；但 opencode 不读该结果 → 仅取证/对照可用。 |
| 同上 | 外部 fast-import 采集器（写独立 ref/gitdir） | **可挂（旁路），但需消费点** | fast-import 可完全在基线外运行、写自己的 ref；要“生效”必须让基线读它 → 归入“需改基线”。 |
| **需改基线** | 开启 fsmonitor | **需改基线（1 行 × 2 处）** | `snapshot/index.ts:331` 改 `true`；`core/src/git.ts:386` 同步改 `true`（否则 core 路径仍 false）。**注意**：仅对 tracked-only 检测有收益；`add()` 里的 `ls-files --others`（line 242）仍是 O(D)，需另配 `core.untrackedCache`（已开，line 336）或改 watcher 供 Δ。 |
| 同上 | 把 `add()+write-tree` 换成 fast-import | **需改基线（核心）** | 复用 `add()` 已算出的 Δ（`snapshot/index.ts:258-261` 的 `all`），改 `track()`（line 318-347）：构造 `commit refs/... + from <last> + M/D <path>` 流，跑 `git fast-import`，取 `rev-parse <ref>^{tree}` 作为快照 hash。`patch()`（line 349-380）需从 “index vs tree” 改为 “tree vs tree”（`git diff-tree`），因为 fast-import **不更新 index**（否则 index 陈旧，`diff-files` 会报全量）。`restore()`（line 382-399）对 tree 仍成立，无需改。 |
| 同上 | core 层同等改造 | **需改基线** | `core/src/git.ts:530-545`（`writeTree`/`captureTree`）是另一实现面，若该路径在用需同步。 |
| **需新增旁路进程** | 常驻 `git fast-import` 侧车 | **需新增旁路 + 基线小改** | 长驻一个 fast-import 进程（stdin 持续喂 delta），每快照 `commit` 一次；省 ~115ms 进程启动，是 55 万稳定 <0.3s 的关键（推断 ~0.24s @55k-dir 根）。需基线/消费点读侧车产出的 ref。 |
| 同上 | 常驻 libgit2 / isomorphic-git 侧车 | **需新增旁路（新依赖）** | 进程内完成 add/tree/commit/ref，无 CLI 启动；但引入原生依赖（libgit2）或纯 JS 慢实现（isomorphic-git 在 70k index 上未必达标），需评估。 |

**最小改动总结**：
- 若只要“70k 快一点”：`snapshot/index.ts:331` + `core/src/git.ts:386`（fsmonitor=true）→ 省 `diff-files` ~300ms，但 `write-tree` 1.1s 与 `ls-files --others` 1.1s 仍在。
- 若要“70k <0.3s”：必须替换 `track()` 的 `add()+write-tree`（line 340-341）为 fast-import 路径，并改 `patch()` 的 diff 基准（line 349-380）。**这不是纯配置能达成的。**

---

## ⑥ 其他算法 / 空间换时间对照

| 算法 | 复杂度（单次） | 本机可行性（Win/NTFS/非管理员） | 备注 / 实测或推断 |
|---|---|---|---|
| **git fast-import（from+M/D）** | O(Δ + 根宽 + 深度) | **本机可达（已实测）** | 70k **217–233ms**；55k-dir 根 342–360ms；需要 delta 路径 + 文件内容（或 blob sha） |
| git 目标组合（add/write-tree/commit-tree/update-ref） | **O(F)（cache-tree 重建）** + O(Δ) | 本机可达 | 70k **1432ms**；瓶颈 write-tree 1122ms |
| Merkle 树（自建，持久化子树 oid） | O(Δ·depth + 各祖先目录条目数) | 本机可达（需侧车） | fast-import 即是其工程化；自建可省进程启动 |
| 内容寻址 CAS（blob 去重） | O(Δ 字节) 哈希 | 本机可达 | 大文件哈希成本按 Δ 字节走；与 git 对象库天然一致 |
| 滚动校验 RDC / rsync | O(Δ·窗口) | 本机可达 | 本地盘必要性低；适合超大二进制/跨机同步；额外 CPU |
| 持久 manifest（path→size/mtime/hash） | O(Δ) 查表 + O(F) 内存 | 本机可达（需侧车） | 常驻内存，watcher 驱动时无 O(F) 扫描；内存 ~F×数十字节 |
| 事件流 RDCW（ReadDirectoryChangesW） | O(Δ) 实时 | **本机可达** | 非管理员；opencode 生态已有 `@parcel/watcher`；需处理溢出/重扫 |
| 事件流 USN Journal（NTFS） | O(Δ) 实时，可回溯 | **需管理员** | 读 USN journal 需提权；能覆盖 RDCW 丢事件，但不适合非管理员部署 |
| 批处理 / debounce | —（降频） | 本机可达（配置） | 不降单次成本，只降频率；与“单次 <0.3s”正交 |
| 内存缓存（index/cache-tree 常驻） | O(Δ) 查表 | 本机可达（需侧车） | 免 index 解析；libgit2/isomorphic 侧车可实现 |
| 磁盘 CAS（独立对象库） | O(Δ) | 本机可达 | 写放大；需 GC/去重 |
| CPU 并行 / 分片 | O(F/P)（扫描类） | 本机可达 | 对 `ls-files`/lstat 类有效；**`write-tree`/fast-import 单线程**，分片需多 ref 再合并，复杂度高 |
| ProjFS（Projected File System） | —（按需物化） | **需管理员/需启用 Windows 功能** | 用于虚拟化按需读取，不是变更检测/快照方案；不适配本目标 |
| reflink（CoW clone） | O(1) 元数据 | **NTFS 不支持**；ReFS 支持有限且需管理员/格式化 | 本机 NTFS 不可达；不能解决“记录哪变了” |
| `index.version=4` + `feature.manyFiles` + `index.threads` | 降低 index 读写常数 | 本机可达（已实测） | **对 `write-tree` 重建无改善**：70k 仍 1032–1227ms（opencode 已开这些，line 333-336/388-390） |
| `core.untrackedCache` | 降低 untracked 枚举 | 本机可达（已实测） | 70k `status` 522ms、`ls-files --others` 1340–1696ms，**收益不明显**（我们的合成仓目录数多、变动频繁） |
| `core.splitIndex` | 降低 index 写/解析 | 本机可达（未测） | **推断**：对 `add` 的 O(F) 索引写有边际收益，**对 cache-tree 重建无帮助**；未实测，标不可判定 |

---

## ⑦ 不可判定项与实验清理说明

### 7.1 不可判定 / 未实测（明确标注，不编造）

1. **55 万文件的 fast-import 实测未完成**：直接 `fast-import` 建 550k 初始树在 **280s 内未完成**（超时中断），因此 55 万结论为**推断**（基于 70k 与 55k-dir 根实测的宽度斜率 2.7µs/dir）。
2. **常驻 fast-import 侧车未实测**：节省 ~115ms 进程启动为**推断**；未构建常驻形态。
3. **`diff-index` 在 fsmonitor ON 下反而变慢（883–982ms）**：原因未定位，标“不可判定/待查”，未作为结论依赖。
4. **fsmonitor 在真实大仓（非合成、含 `.gitignore`/子模块/长路径）的收益**：未测；本报告结论限于合成仓。
5. **55 万真实目录形状**：合成仓为扁平 `d%05d/f%04d`；真实仓根宽/深度不同，fast-import 成本随之变化（已给出宽度斜率，但未在真实仓验证）。
6. **`core.splitIndex`、libgit2/isomorphic-git 侧车**：未实测，标推断/不可判定。
7. **负载敏感性**：所有 ms 均受同机并行负载影响（`git --version` 105–259ms 浮动）；本报告用“同会话 baseline + 多采样 median”降低偏差，但**跨会话数字不可直接相减**。

### 7.2 实验清理

- 所有临时仓/脚本建于 `test_reports/investigation/post_snapoff_20261102/_tmp_algo/`（A_1k_10k、B_7k_70k、C_sep_gd、C2_pure_gd、bare_7000d_10x、bare_55000d_1x、probe_gen、*.py）。
- 已删除上述自建临时目录（仅删自己创建的 `_tmp_algo/`；未触碰 `opencode/`、`public/`、`.trae/rules/`、`AGENTS.md`、任何配置、dev/核/桥进程）。
- 未修改 `opencode/` 基线；所有 git config 只写入临时仓自身。
- fsmonitor daemon 均以 `git fsmonitor--daemon stop` 在临时仓内停止（未 kill 任何全局进程）。

### 7.3 复现命令（关键）

```powershell
# 1) 建仓 + 首次提交
python _tmp_algo\gen.py <root> 7000 10
python _tmp_algo\run_scale.py <root>

# 2) 目标组合分段计时
python _tmp_algo\measure_final.py <root>

# 3) fast-import 单进程快照（核心）
git -C <root> rev-parse HEAD
#  stdin:
#   commit refs/heads/<branch>
#   committer algo <a@b.c> <unix> +0000
#   data 5
#   delta
#   from <parent>
#   M 100644 inline d00000/f0000.txt
#   data 3
#   abc
git -C <root> fast-import --quiet

# 4) fsmonitor 对照
git -C <root> config core.fsmonitor true
git -C <root> status -uno --porcelain        # arm
git -C <root> status -uno --porcelain        # 计时
git -C <root> fsmonitor--daemon status
$env:GIT_TRACE_FSMONITOR=1; git -C <root> status -uno --porcelain; Remove-Item Env:\GIT_TRACE_FSMONITOR
```

---

## 附：证据分级说明

- **实测（强）**：本机临时仓直接计时 + 多次采样 + 必要时 trace/对象计数/内容校验。
- **推断**：基于实测斜率/宽度的线性外推，已标注公式与不确定度来源。
- **不可判定**：超时、未测、或现象未解释，单列于 §7.1，不并入结论。
