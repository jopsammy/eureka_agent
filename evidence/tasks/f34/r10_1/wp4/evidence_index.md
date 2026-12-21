# WP4 证据索引（R10.1 · Q5）

> 所有路径均在 `test_reports/f34/r10_1/wp4/` 下；输入只读、输出仅本 WP 目录。
> 本轮未改产品代码 / 核 / `public/` / 根 AGENTS；未起实例、未重启共享核/桥、未做 live。

## 1. 交付物

| 文件 | 内容 |
|---|---|
| `report.md` | Q5 主报告：0.9GB 纠偏、公式评估/修正、m_session、H_hot、8G/16G 判定、OOM、100 subagent 架构、诚实边界 |
| `evidence_index.md` | 本文件（证据与复算入口） |
| `evidence/wp4_memory_model.json` | 机器可读模型：correction / m_session / formula_eval / judgment_table(360 行) / cap_4g / h_hot / architecture_100 / oom / measurement_plan / self_check |
| `evidence/judgment_matrix.md` | 8G/16G/32G实测 × n_ui × H_hot × m 的判定矩阵（与 JSON 同源生成） |
| `scripts/wp4_memory_analysis.py` | 离线推演脚本（只读 JSON + 核 DB `mode=ro`；红先证；60s 代码级墙） |

## 2. 输入（只读，来自上游 evidence）

| 文件 | 用途 | 关键值 |
|---|---|---|
| `../evidence/env_snapshot.json` | 进程/端口/DB/内存实测 | 核 pid 20004：WS 321.9 / Private 971.6MB；桥 pid 3084：5.4/76.5；Cherry 树 367.3/1107.3；3 个 opencode 进程 WS 923.2–1456.4 / Private 1312–2609.2；sessions 7634；DB 1235.9MB；avail 14020 / total 28357MB |
| `../evidence/derived_models.json` | 上游 memory 节（待纠偏对象） | `correction_0_9gb`、`formula`、`sensitivity_ws`（9 行）、`feasibility` |
| 核 DB `~/.local/share/opencode/opencode-dev.db` | 只读统计每会话载荷 | 7063 会话有载荷；总量 126.95MB；p50 3.1KB / p90 24.2KB / p95 65.5KB / p99 314.9KB / max 4656.9KB |

## 3. 运行与复算

```powershell
# 1) green：生成 evidence/wp4_memory_model.json + judgment_matrix.md
python test_reports/f34/r10_1/wp4/scripts/wp4_memory_analysis.py

# 2) red-first：反事实断言（8×0.9GB 必须超过核 Private）必须抛 AssertionError（exit 1）
python test_reports/f34/r10_1/wp4/scripts/wp4_memory_analysis.py --red

# 3) F40 唯一入口（case/whole 120s；证据落 f40_adapter/）
python test_reports/_harness/test_entry_adapter.py `
  --script test_reports/f34/r10_1/wp4/scripts/wp4_memory_analysis.py `
  --case-timeout-s 120 --whole-timeout-s 120 `
  --evidence-dir test_reports/f34/r10_1/wp4/evidence/f40_adapter
```

## 4. 红先证 / 器械自检 / 墙

| 项 | 证据 | 结果 |
|---|---|---|
| 红先证（反事实） | `evidence/red_first.txt` | `AssertionError: RED-FIRST: 8 x 0.9GB must exceed kernel private`（exit 1）→ 判据能红 |
| green | `evidence/green_run.txt` | `self_check` 8/8：env 11 行进程、kernel pid 存在、DB sessions>0、payload rows>0、judgment_rows=360、m_session=UNMEASURED |
| 器械自检（上游） | `env_snapshot.json.self_check` | `process_rows_observed == 11`、`kernel_pid_present == true`、`port_4096_owner_is_kernel == true` |
| F40 适配器 | `evidence/f40_adapter/summary.json` + 同目录 `result.json` / `time_wall.json` / `stdio` | `PASS`，`exit_code=0`，`total_wall≈1.07s`（case/whole 120s，未触墙） |
| 算术交叉核对（不同实现） | `evidence/crosscheck_powershell.txt` | PowerShell 独立重算 3 行判定与 94.9×，与 JSON 逐字一致（4378 / 9739 / 16939 / 94.9） |
| 代码级墙 | 脚本内 `DEADLINE_S=60` + 单次直方统计、无网络循环 | `wall.elapsed_s < 60`（green 输出含 `wall`） |

> 注：本脚本是**离线数值推演**（只读既有证据），不是产品测试/MDLT；经 F40 运行是为了留下与唯一入口一致的证据形态，F40 不替代脚本自身的 red-first/self-check。

## 5. 关键可复算量（与 report 对应）

| 量 | 公式/来源 | 值 |
|---|---|---|
| in-process 会话全局平均上限 | `971.6MB / 7634` | 0.1273 MB/session |
| 0.9GB×100 / 核 Private | `92160 / 971.6` | 94.9× |
| 0.9GB×8 / 核 Private | `7372.8 / 971.6` | 7.6× |
| 100 × 进程模型 commit | `100 × (1312.0 … 2609.2)` | 128.1–254.8 GB |
| m_session central | `p90×3 … p99×8` | 0.071–2.46 MB |
| m_session heavy tail | `max×8` | 36.38 MB |
| 固定开销 | `(971.6+76.5)×1.2 + 1024` | 2281.7 MB |
| 4G 会话预算 | `4096/1.2 − 1107.3` | 2306 MB |
| 4G 天花板 | `2306 / 20` ；`2306 / 36.38` | 115 ；63 hot |
| 8G FITS 天花板 | `(6144×0.85 − 2281.7)/1.2 − 1107.3` | 1343MB → 67 hot @20MB / 36 @重尾 |

## 6. 未测 / 待 R11

| 项 | 状态 | 方案入口 |
|---|---|---|
| `m_session`（in-process 每热会话边际） | **UNMEASURED** | report §3.3（隔离核 + synthetic；F40；红先证；≤120s/案） |
| CPU / 事件处理吞吐 | UNMEASURED | report §7.6（replay 100 路事件流） |
| 4G 上限执行效力 | UNMEASURED（设计态） | report §5.2/§6（准入+水位+降级实现后 live） |
| 生产 UI 基座 | 推断（本轮为 dev 构建） | 生产构建单独测 commit/WS |
| 100 同时流式 live | 未做（需人类批准） | report §7.6 |

## 7. 失效条件

- 若 `m_session` 实测显著高于 20MB（>50MB 常驻），§5 的 FITS 行需按新值重算，H_hot 默认值下调。
- 若 R11 改为 process-per-agent 架构，§1/§2 的进程项与 128–255GB 结论重新生效，100 目标不成立。
- 若共享核/桥被改为按实例独立（非共享），`C_fixed` 需按 `n_ui` 计入每实例，判定表需重算。
- OS floor（2GB）与 20% 余量为保守推断；实测偏差会改变 TIGHT/FITS 边界（不改变量级结论）。
