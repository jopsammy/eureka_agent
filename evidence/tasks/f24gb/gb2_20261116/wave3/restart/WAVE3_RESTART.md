# GB2 wave3 · 8770 共享桥受控重启（OPS 叶闭合取证）

> 角色：f24 GB2 wave3「产品查询端点接线」运维执行叶（OPS）。授权：人类显式「共享桥 8770 直接拿窗口、直接发起，无需再请示」。
> 本文件 = 本叶证据正本（不越级宣称全局闭合；结论由 lead 复核）。

## 1. 通告 / 窗口

| 项 | 内容 |
|---|---|
| 协同文档 | `.trae/documents/20261116_模块0_8770受控重启协同.md`（s302 四章；通告已落盘、**无逐方 ack 机制**，如实写明） |
| 台账声明 | `.trae/specs/f24-golden-baseline/gb2_wave3_ledger.md` §7「8770 受控重启」启动声明（已 append） |
| 窗口 | 开始 **2026-11-18 23:05:35.83**（taskkill）→ 恢复 **23:06:02.28**（`/healthz` 200） |
| 桥不可用时长 | **26.45s**（目标 <60s；非预期 ~1.5s，见 §2 归因） |
| 影响面 | 8770 上既有连接全部断开后由客户端自动重连；**未动** 23336 / 23333 / 4096 |
| 回滚 | 未触发（§6） |

## 2. before / after

### 2.1 桥进程

| 项 | before | after |
|---|---|---|
| pid | 28480 | **35724** |
| 启动时刻 | 2026-11-18 11:37:06 | 2026-11-18 23:06:00 |
| cmdline | `D:\miniconda3\python.exe -m 模块0_核适配层.u0_http_bridge` | 同（逐字一致） |
| 父进程 | 15292（`start_dev.py --no-kill`） | 15292（同） |
| 所属实例 | **dev-58**（`spectrumOffset=58`，`runtime_ports_dev-58.json`；桥口 = 无偏移基口 8770） | 同 |
| 崩溃前栈判定 | — | 非崩溃：`taskkill /PID 28480 /F` 单 PID 强停（rc=0，"成功: 已终止"），未带 `/T` |

### 2.2 guardian 介入

- 归属：**`bridge_guardian.SharedBridgeSupervisor`**（start_dev 内看护线程；证据 = `test_reports/instances/dev-58/bridge_guardian_events.log`）。
- respawn 次数：**1 次**（`generation` 1→3，`reason="watch"`）。
- 事件序列（原文摘录）：

```
2026-11-18 23:05:38,663  probe_miss consec_miss=1 threshold=3 port=8770
2026-11-18 23:05:45,710  probe_miss consec_miss=2 threshold=3 port=8770
2026-11-18 23:05:58,814  sidecar_stale_cleared .../dev-58/logs/bridge_instance.json sidecar_pid=28480
2026-11-18 23:06:00,891  respawn generation=3 pid=35724 reason="watch"
2026-11-18 23:06:01,440  respawn_ok pid=35724 probe_elapsed_s=0.548
2026-11-18 23:06:01,441  sidecar_ok .../dev-58/logs/bridge_instance.json pid=35724 bridge_port=8770
```

**26.45s 的归因（事实校正）**：看护是**探针式**（连续 3 次 miss、约 5–7s 间隔）而非子进程 exit 即时感知，故不可用窗口 ≈ 3 个探针周期 + 1 次 spawn/健康探测。后续同类窗口请按 **~30s** 预算，不要按「1.5s」估算。**不构成红线**（远小于 60s 目标）。

### 2.3 sidecar（**关键校正**）

本实例的**权威 sidecar ≠ lead 简报所指路径**：

| 路径 | 身份 | after 状态 |
|---|---|---|
| `test_reports/instances/dev-58/logs/bridge_instance.json` | **真实权威**（本桥所属实例 dev-58） | `pid=35724, bridgePort=8770, instanceTag=dev-58, spectrumOffset="58", kernelBaseUrl=http://127.0.0.1:23336, ready=true` |
| `modules/模块0_核适配层/data/logs/bridge_instance.json` | **陈旧残留**（`instanceTag=dev-default`, `pid=28480`, `boundAtMs` 11:37） | **未更新**（不被本次 guardian 使用；mtime 20:53，早于本次窗口） |

→ 简报中「sidecar = modules/…/bridge_instance.json、instanceTag dev-default、offset 0」**与实际不符**；本次按事实操作，未修改那个陈旧文件（不在授权面，且改它无收益）。作残差登记（§7 R-1）。

## 3. 健康与路由矩阵（重启后，8770 实测）

