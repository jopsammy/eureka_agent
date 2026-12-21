# REPRODUCE：F7 B-1 基线对照总表复算说明

## 数据源

`data/` 目录为测量原始数据的完整拷贝（来源：`d:\eureka_agent\sandbox\f7_baseline_probe\results\`，2026-09-10/11 停机窗口测量）：

| 文件 | 内容 | 状态 |
|------|------|------|
| C0_real.jsonl | C0 真实树尝试 1（17:07:39Z，600s 挂载超时 abort）+ 尝试 2（17:20:23Z 起，~1235s 被外部 kill，无终态标记） | 有效（红锚段） |
| C0_real_retry.jsonl | C0 真实树尝试 3（17:41:43Z 起，3754s 被 kill，终态 watchedKeys 110364 / RSS 8645.3MB） | 有效（红锚段） |
| C0_real_r2.jsonl + C0_real_r2.console.log | C0 真实树尝试 4（orchestrator 拉起，19:06:31Z，**1800s 挂载超时 run_abort = 权威终态**） | 有效（权威终态） |
| C1_real.jsonl | C1 真实树完整 run（18:46:49Z 起，run_end） | 有效 |
| **C1_real_POLLUTED_invalid.jsonl** | C1 首跑（18:42:39Z 起）与 C0_real_retry 并发被污染 | **作废，勿计入任何统计** |
| C2_real.jsonl / C3_real.jsonl | C2/C3 真实树完整 run（run_end） | 有效 |
| C0_synth / C1_synth / C2_synth / C3_synth .jsonl(+console.log) | 四配置合成树 run（含 10k 风暴，均 run_end） | 有效 |
| stat100.jsonl + stat100.console.log | 100 路径 stat-only 3 轮 | 有效 |
| orchestrator_progress.log / ORCHESTRATOR_DONE | 编排器时间线（本地时区 UTC+8） | 有效 |

探针源码（记录字段语义的唯一权威）：`d:\eureka_agent\sandbox\f7_baseline_probe\probe.js`、`stat100.js`。

## 复算方法

```bash
# 检查模式：逐格比对 baseline_table.json 的 values 与 JSONL 重算值（91 项）
python verify_table.py          # PASS / 非零退出码表示 FAIL

# 重算模式：从 JSONL 重算全部指标并打印 JSON（不依赖 baseline_table.json）
python verify_table.py --emit
```

- 分位数口径：type-7 线性插值（numpy `percentile` 默认 method='linear'），实现见 `verify_table.py:percentile()`。
- 帧延迟 p50/p99：从各 JSONL 的 `frame` 记录逐条取 `latencyMs` 重算，不用 `frame_summary`（后者只有匹配计数）。
- 稳态 CPU 均值：60 个 `steady_sample` 的 `cpuPercent` 算术平均。
- C0 real 为三段拼接叙事：终态判定以 C0_real_r2 的 `run_abort`（1800s 超时）为权威；retry 段的 110364 keys / 8645.3MB 取自 C0_real_retry.jsonl L31（最后一条 mount_progress）。
- 作废件 `C1_real_POLLUTED_invalid.jsonl` 在 verify_table.py 的 `SKIP_FILES` 中显式排除，仅登记不计入。

## 实测复跑（如需重测，非本汇总任务范围）

```bash
cd d:\eureka_agent\sandbox\f7_baseline_probe
# 单配置单树（real 树 C0 需显式给足 mountTimeout，默认 1800000ms=30min）：
node probe.js --config C0 --tree real --out results/C0_real_r3.jsonl --steady 300 --mountTimeout 1800000
node probe.js --config C3 --tree synth --out results/C3_synth.jsonl
node stat100.js results/stat100.jsonl
# 本机 node.exe 直连被安全层拦截（P-A2），须经 launcher.py / Python subprocess 拉起
```

注意：real 树运行会在 `sandbox/f7_baseline_probe/workdir_real/` 写入 100 个温和文件 + 1 个哨兵文件；synth 树风暴在 `synth_tree/storm_area/` 与 `synth_tree/node_modules/pkg-a/` 内注入，均不碰生产工作区。

## 验证记录（本归档交付时）

```
(TraeAI-5) D:\eureka_agent $ python "d:\eureka_agent\test_reports\f7_baseline_20260911\verify_table.py"
[VERIFY] 比对 91 项，失败 0 项
[VERIFY] PASS
```
