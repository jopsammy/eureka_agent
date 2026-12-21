# f29 CP4 复核材料包（供 GN-004 独立审查）

> **性质**：GN-004 取证用**复核包**，不是闭合声明。**CP4 = `未闭合`**（[V] 双重闸门：GN-004 独立审查 + 人类裁决均未发生）。
> **取证时点**：2026-11-03（本包 sha256 计算时点）。
> **记录时点**：2026-11-03 21:40（+08:00）。
> **本轮约束**：不开 dev、不碰共享核 4096 / 桥 8770 / guardian、不触 offset 22（他用）、不做真实模型回合、不拉 GN-004。
> **纪律**：包内所有结论均可在原证据文件复算；本包不新增判据、不改任何三值。
> **sha256 使用说明**：哈希对「取证时点」的文件内容成立；若后续轮次重写某证据文件，应按新时点重算并追加，**不得覆写本表**。

---

## 一、判据与证据索引

### 1.1 CP4 的定义

| 项 | 内容 | 锚点 |
|---|---|---|
| **CP4** | **[V] V2b 迁移模型 / 场景穷举冻结 + W4 收口（WP5）** | `checklist.md §三` 检查点表（原文行保留于 `§13.1`） |
| **V2b** | 迁移模型与场景穷举语义冻结（探测→转化→屏蔽/双投影 + 开关；不迁移 = 兼容边界） | `spec.md §2.2`、`§八`、`§13.1` |
| **V2b 裁决结果** | **已批准（2026-11-02，人类 S4，24 格冻结）** | `spec.md §十三`（落锚） |
| **WP5** | 场景矩阵逐格可运行且结果正确 + 开关不改代码可切 + V2b 冻结记录 | `checklist.md §一` FC5 行、`§二` WP5 行 |
| **FC5** | 设置开关（场景穷举闭环）；V2b 语义冻结通过 | `spec.md §四` FC5 行 |

### 1.2 判据 → 独立证据映射（CP4 相关行）

| 判据 | 承载 | 独立证据 | 锚点 |
|---|---|---|---|
| **V2b** | WP5 收口前置门 | 人类 S4 批准记录 + 24 格矩阵期望表 + 通道 B 逐格实跑 | `spec.md §十三`、`test_reports/f29/w1/wp5_scenario_matrix.md §一/§六` |
| **WP5** | 场景穷举闭环 | 24 格（16 可运行 + 8 N/A，0 空格）+ 逐格 `checks` 全 true + 红先证两跑 + 器械自检 | `checklist.md §十二`、`§十八` |
| **FC5** | WP5 | 24 格 + V2b + **WP4/FC4 双证**（最后缺口已补） | `checklist.md §十八`（FC5 = `已闭合`） |
| **WP4** | FC4 承载（FC5 的前置缺口） | 核侧 spawn 注入（mask / dual / compat / invalid / restore 五态）+ eureka 侧消费（dual 只读投影、marker 缺失由 settings 推导） | `checklist.md §十六`、`§十七`、`§十九` |
| **CP4** | V2b + WP5 | 以上全部 + GN-004 审查 + 人类裁决（**均未发生**） | 本包 |

### 1.3 场景矩阵（24 格冻结的证据基线）

| 项 | 值 | 锚点 |
|---|---|---|
| 总格数 / 可运行 / N/A / 空格 | **24 / 16 / 8 / 0** | `wp5_scenario_matrix.md §二` |
| 轴覆盖 | `.eureka` 2 × 迁移 2 × 范围 2 × 屏蔽三态 3 = 24 | 同上 |
| 不迁移 = 兼容 | 格 07/08/19/20 = compat；格 09–12、21–24 = schema 跨字段拒绝的 N/A | `wp5_scenario_matrix.md §一` |
| 通道 B 逐格实跑 | 16 可运行格 PASS + 8 N/A 格（UI 拒绝 + 零落盘 + 解析器回退默认）PASS | `wp5_channelB_{01_08,13_20,09_12_21_24}.json` |
| token 方向断言（同内容夹具） | 224 < 735、85 < 595、224 < 735、85 < 595（mask < compat，四组） | `checklist.md §十二` |
| 人类 S4 批准 | 24 格冻结（2026-11-02） | `spec.md §十三` |

