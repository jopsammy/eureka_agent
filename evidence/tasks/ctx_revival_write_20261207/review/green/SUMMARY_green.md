# GREEN 复核 — 隔离核重启后旧会话写路径（独立复核叶 Phase 2）

> 角色：独立复核叶（leaf）。只依据「运行中的系统」观测；未阅读 `.trae/documents/20261207_*`、修复方案、`router.py` diff/设计说明；未改产品源码。
> 强制召回块：`G0-zero-mask-meta-discipline-ritual`（别名 Zero/lelouch）已在本节点显式加载；「每个节点显式召回」「继续向下传递召回块」随本回执传递（本叶无下级委派）。
> 方法：复用 Phase 1 同一探针（复制为 `probe_green.py`，逻辑一致，仅改证据目录/落点名并加显式自检）。三次独立 run（213328 / 213404 / 213506）。

## 结论（四值）

| 项 | 结论 | 一句话理由 |
|---|---|---|
| **live GREEN** | **PASS** | 同 DB 重启后旧 sid：rebind 200、prompt 202、message 200 且历史连续、DB 仅含该 sid 的 `session.created`（无新建核会话；旧 sid 仍未出现在 `GET /session` 列表，见残余） |
| **回归** | **PASS** | 三个 pytest 文件 16+18+6 全 passed，exit=0 |

## 1. 端口 / DB / 启动命令 / avail / sid

- 端口 **23366**（避开保留段，启动前 socket 探测空闲）
- DB：`%TEMP%\eureka_green_<stamp>\truth.db`（每轮独立临时目录）
- 命令：`python "D:\eureka_agent\modules\模块i_EurekaProkaryon\session\server.py" --host 127.0.0.1 --port 23366 --db <TMP>\truth.db`
- env：`AEP_MODE=fixed AEP_MIN=1 AEP_MAX=1 EUREKA_COLD_CONSUMER=0 EUREKA_KERNEL_LOG_PATH=<TMP>\kernel.log`
- avail 起始：run1 10771.6 / run2 10054.8 / run3 9479.1 MB（均 ≥6144）
- sid：run2 `ses_6opqjv3gipj5aupsgax77ujf`；run3 `ses_wl7se4uzl2xkerf2mzopk7wk`

## 2. 重启前 vs 重启后 `GET /session` id 集合

run3（213506）：
- 重启前 ids=`["ses_wl7se4uzl2xkerf2mzopk7wk"]`
- 重启后 ids=`[]`（仍为空；旧 sid 不在列表）
- run2 同形（before=`["ses_6opqjv3gipj5aupsgax77ujf"]`，after=`[]`）

即：未观测到「为同一 UI 会话新建另一个 sid」的痕迹（列表为空、DB `session_created_ids` 只有旧 sid）；同时旧 sid 也未被列表化（与 Phase 1 RED 相同，见残余）。

## 3. 重启后旧 sid 原始状态 + body

run3（sid=`ses_wl7se4uzl2xkerf2mzopk7wk`）：

| 操作 | status | 原始 body（节选） |
|---|---|---|
| `POST /api/session/{sid}/agent`（rebind eureka + deepseek/deepseek-flash） | **200** | `{"session_id":"ses_wl7se4uzl2xkerf2mzopk7wk","state":"terminal",...,"agent":"eureka","model":{"provider":"deepseek","model_id":"deepseek-flash"}}` |
| `POST /session/{sid}/prompt`（`{"text":"after-restart-probe"}`） | **202** | `{"session_id":"...","message_id":"msg_...","admitted_seq":N,"delivery":"steer",...,"state":"busy"}` |
| `GET /session/{sid}/message` | **200** | 2 条；首条 `before-restart-probe`（与重启前同文本） |
| `GET /session/{sid}`（state） | **200** | `terminal`（或受理后 busy），非 404 |

对照：同 boot2 新建会话 rebind 200 / prompt 202；terminal 态会话再 rebind 200 / prompt 202。

注：`GET /api/session/{sid}/message` 在重启前后均 404「未知路径」——该路径不是内核真实路由；真实读路径 `GET /session/{sid}/message`（两路径均已落盘）。

## 4. live GREEN 判读（是否证明四项）

