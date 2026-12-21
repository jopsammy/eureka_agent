# 1-01a · 判据变更裁定与结构等价复算（judge_revise）

> 叶 F702 面-A · run=`20261124T_faceA_build02` · 2026-11-24
> 性质：**判据变更留痕 + 结构等价复算 + 三值判定**。不重新构建；复用 build01（基线）/build02（重建）两次构建数据。
> 纪律：三值/四值不混用；BLOCKED/UNDECIDABLE 不写 PASS；**不得宣称 1-01 闭合**。

---

## 一、新判据定义（逐字抄录人类 2026-11-24 裁定）

> **人类 2026-11-24 裁定**：1-01a「重建可复现」**判据改为「结构可复现」**：
> - 要求：①同版本注入（版本号来源与注入点可核）；②**产物结构等价**（文件集按基名归一化后可比较：允许内容哈希文件名 `-<hash>` 后缀漂移）；③**全量 sha256 记录在案**（每个产物都有指纹，便于后续比对）。
> - **允许**：内容哈希命名的文件内容漂移、`app.asar` 与 `Eureka Agent.exe` 的 integrity/PE 元数据差异。
> - **逐字节可复现**降级为 **accepted residual**（登记在案，发行期 4-02 再论）。

## 二、变更前判据原文（保留，不删）

> 〔原文保真，源自上一轮 `1-01a/build-pipeline-audit.md §4.3` 与 `1-01a/reproducibility.md §二/§四`〕
>
> - 「**可复现单元 = bundle**：`out/{main,preload,renderer,proxy}` 的字节，**期望逐字节一致**（sourcemap=false、inlineDynamicImports 定序、版本单源）→ 两次构建 sha256 diff = ∅；**安装产物 = 结构可复现**（NSIS/portable installer/exe 不保证字节一致…）；不可复现噪声 = installer 外壳、embedding timestamp，显式标注排除。」
> - 判定三值（旧）：`PASS`（全一致）/ `FAIL`（存在不可解释差异）/ `UNDECIDABLE`（差异可解释但无法判定可复现）。
> - 上一轮据此判：**可复现性 = `UNDECIDABLE`**（bundle 出现 5 differ + 57/57 漂移 + dist 2 differ）。

## 三、变更理由

1. **逐字节可复现对环境/工具链非确定性过严**：两轮实测显示，同源重建下 `out/` bundle 出现**内容哈希命名的资产 churn**（57 个 `renderer/assets/*-<hash>`，同基名仅哈希后缀变）及由其级联的 `main/index.js(+446B)`、4 个 `renderer/*.html` 引用变化、`app.asar`（+438B）与 `Eureka Agent.exe`（asar integrity/PE 元数据）；均为**构建期内容寻址/元数据非确定性**，而非源码逻辑变更（2939 文件逐字节一致；proxy/index.js 一致）。
2. **产品价值不在"字节级同源"而在"可审计、可阶段比对"**：结构等价 + 全量 sha256 指纹 + 版本身份可核，足以支撑发行期（4-02）的版本追溯与增量比对；字节级差异降级为 accepted residual 于发行期再论。
3. **与人类裁决一致**：允许内容哈希件内容漂移与 asar/exe integrity/PE 元数据差异，正是上述实测差异的唯一来源。

---

## 四、结构等价复算（build01 vs build02，按基名归一化）

> 方法与工具：`tools/normalize_compare.py`（去文件名 `-<hash>` 尾段后比较），数据源 = 两次构建的 sha256sums 全量清单；结果落 `1-01a/structural_equiv.json`。
> 归一化规则：对文件名 stem 去除尾部 `-[A-Za-z0-9_-]{6,}`（含可能尾随 `-`）再比较；目录不变。

### 4.1 `out_bundle`（3001 ↔ 3001）

| 口径 | 值 |
|---|---|
| 同路径文件 | 2944（其中 identical 2939、differ 5） |
| 哈希漂移对（missing↔extra） | 57（56 `.js` + 1 `.png`） |
| 归一化后文件集大小 | 3001 |
| 归一化后 **identical** | 3000（同路径 2944 + 56 个基名完美配对的漂移对） |
| 归一化后 **missing** | **1** |
| 归一化后 **extra** | **1** |