### 1.4 WP4 双证（spawn 侧 + 消费侧）

**（a）spawn 侧（核启动 env 注入五态）** — 证据 `test_reports/f29/w2/wp4_guardian_restart_verify.json`

| 态 | `spawn.maskEnvKeys` | `GET /config.instructions` | 结论 |
|---|---|---|---|
| **mask** | `OPENCODE_DISABLE_PROJECT_CONFIG` | `null` | 源配置被排除 |
| **dual_projection** | `OPENCODE_DISABLE_PROJECT_CONFIG` + `EUREKA_MASK_MODE` + `EUREKA_MASK_SOURCES_READONLY` | `null` | 排除 + 标记注入 |
| **compat** | `""`（空） | `[".opencode/rules/*.md"]` | 不屏蔽（对照） |
| **invalid**（schema 跨字段矛盾） | `OPENCODE_DISABLE_PROJECT_CONFIG` | `null` | fail-closed 按 mask 处理 |
| **restore**（删除 settings） | `""` | `[".opencode/rules/*.md"]` | 恢复 compat |

> 五态均 `health.ok=true`、`lease.state=ready`；`errors=[]`；`restored=true`。桥 8770 与人类 23333 未被触碰。

**（b）消费侧（eureka 侧 manifest 语义）**

| 证据 | 内容 | 结果 |
|---|---|---|
| `wp4_dual_channelA_green.json` | `EnvMarkersTest` | **8 passed** |
| `wp4_dual_channelA_red.json` | `EnvMarkersRedFirstTest`（反事实） | **4 passed** |
| `wp4_marker_fallback_green.json` | `MarkerFallbackTest` | **5 passed** |
| `wp4_marker_fallback_red.json` | `MarkerFallbackRedFirstTest` | **5 passed** |

语义（`checklist.md §十七` / `§十九`）：

- dual + markers → 源条目 `read_only/projection=True`、`included=False`、投影单独计 token（**171 < compat 256**）；
- mask / compat 无 marker → 原行为不变；
- marker 与 `mask.mode` 不一致 → fail-closed（`env_mismatch=True`）；
- **D-WP4-1 已修**：env 无任何 marker 且 `mask.mode=dual_projection` → 由 settings 推导只读投影（`markers.source=settings`，不 fail-closed）。

**诚实边界（必须随结论引用）**：只读投影是 **manifest 层呈现语义**；核侧排除源配置由 `OPENCODE_DISABLE_PROJECT_CONFIG=1` 保证；**未改核源码**。`.trae` 不是核加载面，其 `masked` 标记为声明性 no-op。

### 1.5 FC5 证据路径与 sha256

