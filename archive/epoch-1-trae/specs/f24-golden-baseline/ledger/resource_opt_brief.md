# D 类资源优化叶 · 简报（f24 L1-g 两文件 + f39 typecheck web）

> 角色：D 类资源优化叶。写面仅 `test_reports/f24gb/channelA/static/resource_opt/**` 与本文件；**未改测试文件/断言/覆盖集**，未写 f24 原证据/current-note/public/规则。
> 上限：**1536MB（未申请、未使用 2G）**。所有正式执行经 `test_reports/_harness/test_entry_adapter.py`；参数 `case=120s / whole=300s / --approved-overrun --approval-ref D-OPT-20261107`（whole 300>120 需特批），无 `--human-approved`、无 >300s、无 >5min。
> 结果机读件：`test_reports/f24gb/channelA/static/resource_opt/results.json`（22 案，含每条 command / peak / status / 覆盖是否不变）。

---

## 一、结论速览

| 残余 | 结论 | 最佳证据 |
|---|---|---|
| `R4Integration.r4.test.tsx` (≈1517–1594) | **优化成功（PASS）** | `NODE_OPTIONS=--max-old-space-size=256 --max-semi-space-size=4` → **2/2 PASS**，6/6 tests，peak(total) **1417.5 / 1468.5MB** |
| `R5VisualFidelity.r5.test.tsx` (≈1529–1585) | **优化成功（PASS）** | 同上 → **2/2 PASS**，11/11 tests，peak(total) **1403.6 / 1423.7MB** |
| f39 `typecheck web` (≈1631 冷) | **稳态可 PASS；冷构建仍 BLOCKED（近物理边界）** | 暖增量 cache：标准命令 **1269MB PASS**，+`--singleThreaded` **1056MB PASS**；冷构建最好 **1537.9MB BLOCKED**（差 ~2MB） |

- **渲染两文件：不建议 2G**（256MB Node heap 下已稳定低于 1536，余量 68–132MB）。
- **typecheck web：若 f39 要求“冷构建”则建议进入 2G 审批；若允许暖增量 cache（仓库默认保留 `.tsbuildinfo`），不需要 2G。** 本叶不代签 2G，交主线程/GN-004 裁决。

---

## 二、方法（未改覆盖的证据）

- 新增包装器 `resource_opt/run_rb_opt.py`：与既有 retry 同形，仅做
  `pnpm vitest --project renderer-browser --run <file> --maxWorkers=1 --minWorkers=1 --no-file-parallelism`；
  新增 progress heartbeat、代码级内部 deadline（110s）+ 自有 PID 树清理、`opt_env.json`（记录本 case 的 NODE_OPTIONS）。
- 唯一变量 = 运行时环境 `NODE_OPTIONS`（Node V8 heap/semi-space）。**未改文件、未改断言、未删用例**；成功案的 vitest 输出为 `Tests 6 passed (6)` / `Tests 11 passed (11)`，无 skip。
- typecheck 用原生 `tsgo.exe` 或 `node tsgo.js`，`-p tsconfig.web.json --composite false` 与 `typecheck:web` 一致；只加 `--singleThreaded` / `--incremental` / `--tsBuildInfoFile`（缓存位置）与 Go runtime 环境，属并行度/缓存/GC 旋钮，**不改检查语义**。

---

## 三、渲染层（L1-g）优化历史

