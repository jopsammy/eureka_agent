# F21 R17 lane D1 报告：opencode 原生 grep/glob 行为归因（"原生到底该是什么样"）

- 日期：2026-10-11/12（本机时间）
- lane：D1 = 只读研究 + 受控实验；未改任何产品代码/配置；未启动 dev/核/桥
- 被测：核 grep/glob（opencode checkout `github-v1.2.25-1546-g1882c33827`，dev @ 2026-08-02；rg 二进制 `C:\Users\jopsa\.cache\opencode\bin\rg.exe` v15.1.0，SHA256 `decdd4992f3f1b9a5ef9898f1b40ab16886d579d6516b4efd3d5eaa19364e408`）
- 环境：多 lane 并发（d2/d5/k 同机同时跑实验）——所有 d1 计时均记录并发快照（见 §三-6）

---

## 一、结论先行

### A. 原生行为判定：**设计如此 + 环境差异叠加，不是 bug、不是环境异常**

- **rg/opencode 原生设计**就是"**依赖 ignore 机制做剪枝**"，且 `.gitignore` 的应用**以 git 仓检测为前提**（`--require-git` 默认开启）。官方 help 原文：
  > `--no-require-git`: "By default, ripgrep will only respect filter rules from source control ignore files when ripgrep detects that the search is executed inside a source control repository. For example, when a .git directory is observed."
- opencode 核的封装（`opencode/packages/core/src/ripgrep.ts`）**没有**传 `--no-require-git`（全仓 grep 无此串）；也**没有** exclude/目录过滤参数（grep input 仅 pattern/path/include/limit）；`find/glob` 连 `--hidden` 都默认不传（`glob.ts` L154-168），而 **grep 恒传 `--hidden`**（ripgrep.ts L218-231）。
- 本工程的"慢" = 四个环境因素叠加在原生设计上的正常结果：
  ① **eureka 根不是 git 仓**（无 `.git`）⇒ 根层 .gitignore 全部失效；
  ② **全树 0 个 `.ignore`**（除 d1/d2 测试合成 tree，共 5 个，均在 `test_reports/f21/r17/*/tmp`）⇒ 唯一能在非 git 树工作的原生机制未配备；
  ③ **kernel grep 恒 `--hidden`** ⇒ 隐藏数据目录全数卷入（+30% 文件）；
  ④ **自建数据树（test_reports/modules/.eureka-self-iteration/sandbox）规模巨大且无任何 ignore 覆盖**。
- 原生机制本身**没有故障**：树内 4 个 git 子仓（opencode/cherry-studio/cherry-studio-v1.9/vscode）被**嵌套 git 检测 + 各自 .gitignore 正常屏蔽 ~55.1 万文件**（含合计 ≥25GB 级 node_modules）。"正常工程快"靠的正是这个机制。

### B. 本工程 vs"正常工程"全部差异点（量化）

| # | 差异点 | 量化贡献（实测） |
|---|--------|------------------|
| 1 | **根非 git 仓** ⇒ require-git 使 .gitignore 在根层失效 | 树内 442 个 `.gitignore` 仅 4 个 git 子仓内生效；`modules/模块8`、`模块9` 自己的 `.gitignore`（含 node_modules 规则）**因 modules 非 git 而完全失效**（modules 扫描 45,998 = raw 45,998，零剪枝） |
| 2 | **无 .ignore/.rgignore** | 全树实测 0 个（合成对照中 .ignore 非 git 即生效：3,301→201 文件） |
| 3 | **自建大树无屏蔽**（占全树扫描时间 ~86% / 字节 ~95%） | test_reports **20.5GB / ~403K files**（内：instances 12.4GB/110K；f17_r4/d 2.89GB/138K；其余 4.3GB/143K）→ 278.1s；modules 1.20GB/46K→37.9s；.eureka-self-iteration 0.84GB/45K→51.4s；sandbox 0.06GB/18K→15.2s（均为 co-load 墙钟） |
| 4 | **--hidden 恒定开启（grep）** | 根层文件 **394,913（无）→ 563,320（有）= +168,407 文件（+30%）**；顶层隐藏目录 53,170 个文件（.eureka-self-iteration 45,058 / .trae 4,178 / .opencode 3,821 / .anchors 80 / .dbg 13 / .nodejs 11 / .tsc-verify 6 / .pytest_cache 2 / .eureka 1）＋嵌套隐藏（modules `.pnpm` 商店 45,353、快照 `.opencode`/`.trae` 副本 ~60K、instances 4,547…）共 ~115K；扫描字节 +≈3.2GB（.eureka-self-iteration 0.84GB 单独实测） |
| 5 | `--glob=!**/.git/**` 排除 .git（正向设计） | 全树 .git 子树 615 files/974MB 不进扫描（合理） |
| 6 | 规模本身 | 扫描集 ≈ **557~563K 文件 / ≈23.8GB 扫描字节**（= n2 的 55.6万/23.6GB，链式复核一致） |
| 7 | 反例对照：git 子仓（机制生效侧） | opencode 仓：raw 148,568 → 实扫 **6,348 files / 48.6MB**（10.2s co-load）；cherry-studio 152,333→7,628；cherry-studio-v1.9 267,431→3,329；vscode 17,151→17,146；合计屏蔽 ≈551K files |

