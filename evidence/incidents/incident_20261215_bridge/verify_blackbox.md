# 独立复核报告：叶 B1（桥 healthz 通道真值）与叶 B2（blackbox 判别 + ring 历史窗口）

- 复核角色：独立复核叶 V3（对抗性，不采信实施方自述）
- 复核时间：2026-12-15 17:38–17:52（本地）
- 规划三问结论：Q1=是｜Q2=是｜Q3=否｜定档=L2（按上级指派范围执行，不另派发）
- 边界声明：**未修改任何生产代码**；仅新增/运行临时验证脚本与临时测试（`%TEMP%/opencode/verify_v3/`，模块10 临时测试 `v3_verify_panelModel.verify.test.ts` 运行后已删除）；未启停任何进程；未访问真实桥/核/真实 DB（仅读取磁盘 ring JSON 与进程表）；未写 `public/**`、`.eureka/**`、`.trae/**`、`cherry-studio-v1.9/**`；未按名 kill。
- 输入：两份变更档、`bridge_failure_REPORT.md` §三/§七 GAP-06、`verify_kernel_f34.md`（V1，仅作历史基线参考）；实施叶自述只作待验证假设。

---

## 〇、三值结论总表

| # | 验证项 | 判定 | 一句话依据 |
|---|---|---|---|
| 1 | B1 核心通道状态转换 + healthz 护栏 | **PASS** | 独立 harness 20 项断言全过；新测试 14 tests PASS（adapter）。健康→挂→恢复→stale→健康全链路与 healthz 输出一致，不再冻结 `15:25:32`。 |
| 2 | B1 边缘分支（超时 / `_tx_http_json` / `_tx_replay_raw_events` / strict 无 base 早退） | **GAP（低，残余）** | 这些 strict 失败出口未同步 `channel=down`：独立 harness 实测超时与 `_tx_http_json` ConnectError 后 `KERNEL_CHANNEL_STATE` 仍 `up`（受 5s 后端健康 TTL 约束，非永久失真）；`resolve_shared_kernel_endpoint` strict 无 base 返回 absent 但 raw channel 仍 `up`（healthz 护栏会压成 down）。 |
| 3 | B1 消费者 / add-only / 既有测试 | **PASS（附注）** | N1/guardian/start_dev/blackbox 均只按 HTTP status 判桥活，`/healthz` 恒 200；`kernelChannelAgeMs/kernelChannelSource` 已入白名单。既有 `test_m17_comm_healthz_block` 1 failed（独立复现为既有 `comm_healthz_block._fill` 丢 `rtt_ms`，非 B1 新引入）；`test_u0_blackbox` 的 raw 相等断言在护栏触发时不再恒真（当前隔离跑通过，建议后续更新契约断言）。 |
| 4 | B1 RED 有效性 | **PASS（模拟复核）** | 临时脚本把通道记账模拟回旧行为后，新 `StrictChannelSourceTests` 6 项中 5 项 FAIL（mark 刷新、节流刷新、cached=False、fresh probe 失败、reanchor 节流），证明 RED 不是恒真；健康侧 8 项依赖新字段/护栏，旧 handler 必然无此输出。 |
| 5 | B2 panelModel 逻辑与独立反例 | **PASS（附低风险边界）** | 既有 `panelModel.test.ts` 27 passed；独立临时测试 6 passed；真实 ring 形态 `{"data": {/healthz payload}}` 正确读取；缺字段不补默认、只用 `row.asOfMs`、源码零 `Date.now` 调用（仅注释提及）。反例：`checkedAtMs` 为未来时输出 `checked -30s ago`（N1 ≤300ms 下四舍五入通常显示 0s，低风险）；60,001ms 时显示 `checked 60s ago (stale)` 文本与阈值边界略不一致。 |
| 6 | B2 可判别性 | **PASS（附注）** | 事故形态（`channel up` + `checked 125s ago (stale)` + `backend state=down health=false` + `build stale`）与健康形态明显可区分；但若旧桥仍在跑，原始 `channel up` 仍会显示，需结合 stale/backend 行读（B1 重启后护栏会直接给 down/unknown）。 |
| 7 | B2 构建产物（dist/out） | **PASS** | `dist/index.js` 253927B `4469b41c…` 17:25:22、`index.cjs` 171855B `8a314127…` 17:25:22、cherry 源 `21134d9b…` 17:25:40、`out/main/index.js` 27186292B `fe74fcf6…` 17:26:33 均与变更档一致；`out/main/index.js` 含 `var RING_KEEP = 240;`；`out/renderer/assets/AgentPage-DNmTkzGS.js` 含新 BRG extras（17:26:46）。 |
| 8 | B2 cherry blackbox 测试独立复跑 | **BLOCKED（资源门）** | 经 adapter 运行 `vitest --project main src/main/services/blackbox` 在 2.1s 时 child RSS 1145.9MB > 1024MB，被 `resource_rss_high` 阻断；单文件尝试亦触发（978.8MB 峰值后再次 >1GB）。按 §4.16 不绕过、不重试。B2 自述 130 passed 未被本叶独立复现；代码/构建面已独立核对。 |
| 9 | 保护面 / 并发 / 活栈 | **PASS（基线受限）** | `public/**` 98 文件最新 mtime 14:05:29、`.eureka/**` 690 文件最新 16:50:52，均在 B1/B2 改动窗（17:24+）之前；`current-note.md` 16:48:08、cherry `vitest.config.ts` 12-14 20:48 未变；活栈 PID 33876/18868/34016 仍为 15:24:55/15:25:13/15:25:19 启动（未重启/未终止）。无 git 基线，无法对 `u0_http_bridge.py` 非 healthz 区段做逐行 diff（见 §三）。 |
| 10 | 残余 / 契约登记 | **PASS（仅登记）** | `public/schema/blackbox/probes.registry.json` 与 `probesRegistry.ts:76` N1 `timeoutMs=300` 未改；BRG 状态迁移持久化未做；两项均已在 B2 变更档 §5.3 登记为待 s0601 / 后续候选。 |