| 案 | 变体 | 结果 | peak child / total (MB) | tests |
|---|---|---|---|---|
| B0_R4 | 无 NODE_OPTIONS（基线） | BLOCKED | 1535.6 / 1562.9 | 被杀未完成 |
| B0_R5 | 无 NODE_OPTIONS（基线） | BLOCKED | 1585.4 / 1612.8 | 被杀未完成 |
| B1_R4 | heap768 | *FAIL（包装器缺陷，见下）* | 1451.8 / 1479.3 | 6/6 passed |
| B1_R5 | heap768 | BLOCKED | 1560.5 / 1588.1 | — |
| C1_R4 | heap768（复跑） | BLOCKED（波动） | 1518.1 / 1545.7 | 6/6（跑完前被杀） |
| C1_R5 | heap512 | BLOCKED | 1519.0 / 1546.6 | — |
| C2_R4 | heap384 | **PASS** | 1468.2 / 1495.8 | 6/6 |
| C2_R5 | heap384 | **PASS** | 1485.6 / 1513.3 | 11/11 |
| C3_R4 | heap384（复跑） | **PASS** | 1454.4 / 1482.0 | 6/6 |
| C3_R5 | heap384（复跑） | BLOCKED（波动） | 1575.7 / 1603.4 | — |
| C4_R5a/b | **heap256** | **PASS ×2** | 1376.0/1403.6；1395.9/1423.7 | 11/11 ×2 |
| C5_R4a/b | **heap256** | **PASS ×2** | 1389.8/1417.5；1440.6/1468.5 | 6/6 ×2 |

**推荐配置（两文件通用）**：`NODE_OPTIONS="--max-old-space-size=256 --max-semi-space-size=4"`（其余命令同基线）。
- 4/4 推荐案 PASS，峰值 total ≤ **1468.5MB**（1536 下余量 ≥ 67.5MB）。
- 384MB 对 R5 不稳定（一过一阻），故**不推荐 384/768**；256 更稳且更快。

### 为什么 256 反而比 384/768 稳（归因证据）

诊断探针 `resource_opt/probe_tree.py`（只读采样，非判分）在 heap512 下按进程组分峰值：

| 文件 | chrome | node | 其它 | 合计 |
|---|---|---|---|---|
| R5 | **1001.1** | 571.2 | ~49 | 1593.8 |
| R4 | **935.8** | 578.0 | ~49 | 1557.8 |

- 峰值大头是 **headless Chromium（≈0.94–1.00GB）**，Node（含 V8 heap）约 0.57GB。收紧 V8 heap 只压 Node 部分；256MB 把 Node 压到更低，从而把 total 稳定压到 ~1.40–1.47GB。
- Chromium 内存由 vitest browser 配置/测试渲染规模决定；在**不改测试、不改 vitest 配置、不改视图规模**的前提下不可再降。故 256 已接近本约束下的下限。

### 包装器缺陷（测试缺陷纪律 D-T2，已修复，非产品红）

B1_R4（heap768）实际 `pnpm` exit=0、`Tests 6 passed (6)`，但包装器在回显 vitest 输出里的 `✓` 时触发 `UnicodeEncodeError`（GBK 控制台），导致包装器自身 exit=1，被适配器记为 FAIL。**该 FAIL 是器械缺陷，不是产品结果**；已修复（stdout 改 UTF-8 + ascii 转义），后续 C 系列均正常。

---

## 四、f39 `typecheck web`

| 案 | cache | 变体 | 结果 | peak child / total (MB) |
|---|---|---|---|---|
| A0_node_default | 暖 | 标准 `typecheck:web`（node tsgo.js，无 single） | **PASS** exit0 | 1241.7 / 1269.2 |
| A0s_node_single | 暖 | 标准 + `--singleThreaded` | **PASS** | 1028.9 / 1056.5 |
| A6_warm_single_confirm | 暖 | 复跑 A0s（稳定性） | **PASS** | 1059.2 / 1086.7 |
| A1_tc_direct_single | 暖 | 原生 exe + `--singleThreaded` | **PASS** | 1121.6 / 1149.1 |
| A2_tc_cold_direct_single | 冷 | 原生 exe + `--singleThreaded` | BLOCKED | 1587.7 / 1615.3 |
| A3_tc_cold_gogc20 | 冷 | + `GOGC=20 GOMEMLIMIT=1024MiB` | BLOCKED | 1520.8 / 1548.3 |
| A4_tc_cold_gogc10 | 冷 | + `GOGC=10 GOMEMLIMIT=900MiB GOMAXPROCS=1` | BLOCKED | 1536.1 / 1563.6 |
| A5_tc_cold_noincremental | 冷 | + `--incremental false + GOGC=20 GOMEMLIMIT=1024MiB GOMAXPROCS=1` | BLOCKED | **1510.5 / 1537.9** |

