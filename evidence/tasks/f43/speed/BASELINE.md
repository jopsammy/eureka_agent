# f43 S1 —— 冷/热启动统计基线（BASELINE）

> 状态：**已建立（S1 统计基线）** · 三值：`已闭合`（就「统计基线建立」范围；性能目标值 V2 仍待人类裁决，不在本文件范围）。
> 日期：2026-12-02 · 执行：f43 S1 统计基线中层组 lead · 只做测量，**未改任何产品代码**。
> 判据承载：`f43-startup-runtime` FC3（统计基线）。
> 测量器械：`test_reports/f43/speed/measure_startup.py`（判据红先证 `--selftest` 全过）。
> 复算脚本：`test_reports/f43/speed/compute_baseline.py` → `BASELINE_stats.json`。

## 一、口径与测量协议

| 口径 | 定义 | 终止信号 | 不触碰 |
|---|---|---|---|
| **warm（人类常用）** | 共享核 23336 + 共享桥 8770 已健康；每轮只起/停 `dev-default`（offset 0 / shared） | `renderer_interactive=ok` + `run terminal ok` | 共享核/桥（pids 25248 / 26840 全程不变）；外部 Cherry 23333（pid 22768） |
| **cold（完全隔离）** | `EUREKA_ISOLATION=full` + offset 230（tag `dev-230`），每轮起该实例**自有**核/桥/HSG | 同上 | 共享核 23336 / 共享桥 8770 |

- 测量点全部来自**真实 bringup 事件 JSONL**（`EUREKA_BRINGUP_DIR`，`schema=eureka-bringup-event/v0.1`）：
  - `wall_ms` = `run` terminal 事件的 `elapsed_ms`（事件时钟，自 child 启动起）；
  - `parent_elapsed_ms` = `start_dev.py --json` 父进程 `elapsedMs`（到 `ports_ready`）；
  - 分阶段 = 各 phase 末事件 `elapsed_ms` 的累计差分。
- 每轮：先 `--stop` 幂等清理 → 确认目标端口空闲 → `python start_dev.py --json`（父进程到 ports_ready 返回）→ 轮询事件至 `run terminal` →
  记录 → `python start_dev.py --stop` 精确停本实例 → 校验端口释放。
- 安全：每轮代码级 deadline 240s（整轮 <5min）；起跑前 `avail≥6144MB`；清理只经 `start_dev.py --stop`（按自身 PID 精确清理），
  **不按名/按端口模糊杀**，绝不触碰外部 Cherry / 共享核 / 共享桥。cold offset 230 领用/释放已 append `test_reports/instances/OFFSET_REGISTRY.md`。

## 二、样本

| 口径 | 计划 n | 有效 n(PASS) | 排除 | 失败清单 |
|---|---:|---:|---:|---|
| warm | 21 | **21** | 0 | 无（0 FAIL / 0 BLOCKED / 0 UNDECIDABLE） |
| cold | 21 | **21** | 0 | 无（0 FAIL / 0 BLOCKED / 0 UNDECIDABLE） |

- 每跑器械自检：`seq` 严格 1..N 连续、`run_id` 恒定、事件数 > 0、wall 取自真实事件 —— **42/42 全成立**。
- 每跑证据目录：`test_reports/f43/speed/_runs/<warm|cold>/<run>/`（`bringup/<run_id>.jsonl` + `events_snapshot.jsonl`）。

## 三、到达 interactive 的 wall（主口径，单位 ms）

| 口径 | p50 | p95 | mean | std | min | max | bootstrap 95% CI（median） | bootstrap 95% CI（mean） |
|---|---:|---:|---:|---:|---:|---:|---|---|
| **warm** | **39316** | **49035** | 40096.5 | 5205.1 | 34093 | 57793 | [37387, 40196] | [38142.5, 42492.1] |
| **cold** | **43902** | **62969** | 48241.3 | 9337.4 | 41201 | 79269 | [41994, 47440] | [44607.6, 52526.5] |

- bootstrap：对 PASS 样本重采样 5000 次，百分位法 95% CI。
- 尾部诚实边界：warm 有 1 次 57.8s、cold 有 1 次 79.3s 的**慢尾**（均 PASS，非失败）；已计入 mean/std/p95，未剔除。

