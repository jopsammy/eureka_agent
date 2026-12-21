# Leaf-T · C-AD-19 测试/证据报告（顺序两实例 + 锁关闭反事实）

- 角色：GL-C / C-AD-19 测试叶（Leaf-T）。**只写测试/证据，不改产品。**
- 日期：2026-11-16
- 依据：
  - `.trae/documents/20261115_模块14_CAD19_验证与注册.md`（矩阵）
  - `landing/GL_C/WP07/C_AD_19_REGISTRATION.md`（判据建议冻结文本）
  - 人类裁决：C-AD-19 = 顺序两实例 + 锁关闭反事实；空库 40 / seed 41；关锁旧覆盖 21 RED；开锁 reload 40/41；第二写者 busy；**不承诺真实并发多写者**。
- 性质：**测试与证据**。本报告**不判产品 PASS/FAIL、不宣称闭合**。

## 0. 结论边界（先声明）

- 下文所有 `PASS` = **F40 适配器的用例状态**（探针自身 oracle / 断言满足、墙内自然退出 0）。
  **≠ 产品验收 PASS**，也**≠ C-AD-19 已闭合**。产品状态判定归 GL / GN-004 / 人类。
- 本叶未运行任何真实并发多写者场景；RED 为**测试内 monkeypatch**，不代表产品提供关锁模式。
- 独立盲复算未由本叶执行（见 §8 残差）。

## 1. 产物与写面

| 写面 | 路径 |
|---|---|
| 探针 | `impl/wp07/cad19/probe_cad19.py` |
| 本报告 | `impl/wp07/cad19/LEAF_T_REPORT.md` |
| 逐 case 原始结果 | `impl/wp07/cad19/results_<CASE>.json` |
| F40 汇总证据 | `impl/wp07/cad19/evidence_f40/run_all_final/**` |

未写入：产品、`tests/**`、`public/**`、`.trae/**`、`.anchors/**`、`.eureka/**`、cherry、根 `AGENTS.md`、`current-note.md`。

## 2. 矩阵实测（canonical `ShardedIndex(data_dir, shards=1)`；行=合法 `ROW_FIELDS`）

持久真值 = **raw sqlite** 逐片 `SELECT leaf_count FROM mmr_state` 求和（不经 Index API）；行真值 = 逐片 `COUNT(*) FROM anchors WHERE deleted=0` 求和。

| case | 构造 | `leaf_count` | raw 行数 | Index `rows()` | 判定 |
|---|---|---|---|---|---|
| GREEN_EMPTY | lock on + reload on；A 20 → close；B 20 → close | **40** | **40** | **40** | 与矩阵一致 |
| GREEN_SEED | seed 1（独立实例写后 close）+ 同上 | **41** | **41** | **41** | 与矩阵一致 |
| RED_OLD | lock **off** + reload **off**；seed 1；A/B **均先 open 后写**；A 20、B 20 | **21**（旧覆盖，RED） | **41** | — | 与矩阵一致（行 41 但叶 21 → 分歧） |
| CONTROL_RELOAD | lock off + reload **on**，同 RED 构造 | **41** | **41** | — | 与矩阵一致（reload 单独可救） |
| BUSY | lock on；A open；B open | — | — | — | index `IDX-E-BUSY`；storage `CUI-E-206` |
| SCALE_1E4 | lock on + reload on；`shards=8`；A 5000 → close；B 5000 → close | 空库 **10000** / seed **10001** | 空库 **10000** / seed **10001** | 空库 **10000** / seed **10001** | 与矩阵一致 |

### 2.1 SCALE_1E4 分片叶数（8 片求和）

- 空库：`1260+1230+1273+1225+1266+1196+1309+1241 = 10000`
- seed（`SSEED0` 落 `shard_2`）：`... shard_2 = 1274 ... = 10001`
- 每片 `leaf_count == 该片 live rows`（两列逐片相等）。

### 2.2 BUSY 精确错误码

- `ShardedIndex` 第二写者：`AnchorIndexError.code == "IDX-E-BUSY"`
- `SqliteStorage` 第二可写 open：`CuiError.code == "CUI-E-206"`
- 释放后重开成功（未 wedge）：`index_reopen_after_close_ok = true`。
- storage 段以 `CUI_DURABLE_MODE=legacy` 隔离运行：durable 路径的长 `BEGIN IMMEDIATE` 会先把第二次 open 打成 DB 级 busy，`legacy` 使**唯一判别因子 = OS 写者锁**（与 WP-07 锁轮同口径）。

## 3. 红先证（两跑制：反事实断言必红 + 正向断言必绿）

每条判据在用于判绿前，先证明**能红**——故意断错的期望必须抛 `AssertionError`：

| case | RED 反事实（期望抛错，全部命中） | GREEN 正向（成立） |
|---|---|---|
| GREEN_EMPTY | `leaf==39`、`raw_rows==39`、`leaf==41` | `leaf==40 ∧ raw_rows==40 ∧ rows()==40` |
| GREEN_SEED | `leaf==40`、`raw_rows==40`、`leaf==42` | `leaf==41 ∧ raw_rows==41 ∧ rows()==41` |
| RED_OLD | `leaf==41`、`leaf==40`、`rows==21` | `leaf==21 ∧ rows==41 ∧ tail_delta==20` |
| CONTROL_RELOAD | `leaf==21`、`leaf==40` | `leaf==41 ∧ rows==41 ∧ tail_delta==40` |
| BUSY | `index_code=='IDX-E-CONFLICT'`、`storage_code=='IDX-E-BUSY'` | `index_code=='IDX-E-BUSY' ∧ storage_code=='CUI-E-206'` |
| SCALE_1E4 | `empty_leaf==9999`、`seed_leaf==10000`、`empty_rows==9999` | 空库 `10000` / seed `10001`（叶=行） |