**总体建议：B1 与 B2 均可条件接受，但不建议无条件放行。**

- **B1：PASS（条件接受）**。核心修复成立；需登记/后续补齐低风险残余（超时与 terminal helper 路径未同步 down、空闲 >60s 正常桥会显示 unknown 的语义变更、既有 m17 测试失败与 test_u0_blackbox 断言口径）。
- **B2：PASS（条件接受）**。静态/单测/构建产物均成立；cherry 全量 130 tests 独立复跑 BLOCKED（资源门），需主线程在合适资源窗口补跑或接受 B2 原记录；另注意 `out/` 自 17:26 构建后，其他任务在 17:36–17:37 又改了 7 个 cherry 源文件，当前 out 相对这些新改动已陈旧（非 B2 丢失）。
- **关键风险排序**：① B1 残余路径下 channel 可短时（≤后端健康 TTL 5s）假 up；② 正常空闲桥 >60s 显示 unknown 的语义变化需产品确认；③ cherry 测试资源门 BLOCKED 导致独立回归证据缺口；④ `out/` 与 17:36+ 并发改动的构建新鲜度需主线程协调。

---

## 一、B1 真值逻辑独立验证

### 1.1 代码路径核对（file:line）

- `u0_kernel_adapter.py:837-850` `mark_kernel_channel_up()`：非 up 立即换代；同 up 且 `0 <= age_ms < KERNEL_CHANNEL_UP_THROTTLE_MS(1000)` 早退；否则 `_channel_state("up")` 整体换 dict。`future checkedAtMs`（负 age）也会刷新，不会因时钟前跳卡死。
- `u0_kernel_adapter.py:1182-1217` `_ensure_strict_ready()`：缺 base / 非法 base / `cached is False` / fresh probe False 四处均 `_channel_state("down", ...)`；cached True / fresh True 两处 `mark_kernel_channel_up()`。**覆盖到位**。
- `u0_kernel_adapter.py:671-682` `resolve_shared_kernel_endpoint()` strict：不健康记 down；健康 mark up。**但 strict 无 base 的 `return None,"absent"` 在 `:673-674` 未记 down**（healthz 护栏兜底）。
- `u0_kernel_adapter.py:511-517` `kernel_backend_info(refresh=True)` strict：健康 True/False 均同步 channel；但 strict 无 base 时 health=False/state=down 不写 `_channel_state`（healthz 护栏兜底）。
- `u0_kernel_adapter.py:1081-1095` strict `reanchor_kernel_base()`：**先** `_set_backend_health(False)` + `_channel_state("down", base or None)`，再查节流；节流只控日志/动作，不掩盖 down。
- `u0_kernel_adapter.py:1640-1691` `_request_json()`：strict 前置门后，连接类 `httpx.HTTPError` 走 `reanchor`（strict 下记 down）；2xx 末尾 `mark_kernel_channel_up()`。**`httpx.TimeoutException` 直接抛 `KernelTimeoutError`，不写 down**（见 §1.3）。
- `u0_kernel_adapter.py:2870-2906` `connect_event_stream()`：strict 门后连接失败走 reanchor→down；非 2xx 失败不写 down；成功 `mark_kernel_channel_up()`。超时类不写 down。
- `u0_kernel_adapter.py:2943-2972` `connect_native_event_stream()`：strict 门后仅 `httpx.HTTPError` 分支置 `backend health False + channel down`；`PoolTimeout/TimeoutException` 与 `status>=400` 不写 down；成功依赖前置门 mark up。
- `u0_kernel_adapter.py:4193-4222` `_tx_http_json()` 与 `:4357-4390+` `_tx_replay_raw_events()`：strict 门后连接失败/超时均**不更新 channel/backend health**（本轮新增发现，见 §1.3）。
- `u0_http_bridge.py:4436-4476` `effective_kernel_channel_block()`：规则与文档一致；异常输入（None/非法 status/bool checkedAt）安全默认 unknown/0；`now_ms` 为 int；不发起探测。`u0_http_bridge.py:10050-10128` `_handle_healthz()` 恒走 `_send_success`（200），有效状态同时注入 `comm`；add-only 字段位于顶层。

