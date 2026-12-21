# 1-01a · 可复现性比对（第二次构建 vs 第一次基线）

> 叶 F702 面-A · run=`20261124T_faceA_build02` · 人类 2026-11-24 授权「第二次构建（超墙一轮，仅本轮）」用于可复现性比对。
> approval-ref：`human-20261124-build2`（跑前授权）；代码级时间墙 1800s；资源门 8192MB。

---

## 一、构建执行（同命令复跑）

- 为真正「重建」，复跑前**清理生成目录** `cherry-studio-v1.9/out`、`cherry-studio-v1.9/dist`（仅产物，无源影响）。
- 命令原文（= 上一轮 `build_log.md` 中 Run#2-part1 与 Run#3 两条 verbatim 命令的 `&&` 串联，逐字一致）：
  ```
  .\node_modules\.bin\electron-vite.CMD build && .\node_modules\.bin\electron-builder.CMD --dir -c.npmRebuild=false
  ```
- 结果（`evidence/build2.result.json`）：**rc=0**，verdict=**COMPLETED**，timed_out=false
  - **实际总时长 = 198.9 s**（<1800s 墙）
  - **峰值 RSS = 3505.9 MB**
  - **avail 起→止 = 21112.6 → 19355.4 MB**（全程 ≫ 8192MB 门）
  - 清理：watchdog `finally` 按自身 PID 树精确清理，无残留构建进程。

### 副作用自查（openapi-spec.json）
- 本轮命令**不含** `generate:openapi`（未跑 `build:unpack`），故该文件不被改写。
- 实测 sha256（preflight 与 post-build 两次）= `4EFD52F47D8FAC9A4389298E63CE5D5342A133F376C3F13A7D6ECCDC3A1322EF` == 期望值 → **match=True，未触发停手闸门**。

---

## 二、逐文件比对结果（`reproducibility.json`）

| 单元 | 基线文件 | 重建文件 | **identical** | **differ** | **missing** | **extra** |
|---|---|---|---|---|---|---|
| `out_bundle` | 3001 | 3001 | **2939** | **5** | **57** | **57** |
| `dist_win_unpacked` | 267 | 267 | **265** | **2** | **0** | **0** |

### 2.1 `out_bundle` differ（5，in-place 同路径）
| 路径 | baseline sha | rebuild sha | 重建字节 |
|---|---|---|---|
| `main/index.js` | `2fb3f359…c9cec9` | `79d7690c…4535e72` | 26,666,162（基线 26,665,716，+446B） |
| `renderer/index.html` | `d03876ec…1bbd5f2ef` | `6dd6d634…b64aaa3` | 17,755 |
| `renderer/miniWindow.html` | `0b9c286a…f1cdab2f59` | `a105f17f…3323e862a5` | 11,716 |
| `renderer/selectionAction.html` | `f6f27fb5…14f434ba0` | `6ddc485f…a423002a4f` | 12,273 |
| `renderer/selectionToolbar.html` | `8281438e…d1939826a4` | `05944935…65f57252` | 12,170 |

### 2.2 `out_bundle` missing=57 / extra=57（全部位于 `renderer/assets/`；56 `.js` + 1 `.png`）
- 形态 = **文件名内容哈希变化导致的"改名"**：同基名、不同 `-<hash>` 后缀，例如
  `AgentMessageDataSource-lN_h0eIE.js`（基线）→ `AgentMessageDataSource-DgrAXd4v.js`（重建）；
  `AntdProvider-po9hXs7T.js → AntdProvider-DlbpMbWV.js`；`gpt_dark--2_yMGcs.png → gpt_dark-<新hash>.png`。
- 涉及共享 chunk（react / dnd.esm / store / llm / col/row/badge/slider/tabs / TooltipIcons / 多个 use* hooks）与页面 chunk（SettingsPage / KnowledgePage / FilesPage / TranslatePage / MiniApp* 等）——即**一组相互引用的 chunk 子图**整体哈希漂移。

### 2.3 `dist_win_unpacked` differ（2）
| 路径 | baseline sha | rebuild sha | 重建字节 |
|---|---|---|---|
| `Eureka Agent.exe` | `d6b7a237…e189d54` | `98cc8396…92a3ab41` | 222,939,136（同大小） |
| `resources/app.asar` | `9f5748f2…211e2ec5a` | `54ad121a…bd22080d` | 370,546,304（基线 370,545,866，+438B） |

> 其余 265 个 unpacked 文件（dll/dat/pak/locales/asar.unpacked 原生件等）**逐字节一致**。

---

## 三、差异来源判定（必须给出，不直接判 PASS）

