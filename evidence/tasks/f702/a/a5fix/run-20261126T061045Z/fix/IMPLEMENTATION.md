# A5 缺陷修复说明（T-router 唯一写权）

> run：`test_reports/f702/a/a5fix/run-20261126T061045Z/`
> 产品文件：`modules/模块i_EurekaProkaryon/session/router.py`
> 写前 SHA256：`B5028316146983889A3A9D9124F0146A3A034296144A97A5274377DB4086494F`
> 写后 SHA256：`110C2C095B60BF66DF93717582152AB9D0988F03F2C2BE8B6311E659195249B9`
> 精确 diff：`fix/diff_router.patch`（`pre_fix_reconstructed.py` 的 SHA256 与写前一致 → diff 可证）

## 一、缺陷（改前，已复现）

| 位置（改前） | 代码 | 问题 |
|---|---|---|
| L253 | `self._global_refresh_lock = threading.Lock()` | 非重入锁 |
| L1421 | `with self._global_refresh_lock:`（冷启动分支） | 冷启动线程持锁 |
| L1424 | `self._refresh_global_round(session_ids)` | 持锁调用刷新 |
| L1520 | `with self._global_refresh_lock:`（`_refresh_global_round` 内） | 同线程二次 acquire → 自死锁 |

触发：真实核 poller 首轮较慢时，冷启动线程先拿到锁并进入 L1424；随后同线程在 L1520 二次 acquire 非重入锁 → 永久阻塞，poller 亦阻塞 → 全局 SSE 永不投递。RED 证据见 `p0_red/minimal_repro_a5.json`（A hung 3s / rounds=0 / lock=lock；C 对照立即返回；B 快 fake 5/5 不 hung）。

## 二、方案取舍

| 选项 | 评价 | 采用 |
|---|---|---|
| ① `threading.Lock()` → `RLock()` | 最小改动，但用可重入锁**掩盖锁边界不清**，后续仍易误用 | 否 |
| ② 去掉外层 `with`，只留 `_refresh_global_round` 自持锁 | 无自死锁，但冷启动的「二次检查」不再与刷新互斥；多个首读并发时会串行重复刷新 → 冷启动瞬间上游 O(S) 突发，削弱 A5 的 O(1) 语义 | 否 |
| ③ 抽 `_refresh_global_round_locked`（无锁体）；调用方持锁调用，`_refresh_global_round` 保留为「自持锁单飞入口」 | 锁边界显式；保留单飞 + 二次检查；不取消合并刷新；不动单会话路径/readmodel | **是** |

## 三、改动（改后行号）

- L1426（冷启动分支）：`self._refresh_global_round_locked(session_ids)`（调用方已持 `_global_refresh_lock`）。
- L1521 `_refresh_global_round`：变为「自持锁 + 调无锁体」的单飞入口（poller 仍走此处，行为不变）。
- L1530 `_refresh_global_round_locked`：原刷新体（逐会话 `port.fetch_events` + 有界缓冲 + `refresh_rounds += 1`），**内部不再取锁**。

未改动：`_global_refresh_lock` 仍为 `threading.Lock`（L253）；`fetch_events(session_id=...)` 单会话路径；`_append_global` / `_global_state_lock`；readmodel；A5 合并刷新语义。

## 四、修复后验证（本 run）

- 最小复现：`p0_green/minimal_repro_a5.json` → A 不再 hung、`refresh_rounds=1`、C 正常返回。
- 冷启动单飞并发探针：`p0_green/coldstart_singleflight_probe.json` → 16 线程同时进冷启动：0 hung、`refresh_rounds==1`、上游 fetch 仅 1 次；coalesce=0 对照路径不受影响。
- 真实核确定性冷启动 live：`live/coldstart-forced2/coldstart_live.json` → 冷启动轮在非 poller 线程（`Thread-41 (process_request_thread)`）start+end 均出现，S=10 投递 10/10、0 断流。