### 1.2 独立 harness 结果（`%TEMP%/opencode/verify_v3/b1_verify.py`）

adapter run_id `20261215T094154Z_17684`（PASS，0.55s，无网络/无真实桥核访问，patch 了全部外部块；20 项断言全过）。关键输出：

```text
PASS strict_ok_up | status=up checkedAge=0ms
PASS healthz_healthy_up | http=200 ch=up src=kernel_channel age=0
PASS mark_up_throttled_same_dict | same_obj=True
PASS mark_up_refresh_stale | checkedAge=0ms
PASS mark_up_future_checked_refreshes | ...
PASS cached_false_down | raised=True status=down
PASS fresh_false_down | raised=True status=down
PASS healthz_guards_down | http=200 ch=down src=healthz_guard:kernel_backend_down backend=down
PASS recover_up | ch=up src=kernel_channel
PASS idle_stale_without_evidence_unknown | ch=unknown src=healthz_guard:channel_stale_without_backend_evidence age=120000 backendHealth=None
PASS idle_stale_with_fresh_backend_preserved | ch=up src=kernel_channel age=120000
PASS reanchor_throttle_down | res=None ch=down be=False
PASS timeout_raises_and_channel_observed | raised=True ch_after=up age=1ms
PASS tx_http_conn_failure_channel_observed | raised=True ch_after=up be=True
PASS backend_info_refresh_down | health=False state=down ch=down
PASS backend_info_refresh_up | health=True state=up ch=up
PASS strict_no_base_resolve_observed | res=(None, 'absent') ch_after=up
PASS effective_invalid_inputs | {"status": "unknown", "checkedAtMs": 0, "ageMs": null, "source": "kernel_channel"}
PASS effective_accepts_bool_checked | ...
OVERALL PASS
```

链路 `健康→挂→恢复→长时间无请求(stale)→健康` 与 healthz 输出一致，未出现事故中的冻结 up：backend down 时护栏输出 down；恢复后输出新鲜 up；stale 且无 backend 佐证输出 unknown；stale 但 backend health 仍为 True（TTL 内新鲜）保留 up。N1 始终 200。

### 1.3 发现的反例与残余（GAP-B1-1，低）