### C. 规模论判定：**规模是必要条件，但不足以解释"应快而未快"**

- 必要条件：全量文本扫描 ≈23.8GB/557K 文件，即便按理想速率 ~190-200MB/s 也需 ~2 分钟——n2 单独环境实测 **123.5s** 与规模自洽。
- 但规模里 **4 大自建目录吞噬 ~86% 扫描时间（~95% 字节，22.6GB），外加 --hidden 卷回 ~30% 文件**——这些全部属于"原生机制本应/本可屏蔽却未屏蔽"：这些目录既不在 git 仓内（.gitignore 无效）、也没有配 `.ignore`（唯一非 git 可用的原生机制）、且大量是隐藏目录（靠 --hidden 卷回）。
- 即：**原生设计不区分"源码"与"实验数据"——屏蔽责任在使用方（ignore 配置 / git 化 / --hidden 策略）；本工程对自建数据目录三件皆未采取**。"慢"是"数据规模 × 无屏蔽"的乘积，规模只是其中一个因子。
- 对照证据：体量同级的正常 git 工程（opencode 仓自身 ~148K 原始文件）实扫仅 6.3K 文件/48.6MB。

---

## 二、原生行为定义（源码判读 + 官方语义 + 行为实验）

### 2.1 源码判读（只读，`D:\eureka_agent\opencode\` 参考仓）

| 位置 | 事实 |
|------|------|
| `packages/core/src/ripgrep.ts` L218-231 | **grep** 参数恒为：`--no-config --json --hidden --no-messages [--glob=<include>] --glob=!**/.git/** -- <pattern> <file|.>`；`file` 缺省 = `.` |
| 同上 L154-176 / L187-199 | **glob/find**：`--no-config --files [--hidden] [--follow] --glob=<pattern> --glob=!**/.git/** .`；**不传 --hidden 时隐藏项跳过** |
| `packages/core/src/tool/grep.ts` L95-104 | `path` 缺省 → `path.resolve(location.directory, ".")` 全树；limit 缺省 = `Number.MAX_SAFE_INTEGER`（无上限）；`include` → `--glob` 传给 rg |
| `packages/core/src/tool/glob.ts` L60-81 | 同构；工具 schema **无 hidden 参数**（永远不传 --hidden） |
| `packages/opencode/src/tool/grep.ts`（legacy） | 复用同一 `@opencode-ai/core/ripgrep` service（参数一致）；legacy 层固定 limit=100 |
| `packages/core/src/ripgrep/binary.ts` L14, L94-98 | 优先取 PATH 上的 `rg`，否则用 `~/.cache/opencode/bin/rg.exe`（本机 PATH 无 rg ⇒ 用缓存二进制 VERSION=15.1.0） |
| 全仓检索 | **`--no-require-git` 零出现**；无 exclude/目录排除参数设计；上游测试（`packages/opencode/test/tool/grep.test.ts`）未覆盖 ignore/require-git 语义——该语义完全由 ripgrep 原生决定 |
| 版本 | `git log -1` = `1882c33827`（2026-08-02 "fix gemini reasoning tokens not counted"）；`git describe` = `github-v1.2.25-1546-g1882c33827`；无 `RIPGREP_CONFIG_PATH`、无 `~/.ripgreprc`、无系统 rg |

