# D1 (W4-07) · verdict — 四值逐条

> **判定 owner ≠ 实现者 → `待独立复核`（非产品 PASS 声明）。**
> run = `20261125T172608Z`；证据目录 = `test_reports/f702/d/d1/run-20261125T172608Z/`。
> 判据来源 = 面 `face-checklist` §二 D1 行：env 未设无 4096 / 空值 fail-closed / ≥5 点统一 / 计数器可见。

## 逐条

| 判据 | 四值 | 证据（可复算） |
|---|---|---|
| **s1** 全仓（EAS+OCM）无活代码 4096 默认 | **PASS** | `p0/static_4096_and_consumption.txt`：`LIVE_DARKPATH_COUNT=0`；4096 残留全为注释/容量常量/身份字面量/fail-closed 错误串。 |
| **s2** env 未设 → 解析 fail-closed（不回落 4096，零请求） | **PASS** | 单测 GREEN `s2`/`s2b`（`p3/green_vitest.txt`）；RED 反证（`p1/red_vitest.txt`：旧码经 4096 成功）。 |
| **s3** env 空串/非法 → fail-closed（零请求） | **PASS** | 单测 GREEN `s3`/`s3b`；RED 反证（旧码空/脏值仍发请求、成功）。 |
| **s4** ≥5 消费点统一同源 resolve | **PASS** | 5 点（8194/9856/9889/9954/9966）全经 `requireKernelMirrorBaseUrl()`（定义 9707）；`KERNEL_MIRROR_BASE_URL` 常量已删（静态）。 |
| **s5** 计数器在拒绝路径递增 | **PASS** | 单测 GREEN `s5`（`rejected≥1`）/`s5b`（`succeeded≥1, rejected=0`）；RED 反证（旧码无 API）。 |
| **s6** 不设 env 启动 → 无 4096 / fail-closed / 计数器可见 | **BLOCKED(kernel_window)** | 需真实 app 启动的 live 腿；本叶无分配 live 窗口。静态+单测子结构（s1–s5）已执行通过；live 未起。 |

## 结论（不夸大）
- **机制级（静态 + 单测）= PASS**：s1–s5 全绿；红先证两跑成立（RED 6 fail → GREEN 7 pass）。
- **live 腿 = `BLOCKED(kernel_window)`**：未做真实启动观测（不写产品绿）。
- **整体 = `待独立复核`**（判定 owner ≠ 实现者）。**不宣称产品全绿。**

## 正式机测入口（adapter）口径 — 诚实登记
- 尝试经 `test_reports/_harness/test_entry_adapter.py` 运行（`p2/adapter_red_run2/`）：结果为
  `BLOCKED(resource_rss_high)`，因主进程 vitest boot 的 node 子进程 RSS 峰值 **1241MB > 默认 1GB 门**
  （适配器是 python 探针/MDLT 入口，对 TS main 单测的 node boot 不适用）。
- §4.16 的 `--rss-limit-mb 2048` **永久例外仅限 cherry renderer-browser / web typecheck**，**不含 main 单测**；
  本叶**不自行提门**。故 adapter 正式证据口径 = **`UNDECIDABLE(entry_not_applicable: rss_gate_1gb < vitest_main_boot_1241mb)`**，
  附**单测原始输出**（`p1/red_vitest.txt`、`p3/green_vitest.txt`、`p3/regression_final.txt`）。**不写 adapter PASS。**

## 残余 / 依赖提示（给 D2/D3）
- **D2（热扫）**：`listKernelSessionsHotFromKernel`（9954）已纳入 fail-closed 同源解析；D2 改 1s 节拍时**沿用 `baseUrl` 解析**，勿再引新默认基址。
- **D3（看门狗证据源）**：`fetchKernelSessionFromKernel`（9966）已 fail-closed（resolver 抛→函数内 try 捕获→null，即"无证据"）；D3 切 `/state` canonical 时保持该 fail-closed 语义。
- **测试夹具**：`tests/main.setup.ts` 新增 env 夹具（`EUREKA_KERNEL_BASE_URL` 未设→`http://127.0.0.1:4096`），D2/D3 若新增核直连测试须知晓此基准；新增 fail-closed 断言请自管 env。
- **c13ShortCircuit P-1** 计时断言在本机既有失败（已对照证非 D1）——非本叶写面，交 C1 车道关注。