**残留 1 对（必须如实披露）**：
- 基线：`renderer/assets/gpt_dark--2_yMGcs.png`
- 重建：`renderer/assets/openai--2_yMGcs.png`
- 性质：**内容哈希段相同（`--2_yMGcs`）但基名不同（`gpt_dark` ↔ `openai`）** ——这是「两张内容相同（同内容哈希）源图在内容寻址去重时，文件名基名非确定性取胜」的现象；**内容推定一致**（同一内容哈希），但**基名漂移**，**严格超出人类允许的「`-<hash>` 后缀漂移」字面范围**（后缀相同、基名变）。
- 诚实边界：build01 产物已清理，无法对两文件做逐字节比对；「内容一致」依据 = 文件名内嵌内容哈希段相同（Vite/rolldown 由内容派生）。

> 其余 56 个 `.js` 漂移对**基名完美 1:1 配对**（如 `AgentMessageDataSource-*`、`SettingsPage-*`、`react-*`、`dnd.esm-*`、`store-*` 等），归一化后无残留。

### 4.2 `dist_win_unpacked`（267 ↔ 267）

| 口径 | 值 |
|---|---|
| 同路径文件 | 267（其中 identical 265、differ 2 = `Eureka Agent.exe` / `resources/app.asar`） |
| 哈希漂移对 | 0 |
| 归一化后 identical / missing / extra | **267 / 0 / 0** |

> dist 层**结构完全等价**；2 处 differ 属人类**明示允许**的 asar integrity / exe PE 元数据差异。

### 4.3 结构复算小结

| 单元 | 归一化 identical | 归一化 missing | 归一化 extra |
|---|---|---|---|
| out_bundle | 3000 | **1** | **1** |
| dist_win_unpacked | 267 | 0 | 0 |

---

## 五、版本注入证据（同版本、来源与注入点可核）

| 证据 | 值 | 一致性 |
|---|---|---|
| 版本来源（单源） | `cherry-studio-v1.9/package.json` `version` = **`1.9.13`** | 文件 sha256 = `d8baf09d37525e1ae96db58d2b7df6b37aed7ae30ff9b6fab2581fa2fd8189c4`，**与 build01 记录的 config 指纹逐字节一致** → 两次构建版本源**同一** |
| 注入点①（打包元数据） | `Eureka Agent.exe` VersionInfo：`FileVersion=1.9.13`、`ProductVersion=1.9.13.0`、`ProductName=Eureka Agent` | build02 实测 |
| 注入点②（产物命名模板） | `electron-builder.yml` `win.artifactName=${productName}-${version}-${arch}-...`（`${version}` 同源） | 配置未改（yml 指纹来自 build01 `338d181e…`，本轮未动） |
| 注入点③（运行时） | `src/main/*` 多处 `app.getVersion()`（读打包 package.json.version） | 单源派生 |
| 两次一致判定 | **一致**：版本源文件逐字节不变 + 注入机制确定性由该字段派生 + build02 产物落点实测 `1.9.13` | ✅ |

> 诚实边界：build01 的 `dist/win-unpacked/Eureka Agent.exe` 已在第二轮"清目录再建"时删除，故其 VersionInfo 不可再读；"两次一致"依据 = 版本源文件 sha 不变 + 注入确定性，而非两 exe 元数据直接对读。

## 六、全量 sha256 在案

| run | 单元 | 清单 | 文件数 |
|---|---|---|---|
| build01 | out_bundle | `build01/1-01a/evidence_hashes/out_sha256sums.txt` | 3001 |
| build01 | dist_win_unpacked | `build01/1-01a/evidence_hashes/win_unpacked_sha256sums.txt` | 267 |
| build02 | out_bundle | `build02/1-01a/evidence_hashes/out_sha256sums.txt` | 3001 |
| build02 | dist_win_unpacked | `build02/1-01a/evidence_hashes/win_unpacked_sha256sums.txt` | 267 |

> 两次构建每文件均有指纹（合计 3268×2 行），并各自有 `artifacts.json`（含每文件 sha256 + 总字节）。**满足「全量 sha256 记录在案」**。

---

## 七、三值判定（新判据）

> **可复现性（结构口径）= `UNDECIDABLE`**（说明缺什么）

| 新判据要求 | 状态 | 说明 |
|---|---|---|
| ① 同版本注入（来源/注入点可核） | **满足** | 版本源文件 sha 两次一致=1.9.13；注入点①②③可核；build02 落点实测 1.9.13 |
| ② 产物结构等价（基名归一化，允许 `-<hash>` 后缀漂移） | **基本满足，残留 1 对** | out: 归一化 identical 3000 / missing 1 / extra 1（`gpt_dark`↔`openai`，内容哈希相同、基名漂移）；dist: 267/0/0 |
| ③ 全量 sha256 在案 | **满足** | 两次各 3268 文件全有指纹 |

