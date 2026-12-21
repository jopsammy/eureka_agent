# f37 · W3 独立复验（W2 之后）· `w3_probe_ui`

> 【强制召回块】本节点已逐字召回 `G0-zero-mask-meta-discipline-ritual`（Zero/lelouch）；本文件继续向下传递该召回块，未召回不得执行。
>
> 日期：2026-11-19（UTC 10:31–10:52）｜角色：lelouch/Zero 下的 **W3 独立复验叶**
> 结论：**W2 未发现产品回归；probe_v3 重跑 467/0 PASS；UI 三态在命名桥 8781 的健康窗内 3/3 PASS（含 red-first 3/3）**。
> 复验性质：只读产品/测试；未改代码、未改测试、未改 H14/public/current-note/f37 四锚；未启动/停止 8781、R17 dev、Cherry；未写 `ui/data/real_snapshot.json`；未发起 refresh POST。

---

## 1. 前置配置门与环境漂移（必读）

| 项 | 事实 | 证据 |
|---|---|---|
| 任务起点 8781 | `GET /api/hsg/snapshot` → 200 / `hsg-snapshot/v1` / `anchors=0` / `confirmed_empty=true` / `relations.state=none`（10:31Z，W3 自己复算，非沿用 W2 结论） | 本报告 §3 前的只读 GET |
| 10:36–10:48 窗口 | 8781 无监听、连接被拒；期间只能跑静态与 503 分支 | `mdlt_green_8781` / `…_v2` 失败现场（器械错误与 BLOCKED 分别落盘） |
| 10:48:32 重启 | 8781 出现新 bridge 进程（PID 15920，`EurekaU0Bridge/1.0`，`kernelChannel=up`） | `GET /healthz` 200 |
| 10:50 瞬时 503 | 8781 返回 `503 {"code":"madoka_inactive"}`（启动/模式窗） | `mdlt_green_8781_v3` 的 `bridge_get` |
| 10:51 健康窗 | 8781 恢复 200 / 空 / `confirmed_empty=true` | `mdlt_green_8781_v4` / `mdlt_red_8781_v4` |

- 上述启停**不是我做的**：W3 对 8781 只做只读 GET，未启停、未翻模式。桥是共享资源，属外部状态变化。
- 命名桥 8781 的健康窗内已完成全量三态复验（§5）；漂移窗口的 BLOCKED 现场按四值原则保留，不改写成产品红/绿。
- 旁证：当前 `runtime_ports_dev-59.json` 的权威 bridge = **8770**（dev-59，实际 LISTEN owner 一致，eureka 态、200/空）。W3 另用它做了一次**第二座真实桥**的补充复验（§5.4），不替代 8781 的结论。

---

## 2. F40 唯一入口执行台账

全部正式执行经 `test_reports/_harness/test_entry_adapter.py`；证据根 = 本目录。probe 用
`--case-timeout-s 120 --whole-timeout-s 300`（300 需审批，已带 `--approved-overrun --approval-ref f37/w3-independent-verification-8779-probe`）；其余 120/120。所有 case `avail≥6144MB`。

| 目的 | F40 run_id | 结果 | 墙(实际) | 证据目录 |
|---|---|---|---|---|
| probe_v3（W2 之后重跑） | `20261119T103501Z_1008` | **PASS 1/1** exit 0 | 51.54s / 300s | `probe_v3_after_w2/` |
| W2 UI states 绿色复跑 | `20261119T103614Z_3656` | **PASS 1/1** exit 0 | 4.68s / 120s | `w2_ui_states_green/` |
| W2 serve proxy 绿色复跑 | `20261119T103625Z_15948` | **PASS 1/1** exit 0 | 3.13s / 120s | `w2_proxy_green/` |
| **MDLT 三态（命名 8781）** | `20261119T105125Z_27764` | **PASS 1/1** exit 0 | 12.53s / 120s | `mdlt_green_8781_v4/` |
| **MDLT red-first（命名 8781）** | `20261119T105146Z_13968` | **PASS 1/1** exit 0 | 12.57s / 120s | `mdlt_red_8781_v4/` |
| 补充：第二座真实桥 8770（green） | `20261119T104941Z_27004` | PASS 1/1 exit 0 | 12.43s | `mdlt_green_8770_v2/` |
| 补充：第二座真实桥 8770（red） | `20261119T105001Z_26100` | PASS 1/1 exit 0 | 12.50s | `mdlt_red_8770_v3/` |
| 漂移窗现场（8781 503 madoka_inactive） | `20261119T105020Z_14040` | 脚本四值 = **BLOCKED**（适配器按子进程 exit 4 记 FAIL） | 11.86s | `mdlt_green_8781_v3/` |
| 器械缺陷现场（保留，不静默） | `20261119T103830Z_22852`、`20261119T104000Z_2900`、`20261119T104512Z_14492`、`20261119T104725Z_472`、`20261119T104816Z_19020` | 见 §7 | — | `mdlt_green/`、`mdlt_green2/`、`mdlt_red_8770/`、`mdlt_green_8781/`、`mdlt_green_8781_v2/` |