读法：
- **暖增量 cache（仓库常态，`.tsbuildinfo/tsconfig.web.tsbuildinfo` 存在）**：标准命令即 **PASS @1269MB**；加 `--singleThreaded` 更稳 **@1056–1087MB**。这是 f39 可直接采用的低风险路径。
- **冷构建（无 tsbuildinfo）**：基线 **1615MB**；用 `--singleThreaded + --incremental false + GOGC/GOMEMLIMIT/GOMAXPROCS` 压到 **1537.9MB**（仍超 1536 约 2MB）。这是**活集下限**：GC 只能回收垃圾，不能压缩程序必须驻留的类型/符号表；再调 GOGC 反而波动（A4 更差）。**这不是“再跑一次”能解决的**。
- 注：`tsgo` 为原生 Go 二进制，`NODE_OPTIONS` 的 Node heap 对它无效（这也是此前 Node heap 尝试无果的原因）；有效旋钮是 `--singleThreaded`、Go `GOGC/GOMEMLIMIT`、以及增量 cache。

### typecheck 是否“物理硬阻断”候选

- **冷构建：是“近物理边界”**（1510.5 vs 有效预算 ≈1508.4，差 ~2MB；且不可稳定复现于更深阈值之下）。
- **暖构建：否**（1029–1242 稳定通过）。
- 结论取决于 f39 口径：若允许使用仓库既有增量 cache → 不需要 2G；若强制冷构建 → **建议进入 2G 审批**。

---

## 五、是否建议 2G

| 目标 | 建议 | 理由 |
|---|---|---|
| L1-g R4 / R5 | **不建议** | heap256 下 4/4 PASS，峰值 ≤1468.5MB，覆盖不变 |
| f39 typecheck web | **条件建议**：仅当“冷构建”为硬要求 | 冷构建活集下限 ~1510.5MB（总 1537.9），1536 差 2MB，GC 无法可靠压低；暖 cache 下无需 |

未自行签署/使用 2G；证据交主线程与 GN-004 裁决。

---

## 六、下一步（交主线程）

1. **L1-g**：在 L1-g 的运行环境注入 `NODE_OPTIONS=--max-old-space-size=256 --max-semi-space-size=4`，或用 `resource_opt/run_rb_opt.py`（保留 `--maxWorkers=1 --minWorkers=1 --no-file-parallelism`）。随后按 §4.13 v46 重跑 R4/R5 各 1 次取证。注意 256 较紧：后续若测试/渲染规模增长导致 V8 OOM，回退 320–384 并复跑（384 对 R5 曾不稳定）。
2. **typecheck web**：采用 `--singleThreaded` 且**保留 `.tsbuildinfo` 增量缓存**（勿在测量前 clean）；如需冷构建口径，转 2G 审批。
3. 若采纳 heap256，请同步检查 L1-g 其余文件的峰值（原本已 <1536 的文件在 256 下应更低；本轮未全量复跑），避免全局统一 env 引入新的 OOM 边界。

---

## 七、证据索引

- 机读汇总：`test_reports/f24gb/channelA/static/resource_opt/results.json`
- 适配器证据：`test_reports/f24gb/channelA/static/resource_opt/runs/<run>/<case>/`（每案 10 件 + `opt_env.json`；共 22 案）
- 原始 vitest / tsgo 输出：`test_reports/f24gb/channelA/static/resource_opt/logs/`
- 进程组归因（诊断）：`test_reports/f24gb/channelA/static/resource_opt/logs/probe_tree_R4.json` / `probe_tree_R5.json`
- 包装器：`resource_opt/run_rb_opt.py`；汇总脚本：`resource_opt/build_results.py`；归因探针：`resource_opt/probe_tree.py`
- 冷/暖对照用的临时 tsbuildinfo：`resource_opt/tsbuildinfo/cold_*.tsbuildinfo`（仅本叶工作区，不改 cherry 配置）