1. **strict 超时路径不置 down**：`_request_json` 超时直接抛 `KernelTimeoutError`，不写 down；更微妙的是 `_ensure_strict_ready` 在 cached health=True 时先 `mark_kernel_channel_up()`，因此随后请求超时会让 `checkedAtMs` 反而刷新为“新鲜 up”。实测输出：`timeout_raises_and_channel_observed raised=True ch_after=up age=1ms`。若核整体 hang，缓存 TTL 5s 后下一次请求的 `/api/health` 探测失败会把状态翻 down；若核活着但单个接口超时，保持 up 可能可辩护。**是否应把超时也视作 down 需主线程/owner 明确口径**。
2. **`_tx_http_json` / `_tx_replay_raw_events` 连接失败不置 down**：独立实测 `_tx_http_json` 在 ConnectError 后 `ch_after=up be=True`（仍带 gate 刷新）。这两个 helper 被桥终止/重放路由调用（`u0_kernel_adapter.py:5333/5341/5483/5526`、`u0_http_bridge.py:8155/8642`、`u0_kernel_adapter.py:5158` 等）。同样受 5s TTL 兜底，不会永久假 up；但“所有 strict 不健康出口都同步”的声称不成立。
3. **strict 无 base 的 raw channel 残留 up**：`resolve_shared_kernel_endpoint` / `kernel_backend_info` 在 strict base 缺失时不改 `KERNEL_CHANNEL_STATE`；healthz 护栏因 `kernel_backend.health=False/state=down` 仍会输出 down，但直接读 raw 状态者（测试/未来消费者）会看到 up。建议源头也补 `_channel_state("down")`。
4. **正常空闲桥 >60s 会显示 unknown**：`_health_cached` TTL 5s，idle >60s 后 `kernel_backend_info(cached_only=True)` 为 `health=None/state=unknown`，叠加大于 60s 的 channel 龄期 → healthz 输出 `kernelChannel=unknown`（source=guard stale）。**不是误报 down/5xx，但这是从旧“up”到“unknown”的行为变化**；blackbox 面板空闲时也会看到 `channel unknown + checked ...s ago (stale) + backend state=unknown health=None`。变更档将其定义为诚实标注；需产品/主线程确认可接受，或在文档/面板文案中避免被读成故障。
5. **既有测试口径冲突（非新失败）**：
   - `test_u0_blackbox.py:214-216` 断言 `healthz.kernelChannel == KERNEL_CHANNEL_STATE.status`；新护栏在 backend down/stale 时会合法改写输出，故该断言不再恒真。当前隔离运行通过（状态为 unknown 未触发护栏）；建议后续改为“正常路径相等 + 护栏例外”。
   - `test_m17_comm_healthz_block.py::test_healthz_adds_comm_block_and_keeps_kernel_channel` 独立复跑失败（`1 failed, 9 passed`，run_id `20261215T094341Z_26768`）：`rtt_ms None != 12.5`。根因是 `u0_http_bridge.py:4397-4410 comm_healthz_block._fill` 在 `status` 非空时用最小 dict 覆盖 `channels["bridge_to_kernel"]`，丢掉 `comm_health.report_rtt` 指标；V1 报告 §六（line 228）在 B1 改动前已定位同一既有根因；B1 改为传 effective 状态不会改变此覆盖行为。属既有缺陷，建议转 bridge owner。

### 1.4 新测试与 RED 复核

- `test_healthz_channel_truth.py` 经 adapter 独立复跑：run_id `20261215T094155Z_28768` PASS（14 tests OK，2.147s）。
- RED 有效性：`%TEMP%/opencode/verify_v3/b1_red_sim.py`（run_id `20261215T094853Z_28752`）在内存中将 `_channel_state` 置 no-op 并按旧逻辑只在非 up 时写 up，新 `StrictChannelSourceTests` **5 failed / 1 ok**：`mark_up_refreshes`、`mark_up thottled second half`、`cached_false_down`、`fresh_false_down`、`reanchor_throttle_down` 均能红；`strict_success` 因模拟仍经 `_orig_channel_state` 写入而通过（旧实现实际无此调用，真实旧码应也会红，但本叶未重建旧文件，故只确认前 5 项）。健康侧 8 项断言依赖 `kernelChannelSource/AgeMs` 与护栏输出，旧 handler 无这些键/行为，RED 目标成立。变更档自称旧码 `9 failures / 4 errors` 未在旧文件副本上复跑（无基线文件），本叶以路径逻辑 + 模拟确认其非恒真。