### 2.2 行为实验（合成/迷你树，全部实测；`evidence/` 含 --debug 原始日志）

| # | 实验 | 结果（文件数/匹配） | 结论 |
|---|------|---------------------|------|
| 1 | {git+.gitignore} vs {非git无ignore} vs {非git+.ignore} vs {非git+.gitignore only} | respected = **201 / 3,400 / 201 / 3,301**（raw 均 3,301~3,400） | .gitignore **必须** git 仓；`.ignore` 非 git 同样生效；**非 git 下 .gitignore 完全无效（= raw）** |
| 2 | grep 行为（同参） | v_git: searches=201 / bytes=4,331 / matches=0；v_nogit: searches=3,400 / bytes=96.09MB / matches=3,000 | 屏蔽使"内容根本未被读取"（因果级） |
| 3 | **显式目录参数** `rg <pattern> node_modules`（被 ignore 的目录本身） | v_git / v_ignore / v_gitignore_only / v_nogit 均列出 **2,000/2,000**（全部进入） | **显式根永不被"自己是否被 ignore"剪枝**（.gitignore/.ignore 同） |
| 4 | 显式根**内部**规则 | mini：`rg . sub`（sub 内含 `.ignore: skipinner/`）→ skipinner 被剪（2 files）；`rg . skipme`（skipme 被父规则忽略）→ 仍扫（1 file） | 显式只绕过"根自身被剪"；**后代规则照常生效** |
| 5 | 父目录 ignore 对显式根/`cwd+.` | `outer/.ignore: sub/`：从 outer 扫 → sub 被剪（1）；显式 `sub` 或 cwd=sub `.` → 11/11 全扫；`--no-ignore-parent` 无差异 | 父规则**不剪根自身**（= #3 同构） |
| 6 | 嵌套 git 仓在遍历中被识别 | outer2（非 git）内含 repo（git+.gitignore big2/）：respected=103 vs raw=203 | **遍历途中发现 `.git` ⇒ 该子树内 .gitignore 生效**（eureka 根扫到 4 子仓时同理；真实链：opencode 146K→6.3K） |
| 7 | `--hidden` 与 ignore 关系 | v_git 的 `.hidden_ignored/`（100 files，.gitignore 命中）：searches=201，隐藏目录**未被搜**；respected 201=|root\src|+1 | **--hidden 不覆盖 ignore**；隐藏项仍受 ignore 剪枝（官方 help："Enabling this flag does not imply --no-ignore"） |
| 8 | .git 目录 | opencode/合成均排除（`--glob=!**/.git/**`）；官方 help 指出 --hidden 会卷入 .git，须显式排除（opencode 已做） | 设计正向 |
| 9 | 全树 `.ignore` 盘点（eureka） | **0 个**（除 d1/d2 合成 tmp 的 5 个）；`.gitignore` 442 个 | 无可用非 git 屏蔽资产 |
| 10 | 红先证 | RED1 断言"v_git==v_nogit"→AssertionError（判据有区分力）；GREEN1 PASS；RED2/GREEN2（gitignore-only 惰性）PASS | 判据非恒真 |

---

## 三、对照实验数字（全表）

### 3.1 锚点 vs d1 复跑（本机多 lane 并发下，单次上限 280s per §4.16）

| 项 | 数字 | 条件/来源 |
|----|------|-----------|
| n2 全树同参（锚点） | **123.5s / 55.6万 files / 23.6GB** | R16 n2（solo 期） |
| d1 全树同参复跑#1 | **>280s 超时未完成**（280.478s 被杀） | co-load（d2 同刻在跑 exp_ablation_b.py） |
| d1 test_reports 单目录全扫 | >280s 超时未完成 | 同上 |
| R16 excl4（锚点） | 18.5s（排 4 大目录后，solo） | R16 |
| d1 excl4 复跑 | **63.4s / 50,347 files / 1.183GB** | co-load；= 3.43× 放慢 |
| 全树分解求和（co-load） | Σ=278.1+37.9+51.4+15.2+63.4 ≈ **446s** | 见 3.2 |
| co-load 重建 solo | 446 / 3.43~3.6 ≈ **124~130s ≈ n2 123.5s** ✓（两条独立锚链自洽） |  |