**最强对照**：RED_OLD（lock off + reload off）与 CONTROL_RELOAD（lock off + reload on）**构造相同**，仅 reload 开关不同 → `21 vs 41`。这既证明 RED 21 可复现，也证明 41 不是恒真、reload 是有效救因。

## 4. root / 行真值一致性（GREEN）

| case | root（重开持久态） | root（单实例同序 replay） | 一致 |
|---|---|---|---|
| GREEN_EMPTY | `sha256:2cc93339118b71fcdc988408b446e598a79d6d9da46bf5bc7fa5cea4f9f02900` | 同值 | ✅ |
| GREEN_SEED | `sha256:8c0e97d27fadbb8ee4d9875ebade7f94d70a0e008429f9f1decc150a8fb9253c` | 同值 | ✅ |

- replay 顺序：GREEN_EMPTY = `A20+B20`；GREEN_SEED = `seed+A20+B20`。
- 行真值三层一致：raw sqlite `deleted=0` 计数 = Index `rows()` = 期望值。

## 5. 器械自检（观测动作发生性）

| 自检项 | GREEN_* / SCALE | RED_* / CONTROL |
|---|---|---|
| 写者锁真实持有 | `_writer_lock is not None` 且非 Noop 且 `.writer.lock` 存在 | — |
| A/B 均 open 成功 | — | `both_open_before_write=true`，两端 `_writer_lock` 均为 `_NoopLock` |
| Noop 生效 | — | RED: `reload_off=true`；CONTROL: `reload_off=false`（reload 保持真实） |
| raw sqlite 读取成功 | `shards_read = 1`（GREEN）/ `8`（SCALE），逐片文件均在 | `shards_read = 1` |
| 样本 / 计数非零 | `leaf>0 ∧ raw_rows>0`；row 合法样本 2/3 条 schema 校验通过 | `leaf=21 (>0) ∧ rows=41 (>0)` |
| storage 锁文件 | BUSY: `cui.db.writer.lock` 存在、`_writer_lock` 非 Noop | BUSY red: 两写者均 Noop 且均 open 成功 |
| 行合法性 | `set(row.keys()) == set(ROW_FIELDS)` + `validate_against("anchor_record", row)` | 同 |

## 6. F40 六值 / 墙 / 清理

最终合并运行：`evidence_f40/run_all_final/summary.json`

| 项 | 值 |
|---|---|
| run_id | `20261116T035833Z_13116` |
| counts | `PASS=6, FAIL=0, BLOCKED=0, UNDECIDABLE=0, STALL=0, TIMEOUT=0` |
| exit_code | `0` |
| 墙参数 | `case=120s / whole=300s / step=30s / stall=30s`；`--approved-overrun --approval-ref GL_C_CAD19` |
| 实际耗时 | `GREEN_EMPTY 0.527s` / `GREEN_SEED 0.524s` / `RED_OLD 0.526s` / `CONTROL_RELOAD 0.523s` / `BUSY 0.530s` / `SCALE_1E4 1.555s`；合计 `4.232s` |
| wall_violation | 全部 `false` |
| orphans | 全部 `0` |
| 临时目录 | 每案 `finally` 清理；`%TEMP%\cad19_*` 残留 = **0** |
| 代码级墙 | `Abort`：120s hard + 30s stall（线程 watchdog + 逐段 `check()`） |

每 case 证据齐全（`result.json` / `time_wall.json` / `preflight.json` / `cmd.json` / `stdout.log` / `stderr.log` / `progress.txt` / `resources.json` / `orphans.json`）。

## 7. 过程事件（诚实登记）

- **D-T3（fixture/环境缺陷，已在测试侧修正）**：BUSY 首次实现中，storage 反事实在默认 `durable` 模式下第二次 open 被 `BEGIN IMMEDIATE` 打成 `CuiError: database is busy`（DB 级），污染「写者锁」判据。修正 = 该段以 `CUI_DURABLE_MODE=legacy` 隔离（与 `probe_wp07_lock.py` 同口径），**未改产品**；修正后 `CUI-E-206` 精确命中。
- **证据目录复用（流程残差）**：首次 BUSY 失败跑与修正跑使用同一 `--evidence-dir .../BUSY`，后者覆盖了前者的 `summary/result`（该次 traceback 不再在盘上）。最终证据以 `run_all_final/**` 为准。已按纪律如实登记，不静默。

## 8. 残差 / 不承诺

1. **不承诺真实并发多写者**：全部为顺序两实例 + 测试内 lock-off 反事实；未测真实并发进程。
2. **R4 跨片 2PC**（`router.db` ↔ `shard_n.db`）仍为已知残差，C-AD-19 不覆盖。
3. **独立盲复算**：本叶未对外置独立核验方发起盲复算；建议由 GL 指派独立叶按 raw sqlite 真值复算 40/41/21/10000/10001 与两处 root 哈希。
4. `PASS=6` 仅为 F40 用例状态，**不构成产品 PASS/FAIL 或闭合声明**。

## 9. 复算命令

```text
python D:\eureka_agent\test_reports\_harness\test_entry_adapter.py \
  --script D:\eureka_agent\test_reports\f37\drift\anchor-discovery\impl\wp07\cad19\probe_cad19.py \
  --script-arg=--case --script-arg=<CASE> \
  --case-timeout-s 120 --whole-timeout-s 300 \
  --approved-overrun --approval-ref "GL_C_CAD19" \
  --evidence-dir <abs>\evidence_f40\<run> --cwd D:\eureka_agent
```

`<CASE>` ∈ {GREEN_EMPTY, GREEN_SEED, RED_OLD, CONTROL_RELOAD, BUSY, SCALE_1E4}；逐 case 数值见 `results_<CASE>.json`。