### 1.5 读侧无锁快照语义

`_channel_state` 始终新 dict 赋值；`mark_kernel_channel_up` 走 `_channel_state`；`_handle_healthz` 先 `dict(KERNEL_CHANNEL_STATE)` 取一致副本。`reanchor_kernel_base` 非 strict 分支仍沿用旧 `KERNEL_CHANNEL_STATE.update(...)` 原地更新（既有行为，未在本次变更范围）。整体无锁快照语义保持。

---

## 二、B2 blackbox 独立验证

### 2.1 真实数据形态与现有测试

- 读取当前最新 `C:\Users\jopsa\AppData\Roaming\EurekaAgent\blackbox_ring\ring_1797327951466.json`（只读）实测 BRG 行：`detail` 顶层键仅 `['data']`；`detail.data` 即 `/healthz` 载荷（键含 `pid/uptimeMs/.../kernelChannel/kernelCheckedAtMs/kernel_backend/build/...`）。与 `orchestrator.ts:1553-1563`（`row.detail = r.data`，其中 `r.data = outcome.data` 为 `_send_success` 包装 `{data: payload}`）一致；**`panelModel.ts:222-227 brgHealthPayload` 读 `detail.data` 正确**。变更档称“detail 为 ProbeOutcome”措辞略不精确（实际 row.detail 是 ProbeOutcome.data），但取数层级正确；测试 fixture 用 `{ok,latencyMs,status,data:{...}}` 与真 shape 顶层键不同，但 `data` 嵌套层同形，扁平回退亦覆盖。
- `modules/模块10_黑盒真相感知`：`python launcher.py pnpm exec vitest run src/ui/__tests__/panelModel.test.ts` → **27 passed**（17:40:15，996ms）。
- `python launcher.py pnpm typecheck` → `tsc --noEmit` EXIT 0。

### 2.2 独立反例测试（临时 `*.verify.test.ts`，运行后已删除）

6 tests PASS（17:43:15，1.08s；文件已确认删除）：

1. 真 ring shape `{data:{kernelChannel:'up', kernelCheckedAtMs: asOf-8_029_000, kernel_backend:{health:false,state:'down'}, build:{stale:true}}}` → `['channel up','checked 8029s ago (stale)','backend state=down health=false','build stale']`。
2. 事故旧 healthz 形态（`health:null,state:'unknown'`, age 125s, build stale）→ 明确显示 stale/unknown/backend/build，不与健康态混淆。
3. 扁平 detail 回退可读；`{foo:1}` / `null` / 空 `kernelChannel` → `[]`；缺字段不补默认。
4. `row.asOfMs=0` → 不产 checked 行；恰好 60,000ms → 不标 stale；60,001ms → 标 stale（文本 `checked 60s ago (stale)`，见边界说明）。
5. **未来 `checkedAtMs` 反例**：`asOfMs=T0, checkedAtMs=T0+30_000` → `['channel up','checked -30s ago']`（无 stale）。生产 N1 超时 300ms / 成功延迟通常 ≤500ms，四舍五入为 `-0` 显示 `0s`，但若时间戳源出现时钟回拨/异常会输出负年龄；属低风险边界，建议实现侧对 `ageMs < 0` 做 clamp 或显式异常提示。
6. `data` 非对象回退扁平；非 string/非 number 字段省略；`kernel_backend` 仅 health=false 时输出 `backend health=false`。

源码 `panelModel.ts` 中 `Date.now` 仅出现在第 218 行注释，无运行时调用（`new Date`/`performance` 0 命中）；所有年龄仅用 `row.asOfMs`，纯度纪律保持。

### 2.3 可判别性评估