---

## 3. probe_v3（W2 之后重跑，非沿用旧 PASS）

- 入口：`run_probe_with_8779.py`（W3 写的 **harness**：只负责自起 8779 `serve.py` 与透传退出码；探针本体 `probe_v3.py` 未改）。
- 结果（`probe_v3_after_w2/result.json`）：

| 项 | 值 |
|---|---|
| status | **PASS** |
| checks | **467** |
| failed | **0** |
| red-first | **33/33 ok**（`RED-R1…R27` 等；含 `RED-R1.trajectory_absent`、`RED-R2.single_ring`，以及折叠/筛选/卷宗/关系/演示等反事实） |
| 耗时 | probe 46.0s；F40 case 51.54s |
| preflight | `base_url=http://127.0.0.1:8779/`；`http=200`；`snapshot_sha256=7cc6824b…38d45d`；`dist_sha256=94140073…3e48de4`；`playwright_chromium=ok` |
| expected | `total=44`（B1 v2：44 members / demo 10 口径沿用） |

- 器械自检（launcher stdout）：`port_free_before=1`（8779 事前空闲）→ `serve_pid=23472` → `port_ready=1` → `port_free_after=1`。8779 是 W3 自起实例，`finally` 只回收自身 PID。
- 旧证据 `constellation_v3/evidence/rebaseline_b1`（W2 前 PASS）**未被用作本轮结论**。

---

## 4. W2 套件独立复跑（新证据，不用 W2 旧证据当结论）

### 4.1 UI states（`w2_ui_states_green`，4/4）

| 场景 | 关键读回 | 判定 |
|---|---|---|
| `ui.static_default` | claims=44，sourceMode=static，`badgeHidden=true`，badgeText="" | PASS |
| `ui.prokaryon_empty` | claims=0，sourceMode=prokaryon，`badgeHidden=false`，badgeText 含“生产 snapshot 确认空（0）”，emptyText 同文案，demoText 不含“样例” | PASS |
| `ui.prokaryon_503` | claims=44，sourceMode=static-fallback，badgeText 含 `503`、`static fallback`、`非 live`，不含“确认空” | PASS |
| `ui.prokaryon_network` | claims=44，sourceMode=static-fallback，badgeText 含 `Failed to fetch`、`static fallback`，不含“确认空” | PASS |

`VERDICT GREEN_OK (green, 4.255s)`。注意：该套件在 **8782** 自起 serve.py，并对 `/api/hsg/snapshot` 做浏览器 route mock；它不触碰 8779/8781。

### 4.2 serve proxy（`w2_proxy_green`，5/5）

`test_200_confirmed_empty_passthrough` / `test_503_upstream_passes_through` / `test_network_failure_is_explicit_502` / `test_entry_redirect_keeps_source_query` / `test_static_default_unchanged` 全 `ok`，`VERDICT GREEN_OK (green, 5 tests, 2.596s)`。默认静态仍是 44-claim 的 `hsg-real-snapshot/v2`，`SNAPSHOT` 常量与 `/api/hsg/snapshot` 并存（add-only）。

---

## 5. 独立 UI MDLT（只读，F40，真实 serve 代理）

脚本：`mdlt_ui_source.py`（本目录）。它自起 **8779**（真实上游）与 **8783**（仅 503 分支的假上游，进程内 HTTP server），真实 Chromium headless，**不做任何浏览器 route mock**；只回收自身 8779/8783 PID 与 browser。
代码级墙：page 10s / step 30s / whole 110s；F40 外层 120/120。

### 5.1 三态（命名桥 8781，健康窗 `mdlt_green_8781_v4`）

| 状态 | URL | 读回（锚点/网络） | 判定 |
|---|---|---|---|
| 默认静态 | `http://127.0.0.1:8779/` | claims=44，sourceMode=static，`badgeHidden=true`，badgeText=""；**无** `/api/hsg/snapshot` 请求 | **PASS** |
| live 空 | `http://127.0.0.1:8779/?source=prokaryon` | claims=0，sourceMode=prokaryon，`badgeHidden=false`，badgeText 含“生产 snapshot 确认空（0）”，emptyText 含“确认空（0）” | **PASS** |
| live 503→fallback | `http://127.0.0.1:8783/?source=prokaryon`（serve→假上游 503） | claims=44，sourceMode=static-fallback，badgeText 含 `HTTP 503`、`static fallback`、`非 live`，不含“确认空” | **PASS** |