| # | 差异 | 来源判定 | 依据 |
|---|---|---|---|
| 1 | `renderer/assets/*` 57 个改名（56 js + 1 png） | **非确定性产物（内容寻址哈希 churn）** | 同基名一一对应、仅 `-<hash>` 后缀变；位于同一 chunk 引用子图；非新增/删除功能 |
| 2 | 4 个 `renderer/*.html` 内容变 | **下游**：引用被改名资产的新哈希文件名 | HTML 入口内联/引用 `assets/xxx-<hash>.js` |
| 3 | `main/index.js` 变（+446B） | **非确定性产物**：主进程 bundle 内容随构建漂移（疑内嵌的 chunk/引用或构建期非确定性；**未能隔离确切 volatile 输入**） | 源未改；proxy/index.js 等 2939 文件一致；仅 main 漂移 |
| 4 | `resources/app.asar` 变（+438B） | **下游**：打包 `out/` 输入变化 → asar 重打包 | 由 #1–#3 传导 |
| 5 | `Eureka Agent.exe` 变（同大小） | **下游 + 签名占位/PE 元数据**：electron-builder 写入 **asar integrity** 资源 + PE 时间戳；asar 变则 integrity 变 | 大小不变、仅内容变；未签名（`WIN_SIGN` 未置） |

**已排除**：
- **非源码逻辑变更**：本轮未改任何源（仅删 `out/`/`dist/` 后重建）；`openapi-spec.json` 字节不变（hash 匹配）；`out/proxy/index.js`（2.5MB）与 265 个 unpacked 文件逐字节一致。
- **非签名差异**：本轮仍未签名（`NotSigned/UnknownError`），故签名时间戳非差异源。

**未能确证（诚实边界）**：
1. 基线产物已清理 → 无法对 differ/renamed 文件做**内容**逐字节 diff（只有哈希级比对）。
2. 仅授权**第二次**构建 → 无法跑「同源第三次」对照以实证「run-to-run 非确定性」。
3. 故 #3（main/index.js）与 #1 的确切 volatile 输入（疑 rolldown-vite 内容哈希对模块/遍历顺序敏感，或构建期随机 seed）**未能隔离**。

---

## 四、判定（三值）

> **可复现性 = `UNDECIDABLE`**

- **非 `PASS`**：存在 64 处（5 differ + 57 missing + 57 extra，去重为 62 个逻辑文件面 + 2 dist differ）差异，不满足「全一致」。
- **非 `FAIL`**：差异均可归因于**构建期非确定性产物**（内容寻址哈希 churn 级联 + 下游 asar/integrity/exe），**不是不可解释差异**，且已排除源码逻辑变更。
- **判 `UNDECIDABLE` 的理由**：差异「可解释但无法判定可复现」——①基线产物已清理无法内容 diff；②第二次已是授权上限，无法做同源重复对照；③确切 volatile 输入未隔离。

### 判定口径（消歧，防误读）
- 本判定**不等于**「构建不可复现」的最终结论，只表示「在现有证据（两次构建 + 哈希级比对 + 未做同源三次对照）下不可判定」。
- 「可复现单元 = `out/` bundle 期望逐字节一致」在本轮**未成立**（bundle 漂移），故不能升级为可复现。

---

## 五、若要推进到可判定（建议，供人类）

| 选项 | 内容 | 预期 |
|---|---|---|
| R1 | 授权**第三次**构建（保留第二/三次产物）+ 对 `out/` 做内容 diff（而非仅哈希） | 若三 vs 二 漂移形态与 二 vs 一 同类 → 坐实「run-to-run 非确定性」→ 可据实判 `FAIL(not-reproducible)` 或转「接受非确定性、改判结构可复现」 |
| R2 | 引入确定性选项（固定 hash seed / 稳定排序 / 关闭内容哈希文件名）后重建 | 若 bundle 稳定 → 可达 `PASS` |
| R3 | 接受「结构可复现」降级口径（文件集 + 非哈希逻辑件一致，哈希命名件豁免） | 需人类改判据（属判据变更，须显式裁） |

---

## 六、产物路径
- `1-01a/reproducibility.json`（identical/differ/missing/extra 计数 + differ 明细 + 全 missing/extra 路径）
- `1-01a/artifacts.json`（本轮产物每文件 sha256 + 总字节；out 3001 / unpacked 267）
- `1-01a/evidence_hashes/{out_sha256sums.txt, win_unpacked_sha256sums.txt}`（本轮）
- `evidence/build2.{log,result.json}`
- 基线来源：`test_reports/f702/pkg/20261124T_faceA_build01/1-01a/evidence_hashes/*`