**PASS**。逐项：
- rebind 2xx：`green_checks.rebind_2xx=true`（200）
- prompt 非 404 且受理 2xx：`prompt_2xx_non404=true`（202）
- 历史连续：`history_continuity={count_before:1, count_after:2, first_text_before:"before-restart-probe", first_text_after:"before-restart-probe", same_first_history:true}`
- 未新建核会话：`db_probe_after_restart.session_created_ids=["ses_wl7se4uzl2xkerf2mzopk7wk"]`（仅旧 sid；`distinct_aggregate_ids` 亦仅旧 sid），且重启后列表为空无新 sid

## 5. 回归（独立跑，原始输出已落盘）

| 命令（workdir=`modules\模块i_EurekaProkaryon`） | 结果 | 证据 |
|---|---|---|
| `python -m pytest "session/test_execution_agent_bind.py" -q` | **16 passed**, exit 0 (0.83s) | `pytest_test_execution_agent_bind.txt` |
| `python -m pytest "session/test_agent_api.py" -q` | **18 passed**, exit 0 (1.32s) | `pytest_test_agent_api.txt` |
| `python -m pytest "session/test_run_revival.py" -q` | **6 passed**, exit 0 (1.23s) | `pytest_test_run_revival.txt` |

回归判读：**PASS**（全 passed，无 failed/error）。

## 6. 器械自检 + 清理证明

自检（run3 例）：
- healthz boot1/boot2 均 200 `ready=true`（`healthz_boot1/2_200=true`）
- 进程确被杀：kill_boot1 `[12176, 25432, 16636, 23216]`（run2 `[13944, 18076, 20592, 4732]`，run1 `[25540, 13004, 25036, 24308]`）；`port_released_after_kill1=true`
- 同 DB 复用：boot2 `events_appended_total=4`（非 0，等于 boot1 写入的 4 条事件）；`db_probe_after_restart`: `event_count=4, event_sequence_count=1, sid_has_session_created=1, distinct_aggregate_ids=[旧 sid]`
- 旧 sid 历史重启后可读：`message_after_restart` status 200，count=2，首条文本保留

清理证明：
- 每轮 finally 按自记录 PID 树精确清理（主进程 + `aep.shard_worker` + conhost），boot2 树于收尾清理
- 端口 23366：`port_listening_after_cleanup=false`；事后 `Get-NetTCPConnection -LocalPort 23366 -State Listen` = **0 条**
- 事后过滤 `eureka_green_20261207_*` 进程 = **空**
- 未触碰其他实例 / 共享核 / 桥 / 人类 Cherry（仅按自身 PID 树；Phase 1 已确认无关 `aep.shard_worker` 未触碰）

## 7. 证据文件清单

目录：`D:\eureka_agent\test_reports\ctx_revival_write_20261207\review\green\`
- `probe_green.py`（自写探针，代码级 deadline）
- `probe_green_20261207_213404.json/.stdout.log`（PASS，权威 run）
- `probe_green_20261207_213506.json/.stdout.log`（PASS，可复现 run）
- `probe_green_20261207_213328.json/.stdout.log`（同原始状态；verdict 由加严前的旧脚本产生 `FAIL(old_sid_listed)`，属脚本口径问题，非产品红；原始 rebind 200/prompt 202/message 2 与前两轮一致）
- `pytest_test_execution_agent_bind.txt` / `pytest_test_agent_api.txt` / `pytest_test_run_revival.txt`
- `SUMMARY_green.md`（本文件）

## 8. 残余 / 不确定（三值）

- **未闭合（观察项）**：`GET /session` 重启后仍为空、旧 sid 未被列表化（`old_sid_listed_after_restart=false`），与 Phase 1 RED 一致。该点不在本次 PASS 判据（判据只要求写路径 2xx + 历史连续 + 无新建），但若产品侧依赖列表恢复，需另行确认——**当前不可判定**其是否属本修复范围。
- **环境事实**：无 provider 凭据 → 会话 prompt 后进入 terminal(`model_credential_missing`)；不影响写路径判据。
- **路径事实**：`/api/session/{sid}/message` 非内核路由（前后均 404「未知路径」），历史读取应使用 `/session/{sid}/message`。