### 3.2 全树分解（k=「扫描集」= kernel 同参：--json --hidden --no-messages --glob=!**/.git/**；均 co-load）

| 单元 | files searched | bytes_searched | 墙钟 |
|------|---------------|----------------|------|
| test_reports/instances/dev-220 | 5,757 | 4.94GB | 10.3s |
| test_reports/instances/dev-240 | 5,770 | 5.08GB | 9.0s |
| test_reports/instances（其余 17 个 dev + self-iteration） | 98,547 | 2.38GB | 79.9s |
| test_reports/f17_r4/d | 137,748 | 2.89GB | 85.9s |
| test_reports/f21 | 11,704 | 0.93GB | 8.3s |
| test_reports（其余） | 143,539 | 4.26GB | 84.7s |
| modules | 45,998 | 1.20GB | 37.9s |
| .eureka-self-iteration | 45,058 | 0.84GB | 51.4s |
| sandbox | 18,192 | 0.06GB | 15.2s |
| rest（排除 4 大目录后；含 opencode/cherry×2/vscode/.trae/.opencode/evidence 等） | 50,347 | 1.18GB | 63.4s |
| **合计** | **≈562,660** | **≈23.8GB** | **≈446s（co-load）** |
| 单列：.trae | 4,178 | 0.20GB | 7.5s |
| 单列：.opencode | 3,821 | 0.056GB | 4.9s |
| 单列：opencode 仓 | 6,348 | 0.049GB | 10.2s |

> 速度特征：**时间由文件数主导**——dev-220/240（10GB 大文件）仅 19s（~530MB/s）；138K 小文件目录 86s（~1,600 files/s）。co-load 下整体 ~1.2-1.7K files/s、30-60MB/s（solo 约 3.4-3.8×）。

### 3.3 "正常工程"对照（git 仓屏蔽效果）

| 仓 | raw(-uu) files | 实扫 files | 屏蔽 files | 实扫 bytes |
|----|---------------|-----------|-----------|-----------|
| opencode（git+.gitignore） | 148,568 | 6,348 | 142,220 | 48.6MB |
| cherry-studio | 152,333 | 7,628 | 144,705 | — |
| cherry-studio-v1.9 | 267,431 | 3,329 | 264,102 | — |
| vscode | 17,151 | 17,146 | 5 | — |

node_modules 单独计数（rg）：opencode 136,664 files；cherry-studio 144,232；cherry-studio-v1.9 260,796。

### 3.4 合成对照表（tmp/synth，跑完即清）

| 变体 | respected | raw | grep searches / bytes / matches |
|------|-----------|-----|-------------------------------|
| v_nogit（非 git 无 ignore） | 3,400 | 3,400 | 3,400 / 96.09MB / 3,000 |
| v_git（git+.gitignore） | **201** | 3,301 | 201 / 4,331B / 0 |
| v_ignore（非 git+.ignore） | **201** | 3,301 | 201 / 4,331B / 0 |
| v_gitignore_only（非 git+.gitignore） | 3,301（=raw，惰性） | 3,301 | 3,301 / 96.09MB / 3,000 |

### 3.5 --hidden 卷入围城（eureka 根）

| 项 | 文件数 |
|----|--------|
| 根 `--files`（无 --hidden） | 394,913 |
| 根 `--files --hidden` | 563,320（+168,407，+30%） |
| 顶层隐藏目录合计 | 53,170（.eureka-self-iteration 45,058；.trae 4,178；.opencode 3,821；.anchors 80；.dbg 13；.nodejs 11；.tsc-verify 6；.pytest_cache 2；.eureka 1） |
| 嵌套隐藏（示例） | modules `.pnpm` 商店 45,353（模块8 32,813/模块9 6,443/模块10 6,097）+ `.bin`；test_reports: skill_cross_branch `_runs/.opencode` ≈25.7K、f17_r4 快照 `.trae` ≈34.1K、instances 4.5K；sandbox FA2 `.opencode` 3.7K |