- live 空态的网络观测（DOM 之外的第二证据）：页面真实发出 `GET http://127.0.0.1:8779/api/hsg/snapshot`，响应 **200**；8779 代理直读同为 200 / `hsg-snapshot/v1` / `anchors=0` / `confirmed_empty=true`。
- 503 态的网络观测：页面真实发出 `GET http://127.0.0.1:8783/api/hsg/snapshot`，响应 **503**（`hsg_snapshot_unavailable`），UI 显式回退静态 B1。

### 5.2 red-first（`mdlt_red_8781_v4`）

三态逐态断言**反向期望**，全部抛 `AssertionError`：`ui.static_default=RED`、`ui.prokaryon_empty=RED`、`ui.prokaryon_503=RED` → `RED_PROOF_OK`。器械自检项（观测动作是否发生）**不随 red 翻转**，仍全部成立。

### 5.3 旁证：第二座真实桥 8770（`mdlt_green_8770_v2` / `mdlt_red_8770_v3`）

`runtime_ports_dev-59.json` + 实际 LISTEN owner（PID 23188）为准的真实桥，eureka 态、200/空。同脚本 `--bridge-url http://127.0.0.1:8770`：green 3/3 PASS，red 3/3 `RED_PROOF_OK`。说明同一 W2 产品路径在另一座真实桥上同样成立。

### 5.4 四值口径

- 三态在命名桥 8781 上：`PASS`。
- 漂移窗口 `mdlt_green_8781_v3`：8781 可达但返回 503 `madoka_inactive` → live 空态 `BLOCKED`（静态与 503 分支仍 PASS）。该窗口**不是**产品 FAIL，也未被写成绿。

---

## 6. 器械自检（观测动作发生性断言）

| 观测类型 | 自检项 | 结果 |
|---|---|---|
| DOM 锚点 | `#app` / `#map` 存在；静态与 503 态 `#map .claim` 命中 >0（44）；live 空态按设计 0 claims，改由网络观测作仪器 | PASS |
| sourceBadge | `#sourceBadge` 元素命中（`badgePresent=true`），三态 `data-source-mode` 与 hidden 状态符合 | PASS |
| bridge GET | 直读 8781（与 8770）有真实响应：200 / `hsg-snapshot/v1` / `anchors=0` / `confirmed_empty=true` / `relations=none` | PASS |
| 代理 GET | 8779 `/api/hsg/snapshot` 独立直读 200 / v1 / 空 / confirmed_empty | PASS |
| 自起实例 | 8779/8783 `port_free_before=true`，记录 `serve_pid`，`port_free_after=true`（未留活实例） | PASS |
| 注入发生 | live 态真实 `request` + `response 200`；503 态真实 `request` + `response 503`（非浏览器 mock） | PASS |

> 0 命中未被报成产品红：live 空态 0 claims 是业务结果，仪器由「真实请求 + 200 + 代理直读」承担。

---

## 7. 器械缺陷与修正（D-T1/D-T2，保留现场，不当产品红）

复验过程中发现并修正了 **3 处 W3 新写 harness 的缺陷**（均在 `mdlt_ui_source.py`，不涉及产品/W2 代码）：

1. **同名函数覆盖（D-T2）**：HTTP 探测与页面就绪探测都叫 `_wait_ready`，后者覆盖前者 → `'str' object has no attribute 'wait_for_function'`。已拆为 `_wait_http` / `_wait_page_ready`。现场：`mdlt_green/`、`mdlt_green2/`（`ERROR`，未据此报产品结论）。
2. **URLError 未捕获（D-T2）**：`_http_json` 只捕 `HTTPError`，桥不可达时 `URLError` 逃逸 → `ERROR` 而非 `BLOCKED`。已改为 `http.client` 直连，返回 `(status, body)`，网络失败记 `error=unreachable`。现场：`mdlt_green_8781/`。
3. **red 期望计数错误（D-T1）**：red 模式把空态排除出 product 却仍按 3 计，导致「3/3 都 RED」被误判 `RED_PROOF_FAILED`。已改为「实时桥可用则 3、不可用则 2」。现场：`mdlt_red_8770/`（脚本判 `RED_PROOF_FAILED`，同时其三态实际均已抛 `AssertionError`）。

上述现场全部保留；对应重跑见 §2 的 v2/v3/v4。修正后 `py_compile` 通过。

---

