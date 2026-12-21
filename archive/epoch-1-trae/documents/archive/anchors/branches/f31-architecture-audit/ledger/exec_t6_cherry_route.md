# f31 · Q9-T6 核实与处置记录（exec_t6_cherry_route.md）

> **锚位**：f31「B2 执行批」Q9-T6 核实件（依据 = `debt_intake.md §七 T6`；人类批复见 `reconcile_C01.md §九` 重呈区）。用途 = 「T6 核实」的核实结论 + **切除呈裁材料**（G-f31-2 / 主线程）。
> **人类原话（2026-10-18，经主线程转达）**：「大概率是我们放弃的 cherry 2.0 的路线。那个仓已经是我们废弃的路线。如果是 cherry 2.0 的路线，则直接可以切了」。
> **纪律**：本件全程只读（预检脚本 = `test_reports/f31/t6/precheck_t6.py`）；**未执行任何删除**——核实发现切除拓扑受阻（§二），按「若非/证据不足 → 返回证据并停」处置。
> **撰写时间**：2026-10-18；执行者：f31 L1（内联核实 + 预检脚本 + git 只读探针）。

## 一、核实结论：cherry 2.0 路线 = 确认

| 检查项 | 实测 | 证据 |
|---|---|---|
| package.json 名/版本 | `CherryStudio` / **`2.0.0-rc.4`** | `cherry-studio/package.json`（read 回显） |
| 分支/HEAD | `main` @ `03d266e029`（2026-08-02 "fix(provider-registry)…"） | `git branch` / `git log -1` |
| 设计体系特征 | `DESIGN.md` = "Cherry Studio Design System"（v2 设计 token 体系，引用 `packages/ui/docs/design-token-system.md`） | DESIGN.md head 回显 |
| v2 残留目录 | `v2-refactor-temp/`（README.md、docs、tools） | 枚举回显 |
| 近 7 天活动 | **0 文件**（排除 node_modules/.git/out/dist/build） | precheck 输出 |
| 规格/模块/文档引用 | `.trae/specs` / `modules` / `.trae/documents` 三域对 `cherry-studio/(packages\|src\|DESIGN\|docs)`、`design-token-system`、`v2-refactor-temp` **零命中** | grep ×3 回执 |
| 根脚本引用 | `start_dev.py` / `run_pnpm.py` / `bridge_guardian.py` 零命中 | precheck 输出 |

→ **`cherry-studio/` 工作树 = 已弃置的 cherry 2.0 路线（2.0.0-rc.4），确认无误。**

## 二、阻断发现（决定性）：该目录同时是 v1.9 的 git 公共目录宿主

- `cherry-studio-v1.9/.git` = **文件**：`gitdir: D:/eureka_agent/cherry-studio/.git/worktrees/cherry-studio-v1.9`；
- `git -C cherry-studio-v1.9 rev-parse --git-common-dir` = **`D:/eureka_agent/cherry-studio/.git`**；
- `git worktree list`：两个 worktree —— `cherry-studio`（main / `03d266e0`）＋ `cherry-studio-v1.9`（detached / `da22fb79` = v1.9.13 发布提交）；
- 仓库 refs 同时含 `main`（2.0 线）与 `v1.9.0~v1.9.13` tags；remotes = `origin`(CherryHQ) / `github`(jopsammy 1-9-13 fork)；
- `.git` 体量：**pack 315,233 objects / 380.55 MiB**（`count-objects -vH`）——**v1.9 的全部历史/对象/refs 与 worktree 元数据都在其中**；
- v1.9 工作树另有 **516 项未提交改动**（eureka S1+ 改造面；`git status --porcelain` 计数）——必须保持索引/引用一致；
- 2.0 工作树体量：8,023 文件 / 515.1 MB（excl `node_modules`/`.git`）＋ `node_modules`（247 顶层包）。

**判定：直接删除 `cherry-studio/` 将摧毁 v1.9 的 git 根基（历史 / 链接 / 差异核验能力）——「直接切除」在字面形态上不可执行（该目录 ≠ 独立废弃仓，而是 v1.9 的宿主）。**
（与 A-02 早期判定一致：`cherry-studio/` = 「在册·功能宿主（v1.9 的 git worktree 宿主 + v2 参考面；零 eureka 痕迹）」。）

## 三、候选处置方案（呈裁：请人类/主线程选 A/B/C）