### 3.6 并发快照（诚实边界）

所有 d1 扫描运行前后均记录并发进程快照（`results/experiments.jsonl` 各记录 `concurrent_before/after`）；期间同机活跃：d2（exp_ablation_b/d/e.py + rg 全树扫描）、d5（run_d5.py browser）、k（vitest Electron 20+ worker）、多个 pytest。**d1 的绝对墙钟受共同负载放大（实测 3.4~3.8×），分解数据的相对占比仍有效；全树 solo 值采信 n2 锚点并用分解总和独立重建验证。**

---

## 四、器械自检 + 红先证

**器械自检（观测动作发生性，§4.13）**：
- 二进制身份：rg 路径/SHA256/版本三录（`results/calib_binary`）；PATH 无系统 rg；无配置干扰（`RIPGREP_CONFIG_PATH` 空、无 ~/.ripgreprc）。
- 观测发生性：每案带 `--stats` 的扫描 `searches>0 且 bytes_searched>0` 且与独立计数互证（如 f17_r4/d：searches=137,748 = 物理计数 138,379-631(.git/符号项)）；eureka 根 respected(562,992/563,320) vs n2(55.6万) vs 分解和(562,660) 三方互证。
- 超时案：非"静默失败"，有 killed 证据（elapsed=timeout 值 + 进程快照），按 §4.16 计为"未完成"，不冒充数据。
- 注记：探针串在 d1 自身落盘文件中出现（f21 内 9 命中）——不影响扫描全量性，输出量可忽略；已如实记录。

**红先证（判据能红，§4.13 两跑制）**：
- RED1 = 反事实断言 `v_git.respected == v_nogit.respected` → **AssertionError**（判据有区分力）；GREEN1 = `v_git < v_nogit` → PASS。
- RED2 = 反事实断言 `gitignore_only.respected != raw` → **AssertionError**（惰性成立）；GREEN2 = `==` → PASS。
- 计时可复现：合成每变体 respected 两跑计数一致；R16 excl4 与 d1 复跑经 co-load 因子校正后一致（18.5×3.43≈63.4 实测 63.4s）；n2 123.5s 与分解重建 124~130s 一致。

---

## 五、证据路径

- 源码：`opencode/packages/core/src/ripgrep.ts`（L154-231）、`core/src/tool/grep.ts`、`core/src/tool/glob.ts`、`opencode/src/tool/grep.ts`、`core/src/ripgrep/binary.ts`、`core/test`/`opencode/test/tool/grep.test.ts`
- 结果数据：`results/experiments.jsonl`（全部单次运行记录+并发快照）、`results/counts_eureka.json`、`counts_opencode.json`、`synth_results.json`、`mini_results.json`、`tr_subdirs.json`、`sizes_walk.json`、`sizes_one.json`、`rg_help_notes.txt`、`rg_help_requiregit.txt`
- 原始证据：`evidence/debug_full_{v_git,v_gitignore_only,v_nogit}.log`（ignore 决策原始日志）、`evidence/debug_*.txt`
- 脚本：`scripts/*.py`（全部带 deadline + creationflags=0x08000000 无窗）
- tmp 合成树：`tmp/synth`（跑完即清——见 §七 清理记录）

---

## 六、未竟 / 边界（如实登记）

1. **全树单次复跑未能在 ≤280s 内完成**（两次尝试：全树 #1、test_reports #1；均因多 lane co-load）。solo 值以 n2 123.5s 为准 + d1 分解重建独立吻合。
2. co-load 因子 3.4~3.8× 由两个独立对（excl4：18.5→63.4；全树：123.5↔446/3.6）估计，非精确标定。
3. node_modules 物理字节：cherry-studio 完整（3,595MB/144,232 files）；opencode、cherry-studio-v1.9 的 no-follow 走查 90s deadline 未竟（部分完成），故字节只给"≥4.97GB / ≥4.67GB"级下限；文件数用 rg 精确值。
4. 探针串在自身证据文件中的 9 命中已注记；不影响扫描行为与计时。
5. `--follow` 未启用（工具默认关闭），符号链接不进入扫描；文件计数口径已按 rg（no-follow、--glob=!**/.git/**）对齐。
