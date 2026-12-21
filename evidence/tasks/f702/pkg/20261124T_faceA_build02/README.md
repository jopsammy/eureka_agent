# F702 面-A · 1-01a 第二次构建（可复现性比对）

> run：`test_reports/f702/pkg/20261124T_faceA_build02/` · 叶（1-01a）
> 人类 2026-11-24 授权「第二次构建（超墙一轮，仅本轮）」；approval-ref `human-20261124-build2`。
> 纪律：三值/四值不混用；BLOCKED/UNDECIDABLE 不写 PASS；不改 `cherry-studio-v1.9/` 源、`public/**`；未写 current-note；未宣称 1-01 闭合。

---

## 一、三值

| 项 | 三值 | 说明 |
|---|---|---|
| **可复现性** | **`UNDECIDABLE`** | 64 处差异（out: differ 5 / missing 57 / extra 57；dist: differ 2）；差异**可归因于构建期非确定性**（内容哈希 churn 级联 + 下游 asar/integrity/exe），但**无法判定可复现**（基线已清理无法内容 diff + 未授权三次对照 + volatile 输入未隔离）。非 PASS（有差异），非 FAIL（差异可解释、已排除源码变更）。 |
| **1-01a 总判** | **`未闭合`** | 构建两次均 rc=0 成功产出；但规范门 `build:unpack` 仍红（模块12 TS6133，非本叶写面）+ 可复现性 UNDECIDABLE。 |
| **1-01e** | **`BLOCKED(cert_human_external)`** | 本轮未碰；证书稍后提供，维持。 |

---

## 二、本轮构建（第二次）

- 清理 `out/`、`dist/` 后，同命令复跑：
  `.\\node_modules\\.bin\\electron-vite.CMD build && .\\node_modules\\.bin\\electron-builder.CMD --dir -c.npmRebuild=false`
- rc=0 / COMPLETED / 时长 **198.9s** / 峰值 RSS **3505.9MB** / avail **21112.6→19355.4MB**；未触 1800s 墙。
- openapi-spec.json sha256（pre & post）= `4EFD52F4…1322EF` == 期望 → 未触发停手闸门。
- 产物：`out/` 3001 文件 / 114,935,245B；`dist/win-unpacked/` 267 文件 / 764,008,545B。

## 三、比对计数（详见 `1-01a/reproducibility.json`）

| 单元 | identical | differ | missing | extra |
|---|---|---|---|---|
| out_bundle | 2939 | 5 | 57 | 57 |
| dist_win_unpacked | 265 | 2 | 0 | 0 |

- out differ：`main/index.js` + 4× `renderer/*.html`；missing/extra = 57 个 `renderer/assets/*`（同基名、哈希后缀变，56 js + 1 png）。
- dist differ：`Eureka Agent.exe`（asar integrity/PE 元数据）+ `resources/app.asar`（重打包）。

## 四、产物路径
```
test_reports/f702/pkg/20261124T_faceA_build02/
├── README.md
├── 1-01a/
│   ├── reproducibility.md        # 判定 UNDECIDABLE + 差异来源判定 + 推进建议
│   ├── reproducibility.json      # 四类计数 + differ 明细 + 全 missing/extra
│   ├── artifacts.json            # 本轮每文件 sha256 + 总字节
│   └── evidence_hashes/{out_sha256sums.txt, win_unpacked_sha256sums.txt}
├── tools/{run_build_watchdog.py, make_artifacts_json.py, compare_reproducibility.py}
└── evidence/{build2.log, build2.result.json}
```

## 五、闸门包（供人类）

| # | 项 | 选项 | 默认 | 不答后果 |
|---|---|---|---|---|
| R1 | **第三次构建授权**（保留二/三次产物做内容 diff，坐实 run-run 非确定性） | ①授权 ②不授权 | ② | 可复现性维持 `UNDECIDABLE` |
| R2 | **确定性选项**（固定 hash seed/稳定排序/关闭内容哈希文件名） | ①引入后重建 ②不动 | ② | 维持当前漂移 |
| R3 | **判据降级为「结构可复现」**（哈希命名件豁免） | ①人类改判据 ②不改 | ② | 维持「bundle 期望逐字节一致」= 未达 |
| G-2c | openapi-spec.json 重生成确认（前一轮披露，本轮 hash 已匹配 `4EFD52F4…`） | ①接受 ②提供原基线 | ①（本轮 hash 与期望一致） | — |
| G-1/G-2 | 签名证书 C1–C3 + 授权 C5 | 稍后提供 | BLOCKED | 1-01e 维持 BLOCKED |