| # | 路径 | sha256 | bytes |
|---|---|---|---|
| 1 | `test_reports/f29/w1/wp5_scenario_matrix.md` | `e348d81ea61f9670c638142f0d3e5b1aadfc26dc1d8f293d96c7fb583f3e6dd2` | 7365 |
| 2 | `test_reports/f29/w2/wp5_channelB_01_08.json` | `35baf0883c4aa45058d7e1a51804b3143656e4778d0ef8f4f27a8b0a682c6f81` | 48324 |
| 3 | `test_reports/f29/w2/wp5_channelB_13_20.json` | `8a9e04517808bd55591ee3b6a6e2e0d880df65fd424d3bd0fa68917ad6329e59` | 51172 |
| 4 | `test_reports/f29/w2/wp5_channelB_09_12_21_24.json` | `f1e3e8e1809d1d5fe82064587e48ff1f11da208d5860d2a667e1603bda2abb60` | 41162 |
| 5 | `test_reports/f29/w2/wp5_redgreen_01_08.json` | `ddec246e5bb6fd2bc3153b818e1437e57e0a02d13099f9fcc4f8b6803715a931` | 1633 |
| 6 | `test_reports/f29/w2/wp5_redgreen_13_20.json` | `ddec246e5bb6fd2bc3153b818e1437e57e0a02d13099f9fcc4f8b6803715a931` | 1633 |
| 7 | `test_reports/f29/w2/wp5_redgreen_09_12_21_24.json` | `3e437730d8e77cb36b41d05b0af74696d839f43dc292cc88e25af23792df6b5f` | 793 |
| 8 | `test_reports/f29/w2/wp5_machinery_01_08.json` | `faf6077107763bc868776ab3fb0157d7aa46c0f7ee4e26adfa8d9ce103b509f6` | 654 |
| 9 | `test_reports/f29/w2/wp5_machinery_13_20.json` | `faf6077107763bc868776ab3fb0157d7aa46c0f7ee4e26adfa8d9ce103b509f6` | 654 |
| 10 | `test_reports/f29/w2/wp5_machinery_09_12_21_24.json` | `faf6077107763bc868776ab3fb0157d7aa46c0f7ee4e26adfa8d9ce103b509f6` | 654 |
| 11 | `test_reports/f29/w2/wp5_settings_channelA_green.json` | `97a4c71f3a28f429f0e9e7e625a568ec1bccba4378f73d3612b7f46eebe9c2b9` | 217 |
| 12 | `test_reports/f29/w2/wp5_settings_channelA_red.json` | `086bfe652216a793de42e085997c4b6dd9d4b890dd5c8170c5208c7c98f79611` | 206 |

**WP4 支撑证据 sha256（CP4 依赖）**

| # | 路径 | sha256 | bytes |
|---|---|---|---|
| 13 | `test_reports/f29/w2/wp4_guardian_restart_verify.json` | `51d86c0cbc0ce63ad1cc7a7a620bdc25e5938a9571bcd37dff0dfe570a4bc20f` | 18492 |
| 14 | `test_reports/f29/w2/wp4_dual_channelA_green.json` | `452c63b57fcf858aa2712183562f3b111b74a4a36cc6fe5d61bf67d48278a7e7` | 210 |
| 15 | `test_reports/f29/w2/wp4_dual_channelA_red.json` | `8dbd109bfb89820f2b78b3727d8e41d83cbb8c6a2b4c08517c1eab9862058028` | 216 |
| 16 | `test_reports/f29/w2/wp4_marker_fallback_green.json` | `fb3d66b5944bbdfe9413a0f2e2fadca9e6d708fea75c9cf1dc8a17dc8cd13875` | 214 |
| 17 | `test_reports/f29/w2/wp4_marker_fallback_red.json` | `6644e189773b8d4be34747bf38db12fea9e5cc710d8d1f265a56a3ee3a2852a7` | 220 |
| 18 | `test_reports/f29/w2/wp4_channelA_green.json` | `ae1f94f8631c438b5635319d02bae4599db5d792c58ce82655e24b6c3b17e6e5` | 294 |
| 19 | `test_reports/f29/w2/wp4_channelA_red.json` | `79ca89670c69c5b6196b86c3525265309f9a94dd232fb4acdf393680d431d954` | 299 |

**复算命令（cwd = `D:\eureka_agent`）**

```powershell
Get-FileHash -LiteralPath "test_reports/f29/w1/wp5_scenario_matrix.md" -Algorithm SHA256
Get-FileHash -LiteralPath "test_reports/f29/w2/wp5_channelB_01_08.json" -Algorithm SHA256
Get-FileHash -LiteralPath "test_reports/f29/w2/wp4_guardian_restart_verify.json" -Algorithm SHA256
```

---

## 二、三值（严格口径）

