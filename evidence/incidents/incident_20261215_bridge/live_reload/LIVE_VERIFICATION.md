# 2026-12-16 桥全局事件流全量回放修复 + engage 探针幽灵修复 + 内核空闲删除：重建/重载/活测记录

## 1. 构建与重载
- prebuilt 重建：`electron-vite.js build`（Python subprocess 调 node，cwd cherry，EUREKA_SPECTRUM_OFFSET=0，EUREKA_RENDERER=prebuilt，NODE_OPTIONS 清除）→ BUILD_RC=0，elapsed 16.8s（log: `live_reload/prebuilt_build.log`）；out/main/index.js 27,223,183 B @ 2026-12-16 00:52:19；out/renderer/index.html 20,382 B @ 00:52:29；out/main 含 `Last-Event-ID`/`ses_probe`/`probeFirstPrompt` 新符号。
- 进程清理与重载（精确 PID，不按名杀）：旧 start_dev 36932/bridge 44772/electron 28984 经 `start_dev --stop` 清理；残留旧内核/guardian/f34e/CUI/HSG 按精确 PID 停止后，以 start_dev.build_prokaryon_kernel_env + ensure_prokaryon_kernel + ensure_kernel_guardian 拉起新核（guardian 21364 / kernel 15492，00:56:33-37 加载最新内核代码）。
- bridge 最新进程 26928（standalone 40420，01:01:39）加载最新 u0_http_bridge.py/u0_kernel_adapter.py；Electron main 8540（01:01:40）加载最新 out/main/index.js；start_dev 10716（01:01:27）以 `EUREKA_E2E_CDP=1` 启动（CDP 9333，仅测试用，默认 off）；API 23333。
- 冷启动 bridge 全局 `/api/event` 原始 socket 探针：3s 仅收到 190B 响应头，无历史事件回放。
- 主进程 `global event stream connected` @ 01:01:57（无 full replay 卡顿）。

## 2. 幽灵会话清理
- kernel `ses_tjkpbfexdxif6l7fqmqvkkez`：interrupt（state→terminal）后直接 kernel `DELETE /session/:id` → 200，`removed_events=203`，`GET` 404。
- 本地 mirror 行：启动时 mirror gap heal 曾重建 `session_1797353797129_f1mpuycd3`；按精确条件（id + agent_session_id + configuration.mirror=1）删除；备份 `live_reload/agents.db.ghost_backup_20261216*.db`；最终 `sessions` 0 行匹配、kernel 404。

## 3. 真实主进程 SSE 活测（E2E）
- 方法：通过 Cherry 主 API Server `http://127.0.0.1:23333`（Bearer key，运行时从 api-server-config-cache 读取，不落盘/不打印）调用与渲染层消息发送相同的 `POST /v1/agents/{agentId}/sessions/{sessionId}/messages` streaming 接口；经 CDP 调用 `window.api.eurekaSetMadokaEnabled(true)` 切到 eureka 模式。
- 会话：Cherry `session_1797354195708_9o7btn1zn` → kernel `ses_3iqjjgdaojj2rd2n735l7tsp`（新建 workspace D:/eureka_agent）。
- 结果（`live_e2e_api.log`）：HTTP 200 SSE；+0.12s `raw init`；+5.84s reasoning/text 事件到达；文本 `LIVE_OK_20261216`；+5.84s `finish`/`[DONE]`；elapsed 5.84s。kernel `/session/ses_3iq.../message` 有 user seq1 + assistant seq3 `LIVE_OK_20261216`。
- app log：`Eureka prompt submitted` @ 01:03:15；无 `stream chunk dropped`、无 global stream disconnect；01:01:57 连接后无 500 循环。
- bridge log 01:03–01:05 无 legacy `GET /event` 上游调用（grep=0）。

## 4. 独立复核结论（前序测试）
- 桥/核 SSE：V-A 第三轮 PASS（条件）——RR1/RR2/R1+叶C 契约均已实证；`test_bridge_global_sse_tail.py` 16 passed；内核 102 passed；桥核心 206 passed / 1 既有基线失败；C 叶 5 passed + channels 206 passed。
- engage 探针 + 内核空闲删除：V-B 第四轮 PASS——`test_purge.py` 12 passed；resume/reconcile 27 passed；engage 9 files 152 passed；真实临时内核 idle custom/auto id DELETE 200、GET 404、events 0、lease None；busy/pending question 仍 409；purging 中 resume 不复活（EVENTS_FINAL []/lease None/worker false）。
- 保护面/并发：目标文件 sha 与叶回报一致，未被 anya 覆盖；未改 public/**、.eureka/**、.trae/rules/**；测试 DB/端口均为临时并清理。

## 5. 残余 / 未闭合
- 桥写泵确认交付语义窗（meta 在写入泵后提交，非 socket ACK）；治理注入帧无稳定 id；prelude 有界（≤32 会话/并发8/2.5s）；跨桥/核重启锚点失效时回落 tail（不保 gap）；每下游全局流仍一条上游原生流；单会话 replay >5000 行 503。
- 探针：内核 base 不可用回退桥 create 超时 `unreclaimable`；纯前缀 `ses_probe` 理论误伤非零；直连内核 create 绕过 U0/桥 HSG 登记；清理失败时 detail 丢失前次错误；最坏激活预算 ≈17–19s；旧幽灵仅本实例已清（其它实例可能残留需按同法识别清理）。
- 活栈当前以 `EUREKA_E2E_CDP=1` 启动（CDP 9333 开）；后续正常重启（不带该 env）即恢复默认关闭 CDP；届时需用户在 UI 重新拨到 eureka（本次已拨 true）。
- 人类最终 UI 观感/签收未做（机器活测仅覆盖主进程 API SSE 与桥/核/单测）。