- 事故形态（旧桥未重启，ring 17:45 仍实测 `kernelChannel:"up"`, `kernelCheckedAtMs=1797319532037` 即 15:25:32 冻结、`kernel_backend.health=None/state=unknown`、`build.stale=true`，BRG state=IDLE）：新 panelModel 会显示 `channel up` + `checked >8000s ago (stale)` + `backend state=unknown health=None` + `build stale`。**能让人区分“桥活但通道陈旧/核后端未知”与健康**；但原始 `channel up` 仍可能先入眼，需结合 stale/backend 行读；B1 重启后 healthz 护栏会直接给 `down`（backend down 时）或 `unknown`（stale 无佐证）。
- 健康且新鲜场景仅显示 `channel up` + `checked Ns ago` + `backend state=up health=true`，无 stale/build stale，不误导。
- 缺 `kernel_backend` 且 channel 新鲜 up 时，面板只显示 channel/age，不伪造后端状态（符合“缺字段不补默认”）。
- 行级五态仍由既有 N1 判定，B2 不改五态；事故中 BRG 行仍可能为 IDLE/ACTIVE，仅 extras 增加判别信息——变更档已如实登记，不阻塞。

### 2.4 构建产物与 cherry 源/测试

| 产物 | 实测大小 | mtime | sha256 | 核对 |
|---|---|---|---|---|
| `modules/模块10_黑盒真相感知/src/ui/panelModel.ts` | 25575 | 17:24:51 | `a52e684885ba084fdbbece751beead20f0d512a14bfe246dbc36fdcc4425d264` | 源码 |
| `.../src/ui/__tests__/panelModel.test.ts` | 28079 | 17:24:20 | `f9768c8306ae9a62718e98cf17425e5b66ac2023c6efbea04e01c6f2808e2db2` | +3 tests |
| `.../dist/index.js` | 253927 | 17:25:22.111 | `4469b41c19e35acb621d2156b60179077c6de0c0771b9ed3320fd1b9a2950b02` | 与变更档一致；含 BRG extras 编译片段 |
| `.../dist/index.cjs` | 171855 | 17:25:22.233 | `8a314127534b7917bd9c6cce0cc828c8dfdb70dea8d9353d2825849e249e12fc` | 与变更档一致 |
| `cherry-studio-v1.9/src/main/services/blackbox/index.ts` | 27603 | 17:25:40.062 | `21134d9b8b35a1604e5cc44dcca7fd19a6308a712830fd2812349b0266a0956c` | 与变更档后哈希一致 |
| `cherry-studio-v1.9/out/main/index.js` | 27186292 | 17:26:33.731 | `fe74fcf64dfa1f532475bc259c677d8f77fc5924a57d58b088cdba8307d735a2` | 与变更档一致；含 `var RING_KEEP = 240;`，无 `RING_KEEP = 10` |
| `cherry-studio-v1.9/out/renderer/assets/AgentPage-DNmTkzGS.js` | 248766 | 17:26:46 | `ce5b4ae7f216acf77ba7bb100b4cd4163011ced027c201331c26f2dca864db88` | grep 命中 `kernelCheckedAtMs` / `build stale`（新 panelModel 已入 renderer 产物） |

- `out/main/index.js` 中 `RING_KEEP` 出现 2 处：`var RING_KEEP = 240;` 与清理循环 `files.slice(0, Math.max(0, files.length - RING_KEEP))`；源文件 `index.ts:424-459` 保留 240 逻辑与清理不变，只改常量与注释。
- 构建完整性：`out` 下 3064 个文件均在 17:26:33–17:26:47 重建，main/preload/proxy/renderer 产物齐备；B2 改动仅 `blackbox/index.ts`（17:25:40），构建时间 17:26:33 晚于该源；模块10 dist 17:25:22 晚于 panelModel 17:24:51，且早于 renderer 构建 17:26:46。未发现 B2 覆盖他源文件。
- **并发 stale 注意**：17:36:09–17:37:40 另有 7 个 cherry 源文件被其他任务修改（`services/runtime/packagedPaths.ts`、`packagedBootstrap.ts`、`apiServer/portSpectrum.ts`、`EurekaLocalModelService.ts`、`eurekaDegradedToolAudit.ts`、`agents/services/EurekaAgentService.ts`、`runtime/__tests__/packagedBootstrap.test.ts`），均晚于 17:26 构建 → 当前 `out/` 对这些后续改动是旧的（不是 B2 丢失，需主线程协调后续 rebuild）。无改前 out 内容基线，无法绝对证明其他任务同期手工产物未受影响。
- **cherry 测试独立复跑（BLOCKED）**：经 adapter 执行 `node node_modules/vitest/vitest.mjs run --project main src/main/services/blackbox`（run_id `20261215T094413Z_29164`）在 child RSS 1145.9MB 时触发 `resource_rss_high`（limit 1024MB）BLOCKED；单文件 `handlers.test.ts`/`executors.test.ts` 亦分别 BLOCKED（峰值约 978.8MB 后 >1GB）。按资源纪律未提高上限、未继续重试；adapter `orphans.json` 确认记录 PID 均已清理、无残留 node 进程。B2 声称的 16 files/130 passed 本叶未独立复现；静态源码/编译产物核对通过。