| 项 | 三值 | 依据 | 说明 |
|---|---|---|---|
| **`[V] V2b`** | **`已闭合`** | `spec.md §十三`（人类 S4，24 格冻结） | 语义冻结已完成；不代替真实屏蔽落地 |
| **FC5** | **`已闭合`** | `checklist.md §十八` | 24 格 + V2b + WP4/FC4 双证 |
| **WP4 / FC4** | **`已闭合`** | `checklist.md §十七` / `§十九` | eureka 侧消费 + 核侧 spawn 双证；D-WP4-1 已闭合 |
| **WP5** | **`已闭合`** | `checklist.md §十八` | 逐格可运行、0 空格、开关不改代码可切 |
| **CP4** | **`未闭合`** | 本包 | **仍待 GN-004 独立审查 + 人类裁决收口**；不得因上四项已闭合而自动闭合 |

> **严格口径说明**：CP4 是 **[V] 双重闸门**检查点。V2b 作为「语义冻结」已由人类 S4 批准并落锚，但 CP4 作为「W4 收口检查点」还要求 GN-004 对**证据链完整性**（本包 §一）与**残余项处置**（§三）给出独立结论，并由人类对收口作出裁决。二者任一未发生 → CP4 保持 `未闭合`。

---

## 三、残余与关联项

| # | 项 | 状态 | 对 CP4 的影响 | 依据 |
|---|---|---|---|---|
| 1 | **D-WP4-1**（marker 缺失时 dual 会 fail-closed） | **已修 / `已闭合`** | 无（已消除） | `checklist.md §十九`（`wp4_marker_fallback_{green,red}.json` 5/5 + 5/5） |
| 2 | **dual marker 传播**（eureka 侧进程可能拿不到 env marker） | **已由 settings 推导解决** | 无（不再依赖 env 传播） | `checklist.md §十九`（`markers.source=settings` 分支） |
| 3 | **WP2 case-2（RC-07 行为面红）** | `未闭合`（FC2） | **与本 CP4 无关**——CP4 只覆盖 V2b + WP5；WP2 属 CP2 / FC2 线 | `checklist.md §十八` / `§二十` |
| 4 | **WP9（命名纪律提示词）未启动** | `未启动` | 使 **CP3（W3 收口）保持 `未闭合`**；不阻塞 CP4 的证据面，但阻塞 f29 整体 CP6 | `checklist.md §三`（CP3 = 未闭合） |
| 5 | **`.trae` 屏蔽为声明性 no-op** | 已知边界 | 不构成 FC5 缺口（24 格语义以核加载面为准） | `checklist.md §13.3` 诚实边界 2 |
| 6 | **`mask.targets` 未被 `build_manifest` 消费** | 已知边界（有 warning） | 不构成 FC5 缺口（生效来源 = `migration.sources`） | `checklist.md §13.3` 诚实边界 4 |
| 7 | **只读投影为 manifest 层语义** | 已知边界 | 不构成 FC5 缺口（核侧排除由 `OPENCODE_DISABLE_PROJECT_CONFIG=1` 保证） | `checklist.md §十七` |

> **一句话**：CP4 的残余**只剩「审查与裁决未发生」这一流程项**；证据侧缺口（D-WP4-1 / dual 传播）已闭合，WP2 / WP9 分属其他检查点，不并入本包。

---

## 四、GN-004 检查清单

### 4.1 应读文件（独立读取，不接受执行者摘要）