### A（轻量切·保 `.git`）——推荐；可逆
- **动作**：删除 `cherry-studio/` 下**除 `.git/` 外**的全部内容（2.0 工作树 ≈515MB + `node_modules`）→ 保留 `.git/`（v1.9 宿主）。
- **可逆性**：2.0 工作树 `git status` = **0（全 tracked、无本地改动）** → 在 `.git` 完好前提下 `git -C … checkout -- .` 可完整还原；`node_modules` 可重建。
- **副作用**：目录变为「仅 `.git` 的宿主目录」（建议置 README 说明）；`git -C cherry-studio status` 将显示全量删除（无害但易误读）。
- **前置**：全树引用终扫（含 `.trae/documents` 之外的通用扫描）+ 改前快照（manifest + 关键文件）+ G-f31-1 逐项闸门 + 执行后 v1.9 完整性复算（status 516 项逐项不变、log/objects 可达）。

### B（彻底切·git 独立化手术）——深度，需演练
- **动作**：先将公共 `.git` 转为 v1.9 自持（worktree 转正：迁移元数据、修 `.git` 链接、校验 516 项状态），全量 `git bundle --all` 快照后，再整删 `cherry-studio/` 残余目录。
- **风险**：git 手术 + 516 项未提交改动的一致性；须独立执行批 + 人类在场 + 先演练；**不建议在 W1 并行期执行**。
- **说明**：即便 B 案也**不应删 2.0 历史对象**（与 v1.9 历史共享同一仓库）——可切者仅为工作树内容与目录壳。

### C（维持现状）
- 仅登记（v1.9 依赖该宿主）；0 动作；空间不回收。

## 四、器械自检（观测动作发生性）

- 预检脚本实跑回显（`.git` 类型 / worktree 元数据 / 版本 / mtime / 引用扫描）；git 只读命令回执（`count-objects -vH` / `worktree list` / `branch` / `tag` / `status 行数`）在案。
- 非空计数：8,023 files / 315,233 objects / 380.55 MiB / 516 项 status / 52 顶层项——观测确发生。

## 五、状态与接续

- **T6 = 核实完成；切除呈裁**（未执行任何删除；零变更，回退点 = 现状）。
- 接续：主线程/人类选定 A/B/C → 若 A：立执行批（快照 + G-f31-1 + 复算）；若 B：独立执行批（bundle 快照 + 演练 + 人类在场）；若 C：登记结案。

## 六、执行结果（T6-A，2026-10-19）

> **授权**：人类裁定「T6 = ①A 删非 .git 内容（可逆）」（2026-10-18，经主线程转达）；按 f31 执行期口径执行（先列后删 + 保留 `.git` + 可逆证明）。

- **先列后删**：删前记录 = `test_reports/f31/t6/pre_delete_records.txt`（52 顶层项逐项 size/文件数；`.git` 403,504,783 B；`git status` cs=0 / v19=556；HEAD/pointer 在案）。
- **删除**：`node_modules` 先行（93.9s）→ 其余 50 项（保 `.git`；50/50 OK）；脚本 = `t6a_delete.py`（幂等、逐项打印、缺 `.git` 即 REFUSE）。
- **删后核验**（`test_reports/f31/t6/post_delete_records.txt`）：残余顶层 = **仅 `.git`**；**v1.9 完整** = status **556 行（与删前一致）** / HEAD `da22fb79` / log 正常 / worktree 双链完好 / v19 `.git` 指针原样；`.git` = 384.8 MB 保留；cs 经 `.git` 仍可 `rev-parse HEAD`（`03d266e0`）；cs `status` 显示 7631 项删除（预期态，无害）。
- **回收 ≈ 2.2 GB+**（node_modules ≥1.62GB 实测下限〔删前 12s 上限 CAP〕+ 其余 ~0.60GB）。
- **回退法（可逆证明）**：2.0 工作树删前 `git status` = 0（全 tracked）→ 在 `.git` 完好前提下 **`git -C cherry-studio checkout -- .` 可完整还原**全部工作树文件（含 7631 项）；`node_modules` 可 `pnpm install` 重建；git 对象（315,233）未动兜底。**注**：还原为「如需」选项——人类已裁该路线可弃。
- **T6 = 已闭合**（裁定 A 执行完毕；`reconcile_C01 §九` 回执链闭合）。
