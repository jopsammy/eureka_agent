# RED 基线取证 — 隔离核重启后旧会话写路径 404（独立复核叶）

> 角色：独立复核叶（leaf），只依据「运行中的系统」观测；未阅读任何 `.trae/documents/20261207_*`、修复方案、`router.py` diff/设计说明，未改产品源码。
> 强制召回块：`G0-zero-mask-meta-discipline-ritual`（别名 Zero/lelouch）已在本节点显式加载并执行；「每个节点显式召回」「继续向下传递召回块」随本回执传递（本叶无下级委派）。
> 时间：2026-12-07 21:23–21:25（本地）。

## 判定

**RED 基线 = PASS**：在「当前工作区未修状态」上，独立拉起隔离核、建会话并制造历史、按 PID 精确杀树后以**同一 truth DB** 重启，对**同一旧 sid** 执行 rebind / prompt 均被内核以 **HTTP 404 `EUREKA_SESSION_NOT_FOUND`（"session 不存在"）** 拒绝。三次独立重复（212310 / 212359 / 212515）结论一致。

一句话理由：`POST /api/session/{old_sid}/agent` → 404，`POST /session/{old_sid}/prompt` → 404，而同一实例事后新建的会话 rebind 200 / prompt 202（含 terminal 态会话也 200/202），证明 404 是「重启后旧会话未被恢复进注册表」导致，不是端点缺陷或 terminal 态所致。

## 1. 端口 / truth DB / 启动命令 / avail

- 端口：**23366**（避开保留段 23333–23344 / 5173–5183 / 9333–9343；启动前经 socket 探测确认空闲）
- truth DB：`%TEMP%\eureka_red_<stamp>\truth.db`（每轮独立临时目录；三次分别 `eureka_red_20261207_212310` / `_212359` / `_212515`）
- 启动命令：
  `python "D:\eureka_agent\modules\模块i_EurekaProkaryon\session\server.py" --host 127.0.0.1 --port 23366 --db <TMP>\truth.db`
- 环境：`AEP_MODE=fixed` `AEP_MIN=1` `AEP_MAX=1` `EUREKA_COLD_CONSUMER=0` `EUREKA_KERNEL_LOG_PATH=<TMP>\kernel.log`
- avail 起始：run1 12811.2 MB / run2 11380.9 MB / run3 11681.1 MB（均 ≥ 6144MB 硬门）

## 2. 会话 sid 与重启前后 `GET /session` id 集合

以 run3（`212515`）为例：
- 建会话：`POST /session` → **201**，sid = `ses_3hszoz7tfdh5amor7hirhxce`
- 重启前 `GET /session` → `{"sessions":[{"session_id":"ses_3hszoz7tfdh5amor7hirhxce",...}],"next_cursor":null}` → ids=`["ses_3hszoz7tfdh5amor7hirhxce"]`
- 重启后 `GET /session` → `{"sessions":[],"next_cursor":null}` → ids=`[]`
- 即：**重启后列表为空，旧 sid 不在列表中**（`old_sid_present_in_list_after_restart=false`）

## 3. 重启后旧 sid 写路径（原始证据）

run3（同上 sid）：

| 操作 | HTTP | 原始 body |
|---|---|---|
| `POST /api/session/{sid}/agent`（rebind, agent=eureka + deepseek/deepseek-flash） | **404** | `{"error":{"code":"EUREKA_SESSION_NOT_FOUND","message":"session 不存在"}}` |
| `POST /session/{sid}/prompt`（`{"text":"after-restart-probe"}`） | **404** | `{"code":"EUREKA_SESSION_NOT_FOUND","message":"session 不存在","session_id":"ses_3hszoz7tfdh5amor7hirhxce","details":null}` |
| `GET /session/{sid}/message` | 200 | `{"session_id":"ses_3hszoz7tfdh5amor7hirhxce","messages":[{...user "before-restart-probe"}],"next_cursor":null}`（1 条，历史可读） |
| `GET /session/{sid}`（state） | 200 | `state=terminal, terminal_reason=failed, terminal_error_code=model_credential_missing` |

对照（同一 boot2 实例）：
- 新建会话 rebind → **200**，prompt → **202**
- 该新会话 prompt 后进入 terminal，**再 rebind → 200，再 prompt → 202**（排除「terminal 态导致 404」）

注：`GET /api/session/{sid}/message` 在**重启前后均 404 `未知路径`**——该路径不是内核真实路由；真实历史读取路径为 `GET /session/{sid}/message`。两者均已原始落盘。

## 4. 判读

**RED = PASS**（观测到 rebind/prompt 双 404）。三次重复一致；且同实例新会话对照 200/202，证明 404 属重启后旧会话未被恢复，而非端点缺失或 terminal 态。

## 5. 证据文件清单与清理证明

证据目录：`D:\eureka_agent\test_reports\ctx_revival_write_20261207\review\red\`
- `probe_red.py`（自写探针：启动/建会话/prompt/杀树/同 DB 重启/写路径/列表差分/对照/清理，全部等待带代码级 deadline）
- `dbcheck.py`（只读 DB 探查）
- `probe_red_20261207_212310.json` + `.stdout.log`（run1）
- `probe_red_20261207_212359.json` + `.stdout.log`（run2）
- `probe_red_20261207_212515.json` + `.stdout.log`（run3）
- `SUMMARY.md`（本文件）

清理证明（每轮 finally 精确按自身 PID 树）：
- run3 kill：`[23088, 10792, 25768, 26724]`（shard_worker + 2×conhost + 主进程）；重启后清理 kill `[25700 树]`
- 端口 23366：`port_listening_after_cleanup=false`；事后复查 `Get-NetTCPConnection -LocalPort 23366 -State Listen` = **0 条**
- 事后 `Get-CimInstance Win32_Process` 过滤 `eureka_red_20261207_*` = **空**（无残留）
- 说明：另见一个 `aep.shard_worker`（PID 20740，创建于 20:42:14，父 21960 存活）**非本叶进程**，未触碰。

## 6. 器械自检结论

- healthz 200：boot1 / boot2 均 `{"ok":true,...,"ready":true}`（run1/2/3 一致）
- 进程确被杀：kill 前后 `psutil` 记录 PID 树；杀后端口释放（`port_released_after_kill1=true`）
- 同 DB 复用确证：
  1. boot2 `healthz.counters.events_appended_total` = boot1 写入的事件数（run3 中 boot2 启动即计到既有事件），非 0；
  2. 只读查 DB（run3）`event`=11 行、`event_sequence`=2；含旧 sid `ses_3hszoz7tfdh5amor7hirhxce` 的 `session.created`(seq0) 与后续事件——**durable 事件历史存在**，但重启后列表为空 / 写路径 404；
  3. 同一 `--db` 路径两次启动（boot1/boot2），文件与 WAL 保留。
- 未进入被测路径的情形：无（三轮均完整进入被测路径）。

## 需知悉的观测细节（不作产品红绿之外延伸）

- 旧会话在 kill 前已因 `model_credential_missing` 进入 terminal（provider 凭据缺失，属预期环境事实，不影响本基线判据）。
- 重启后 `GET /session/{sid}/message` 仍可读出 1 条历史，`GET /session/{sid}` 仍返回 terminal 态；与 `GET /session` 为空、rebind/prompt 404 并存 → 说明「durable 事件可读」与「会话注册表未重建」两条读/写路径分叉。此现象如实记录，不据此推断修复方案。