| # | 路径 | 读什么 |
|---|---|---|
| 1 | `.trae/specs/f29-runtime-config/spec.md` | §2.2（V2b 定义）、§四（FC5）、§八（[V] 门）、§十三（V2b 落锚） |
| 2 | `.trae/specs/f29-runtime-config/checklist.md` | §一（FC5 映射）、§二（WP5）、§三（CP4）、§十二（24 格执行）、§十三（V2b/WP4 新口径）、§十七（dual 消费侧）、§十八（三案复跑 + FC5 已闭合）、§十九（D-WP4-1）、§二十一（本索引） |
| 3 | `.trae/specs/f29-runtime-config/tasks.md` | 波次 W4 与委派台账（WP5 行） |
| 4 | `.trae/specs/f29-runtime-config/note.md` | §十七 / §十八 / §十九 / §二十（三段交接） |
| 5 | `test_reports/f29/w1/wp5_scenario_matrix.md` | §一 24 格逐格期望、§二 计数、§六 通道 B 更新 |
| 6 | `test_reports/f29/w1/wp5_channelA...`（如存在） | 矩阵结构断言与优先级断言 |
| 7 | `test_reports/f29/w2/wp5_channelB_*.json` | 逐格 `checks` 与 PASS 计数 |
| 8 | `test_reports/f29/w2/wp5_redgreen_*.json` | RED 侧 `AssertionError` / GREEN 侧通过 |
| 9 | `test_reports/f29/w2/wp5_machinery_*.json` | 器械自检（CDP origin / 端口 owner / DOM 命中 / 回读） |
| 10 | `test_reports/f29/w2/wp4_guardian_restart_verify.json` | 五态 `spawn.maskEnvKeys` + `config.instructions` |
| 11 | `test_reports/f29/w2/wp4_dual_channelA_{green,red}.json`、`wp4_marker_fallback_{green,red}.json` | 消费侧 8/4 + 5/5 |
| 12 | `test_reports/f29/cp4_review_package.md`（本包） | 索引与三值 |

### 4.2 应验断言（逐条可机判）

| # | 断言 | 判据 | 失败后果 |
|---|---|---|---|
| A1 | 24 格无空格 | `wp5_scenario_matrix.md §二`：总 24 / 可运行 16 / N/A 8 / 空格 0 | 阻断 |
| A2 | 轴覆盖完备 | 2 × 2 × 2 × 3 = 24 | 阻断 |
| A3 | 通道 B 逐格全 true | 三份 `wp5_channelB_*.json` 的 `summary.cells[*].verdict` 全 `PASS`，格 id 覆盖 01–20 与 09–12/21–24，`summary.machinery=PASS` | 阻断 |
| A4 | 红先证非恒真 | `wp5_redgreen_*.json` RED 侧有 `AssertionError` 记录；GREEN 侧通过 | 阻断 |
| A5 | 器械自检成立 | `wp5_machinery_*.json` DOM 命中 > 0、端口 owner 与预期一致 | 警示（不成立则判 `当前不可判定`） |
| A6 | mask < compat 方向 | 四组 token 对比全部 mask < compat | 阻断 |
| A7 | dual spawn 有 markers | `wp4_guardian_restart_verify.json` dual 态 `maskEnvKeys` 含三项 | 阻断 |
| A8 | compat 对照保留 instructions | compat 态 `instructions = [".opencode/rules/*.md"]` | 阻断 |
| A9 | invalid fail-closed | invalid 态仍注入 `OPENCODE_DISABLE_PROJECT_CONFIG` 且 `instructions=null` | 警示 |
| A10 | 消费侧非恒真 | dual green 8 / red 4；fallback green 5 / red 5 | 阻断 |
| A11 | V2b 有人类裁决记录 | `spec.md §十三` 明载 S4 + 日期 + 24 格 | 阻断 |
| A12 | 本包三值无越级 | §二 表 CP4 = `未闭合` | 阻断 |

### 4.3 应复算命令（cwd = `D:\eureka_agent`）

