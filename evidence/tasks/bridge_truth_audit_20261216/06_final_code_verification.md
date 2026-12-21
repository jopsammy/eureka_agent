# 06 · 最终代码独立复核（T1/T2/T3 返修 + T4 P1）

- 角色：独立复核叶（只读代码/测试/只读 live；未改业务/锚点/契约；未重启/未按名杀进程）
- 日期：2026-12-16（第二轮；以本报告为准）
- 复核对象：`fix_t1_report.md` / `fix_t2_report.md` / `fix_t3_report.md` / `fix_t4_report.md` 及四份 `.trae/documents/20261216_*` 变更档
- 判定口径：`PASS` / `FAIL` / `UNDECIDABLE`；本报告为独立复核结论，不替代主线程闭合

## 0. 结论总表

| 项 | 结论 | 摘要 |
|---|---|---|
| 1. 保护面 + 变更档 + SHA + T1 保留 | **PASS** | `public/**`/`.eureka/**`/`.trae/rules/**` 无 22:20 后改动；四份变更档存在；关键文件改后 sha 全数与报告一致；T4 保留 T1 采样器/上报（代码+测试 10 passed 复核） |
| 2. T1 返修（4xx/5xx 不污染 + 单次超时保持） | **PASS（含残余语义风险）** | `test_bridge_kernel_transport_sampling.py` 独立跑 **10 passed**；139 组与 79 回归通过；4xx/5xx 按传输成功、超时/网络失败仍 unobservable/refusal 不判死；hold 至多 1 次失败有界。残余：**交替 success/failure 可被永久掩平为 healthy**；HTTP 5xx 全判传输 healthy（readiness 语义边界） |
| 3. T2 返修（合成占位/会话切换） | **PASS** | `isSyntheticCommSignal`+`filterObservedCommChannels` 覆盖 `unwired/no_sample_yet/no_transport_sample` + 缺 `sampled_at_ms`；真实 unknown/dead 保留；sessionId 变化返回安全初值+按会话合并；cherry hooks 3 files/**56 passed**，模块12 5 files/**62 passed**；cherry `out/` 仍 20:25 旧包，模块12 `dist/` 已重建含 `transportObserved` |
| 4. T3 返修（纵向预算） | **PASS（模型/测试）；live 像素 UNDECIDABLE** | 实际代码为 `A46/B29/D25`、`brgRowPx=26`（报告同值；任务描述写 25 与代码不符，以代码/报告 26 为准）；BRG 首行 13px+次行 12px=25≤26；A/B/D 预算 180.32/113.68/98 各余 9.32/6.68/13px；模块10 全量 **39 files/464 tests passed**；BRG 语义/契约未改；dist 22:23 重建含新文案。残余：D 区由原可容 4 网格行收紧到 3 行（15 个单元含 UNKNOWN/ABSENT 文案），需像素确认不裁切 |
| 5. T4 P1（readiness + prewarm + SSE 阻断） | **PASS（readiness/prewarm）；SSE 扇出：未做（残余，不计 PASS）** | readiness 纯缓存（不采样/不探测/异常降级 healthz 仍 200/add-only）；prewarm 时间字段保留旧键、stale 语义、`incomplete` 可重试且 complete 幂等、桥后台重试有界且不阻塞 healthz；组合回归 139 passed；`test_u0_blackbox.py` 16 passed + 1 预存 `os.stat` 失败（既有 `_bridge_module_snapshot`）；SSE 共享扇出未改，仅阻断分析 |
| 6. 集成前确认清单 | 见 §6（含 live 当前仍旧代码：无 readiness/旧 prewarm 形状） | 无代码级硬 blocker；列 build/reload 后必验实际读数与残余 |

---

## 1. 保护面 / 变更档 / SHA / T1 保留

### 1.1 保护面

- `Get-ChildItem -Recurse -File` 检索 `public`、`.eureka`、`.trae/rules`，过滤 `LastWriteTime > 2026-12-16 22:20:00` → **三处均 0 文件**。
- `public/schema/blackbox/probes.registry.json` 只读核对：1.4.0、N1 `T_idle_ms=10000` 原值；本次未触碰 public。
- 注：三目录在 `git status` 中整体 untracked（无版本基线），以上为时间窗 + 只读内容复核。

### 1.2 四份变更档存在

| 文件 | 大小 | 时间 |
|---|---|---|
| `.trae/documents/20261216_模块0_桥核传输真实采样修复.md` | 13282B | 22:27:50 |
| `.trae/documents/20261216_模块12_会话传输轴误报与未观测态修复.md` | 8326B | 22:24:50 |
| `.trae/documents/20261216_模块10_blackbox桥态呈现清晰化.md` | 8475B | 22:23:33 |
| `.trae/documents/20261216_模块0_桥健壮性P1加固.md` | 7958B | 22:39:27 |

### 1.3 关键文件改后 SHA256（独立 `Get-FileHash`，全数匹配报告）

| 文件 | 实测 SHA256 | 报告 |
|---|---|---|
| `modules/模块0_核适配层/u0_http_bridge.py` | `3DFA5BA98C377AFA24C58AB3EB24421621ACA7CF428DB5D89383402ABA159748` | 一致（T4 改后） |
| `modules/模块0_核适配层/u0_kernel_adapter.py` | `8F22290A199F11775C56F6E03C71A61914FA153968B05FE2046BBB3510EF9D66` | 一致（T4 改后） |
| `modules/模块0_核适配层/test_bridge_kernel_transport_sampling.py` | `3FAC964A9D539C8754B0C54210F58DBD8080CC9F2FBF48AFB384C00A15EBC48D` | 一致（T1 返修后，T4 未改） |
| `modules/模块0_核适配层/test_bridge_p1_hardening.py` | `B7BBD85613D429041B88F5D6D14A72CA88F1E2BE8417641A04FC9A36860FEB43` | 一致 |
| `modules/模块0_核适配层/test_u0_blackbox.py` | `175B0026CD58DB6E1D2F4858F6D779DD409472F1D3E968F27DF3B9B308FCCB49` | 一致 |
| `modules/模块0_核适配层/comm_health.py` | `7FEA7BD605BD7EE289A55891E9EBC77463C1362E30D2E0B6E0A617D68F805E92` | 一致（未改） |
| cherry `hooks/useSessionStatusView.ts` | `10797930C35EB35883AA3043E6121613E9AA1A6B5C01C41370664A2F204076C6` | 一致 |
| cherry `hooks/__tests__/useSessionStatusView.transportTruth.test.ts` | `58686D5EE0D693106F69AA9016EE716F414D88758024908FC968929EA04031B1` | 一致 |
| cherry `AgentSessionMessages.tsx` | `3683E4B5DF2849924EFE2ADB21B9F3B98315844F66ACF559BC8B0C733437F47B` | 一致（未再改） |
| 模块12 `src/domain/sessionStatusView.ts` | `38DD8D0E3208606EA63B3DB2C2F23E11498315F2BFDDB1CD8CA81B352C2FACD6` | 一致（未再改） |
| 模块12 `src/view/SessionStatusStrip.tsx` | `A55CEB1F1BB9561287C82519B47299EF022A0AE484E8F78FC2E36C896EA530F8` | 一致（未再改） |
| 模块12 `dist/index.js` | `1C53EB16AC27B14ADAFC79A96104291BAEDA937A09ACC2A5597F25214257112E`（4456069B，22:23:51） | 一致 |
| 模块10 `src/ui/BlackboxPanel.tsx` | `9337B5247B6E61669C9207F42B6489300BD5E17EEB443E65EAAC47DBAD476C6D` | 一致 |
| 模块10 `src/ui/panelLayout.ts` | `47E132EA116716B17B953B7F96E05F4D81E0D8A00C0A827E1BF6D3FB01B16EE8` | 一致 |
| 模块10 `src/ui/__tests__/panelLayout.test.ts` | `B2F2F97EDDA6F1240C8631656F5FA05BDC8A93C8B5987DB0F409B9183BAB53A6` | 一致 |
| 模块10 `src/ui/panelModel.ts` / `BlackboxChain.tsx` / `lexicon.ts` | `E82C4B08…` / `3BFD6E68…` / `E67A0304…` | 一致（未再改） |
| 模块10 `dist/index.js` | `A065477AAB00E41D9BFE7328BBAAB9F94C1C897EA93804F8886D34C06115872D`（260873B，22:23:02） | 一致 |
| 模块10 `dist/index.cjs` | `80BD057116EF599432294CDC10E682A1CB2A3B1E6A4649844685692B168551FC`（175837B，22:23:02） | 一致 |

- `__pycache__` 已清理（`modules/模块0_核适配层` 无 `__pycache__` 目录）。
- cherry `out/` 仍为 `main/preload/proxy 20:24、renderer 20:25`（未重构，符合待主线程）。

### 1.4 T4 是否保留 T1

- `u0_http_bridge.py:4550-4770`：`make_bridge_kernel_transport_sampler`（含 response 口径与回退）、`_wrap_bridge_transport_transient_hold`、`start_bridge_transport_sampler`（hold 包装 + daemon 线程 + `wire_samplers`）、`stop_bridge_transport_sampler` 完整保留；`run_bridge` 的 `start_bridge_transport_sampler()`/`stop_bridge_transport_sampler()` 仍在（T4 仅增 readiness/prewarm 区段）。
- `u0_kernel_adapter.py:1777-1902`：`_bridge_transport_report_enabled`、`_report_bridge_transport_sample`、`_request_json` 真往返上报完整保留（T4 仅改 prewarm 段）。
- `test_bridge_kernel_transport_sampling.py` sha 与 T1 报告一致（T4 未改），独立跑 **10 passed**。

---

## 2. T1 返修复核

### 2.1 代码核查

- **业务 4xx/5xx 不污染传输**：
  - 桥采样器 `make_bridge_kernel_transport_sampler`（`u0_http_bridge.py:4592-4623`）：`_probe` 对 successful `opener.open`（`:4597-4601`）及 `urllib.error.HTTPError`（`:4602-4614`，`exc.read(65536)` 确保响应完整，读失败归 error）均返回 `("response", rtt_ms, None, status)`；仅 `status in (404,405)` 回退 `/session/status?busy_only=1`（`:4620-4621`）；`kind=="response"` → `SampleResult(ok=True, rtt_ms=rtt_ms)`（`:4622-4623`）；超时/网络异常 → `rtt_ms=None`（`:4625-4644`）；连接拒绝 → `refusal=True, rtt_ms, peer_alive=None`（`:4632-4639`）→ 不产生 `dead`/`disconnected_confirmed`。
  - kernel 请求路径 `u0_kernel_adapter.py:1866-1869`：收到完整 HTTP 响应（含 4xx/5xx）统一 `_report_bridge_transport_sample(ok=True, rtt_ms=rtt_ms)`；业务状态码仍走原 `:1872-1902` 抛 `http_error_factory`，不改请求/异常语义。网络失败/超时/重试失败仍 `ok=False, rtt_ms=None` → `report_unobservable`（`:1843-1864`）。无调用方再传 `ok=False, rtt_ms!=None`（`_report_...` 的失败 RTT 分支现为死路保留）。
- **单次瞬态保持有界** `_wrap_bridge_transport_transient_hold`（`u0_http_bridge.py:4649-4693`）：
  - 成功：更新 `last_ok_rtt/last_ok_t`，`hold_used=False`；失败：仅在 `not hold_used && last_ok_t 存在 && now-last_ok_t <= hold_s` 时折算为一次 `ok=True`（复用上次 RTT）并置 `hold_used=True`；否则原样返回真实失败；连续失败从第 2 次起不再吸收；无先前成功或超窗不造 healthy。
  - `start_bridge_transport_sampler`（`:4720-4724`）：`hold_s = max(2*interval, interval+probe_timeout)+0.5s`；默认 1s interval + 1s timeout → 2.5s；仍为最多吸收 1 次失败（时间窗额外约束首例外）。
  - 线程仍 daemon/异常捕获/Event 停止不变；`healthz` 读面 `comm_healthz_block` 未改（纯缓存 + A2 断言），不因采样失败 5xx。
- **不判死**：`comm_health.py` 未改；`dead` 仍需 `death_evidence` 或 `peer_alive is False` + refusal>=3；采样器 refusal `peer_alive=None`；超时 `report_unobservable`。

### 2.2 独立执行测试

| 命令（cwd=`D:\eureka_agent`，`NO_PROXY=127.0.0.1,localhost`，`PYTHONDONTWRITEBYTECODE=1`，`-B -p no:cacheprovider`） | 结果 |
|---|---|
| `-m pytest modules/模块0_核适配层/test_bridge_kernel_transport_sampling.py -q` | **10 passed in 2.92s**（与报告一致） |
| `-m pytest test_bridge_p1_hardening.py test_bridge_kernel_transport_sampling.py test_m17_comm_healthz_block.py test_healthz_channel_truth.py test_comm_health.py test_comm_health_transport.py test_u0_module17_wiring.py test_w2_healthz_prewarm_decouple.py test_bridge_global_sse_tail.py -q` | **139 passed in 32.82s** |
| `-m pytest test_u0_http_bridge.py -q` | **79 passed in 59.03s** |

- 新测试核对：`test_business_http_4xx_5xx_do_not_pollute_transport_success_rate`（7×200+404+409+500 → `sample_count=10, success_rate=1.0, healthy, transport_health=normal`）；`test_single_transient_timeout_is_held_one_interval_but_sustained_failure_is_not`（ok→timeout 保持 healthy/normal→第二次 timeout 立即 unknown 非 dead）；`test_transient_hold_never_invents_health_without_prior_success_or_after_expiry`（无成功/超窗不造 healthy）均绿。

### 2.3 反例 / 新语义风险（独立评估）

1. **交替失败模式被永久吸收（新语义漏洞，建议知情/后续收敛）**：`_wrap` 每次成功都会 `hold_used=False`。若采样呈 `ok, timeout, ok, timeout, ...`（或 `ok, refused` 交替），则每一个失败都紧跟成功且间隔≈1 周期（<hold 2.5s）→ 全部被折算成 `ok`（复用旧 RTT）。结果：comm_health 只看到全成功，`success_rate=1.0`、`state=healthy`、`transport_health=normal` 永久成立，50% 真实探针失败被完全掩平（旧行为会因成功率 0.5 → `slow/reconnecting`）。这仍满足「至多吸收 1 次**连续**失败，不吞持续不可达」，但不是「失败占比不可掩」；属于新引入的语义折损。建议：后续可让 hold 合成样本仍计入 `last_rtt`/失败统计，或限制单位窗口 hold 次数；本轮按约定口径不改 comm_health，列为残余风险（不判 FAIL）。
2. **HTTP 5xx 全当传输 healthy（按报告口径，但需知其边界）**：若核进程存活但所有接口（含 `/healthz`）返回 500/503，采样器仍 `healthy`、`_request_json` 仍上报成功；`kernelChannel` 不因非 2xx 置 down（`mark_kernel_channel_up` 仅 2xx），故 `readiness` 可仍为 `ready`（报告 §6 已声明「ready 不代表业务读面全部可用」）。这是传输层 vs 应用层的合理取舍，不是传输假健康；但主机级存活探针无法识别「核应用层全 5xx」，列为已知语义边界。
3. **持续连接拒绝的降级延迟**：拒绝是带 RTT 的失败样本（非 unobservable），受 10s 成功率窗口与 hold 影响；单成功 + 连续拒绝时约 2–4 个周期仍可能 healthy，之后才 `slow/reconnecting`（不出现 `dead`/`disconnected_confirmed`，peer_alive 未知）。超时/网络错误路径则第二次失败即 `unknown`。属有界延迟，非无限吞没。
4. **单次 hold 复用旧 RTT**：保持的样本 `rtt_ms` 为上次成功值，`sampled_at_ms` 刷新为当前，年龄/成功率不含该次失败；与 §2.3-1 同源。对持续不可达无影响（第 2 次失败即真实上报）。

---

## 3. T2 返修复核

### 3.1 代码核查

- `cherry-studio-v1.9/src/renderer/src/pages/agents/hooks/useSessionStatusView.ts`（sha `10797930…`）：
  - 新增 `SYNTHETIC_COMM_REASON_MARKERS = ['unwired','no_sample_yet','no_transport_sample']`（`:319`）；`isSyntheticCommSignal`（`:330-336`）：`reason.toLowerCase()` 命中任一 marker **且** `sampled_at_ms`/`sampledAtMs` 缺失或 null；带数值 `sampled_at_ms` 不算占位（防真实 unknown/dead/healthy 误杀）。
  - `filterObservedCommChannels`（`:342-353`）：仅保留主通道（`cherry_to_bridge`/`bridge_to_kernel`）中非合成占位信号；无任何真实主通道 → `undefined`（未观测）。`hasObservedCommChannels` 复用之。
  - comm 分支（`:481-493`）：改用 `observedChannels = filterObservedCommChannels(channels)`，仅真实主通道聚合；纯 `unwired/no_sample_yet` 或空 channels 保留上一帧/初始 unobserved。
  - 真实 unknown（`no_success_in_window` 等无 marker）与 dead（`peer_absent_after_3_refusals` 等）不被过滤 → `observed=true`，经冻结映射 `unknown→abnormal`、`dead→disconnected_confirmed`，未被吞。
  - `hasObservedAxesTransport` 未变（合成 `no_transport_sample`/`channel_id=unknown` 无样本等仍被忽略；真实 axes 可覆盖）。
  - **sessionId 隔离**（`:371-380, 434-438, 524-529`）：state 改为 `{sessionId, snapshot}`；返回时若 `state.sessionId !== 当前 sessionId` 返回 `createInitialSessionStatusSnapshot()`（`transportObserved:false, lifecycle:'starting', transport:'abnormal'`）；`tick` 的 `setState` 以 `sameSession` 决定 base（`createInitial` 或 prev）并写回当前 `sessionId`；effect cleanup `cancelled=true` 阻止旧会话在途结果写回。
  - `transportObserved` 初值/`sameSnapshot`/模块12 透传（`AgentSessionMessages.tsx:1497`）保持首轮修复。
- 模块12 `src/domain/sessionStatusView.ts` / `SessionStatusStrip.tsx` sha 未变（本轮未再改）。
- cherry `out/` 未构建（仍 20:24–20:25）；模块12 `dist/index.js` 已重建（22:23:51，sha `1C53…`），UTF-8 字节检索含 `transportObserved` 与 `检测中` 均 True；cherry vite/vitest 仍 alias 模块12 `src`（既有口径）。

### 3.2 独立执行测试

| 命令 | 结果 |
|---|---|
| cherry renderer：`node node_modules/vitest/vitest.mjs run --project renderer useSessionStatusView.transportTruth.test.ts useSessionStatusView.anyaforger.test.ts useSessionStatusView.canonicalAxes.test.ts`（经 Python subprocess，cwd=cherry-studio-v1.9） | **3 files / 56 tests passed**（新 17 + 旧 39，与报告一致） |
| 模块12：`node node_modules/vitest/vitest.mjs run src/__tests__/sessionStatusView.transportObserved.test.tsx ...anyaforger... ...canonicalAxes... ...axes... ...sessionStatusStrip.axes.test.tsx`（5 files，cwd=模块12） | **5 files / 62 tests passed**（新 6 + 旧 56，与报告一致） |

### 3.3 反例 / 缺口

1. `isSyntheticCommSignal` 依赖 `reason` 文本标记 + 缺 `sampled_at_ms`。`transportHealthz.ts` 归一时剥离了 `sampled_at_ms`（只留 `state/reason`），因此凡真实信号的 `reason` 含 `unwired/no_sample_yet/no_transport_sample` 子串也会被误判为未观测；当前 comm_health 真实 reason 域（`ok` / `no_success_in_window` / `timeout:*` / `peer_absent_after_*_refusals` / `rtt=...` 等）不含这些子串，现状无冲突；若未来新增 reason 词需注意。
2. mixed 通道（真实 `cherry_to_bridge=healthy` + 合成 `bridge_to_kernel=unwired`）被过滤为仅 cherry → 聚合 `normal/observed=true`；即把「未接线的桥通道」当未观测而非异常，符合修法意图，但属有意的信息省略（tooltip 无提示桥通道尚未观测），可接受。
3. `hook` 的 `sessionId` 变化安全初值已由测试钉死；生产 `AgentChat.tsx:563 / :1409-1412` 的 key 重挂载仅报告声明，本次未读该文件（非必要，hook 自身已兜底）。
4. cherry 全量 20 条既有无关类型错误未复跑（报告已列，非本范围）。

---

## 4. T3 返修复核

### 4.1 代码核查

- `panelLayout.ts`（sha `47E132EA…`）：`RIGHT_COL_FLEX = {A:46,B:29,D:25}`（合计 100）；`PANEL_LAYOUT.brgRowPx = 26`（报告/代码一致；任务描述写 25 为笔误，实测为 **26**）；新增 `RIGHT_COL_BUDGET` 与 `rightColAreaHeightsPx()`：
  - `free = mainPx(394) - separators(2) = 392`；A=392*46/100=**180.32**；B=392*29/100=**113.68**；D=392*25/100=**98.00**。
  - 预算常量：padding 12、title 19、aStdRows 6、brgLines 25、bMinRows 4、dMinGridRows 3、dGridRowPx 18、minSlackPx 2。
- `BlackboxPanel.tsx`（sha `9337B524…`）：
  - BRG 活动窗行：容器 `height: L.brgRowPx (26)`；首行新增 `height: 13, lineHeight: '13px'`（`rowText` 11px 字号；marker/Mark/40px 名/label/stateNote 均在此行）；次行 `fontSize:10, lineHeight:'12px'`；**内部行高合计 13+12=25 ≤ 26**，`justifyContent:center`；无第三行/无额外 margin → 实际文字行高不溢出容器（前提：首行 `<span>` 继承 13px lineHeight、Mark 6px、marker 11px，均 ≤13；CSS 计算无 min-height 冲突）。
  - 非 BRG 行与 BRG UNKNOWN/FAILED/ABSENT 仍原单行 `rowText height 19` 渲染；`data-blackbox="panel"`/零定时器/无 transition 等纪律未变。
- `panelModel.ts` / `lexicon.ts` / `BlackboxChain.tsx` sha 未变（首轮已核：state/label/extras 原值、BRG 注记仅 ACTIVE/IDLE、UNKNOWN/FAILED 不美化、N1 契约未改）。
- dist：`dist/index.js` 260873B（22:23:02）UTF-8 检索含 `在位·空闲`/`在位·活跃`/`ACTIVE/IDLE 按近 10s`/`rightColAreaHeightsPx` 均 True；`dist/index.cjs` 175837B。

### 4.2 独立执行测试

| 命令（经模块10 `launcher.py`，cwd=`D:\eureka_agent`） | 结果 |
|---|---|
| `python modules/模块10_黑盒真相感知/launcher.py pnpm test` | **39 files / 464 tests passed（5.74s，与报告一致）** |

- 新增 5 条预算断言通过：手算基线 A171/B107/D85；A/B/D 实得 ≥ 必需 + 2px；BRG 行 25≤26 与组件源码 `height:13/lineHeight 13px/lineHeight 12px` 咬合。BRG 语义/契约测试（panelModel/lexicon/registry.contract/depDag）全绿。

### 4.3 反例 / 缺口

1. **纵向预算现为静态手算 + 源码字符串断言，非真实渲染测量**：
   - A：实得 180.32 ≥ 171，余 **9.32px**（比首轮 ~0px 明显改善；足以吸收 monospace 11px 真实行高 19px 假设的 ±几 px 偏差）。
   - B：实得 113.68 ≥ 107（12+19+4×19），余 **6.68px**，4 会话行完整；若 >4 行仍会 `overflow:hidden`（与旧版相同：旧 117.6 也仅容 4 行）。
   - D：实得 98.00 ≥ 85（12+19+3×18），余 **13px**；但 D 从旧 28%（109.76px，可容 3+1 行约 103px）收紧到 25%（98px），**只保证 3 网格行**。`orchestrator.ts:1667-1760` 实际产出 **15 个单元**（U0/U1/U2/U3/U6/U4/U5/U7/U5p/M8/M9/HSG/CUI，加若干 label/reason 文案），256px 内宽下若换行到 4 行（约 103px）将被 D 区 `overflow:hidden` 裁切。静态注释「11 格约 2 行/保守 3 行」与实际 15 格 + 文案宽度存在低估风险；**需 live/像素活测确认 D 区末行模块格可见**（尤其 UNKNOWN/ABSENT 带 reasonLabel 的宽单元）。
2. BRG 两行 26px 本身不溢出（25≤26，且逐行显式 lineHeight）；但浏览器对 `ui-monospace` 回退字体的字形高度若超过 11px（不可能超过显式 13px line box 除非 CSS min-height），按 CSS 规范不会；仍建议像素目检首行 `◆ 桥 ■ IDLE · 在位·空闲` 与次行 `channel up · checked Ns · Xms` 不互相挤压。
3. 未做 cherry build/reload、无组件渲染测试（报告已列）；live 像素 **UNDECIDABLE**。

---

## 5. T4 P1 复核

### 5.1 `/healthz.readiness`（add-only 纯缓存）

- 代码：`u0_http_bridge.py:4825-4957` 常量/`_readiness_number`/`build_readiness_block`；`_handle_healthz_impl` 在 payload 全部组装后于 `:11296-11308` 调 `build_readiness_block(payload, now_ms)` 写入 `payload["readiness"]`，异常则写 `{ready:false, state:'degraded', reasons:['readiness_error:<Type>'], ...}`，随后 `_send_success`（200）；外层 `_handle_healthz` 仍兜底 200。
- **纯缓存读**：`build_readiness_block` 只读 `payload` 的 `kernelChannel/kernelChannelSource/comm.channels.bridge_to_kernel/build/bridgeCounters`（`:4867-4927`），无网络/无 `comm_health.collect_once`/无锁等待；`healthz` 原 `comm_healthz_block` 仍纯缓存；测试 patch `collect_once` 抛错仍通过。
- 阈值/状态逻辑（`:4885-4935`）：
  - `kernelChannel=down` → unready `kernel_channel_down`；`unknown` 时若有 `comm.state=healthy` 且 `sampled_at_ms` 为数值 → 视为可用（空闲 60s stale→unknown 不误判），否则按 `kernelChannelSource` 含 `stale` 归 `kernel_channel_stale`，其余 `kernel_channel_unavailable`；`comm.state=dead` → unready `comm_bridge_to_kernel_dead`。
  - loop lag p95 ≥1000 unready / ≥200 degraded；queueDepth ≥32 unready / ≥8 degraded；worker/sse busy>=cap（cap>0）degraded；`build.stale=true` degraded。任一 unready→unready，否则 degraded，否则 ready；reasons 去重保序（`dict.fromkeys`）。
  - 反例核对：`kernelChannel=up` + `comm=unknown`（未接线）→ readiness `ready`（kernelChannel 为 up 证据；合理）；`kernelChannel=unknown` + `comm=healthy` 且有 `sampled_at_ms` → ready；`unknown` + 合成 `unwired/sampled=null` → unready；`dead` → unready；`up`+`dead` → unready。无「unknown + 假 healthy」路径。
  - 边缘：`comm.state=healthy` 但 `sampled_at_ms` 数值已陈旧时，`comm_health` 自身在 5s 后已把 state 降为 `unknown`，不会 trusting stale healthy；`sampled_at_ms=inf` 时 `int()` 会在 builder 抛异常 → 外层降级 degraded（healthz 200），非 silent ready。
  - 已知语义边界：`ready` 仅代表核通道可达+桥/队列/池/build 未越阈；核应用层全 5xx 不触发 unready（见 §2.3-2）。
- 健康字段未破坏：原字段原样保留；`readiness` 为新增字段；`test_u0_blackbox.py` 只在 healthz add-only 白名单登记 `readiness` 一行（`:183-185`），属合理 add-only 白名单更新；独立跑 `test_u0_blackbox.py` 16 passed + 1 既有失败（见下）。
- 纯缓存/降级/阈值测试：`test_bridge_p1_hardening.py` 16 例全部通过（含 happy、lag 两级、idle unknown+comm healthy ready、unknown 无 healthy unready、down、stale 两级、worker/sse 饱和、queue 两级、build stale、异常 degraded 仍 200、builder 纯缓存）。

### 5.2 prewarm 时间字段 / 有界重试

- `u0_kernel_adapter.py:1501-1563` `prewarm_healthz_block()`：add-only 输出 `captured_at_ms/started_at_ms/finished_at_ms/age_ms/stale_after_ms/stale`；`stale` 仅 `status=="incomplete"` 且 age>阈值（默认 30000ms，env `EUREKA_PREWARM_STALE_AFTER_MS`）为 True；旧键 `status/complete/incomplete/prewarm_incomplete/elapsed_ms/profiles/errors` 全保留（异常分支同样带时间字段，`:1520-1525`）。`age_ms` 取 `finished_at_ms` 优先，否则 `started_at_ms`；无时间戳为 null。
- `prewarm()`（`:1411-1485`）：仅 `warming/complete` 直接返回；`incomplete/disabled/idle` 可重入；重入时重置 sampling `started_at_ms/finished_at_ms/errors/profiles`；成功转 `complete`；完成后再调不重复构造（测试断言第二次调用无新增 client 构造）。幂等/可重试语义正确。
- 桥 `_prewarm_shared_client`（`u0_http_bridge.py:13395-13463`）：`max_attempts=4`、指数退避基数 1s 指数、单次封顶 8s、total 30s；`complete/disabled` 即 return；重试完成记 INFO，耗尽/异常仅 WARNING；仍由 run_bridge 单个 daemon 线程 `eureka-bridge-prewarm` 执行（`:13891-13892`），不新建线程；healthz 不等待 prewarm（`:11272-11281` 只读 `prewarm_healthz_block` 快照），`wait_prewarm_ready` 未被接入 healthz；不阻塞请求线程。
- 边界/反例：
  1. `total` 封顶是「发起下一次尝试前」检查（`:13447-13450`），最后一次正在执行的 `prewarm()` 可超出 30s（受其内部 HTTP 超时/构造耗时与最多 4 次限制），故总时长是软上限而非硬墙；因 daemon 且不阻塞 healthz，列残余而非 FAIL。
  2. 若 `prewarm()` 在 `try/finally` 之前极端异常（如 `_prewarm_now_ms` 失败）可能停留 `warming`，后续重试因 `warming` 直接返回；概率极低，不影响本结论，记录边界。
  3. 重试总时长 30s 后仍 `incomplete` 时快照会随时间变 `stale=true` + `age_ms` 增长（不再无限被误读为正在失败）；符合报告口径。

### 5.3 SSE 共享扇出（项 3）

- `fix_t4_report.md` §4 为阻断分析（未改 SSE 代码）。本轮未发现 SSE 新改迹象（改动集中在采样器/readiness/prewarm 区段）；`test_bridge_global_sse_tail.py` 随 139 组通过。**共享扇出未实现 = 残余风险（结构性 N 下游×N 上游、核 SSE 容量放大），不计 PASS**；是否另开波次由主线程/人类裁决。

### 5.4 独立执行测试（T4 相关）

| 命令 | 结果 |
|---|---|
| 139 组合（含 `test_bridge_p1_hardening.py` 16 + `test_bridge_kernel_transport_sampling.py` 10 + m17/healthz/comm/wiring/prewarm_decouple/sse_tail） | **139 passed in 32.82s** |
| `test_u0_http_bridge.py`（`NO_PROXY=127.0.0.1,localhost`） | **79 passed in 59.03s** |
| `test_u0_blackbox.py` | **16 passed, 1 failed**；唯一失败 `TestRouteFreeze::test_no_stat_mtime_anywhere_in_bridge_source`：命中 `u0_http_bridge.py:5162` 既有 `_bridge_module_snapshot()` 内 `os.stat(path)`（与本次 readiness/T1/T4 新增区段无关；无改前基线可独立证「预存」，但命中代码非本批新增）。`readiness` 白名单一行已于 `:183-185` 正确登记（否则应为另一条未登记字段红）。 |

- 说明：`fix_t4_report.md` 另提到的 `test_f702_yellow_bridge_semantics.py` 1 失败本轮未复跑（非本次清单要求），列为未复核项。

---

## 6. 集成前确认清单（主线程 build/reload 后必验）

### 6.1 当前 live 只读基线（未 reload；本轮实测）

- 进程未动（未重启/未按名杀）；只读 `GET http://127.0.0.1:8770/healthz` → **200**，顶层键**无 `readiness`**（旧桥代码），`comm.channels.bridge_to_kernel = {state:"unknown", reason:"kernel_channel:up;unwired", sampled_at_ms:null}`、`comm.transport_health = abnormal/no_transport_sample`；`prewarm` 为旧形状（无 `captured_at_ms/age_ms/stale`，`status:"incomplete"`）。→ 新旧代码 live 生效均 **UNDECIDABLE（待统一 reload）**。
- 只读核 `/healthz`：`GET http://127.0.0.1:23336/healthz` → 200 JSON 对象；`/api/blackbox/units` 200 `{data:{units:[U0,U1,U2]}}`；`/api/blackbox/pending` 200。
- cherry `out/` 仍 20:24/20:25；模块10 `dist/` 22:23 新、模块12 `dist/` 22:23 新；cherry alias 指向模块10 dist、模块12 src。

### 6.2 主线程按序确认

1. **桥 reload（共享面，按 `AGENTS.md §4.15` 协同）**：
   - `GET /healthz` 200 且含 `readiness`；`comm.channels.bridge_to_kernel.state=="healthy"`、`reason=="ok"`、`sampled_at_ms` 为数值；`comm.transport_health.state=="normal"` 且 `channels.bridge_to_kernel=="normal"`（连续观察 ≥3s，确认非合成、非单次 hold）。
   - `readiness.state=="ready"`、`ready==true`、`reasons==[]`、`thresholdVersion=="bridge-readiness/1"`；`signals` 中 `commBridgeToKernelHealthySample==true`（若空闲导致 `kernelChannel=="unknown"` 也应 ready）；若核不可达/未接线，应如实 `unready` + `kernel_channel_unavailable/kernel_channel_stale/comm_bridge_to_kernel_dead` 之一（healthz 仍 200）。
   - `prewarm` 字段含 `captured_at_ms/started_at_ms/finished_at_ms/age_ms/stale_after_ms/stale`，旧键仍在；启动窗口后应为 `status=="complete", complete==true, stale==false`（若 30s 后仍 incomplete，则 `stale` 随 age 变 true）；`healthz` 不因 prewarm 阻塞/5xx。
   - 持续观察 10–20s：不应出现每 1s 级 `unknown→abnormal` 脉冲或频繁 `slow/reconnecting`（残余风险 §2.3-1/3 的 live 表现）。
2. **cherry renderer 重建 + reload**（吸收： cherry hook/AgentSessionMessages + 模块10 新 dist + 模块12 src 新代码；模块12 dist 已重建可选）：
   - 会话状态条应显示「传输：连接正常」（`data-transport="normal"`, `data-transport-observed="true"`），即使核 `/state.axes.transport_health.reason=="no_transport_sample"` / `state=="abnormal"`、`axes.transport=="abnormal"`（T2 应忽略合成 axes，由 comm healthy 决定）。
   - 首屏/桥未就绪/读失败时应显示「传输：检测中…」、`data-transport="pending"`、`data-transport-observed="false"`，不出现「连接异常/连接正常」；若 `reason` 为 `unwired/no_sample_yet/no_transport_sample`（无 `sampled_at_ms`）仍视为未观测，不显示异常。
   - 真实 comm `state=unknown`（带样本、非占位）→「连接异常」；`dead` →「确认断开」（确认未被吞）。
   - 切换会话（sessionId 变化）立即回到未观测初值，无上一会话「连接正常」残留。
3. **blackbox 呈现（模块10 新 dist 生效）**：
   - BRG=IDLE 首行 `◆ 桥（BRG） ■ IDLE · 在位·空闲`（ACTIVE 为「在位·活跃」），次行在 272px 内可见 `channel up · checked Ns · Xms`；完整 extras/活动窗说明可在 hover tooltip 查看；`state` 仍 IDLE、`label` 仍 IDLE（底层语义未改）。
   - 实测像素/截图检查：A 区末行链线「─ 脉距 PULSE AGE → continuous」完整可见（预算余 9.32px）；B 区至少 4 行会话完整（余 6.68px）；**D 区 15 个模块格**（尤其 UNKNOWN/ABSENT 带 reasonLabel）是否在 3 行内显示不被 `overflow:hidden` 裁切（余 13px 但容量由 4 行降为 3 行，风险最高）。
   - BRG 两行内部 13+12=25 ≤ 26px，观察首行/次行无挤压、无重叠。
4. **仍保留的残余/非 blocker（主线程知情）**：
   - T1 hold 对交替 `ok/fail` 模式可永久掩平为 healthy（§2.3-1）；HTTP 5xx 全判传输 healthy（§2.3-2）；建议 live 观察 runtime `rtt_ms/success_rate/reason`，必要时后续收敛 hold 策略（本轮不改 comm_health 契约）。
   - T4 prewarm total 30s 为软上限（§5.2-1）。
   - SSE 全局共享扇出未做（结构性风险保留，需另波次/裁决）。
   - `test_u0_blackbox.py` 既有 `os.stat` 路由冻结失败与 `test_f702` 1 项（未复跑）为既有测试债，另案处理。
   - 模块12 `dist/` 已重建但 cherry 仍用 src alias；打包/发布需确认 dist 版本同步。

---

## 7. 复核执行环境与命令摘要

- 全程只读业务/锚点；仅写本报告。测试全程 `PYTHONDONTWRITEBYTECODE=1`、`-B`、`-p no:cacheprovider`；Python=`D:\miniconda3\python.exe`；node 经 Python `subprocess.run`；网络测试 `NO_PROXY=127.0.0.1,localhost`；单轮均 <5min（最长为 `test_u0_http_bridge.py` 59.03s）。
- 独立执行结果汇总：T1 新测 10 passed；组合回归 139 passed；`test_u0_http_bridge` 79 passed；`test_u0_blackbox` 16 passed/1 预存失败；模块10 39 files/464 tests passed；模块12 5 files/62 tests passed；cherry hooks 3 files/56 tests passed。
- 未重启/未杀任何进程、未改 live 栈；未做 cherry build/reload、未做像素活测（按契约留给主线程/D3）。