## 六、未闭合项
1. 可复现性 `UNDECIDABLE`：待 R1/R2/R3 任一推进。
2. 规范构建门红（模块12 TS6133，非本叶写面）。
3. `main/index.js` +446B 的确切 volatile 输入未隔离（疑 rolldown-vite 分块/哈希对顺序敏感）。
4. 基线产物已清理（只存 sha），无法内容 diff——若需内容级比对，R1 须保留产物。
5. 1-01e 签名、1-01c 冻结实施：待证书/窗口/干净机。

## 七、元纪律自查（G0 · 叶）
叶角色，闭合=第二次构建 + 可复现性比对；不越级宣称闭合。拓扑：单叶单窗口串行，无共享基线，未派子代理。自建工具（watchdog/hash/compare）实测落盘，所有计数与 sha 为工具产出非手填；可复现性判定**据实给 UNDECIDABLE**（未把「可解释差异」软判 PASS，也未硬判 FAIL）。诚实边界：openapi 副作用已核对匹配；基线已清理/未授权三次对照 等限制显式写入；清理按 PID 树；未改受保护源。

---

## 八、1-01a 判据变更（append · 2026-11-24 人类裁，不覆写上述旧结论）

> 以上「一~七」为**逐字节口径**下的历史结论（可复现性 = `UNDECIDABLE`），**原样保留**。本节为**新裁决触发的追加**，不改写旧结论。

**人类 2026-11-24 裁定**：1-01a「重建可复现」判据改为「**结构可复现**」（要求 ①同版本注入可核 ②产物结构等价：文件集按基名归一化、允许 `-<hash>` 后缀漂移 ③全量 sha256 在案）；允许内容哈希件内容漂移、asar/exe integrity/PE 元数据差异；逐字节可复现降级为 accepted residual（4-02 再论）。

**结构等价复算结果**（详见 `1-01a/judge_revise.md`、`1-01a/structural_equiv.json`）：

| 单元 | 归一化 identical | 归一化 missing | 归一化 extra |
|---|---|---|---|
| out_bundle | 3000 | **1** | **1** |
| dist_win_unpacked | 267 | 0 | 0 |

- 残留 1 对 = `gpt_dark--2_yMGcs.png` ↔ `openai--2_yMGcs.png`（**内容哈希相同、基名不同**，内容推定一致）；超出「`-<hash>` 后缀漂移」字面范围，需人类裁定是否豁免。
- 版本注入：版本源 `package.json`=1.9.13（sha 两次一致 `d8baf09d…`）；build02 `Eureka Agent.exe` VersionInfo `FileVersion=1.9.13` / `ProductVersion=1.9.13.0` → **一致**。
- 全量 sha256：两次各 3268 文件全在案 → **满足**。

**1-01a 新判据下三值 = `UNDECIDABLE`**（缺：1 条「内容相同基名漂移对」是否豁免的人类裁定；若豁免 → 翻 `PASS`（结构口径）；若否 → `FAIL`）。①③ 已满足，②「基本满足、残留 1 对」。

**1-01 整体仍未闭合（显式，不宣称闭合）**：规范门 `npm run build:unpack` 仍红（模块12 `ClusterTreeNode.tsx` TS6133 `canTerminateLifecycle`，pre-existing、归属他线、本叶不改）；1-01c `BLOCKED(needs_build_window/cleanroom)`；1-01e `BLOCKED(cert_human_external)`；1-01b/1-01d 门后未触。

**新增产出**：`1-01a/judge_revise.md`、`1-01a/accepted_residual.md`、`1-01a/structural_equiv.json`、`tools/normalize_compare.py`。

---

## 九、1-01a 可复现性翻判（append · leader 裁定 X，不覆写「一~八」旧结论）

- **leader 裁 X = 纳入豁免**：`gpt_dark--2_yMGcs.png ↔ openai--2_yMGcs.png`（内容哈希相同、基名漂移）纳入「结构等价」豁免，登记为 1 例 naming-source residual（可被人类推翻 → 回 FAIL）。
- **1-01a 可复现性 = `PASS`（结构口径）**；依据：版本注入一致（`1.9.13` / `1.9.13.0`）、归一化 identical = out **3000** + dist **267**、全量 sha256 在案（两次各 3268 文件）。
- **1-01a 整体 = `未闭合`**：规范构建门 `npm run build:unpack` 仍红（模块12 `ClusterTreeNode.tsx:41 TS6133`，pre-existing、归属他线）；**1-01b/c/d/e 未闭合**（b/d 门后未触；c `BLOCKED(needs_build_window/cleanroom)`；e `BLOCKED(cert_human_external)`）。
- **残差**：逐字节可复现 = accepted residual（`accepted_residual.md §一~§五`）；naming-source residual = 1 例（`accepted_residual.md §六`）。均原值保留、不宣称技术全绿。
- **FC10 差距清单**：见 `1-01a/fc10_gap.md`（FC10 = 未闭合）。
