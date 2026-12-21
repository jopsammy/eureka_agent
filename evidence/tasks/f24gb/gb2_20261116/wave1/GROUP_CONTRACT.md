# GB2 Wave1 · 组级契约（GROUP CONTRACT）

> 组：f24-golden-baseline / GB2 全量 live / Wave1。日期：2026-11-18。
> Lead：主线程（GB2 lead）。叶：L-A2B2（offset 45）、L-RT2（offset 46，环境级失败时 fallback 48）。
> 性质：**共享口径与证据契约**。不宣称 B2 / GB1 / 136 / 基线闭合；六值原样，`BLOCKED` / `UNDECIDABLE` 不得写成 PASS。

## 1. 一致性口径（所有叶必须一致）

| 项 | 取值 |
|---|---|
| 执行判定 | F40 六值 `PASS / FAIL / BLOCKED / UNDECIDABLE / STALL / TIMEOUT`；`SKIP` 不计 verdict |
| 交接状态 | 三值 `已闭合 / 未闭合 / 当前不可判定` |
| 唯一入口 | `test_reports/_harness/test_entry_adapter.py`（正式执行/复跑/取证）；直跑探针只能作为 `--script` |
| case 证据 | run 级 `summary.json` + case 级 9 件（`result/time_wall/preflight/cmd/stdout/stderr/progress/resources/orphans`）= 10 件；另加 `selfcheck.json` / `red_first.json` / `defects.json` |
| 时间墙 | 单步 ≤30s；MDLT 单案 ≤120s；整轮/分片 ≤300s（≤5min 硬顶）；stall 30s；动作-读回 10s 无变化 = `step_timeout` 早停 |
| 资源 | 每次 spawn 前 `avail ≥6144MB`；本进程 RSS <1GB；CPU/内存占用 <80%；每 30s 采样一次 |
| 内存纾困 | 先 `D:\机械化内存整理\tools\WinMemoryCleaner\WinMemoryCleaner.exe`（静默 CLI，非管理员跳过），或 F40 `--mem-cleaner`；清理结果不替代资源门 |
| 前置门 | `live_prep.md` 14 项（实例归属 / 端口三源 / 实际 LISTEN / owner 一致 / 人类 Cherry 未触 / kernel API / agent API / `#/agents` / textarea / madoka / provider-model-key / avail / probe RSS / instance RSS）；**不过门不注入** |
| 清理 | 只按本实例 launcher/runtime PID 树 `taskkill /PID <pid> /T /F`；禁按名/端口；`finally` 落 `orphans.json` |
| 共享面 | 共享核 4096 / 桥 8770 / 人类 Cherry 23333 只读 attach；**不重启、不 kill、不替换** |
| 红线 | 不改产品码 / `public/**` / rules / 根 `AGENTS.md` / `current-note.md`；不覆写 f24 冻结值与既有证据 |

## 2. 证据落点（append-only，不覆写）

```
test_reports/f24gb/gb2_20261116/wave1/
  GROUP_CONTRACT.md            (本文件)
  WAVE1_SUMMARY.md             (lead 收口)
  a2/                          L-A2B2：A2 L3–L5 + B2 抽样
    preflight_45.json, ledger.json, adapter_runs/**, a2_evidence/**, b2_sample/**
    resources_samples.jsonl, orphans.json, time_wall_batch.json
  rt2/                         L-RT2：RT2 前 20–30 案
    preflight_46.json (或 48), ledger.json, adapter_runs/**, rt2_evidence/**
    resources_samples.jsonl, orphans.json, time_wall_batch.json
  offset_claim.json            lead 领用记录（45/46）
```

## 3. 并发窗口契约（避免互扰）

- 两个叶各持一个 offset；**CDP 只连本实例口**（9333+N），禁止连 baseline 9333。
- 启动串行：L-A2B2 先领用/启动；L-RT2 启动前与启动后各采样一次 avail，若 <7500MB 先等 ≤180s（30s 一步），仍不足则 mem-cleaner；仍 <6144MB → 本窗 `BLOCKED(resource_avail_low)`，不 spawn。
- 同窗口内 chunk 串行（A2 → B2 抽样；RT2 按风险优先级逐案）。`--parallel` 只在同实例内、且 CPU/内存 <80% 时使用（建议 ≤2）。
- 任一时点命中停手：CPU 持续 100% / avail <6144MB / 本进程 RSS >1GB / 端口撞号 / 前置门不可消除 / 连续 2 检查点 UNDECIDABLE / 时间墙 P0。

## 4. 各叶验收（本波）

| 叶 | 必须产出 |
|---|---|
| L-A2B2 | ① preflight 14 项逐项机判结果（PASS/BLOCKED 逐项）；② A2：L3/L4/L5 逐片六值（无 runner 的层 → `BLOCKED(no_runner)` 并写明缺口与最小补法）；③ B2：抽样 10–20 点冒烟，逐点 `点→路径→证据→自检→红先证` 五段链骨架与六值；④ 10+3 件证据；⑤ 清理与 `orphans.json`；⑥ `a2/ledger.json` 与 `a2/time_wall_batch.json` |
| L-RT2 | ① preflight 逐项；② RT2 前 20–30 案（按风险优先级：拒绝类 > 收敛类 > 不可机判），逐案 `攻击→预期决策/收敛→证据`、oracle 来源、双真值；③ 每案 10+3 件；④ 不可机判 → `UNDECIDABLE`，不得 PASS；⑤ 清理与 `orphans.json`；⑥ `rt2/ledger.json` 与 `rt2/time_wall_batch.json` |

## 5. 交付回传格式（叶 → lead）

1. 前置门逐项结果（14 项）；
2. 已跑案逐值表（case_id / 产品六值 / 适配器 status / wall_s / 关键读数 / 证据路径）；
3. 资源峰值（avail_min / 本进程 RSS max / CPU max / 采样次数）；
4. 共享面 owner 前后对比；
5. 清理证据与 orphans；
6. 未执行/阻塞逐条（owner + 消除尝试 + 最小下一步）；
7. 本叶 `task_id`（若被再委派，登记链）；
8. 明确状态声明：未宣称 B2/GB1/136/基线闭合。

## 6. 回退点

- A2 回退：A1 静态证据（`channelA/static/**`）。
- B2 回退：B1 注册表（`channelB/registry/**`）+ `ledger/b2_brief.md`。
- RT2 回退：RT1 注册表（`redteam/registry/cases.json`）。
- 任一叶失败：释放本实例 offset → 回退静态面；不得占用对方 offset。