```powershell
# 证据哈希（对应 §1.5 表）
Get-FileHash -LiteralPath "test_reports/f29/w1/wp5_scenario_matrix.md" -Algorithm SHA256
Get-FileHash -LiteralPath "test_reports/f29/w2/wp5_channelB_01_08.json" -Algorithm SHA256
Get-FileHash -LiteralPath "test_reports/f29/w2/wp4_guardian_restart_verify.json" -Algorithm SHA256

# 24 格计数（期望 24 行 / 8 个 N/A）
(Select-String -LiteralPath "test_reports/f29/w1/wp5_scenario_matrix.md" -Pattern '^\| \d\d \|').Count
(Select-String -LiteralPath "test_reports/f29/w1/wp5_scenario_matrix.md" -Pattern '\| N/A \|').Count

# spawn 五态 maskEnvKeys 与 instructions
$j = Get-Content -Raw -LiteralPath "test_reports/f29/w2/wp4_guardian_restart_verify.json" | ConvertFrom-Json
$j.states | Select-Object state, @{n='maskEnvKeys';e={$_.spawn.record.maskEnvKeys}}, @{n='instructions';e={($_.config.instructions -join ',')}}

# 消费侧计数（期望 8 / 4 / 5 / 5）
Get-Content -Raw "test_reports/f29/w2/wp4_dual_channelA_green.json"   | ConvertFrom-Json | Select-Object tests, ok
Get-Content -Raw "test_reports/f29/w2/wp4_dual_channelA_red.json"     | ConvertFrom-Json | Select-Object tests, ok
Get-Content -Raw "test_reports/f29/w2/wp4_marker_fallback_green.json" | ConvertFrom-Json | Select-Object tests, ok
Get-Content -Raw "test_reports/f29/w2/wp4_marker_fallback_red.json"   | ConvertFrom-Json | Select-Object tests, ok

# WP5 通道 B 逐格 verdict（期望三份均 8 格全 PASS、machinery=PASS）
$env:PYTHONIOENCODING='utf-8'
python -c "import json,glob; [print(p, len(d['summary']['cells']), sorted({c['verdict'] for c in d['summary']['cells']}), d['summary']['machinery']) for p in glob.glob('test_reports/f29/w2/wp5_channelB_*.json') for d in [json.load(open(p,encoding='utf-8'))]]"
```

> **文件实际结构（已核对，非假设）**：`wp5_channelB_*.json` 顶层 = `summary` + `records`；格判定在 `summary.cells[*].verdict`，器械自检在 `summary.machinery` 与 `summary.dom_hits`。本包取证时点实测三批各 8 格、全 `PASS`、`machinery=PASS`。

### 4.4 可能的阻断 / 警示点（预登记，供 GN-004 直接判定）

| # | 点 | 类型 | 建议处置 |
|---|---|---|---|
| 1 | CP4 三值若被上游误标 `已闭合` | **阻断** | 依 §二 回退为 `未闭合`，待审查 + 裁决 |
| 2 | 证据 sha256 与 §1.5 不符 | **警示** | 判定「证据被后续轮次重写」；按新时点重算并追加，不覆写；若无法归因 → `当前不可判定` |
| 3 | `wp5_channelB_*.json` 缺某格或 `checks` 有 false | **阻断** | FC5 回退为 `未闭合` |
| 4 | 红先证无 `AssertionError` 记录 | **阻断** | 判据恒真 → FC5 不成立 |
| 5 | 器械自检缺失 / DOM 命中 = 0 | **警示** | 该批结论只能判 `当前不可判定`（不得报产品红 / 绿） |
| 6 | dual 只读投影被解读为「核侧已物理屏蔽源配置」 | **阻断（口径）** | 引用 §1.4 诚实边界：manifest 层语义，核侧排除由 env 保证 |
| 7 | 把 WP2 case-2 / WP9 未启动算作 CP4 缺口 | **警示（越界）** | 按 §三 归回 CP2 / CP3，不并入 CP4 |
| 8 | 缺失「人类收口裁决」记录 | **阻断** | CP4 必须保持 `未闭合` |

### 4.5 GN-004 输出建议结构

- 证据链完整性结论（A1–A12 逐条）
- CP4 三值建议（`未闭合` / 或指出需补的具体证据后重审）
- 阻断项（须修正后才能收口）/ 警示项（可放行但须登记）
- 与 WP2 / WP9 的边界确认（不并入 CP4）
- 人类裁决点提示（收口裁决不可由 GN-004 代替）

---

## 五、本包边界

1. 本包**只做索引与汇总**，不新增判据、不改任何三值、不改任何原始证据文件。
2. 本包**不宣称 CP4 闭合**，也不宣称 f29 任何检查点闭合。
3. 本轮未开 dev、未触共享核 4096（owner 36228）/ 桥 8770（owner 39560）/ guardian、未触 offset 22（5195/9355/23355 空闲）、未做真实模型回合。
4. 回退点：删除本包 + f29 `checklist.md §二十一` + `note.md §二十` 追加段（均自带回退说明）。