## 四、两口径对照（到 ports_ready / 到 interactive，单位 ms）

| 口径 | ports_ready p50 | ports_ready p95 | interactive(wall) p50 | interactive(wall) p95 |
|---|---:|---:|---:|---:|
| warm | 16820 | 17799 | 39316 | 49035 |
| cold | 40013 | 52131 | 43902 | 62969 |

> 参考：`parent_elapsed_ms`（父进程到 ports_ready）warm p50=17276 / p95=18843；cold p50=40761 / p95=52805。

## 五、分阶段耗时中位数（ms）

| phase | warm median | warm p95 | cold median | cold p95 |
|---|---:|---:|---:|---:|
| boot | 8 | 10 | 9 | 12 |
| config_seed | 6 | 7 | 8 | 11 |
| preflight | 21 | 24 | 18 | 24 |
| disk_gate | 2991 | 3012 | 2995 | 3015 |
| kernel | 358 | 417 | **3540** | 4647 |
| bridge | 1012 | 1055 | **13271** | 16094 |
| dev_spawn | 37 | 44 | 32 | 52 |
| vite | **8100** | 8946 | **6486** | 12112 |
| api | **4183** | 4265 | **13285** | 17027 |
| runtime_ports | 54 | 87 | 636 | 659 |
| hsg | 21 | 41 | 594 | 625 |
| ports_ready | 6 | 7 | 5 | 11 |
| renderer_interactive | **21939** | 31276 | **3828** | 12158 |

**最大三个阶段（按中位数）**
- warm：`renderer_interactive` 21939ms · `vite` 8100ms · `api` 4183ms。
- cold：`api` 13285ms · `bridge` 13271ms · `vite` 6486ms。

> 解读（测量事实，非结论承诺）：warm 主要成本在**渲染层首屏**（renderer_interactive）与 vite/api；cold 主要成本在**自有桥/核冷启 + API 就绪**（bridge/api 各约 13s）。
> `disk_gate` 稳定约 3s 出现在两口径（疑似固定同步开销，供 S2/S3 阻塞点排查参考，本任务不改代码）。

## 六、失败清单

无。两口径各 21/21 有效样本，均到达 `renderer_interactive=ok` 且 `run terminal ok`。
（失败/超时/BLOCKED 若有将单列于此并排除出均值，本批为空。）

## 七、复算命令

```powershell
# 统计复算（读 jsonl，输出 BASELINE_stats.json 并打印）
python test_reports\f43\speed\compute_baseline.py `
  --warm test_reports\f43\speed\baseline_warm.jsonl `
  --cold test_reports\f43\speed\baseline_cold.jsonl `
  --out-json test_reports\f43\speed\BASELINE_stats.json

# 判据红先证（GREEN 真跑判绿；RED 反事实输入被判非绿）
python test_reports\f43\speed\measure_startup.py --selftest
```

## 八、诚实边界 / 未闭合项（显式）

1. `wall_ms` 为**事件时钟**（自 child `run started` 起，到 `run terminal`，即到渲染层可交互）；`parent_elapsed_ms` 为父进程墙钟到 `ports_ready`，二者口径不同，勿混用。
2. warm 的 `api` 实际口＝**23334**（23333 被外部 Cherry 22768 占用，非本实例）；本基线记录了该真实运行形态，未改外部环境。
3. cold 走 offset 230（自有 kernel 23566 / bridge 9000 / hsg 9009），与共享面完全隔离；共享核/桥在起跑前后 owner pid 不变。
4. 本器械为 **S1 性能测量器械**（判读 PASS/FAIL/BLOCKED/UNDECIDABLE + 代码级 deadline + 资源门 + PID 精确清理），
   与「通道 A/B 正式判决 run」的 §4.13 适配器是不同用途；后者用于功能判据取证，本文件用于**启动耗时统计基线**（FC3 证据＝jsonl + 复算脚本）。
5. **V2（性能目标值）未裁决**：本文件只给基线实测值，不设「达标/不达标」阈值。
6. S1 仅建立「改前」基线；阻塞点消除后的「改后」对比与回归守卫属 S2–S6。