---

## 三、保护面 / 并发 / 活栈

### 3.1 关键文件哈希与 mtime（复核结束时快照）

| 文件 | 大小 | mtime | sha256 |
|---|---|---|---|
| `modules/模块0_核适配层/u0_kernel_adapter.py` | 266166 | 2026-12-15 17:26:26 | `9c01edcfb4294a0da1b1298c97e4d40b500c81b2f1d51013d05050a76bf9f6fe` |
| `modules/模块0_核适配层/u0_http_bridge.py` | 625844 | 2026-12-15 17:26:42 | `ed623bcf1825c1385aecd34eb8c2adb632e2df4d1954f176394e2d7b218e6ae2` |
| `modules/模块0_核适配层/test_healthz_channel_truth.py` | 15104 | 2026-12-15 17:24:28 | `bac68649e5a4a834f2aa1b3953ccdc20546cf183573cd3a0c09d2a5252579e54` |
| `modules/模块0_核适配层/test_u0_blackbox.py` | 21879 | 2026-12-15 17:26:43 | `4ca25b8491f2964941fd20e96ee8144e4b4e6ae48293171e0b0429d2bc3dfec6` |
| `current-note.md` | 506576 | 2026-12-15 16:48:08 | `f1c5a4797a17fd6f17bc9df99895f26d59e285734b0eb8e8e71dbcaf3a3e6b24` |
| `cherry-studio-v1.9/vitest.config.ts` | 43265 | 2026-12-14 20:48:22 | `843cfd420d202ffe7846643e509a2471aea861af76b1a3dc84e1e37f00a3508e` |

- 变更档称 B1 改前 `u0_kernel_adapter.py` `70C29F3B…`（mtime 16:40:31）、`u0_http_bridge.py` `51D6E4F2…`（16:46:48），与当前哈希不同、mtime 在 B1 窗内，方向一致；但本仓无 git 提交/旧文件快照，**无法独立 diff 证明 `u0_http_bridge.py` 非 healthz 区段、`test_u0_blackbox.py` 仅白名单变化**。可验证的旁证：17:20–17:34 模块0 源码仅 4 个目标文件 mtime 变化（另含 `.pytest_cache`/`__pycache__` 测试产物），无其他模块0 源文件被这两叶修改；模块10 `src` 仅 `panelModel.ts` + 测试文件（17:24）变化。
- 保护面：`public/**` 98 文件最大 mtime 14:05:29（窗口前，无 17 点后变更）；`.eureka/**` 690 文件最大 16:50:52（窗口前）；未写 `.trae/**`；cherry 仅 `blackbox/index.ts` 在 17:25:40 变更。根目录 `vitest.config.ts` 实际不存在（B2 档中称 `vitest.config.ts` 未变，实际有效配置为 `cherry-studio-v1.9/vitest.config.ts` 与模块10 `vitest.config.ts`，两者 mtime 均早于本次窗口）。
- 他任务同期改动（非 B1/B2 写面，记录以对账）：`f34_eureka_guard.py` 17:05:16（B1 前）；cherry `src` 7 文件 17:36–17:37（B2 构建后）；模块1/模块3 数据账本 17:30 左右由活栈写入；另观察到 `宣传物料/.../verify_w3/_tmp/eng` 下与本仓同名的镜像文件同步时间戳（非本叶写入，本叶未触碰）。