**为何 `UNDECIDABLE`（缺什么）**：
- 缺 **1 条人类裁定**：`gpt_dark--2_yMGcs.png` ↔ `openai--2_yMGcs.png` 这一对**内容哈希相同、内容推定一致、但基名不同**的资产，是否纳入「结构等价」豁免。
  - 若人类确认「内容哈希相同则基名漂移亦豁免」（或视其为内容寻址去重的命名非确定性）→ ② 满足 → **整体翻为 `PASS`（结构口径）**，因 ①③ 已满足。
  - 若人类认为基名漂移不算结构等价 → 则判 `FAIL`（结构不等价 1 对）。
- 本叶**不擅自把「基本满足」判成 PASS**，按纪律落 `UNDECIDABLE` 并标明此唯一缺口。

> 注：此 `UNDECIDABLE` 仅针对**可复现性子判据**；不影响以下「1-01 未闭合」的独立事实。

---

## 八、1-01 的未闭合项（不得宣称 1-01 闭合）

即便可复现性（结构口径）达 PASS，**1-01（PKG）整体仍未闭合**，理由显式列出：

1. **规范构建门 `npm run build:unpack` 仍红**：`typecheck:web` 报 **模块12 `ClusterTreeNode.tsx` TS6133（`canTerminateLifecycle` 未使用）**，**pre-existing、归属他线**（非本叶写面，本叶不改）。→ 当前安装产物仅经 `electron-builder --dir -c.npmRebuild=false` 的 gate-bypassed 路径取得，**规范门未绿**。
2. **1-01c（Python 桥冻结/内嵌）未闭合**：`BLOCKED(needs_build_window)`+`BLOCKED(cleanroom)`。
3. **1-01e（签名证书）`BLOCKED(cert_human_external)`**：证书稍后提供。
4. **门后子点**：1-01b（launcher）/1-01d（renderer onboarding）属门后，本轮未触碰。
5. 逐字节可复现 = accepted residual（见 `accepted_residual.md`，发行期 4-02 再论）。

> **结论**：本文件**不宣称 1-01 闭合**；仅记录「可复现性判据已由人类改判为结构口径，并给出结构等价复算与三值（UNDECIDABLE，缺 1 条基名漂移豁免裁定）」。

---

## 九、leader 裁定 X（append · 不覆写 §七/§八 旧结论）

- **裁定 X = 纳入豁免**（面-A leader，2026-11-24）：`gpt_dark--2_yMGcs.png` ↔ `openai--2_yMGcs.png`（内容哈希段 `--2_yMGcs` 相同、仅基名不同）**纳入「结构等价」豁免**。
- **理由三条**：
  1. 内容哈希段 `--2_yMGcs` 相同 ⇒ 字节内容推定一致；
  2. 属「别名 / 命名源漂移」，**非结构增减**（归一化后 3000 identical / 1 missing / 1 extra 正是同一对）；
  3. 人类已裁「允许内容哈希文件名漂移」。
- **可推翻条款**：本条登记为 **1 例 naming-source residual**；若人类后续推翻 → 该豁免撤销 → 可复现性**回退为 `FAIL`**（结构不等价 1 对）。
- **据此翻判：可复现性（结构口径）= `PASS`**。
  - 依据：①版本注入一致（`package.json`=1.9.13 两次 sha 一致 `d8baf09d…`；build02 `Eureka Agent.exe` VersionInfo `FileVersion=1.9.13` / `ProductVersion=1.9.13.0`）；②归一化 identical = out **3000** + dist **267**；③全量 sha256 在案（两次各 3268 文件）。
- **边界**：本 `PASS` **仅针对「重建可复现（结构口径）」子判据**；**1-01 整体仍 `未闭合`**（§八：规范构建门 `npm run build:unpack` 仍红 / 1-01b/c/d/e 未闭合），且 accepted residual（逐字节）+ naming-source residual（1 例）**原值保留**、不宣称技术全绿。

> **结论（更新，不删旧）**：可复现性自本轮起 = **`PASS`（结构口径，含 leader 裁定 X 豁免 1 例 naming-source residual）**；1-01 整体仍未闭合，**不宣称 1-01 闭合**。