| # | 端点 | 状态码 | 关键字段（原文摘录） | 证据文件 |
|---|---|---|---|---|
| 1 | `GET /healthz` | **200** | `pid=35724`; `kernelChannel="up"`; `kernelBaseUrl=http://127.0.0.1:23336`; `bridgeCounters.rejected=0`; `accepted=688`; `sseWriteFailures=0`; `listenBacklog=128`; `workerCapacity=24`; `anchorD2.wired=true` | `after/healthz.json` |
| 2 | `GET /api/session/status` | **200** | 18 个会话 id 列表（与 before 同形） | `after/session_status.json` |
| 3 | `GET /api/idempotency` | **200** | `count=10`; `ledger_path=…\modules\模块0_核适配层\data\capability_ledger.jsonl`; `key_derivation.available=true`（12 capabilities） | `after/idempotency.txt` |
| 4 | `GET /api/capability/ledger` | **200** | 与 #3 **JSON 深等**（`deep_equal=True`） | `after/capability_ledger.txt` |
| 5 | `GET /api/session/ses_u2cxaxxmyasxqip7k6hetm75/children` | **200** | `children=[]`, `count=0`, `target_found=true`, `truncated=false`, `source="kernel:/session"` | `after/children.txt` |
| 6 | `GET /api/hsg/anchor` | **503** | `{"error":{"code":"hsg_not_ready","capability":"hsg.anchor","status":"on_hold_hsg",…}}` | `after/hsg_anchor.txt` |
| 7 | `POST /api/session/ses_doesnotexist0000000000/undo` `{}` | **400** | `{"error":"ValueError: UndoIntent 缺字段: ['actor','kind','policy','request_id','scope','session_id','v']"}` → **非 404「桥接未暴露端点」**，证明路由已注册且进入语义层 | `after/undo_bogus.txt` |

重启前对照（同一批路径）：#3/#4/#5/#7 均为 **404 + `桥接未暴露端点`**、#6 为 404（旧代码）；before 证据见 `before/*`。

## 4. 端到端复验（产品面生效实证）

三案均经**唯一入口适配器** `test_reports/_harness/test_entry_adapter.py` 执行（单案/整轮 ≤120s，无超墙）。

### 4.1 真实 undo 收据（隔离影子桥 + tmp workspace + tmp CUI data dir）

- 采用任务书 F1 的**第二条**：8770 生产 env 不注入 `EUREKA_URSL_WORKSPACE`（保持生产默认），真实 undo 收据在**隔离影子桥**（tmp ws + tmp data dir，真实发布 checkpoint seq=1）上完成；**未对生产默认工作区执行任何撤销**（避免破坏性副作用）。
- 适配器 run：`test_reports/f40_test_adapter/runs/20261118T151113Z_11004`（PASS，34.5s）
- 报告：`e2e/report_gb2v-undo.json` → **24 PASS / 0 FAIL**
- 关键断言：`POST /api/session/<sid>/undo` → **200**；顶层 `v="eureka.undo.receipt/1"`（不包 `data`）；`target.seq=1 / target.root=4f289fd87dfc9bcc…` 与发布值**逐字一致**；**`status=applied` / `verdict=complete`**；`applied` 为 list / `legs` 为 dict；写锁 holder == 桥 pid 且请求后释放；`journal` `undo_execution` 0→1；同 intent 重放 → `status=noop` 且不重复执行；他进程持锁 → `blocked(write_locked)`；空工作区 → `blocked(no_previous_turn)`。

### 4.2 idempotency 同键二次 fork → 核只调 1 次

- 适配器 run：`runs/20261118T151203Z_13840`（PASS，19.9s）；报告 `e2e/report_gb2v-idempotency.json` → **23 PASS / 0 FAIL**
- 方式：**受控 mock 核**（真实 fork 会在共享核建会话，任务书允许且要求替换）+ 进程内真实桥 HTTP server + tmp 账本，**显式标注**。
- 断言：首跑 `/fork` 核调用 **1**；同键二次 → 核调用仍 **1**（`red=False,green=True`）；回放响应与首响逐字等价；账本同键活跃行 **1**；异键 → 核调用累计 **2**（去重非「一律缓存」）；伪造键 → 400。
- 查询面：真实账本 `count=10`，`rows` 无 `response` 字段，`/api/capability/ledger` 与 `/api/idempotency` **深等**。

### 4.3 children 逐元素相等（真实核 oracle）

- 适配器 run：`runs/20261118T151339Z_21460`（PASS，19.3s）；报告 `e2e/report_gb2v-children.json` → **16 PASS / 0 FAIL**
- oracle：自算 `GET http://127.0.0.1:23336/session?limit=200`（**140 行 / 1 页**）；目标父 `ses_sguxcedxy4kbskq5c4fmdy2d`、oracle 子集合 **3** 个。
- 断言：桥返回 id 集合与 oracle **逐元素相等**（`children.exact_set`）；`count==len(children)`；`source=kernel:/session`；`truncated=false`；零子会话 → 200+count=0；幽灵 sid → 404 `EUREKA_SESSION_NOT_FOUND`。

## 5. 他线影响