## 8. 判据核对 / 是否回归 / 残余

| 判据 | 结果 |
|---|---|
| probe_v3 为 W2 后新跑，≥467 checks / 0 failed | **通过**：467/0，run `20261119T103501Z_1008` |
| 红先证为新行为仍可红 | **通过**：probe red-first 33/33；UI red-first 3/3 |
| 默认静态 44 + sourceBadge 隐藏 | **通过**（MDLT 8781 + 8770；W2 UI 4/4） |
| live 空 0 + 确认空 | **通过**（命名 8781 健康窗；网络 200 真实观测） |
| live 503 可见 fallback / 非 live | **通过**（serve 代理 503 分支） |
| 三态任一假绿 | **未发现假绿** |
| W2 是否回归 | **否**（未发现产品回归） |

**残余（不静默）**

1. **真实 live 非空态未取证**：两座桥当前 `anchors=0 / confirmed_empty=true`；非空 anchors/relations 路径仍只由 W2 adapter/UI mock 覆盖。
2. **Cherry live 未测**：未启动 Cherry，未做 iframe + IDE jump 的 live 回读（沿用 W2 的未闭合项）。
3. **8781 桥稳定性**：本轮观测到 10:36–10:48 停摆、10:48:32 重启、10:50 瞬时 503 `madoka_inactive`、10:51 恢复。非 W2 引入、非 W3 启停；但说明「命名端口＝事实」不成立，复验必须按运行期权威口与主人核对（本次已按此处理）。
4. **probe_v3 的 live refresh 分支**仍是 idle 观测 + 路由 mock 404（不 POST），与原设计一致。
5. **503 分支来源**：MDLT 第三态用进程内假上游（任务允许的 proxy 503 分支）；真实 8781 的 503 窗口独立观测到但未用作 fallback oracle。

---

## 9. 边界合规与回滚

- 写面：仅 `test_reports/f37/hsg/verification/w3_probe_ui/**`（含 F40 证据）与临时文件；未写产品、测试、H14、public、current-note、f37 四锚、`.anchors`、`ui/data/real_snapshot.json`。
- 未改 `probe_v3.py`、W2 测试脚本、`serve.py`、前端源码与 dist。
- 对 8781 / 8770 仅只读 GET；未启停 8781、dev、Cherry；未发 refresh POST。
- 进程：8779/8783 均为自起自收；`port_free_after` 全 true；F40 `orphans.json` 无本套件残留。
- 回滚：删除本目录即回滚（无产品副作用）。

---

## 10. 复算入口

```text
# probe_v3（W3 harness 自起 8779）
python test_reports/_harness/test_entry_adapter.py \
  --script test_reports/f37/hsg/verification/w3_probe_ui/run_probe_with_8779.py \
  --script-arg --evidence-dir --script-arg test_reports/f37/hsg/verification/w3_probe_ui/probe_v3_after_w2 \
  --case-timeout-s 120 --whole-timeout-s 300 --approved-overrun \
  --approval-ref f37/w3-independent-verification-8779-probe \
  --evidence-dir test_reports/f37/hsg/verification/w3_probe_ui/probe_v3_after_w2 --cwd d:/eureka_agent

# W2 套件
python test_reports/_harness/test_entry_adapter.py \
  --script test_reports/f37/hsg/full_authorization/w2/test_w2_ui_states.py \
  --script-arg --mode --script-arg green --case-timeout-s 120 --whole-timeout-s 120 \
  --evidence-dir test_reports/f37/hsg/verification/w3_probe_ui/w2_ui_states_green --cwd d:/eureka_agent
python test_reports/_harness/test_entry_adapter.py \
  --script test_reports/f37/hsg/full_authorization/w2/test_w2_serve_proxy.py \
  --script-arg --mode --script-arg green --case-timeout-s 120 --whole-timeout-s 120 \
  --evidence-dir test_reports/f37/hsg/verification/w3_probe_ui/w2_proxy_green --cwd d:/eureka_agent

# MDLT 三态（green / red，桥口按运行期权威口选择）
python test_reports/_harness/test_entry_adapter.py \
  --script test_reports/f37/hsg/verification/w3_probe_ui/mdlt_ui_source.py \
  --script-arg --mode --script-arg green --script-arg --evidence \
  --script-arg test_reports/f37/hsg/verification/w3_probe_ui/mdlt_green_8781_v4 \
  --script-arg --bridge-url --script-arg http://127.0.0.1:8781 \
  --case-timeout-s 120 --whole-timeout-s 120 \
  --evidence-dir test_reports/f37/hsg/verification/w3_probe_ui/mdlt_green_8781_v4 --cwd d:/eureka_agent
```