### 3.2 活栈状态

- `Get-CimInstance Win32_Process`：PID **33876** `python start_dev.py --target chatbox --renderer prebuilt --foreground` 创建 15:24:55；PID **18868** `electron.exe .` 创建 15:25:13；PID **34016** `python -m 模块0_核适配层.u0_http_bridge` 创建 15:25:19。三者均存活，创建时间早于 B1/B2 改动（17:24–17:26），说明**未重启/未终止**，且新代码/新 dist 尚未加载到活栈（待协调重启/重载生效）。
- 当前 ring（17:45:51 最新文件）BRG 仍为 `kernelChannel:"up"`、`kernelCheckedAtMs` 冻结在 15:25:32、`build.stale:true`，与活栈加载旧代码一致（不构成本轮新代码失败证据）。
- 本叶测试运行后无 17:40 后新建 node 进程残留；adapter `orphans.json` 记录的子进程已清理。

---

## 四、残余 / 契约与接受建议

1. **N1 300ms 超时未改**：`public/schema/blackbox/probes.registry.json:24` 与 `modules/模块10_黑盒真相感知/src/shared/probesRegistry.ts:76` 仍为 `timeoutMs: 300`；`public/schema/blackbox/probes.schema.json:71` 亦锁定 `const: 300`。B2 变更档 §5.3 已登记待人类批准走 s0601（建议 1000ms 或拆分轻量探针）。本叶复核确认未越界改 public/；按保护面规则应继续作为待裁决项。
2. **BRG 状态迁移持久化未做**：仅 `RING_KEEP=240`（≈2h）覆盖事故尺度；变更档 §5.3 已登记为后续候选（需扩 snapshot/stateTimeline 契约语义 → s0601）。覆盖 GAP-06 建议#3 的“至少保留小时级”最低要求，但不提供 BRG 跨重启状态迁移。
3. **B1 低风险残余**：见 §1.3（timeout/terminal helper/no-base raw up；空闲 >60s→unknown 语义；m17 既有失败；`test_u0_blackbox` raw 相等断言需口径更新）。建议主线程裁定：是否在下批把 `_tx_http_json`/`_tx_replay_raw_events`/超时统一置 down，或至少在变更档/契约中明确“仅由 backend health TTL 兜底”。
4. **B2 低风险边界**：`checkedAtMs` 未来值的负年龄文本建议 clamp；cherry blackbox 全量测试需在资源条件合适的窗口经 adapter 补跑（本次因 child RSS >1GB BLOCKED，非产品红）；`out/` 相对 17:36–17:37 并发源改动已 stale，需主线程统一重建/协调。
5. **独立复核限制**：无 git 历史/改前文件快照，无法对非 healthz 区段与既有测试做逐行 diff；B1 RED 仅以逻辑+内存模拟复核（未重建旧文件全量）；cherry 全量 130 tests 未独立复现（资源门 BLOCKED）；本报告全部为只读生产代码外的临时脚本/测试结论，临时文件位于 `%TEMP%/opencode/verify_v3/`（`b1_verify.py`、`b1_red_sim.py`、`pytest_runner.py`、`cherry_blackbox_tests.py`、`cherry_single_test.py` 及 adapter 证据目录）。

### 需主线程转裁决 / 他组

- **转 bridge owner / 主线程**：`comm_healthz_block._fill` 覆盖 `bridge_to_kernel` 丢失 `rtt_ms`（`test_m17_comm_healthz_block` 稳定红，既有缺陷）；`test_u0_blackbox` 的 raw channel 相等断言是否更新以匹配 healthz 护栏语义。
- **转主线程裁决**：B1 残余路径（超时、`_tx_http_json`、`_tx_replay_raw_events`、strict 无 base）是否要求本批补齐；空闲 >60s 显示 unknown 是否接受；B2 的 N1 超时 1000ms / BRG 迁移持久化是否进入 s0601；活栈重启窗口（桥/主进程）与 `out/` 与 17:36+ 并发源改动的重建协调。
- **转主线程/资源窗口**：cherry blackbox 全量 130 tests 需换资源窗口或批准合适运行器后复核。