| 资源 | before | after | 结论 |
|---|---|---|---|
| 共享核 23336 | owner **9712** | owner **9712** | 未动 |
| 人类 Cherry 23333 | owner **19856** | owner **19856** | 未动 |
| 4096 | 无 LISTEN | 无 LISTEN | 未动 |
| 其他 python 桥/看护 | — | 仅 35724（8770）；无 shadow 残留（8791 及临时口已释放，仅 TIME_WAIT） | 无孤儿 |
| 8770 客户端 | 重启前 ESTABLISHED 多路 | 重启后 **21 路 ESTABLISHED** | 客户端自动重连（含渲染层/blackbox 侧） |

**是否影响他线**：8770 为全机共享桥，窗口内他线 attach 会话短暂断开并自动重连（共享面固有）；**未杀任何他线进程**（只 `taskkill /PID 28480 /F`，无 `/T`、无按名/端口杀）。

**回滚**：未触发。回滚快照已备：`restart/rollback/{u0_http_bridge.py,u0_gb2_endpoints.py}`；sidecar before 副本 `restart/backup/bridge_instance.json.before`。

## 6. task_id

| 节点 | task_id |
|---|---|
| 本 OPS 叶 | 本会话（子代理；由 lead 从其 task 工具结果捕获登记） |
| 本叶拉起的子节点 | **无**（叶级自闭合，未委派） |

## 7. 残差（逐条，不粉饰）

| # | 残差 | 性质 | 去向 |
|---|---|---|---|
| R-1 | **sidecar 双源**：简报据 `modules/…/data/logs/bridge_instance.json`（dev-default/pid 28480）操作，实际权威为 `test_reports/instances/dev-58/logs/bridge_instance.json`；前者**仍为陈旧内容**（未被 guardian 回写） | 状态面 docs 漂移（非产品缺陷） | 建议 lead/owner 明确「谁是权威 sidecar」并清理陈旧文件（本叶无授权，未动） |
| R-2 | 不可用窗口 **26.45s**（非 ~1.5s）：看护为探针式 3×miss | 设计事实（预算口径） | 后续窗口按 ~30s 预算；若需更快，考虑 exit 即时感知（他模块改动，另批） |
| R-3 | 生产 8770 的 undo **未对默认工作区执行**（避免破坏性撤销）；真实收据在隔离影子桥完成 | 证据边界（诚实标注） | 如人类需要生产工作区 undo 实测，须显式授权「可撤销内容」的会话/工作区 |
| R-4 | 去重端到端为**受控 mock 核**（真实 fork 会在共享核建会话） | 证据强度 | 若批准沙箱 fork，另批补真核证据 |
| R-5 | children 枚举上限 5×200=1000 会话（本次 140 行未触发 `truncated`） | 设计边界 | 消费方处理 `truncated` |
| R-6 | 渲染层（Cherry UI）新端点可视/交互未在本次机器验证（仅证明 8770 产品面路由已生效 + 客户端已重连） | 覆盖缺口 | 人类活测 / UI 通道另批 |
| R-7 | **器械缺陷修正 2 处**（均为测试代码，非产品）：①`probe_undo.py` L241 detail 字符串 `sorted(holder)` 含 `None` → `TypeError` 崩溃（已改为过滤 None；仅影响 detail 文本，**未改任何断言**）；②`verify_lib.free_port()` 在 Windows 回环 TIME_WAIT 下选到「可连但空闲」口 → 私有桥假 `BLOCKED(port already in use)`（已加候选口可连性复验，**不放宽任何判据**） | D-T2 器械缺陷（已留痕、已复跑验证） | 已修；shard 所属 VERIFY 波次知悉即可 |
| R-8 | `undo` 非 404 证明用的是**缺字段 body**（400 语义）；`undo` 对不存在 sid 的 404 分支未单独取证（路由已由「非 404」与影子桥真实收据共同证明） | 证据口径 | 如需严格 404 语义，另加一例（需真实 CUI 环境） |

## 8. 器械自检清单

| 项 | 证据 |
|---|---|
| 观测动作确实发生（重启） | taskkill rc=0 + 旧 pid 消失 + 新 pid 35724 由 15292 拉起 + `/healthz` pid=35724 |
| 路由「新」而非缓存 | 重启前同路径 404「桥接未暴露端点」；重启后 200/503/400（语义层） |
| 子代理/私桥清理 | 三个私桥 stop 均 `port_closed=True / bridge_alive=False`；无 python 桥残留（仅 35724） |
| 资源 | 适配器记录 avail ≥10.5GB、adapter RSS ≤28MB、child RSS ≤11MB（远低于 1GB/6144MB 门） |
| 时间墙 | 三案 wall 34.5s / 19.9s / 19.3s（限额 120s）；重启整体 26.45s（限额 60s） |
| 未超墙/未呆滞 | 无 STALL/TIMEOUT；采用 0.25s/短轮询，无固定 sleep 长等 |
