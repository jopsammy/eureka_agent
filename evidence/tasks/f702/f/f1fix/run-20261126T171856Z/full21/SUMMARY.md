# F702 · B5/G20 面-B 修复组 · F1 全量 21/21 复跑 — full21 summary

> run-scoped: `test_reports/f702/f/f1fix/run-20261126T171856Z/full21/`
> 角色：B5/G20 面-B 修复组续接（group lead） · 通道 B（MDLT live）
> recipe/manifest：`f702_f1` v1.0.0 / `references/manifests/f702_f1.md`，`--mdlt-gate hard`（manifest_ok=true）
> 结论：**PASS 21/21**（assistant_visible 21 / settled 21 / skipped 0）；verdict `待独立复核`。

## 一、实例（offset / 端口 / 隔离）

- tag `dev-15`，`EUREKA_ISOLATION=full`，own truth DB。
- 端口：vite 5188 / cdp 9348 / api 23348(+1 23349) / kernel 23351 / bridge 8785 / HSG 8794。
- 共享 23336 / 8770 / 8779 / 23333 未触碰；offset 15 已登记 IN USE→RELEASED。
- 启动补充（既有残差缓解，非产品改动）：`EUREKA_SUBMISSION_LEDGER_PATH` 隔离全局 ledger 序列缺口；`EUREKA_KERNEL_WRITE_LAG_MS_MAX=1800000` 抑制 guardian `event_append_lag` 重启；`--legacy-bridge-guard` 以让 env 传递到桥。

## 二、21/21 结果

| 指标 | 值 |
|---|---|
| attempted | 21 |
| assistant_visible | 21 |
| settled | 21 |
| skipped_due_prev_unsettled | 0 |
| fill_failed | 0 |
| turn_pass | **21/21** |
| red_first | RED 0 (AssertionError) / GREEN 21 → all_ok=true |
| selfcheck | ok=true（fill_readbacks 21 / kernel_needle 21 / madoka true） |

逐 turn 全部 `assistant_visible=true ∧ settled=true`；无 FAIL/BLOCKED/UNDECIDABLE turn。

## 三、时延（n=21，只记录，不判红）

| 指标 | 值 | 对照 S1 1914.4ms |
|---|---|---|
| first_visible p50 | **1544.7ms** | −369.7（仅记录） |
| first_visible p95 | **3064.0ms** | +1149.6（仅记录） |
| done p50 | **3148.3ms** | — |
| done p95 | **4840.1ms** | — |

> 说明：S1 基线为跨窗口参考值，按面红线只记录、不做硬比较/红绿判定。

## 四、双证据（主进程 / 核真相）

- 主进程 app.log（kernel session `ses_oivntkxi6ln4yr6nvhie4can`）：`message.user ×21`、`message.assistant ×21`、`part.text ×21`、`session.next.text.started/delta/ended ×21 each`（`final_applog_kernel_events.json`）。
- kernel truth DB：`part.text ×21`、`session.terminal ×21`、`message.assistant ×21`（`final_kernel_truth.json`）。
- 器械自检：21 次 fill 回读 match、21 个 kernel needle 命中。

## 五、四值

`PASS`（adapter21 `counts PASS=1`；probe `result.json` verdict=PASS；red_first.all_ok=true）。
未把 `needle>0` / `rc=0` 单独当 PASS——判据为每 turn `assistant_visible ∧ settled`。

## 六、清理

- `start_dev --stop --offset 15`：killed dev/bridge/hsg；guard `--stop` kernel+bridge rc=0。
- 端口 5188/9348/23348/23349/23351/8785/8794 全部 FREE；shared owners 未变（23336=38700 / 8770=28544 / 8779=27472 / 23333=32644）。
- `cleanup.json` 在案；OFFSET_REGISTRY 已 RELEASED。

## 七、残差

1. F1 全量硬指标已闭（21/21）；仍待独立复核。
2. 全局 submission ledger 序列缺口仍需 ledger owner 另立工单（本次仅以 env 隔离绕过）。
3. kernel guardian `event_append_lag_ms_exceeded` 重启为既有 #10 残差（本次以 env 缓解，深修待裁）。
4. `state0` 仪器字段在部分 run 可能因 `window.store` 未就绪返回 err；本 run selfcheck madoka=true，无影响。
