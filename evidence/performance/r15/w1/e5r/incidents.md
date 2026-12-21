# R15 W1-E5R · 事件与未闭合项（incidents）

> 本文件只登记事实与归因，不替代 README 结论。

## I-1 专用桥 8771（新代码）部署与边界（OK）

- 启动：`python -m 模块0_核适配层.u0_bridge_standalone --port 8771
  --guard-path test_reports/bridge_standalone_guard_8771.json
  --sidecar test_reports/instances/dev-63/logs/bridge_instance.json
  --env EUREKA_KERNEL_BACKEND=prokaryon
  --env EUREKA_KERNEL_BASE_URL=http://127.0.0.1:23336
  --env EUREKA_KERNEL_DEFAULT_MODEL=deepseek:deepseek-flash`
- 首启（13:02）`kernel_backend.default_model=null` → 按 `start_dev.py:79,696` 同源补
  `EUREKA_KERNEL_DEFAULT_MODEL` 后重起；**这是产品默认值的镜像注入，不是放宽**。
- 最终 guard pid=36104 / bridge pid=32612；sidecar 写**独立路径**，未触碰
  `modules/模块0_核适配层/data/logs/bridge_instance.json`（共享 8770 的 sidecar）。
- 共享面全程只读：kernel 23336 pid 9712 / bridge 8770 pid 28480 / Cherry 23333 pid 19856
  前后 owner 一致（`cleanup.json`、`cleanup_final.json`）。

## I-2 共享核「lease 过期但仍 busy」——11 个本叶会话 + 3 个既有会话（未闭合，需裁决）

- 现象：`GET :23336/session/status` 恒定 14 个 busy；`GET /session/<id>` 返回
  `state=busy, fencing_token=2`；`POST /session/<id>/abort` →
  `409 {"code":"EUREKA_FENCING_STALE", ..., "details":{"lease_state":"expired","expected_token":2,"actual_token":2}}`。
- 归属：14 个中 11 个可归因到本叶探针（truth DB `message.user` 含 `F02SI` nonce 且首条
  消息 ≥ campaign 起点），另有 3 个在 campaign **之前**已 busy（`ses_2wzkndo5...` /
  `ses_stlhbfgy...` / `ses_4jzolma...`，首条消息 12:55 前后）→ **不是本叶造成，也为
  lease-expired busy**。
- 本叶已尝试清理：`cleanup_leaked_sessions.py` 对 11 个会话逐个 abort，全部 409；
  `cleanup_leaked_sessions_pass2.py` 再对后段 4 个（c19/c20 等）逐个 abort，同样全部 409
  （`instrument/leak_cleanup.json` / `leak_cleanup_pass2.json`）；未按名/端口/端口号模糊杀，
  未重启共享核（禁）。
- handoff 时共享核 busy = **18**（本叶可归因 15，既有 lease-expired 3；另 2 个其它会话）。
- 影响：busy 计数虚高触发池扩容（13:30:54 `scale_up shard-1→shard-8`，capacity 32）；
  页面会话规模膨胀到 2664；campaign 后段 `bind_active_root` 恒定失败（见
  `instrument/README.md`）。**判定：共享核（模块i/prokaryon）缺陷/条件，非本叶可修**。

## I-3 资源门（BLOCKED，已登记）

- 第一次 c03/c04：F40 `BLOCKED(resource_avail_low)`，采样 min 6137.8 / 6105.5 MB
  （<6144）；c05 首次尝试同样被 `--min-avail-mb` 挡住。后 avail 回升到 16GB，
  campaign 恢复。**未降 floor、未绕过**。

## I-4 时间墙纪律（自报违规）

- 批「c16–c18」该次命令 **wall=316.7s > 300s**（§4.16 / v46 5min 硬上限），未取授权。
  成因：3 个样本均卡在 `bind_active_root` 走满 per-sample wall（~105s）后才返回；
  `BATCH_WALL_S-70` 的前置判断不足以覆盖"每案都吃满墙"的退化。
  该批 3 案 **全部 invalid**，未用于任何产品红/绿结论。**登记为纪律违规，不重试同路径**。
- 其余批次：78 / 134 / 150 / 236 / 282 / 299 / 213 / 113s，均 ≤300s；单案 ≤120s。

## I-5 采集器 terminal 白名单（E8 修复生效）

- c01 的 `trace/c01/sse.jsonl` 落有 `{"type":"session.status","sid":"ses_id2wxy...","status":"idle"}`
  与 `{"type":"session.idle",...}`；`case.json → parsed.terminal_clear` 捕获
  `{"source":"idle_terminal","seq":4,"busy":false}` → terminal-bearing 帧不再被丢。

## I-6 native terminal 通道一次性不可用

- `/healthz.bridgeCounters.terminalNativeUnavailable = 1`（bridge 启动早期一次）；
  原生通道是**单连接、不独立重连**（`u0_http_bridge.py:6855-6872` 注释），
  此后由客户端 SSE 重连驱动新泵。后续 campaign 中 native/canonical 计数持续增长，未再不可用。

## I-7 证据口径

- `cleanup.json`（dev-63 清理）verdict=`FAIL` 仅因当时专用桥 guard 36104 仍在（尚未停）；
  随后以 `u0_bridge_standalone --stop` 精确停 guard+bridge，`cleanup_final.json` 复核：
  5236/9396/23396/8771 全 FREE，shared owner 不变，residue=空。
