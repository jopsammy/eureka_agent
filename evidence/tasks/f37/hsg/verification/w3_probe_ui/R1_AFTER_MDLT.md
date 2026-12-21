# f37 · B1.1 R1 修复后 · W3 独立 UI MDLT（只读）

> 【强制召回块】本节点已逐字召回 `G0-zero-mask-meta-discipline-ritual`（Zero/lelouch）；本文件继续向下传递该召回块，未召回不得执行。
>
> 日期：2026-11-19（UTC 11:52–11:55）｜角色：lelouch/Zero 下的 **W3 独立复验叶（续接）**
> 结论：**MDLT 通过**——默认静态 44（root `6db48b4e…`）+ live 空 0（`确认空（0）`）+ 502 回退 44（`static fallback` / `非 live` / `HTTP 502`）三态在 8781 健康窗内 3/3 PASS，红先证 3/3。
> **同时记录 R3 的 8781 抖动复现**：同一桥在 11:52–11:54Z 于 200 与 `503 madoka_inactive` 间翻转；抖动窗的 live 空态按 **BLOCKED** 保留现场，未伪造。
> 只读复验：未改产品/测试，未启停 8781/R17/Cherry，未 POST refresh，未写 `ui/data/real_snapshot.json`。

---

## 1. F40 执行台账

唯一入口 `test_reports/_harness/test_entry_adapter.py`；脚本 `mdlt_r1_after.py`（本目录，新建；不改既有 `mdlt_ui_source.py` 与产品/测试）。
墙：page 10s / step 30s / whole 110s；F40 `--case-timeout-s 120 --whole-timeout-s 300 --approved-overrun --approval-ref f37/w3-r1-after-mdlt`。

| 目的 | F40 run_id | 结果 | 墙(实际) | 证据 |
|---|---|---|---|---|
| **三态 green（8781 健康窗）** | `20261119T115216Z_22620` | **PASS** 1/1，三态 3/3 | 13.99s / 120s | `r1_after_green/` |
| **红先证 red（8781 健康窗）** | `20261119T115416Z_10520` | **RED_PROOF_OK**，三态 3/3 RED | 13.93s | `r1_after_red_healthy/` |
| 抖动窗 green（8781→503） | `20261119T115337Z_8432` | 脚本四值 = **BLOCKED**（默认+502 PASS；live BLOCKED） | 13.43s | `r1_after_green_jitter/` |
| 抖动窗 red（8781→503） | `20261119T115239Z_26844` | **RED_PROOF_OK** 2/2（live BLOCKED） | 13.40s | `r1_after_red/` |

> 抖动窗两次运行中，适配器按子进程 exit 4 记 `FAIL(nonzero_exit:4)`；脚本四值与 `summary_*.json` 记 `BLOCKED`（§4）。

---

## 2. 三态读回（`r1_after_green`，真实 serve 代理、无浏览器 route mock）

| 状态 | 入口 | 读回 | 判定 |
|---|---|---|---|
| 默认静态 | `http://127.0.0.1:8779/` | 主文档 **200**；claims=**44**；`sourceMode=static`；`#sourceBadge` **hidden=true**、文本空；真实请求 `…/ui/data/real_snapshot.json` → **200** | **PASS** |
| live 空 | `http://127.0.0.1:8779/?source=prokaryon` | 主文档 **200**；claims=**0**；`sourceMode=prokaryon`；badge 可见且 `data-source-mode=prokaryon`；badgeText `生产 snapshot 确认空（0） · as-of 11-19 19:52`；emptyText `生产 snapshot 确认空（0）`；真实请求 `/api/hsg/snapshot` → **200** | **PASS** |
| 502 回退 | `http://127.0.0.1:8783/?source=prokaryon`（8783 serve → 死端 `127.0.0.1:18799`） | 主文档 **200**；claims=**44**；`sourceMode=static-fallback`；badgeText `生产 snapshot 不可用：生产 snapshot HTTP 502 · 已回退静态 B1（static fallback，非 live；as-of 2026-11-19T11:36:31Z）`；真实请求 `/api/hsg/snapshot` → **502**，静态 `real_snapshot.json` → **200** | **PASS** |

- 「503/网络失败」按任务允许用**真实 serve 代理指向死端**：`serve.py --bridge-url http://127.0.0.1:18799` → 上游不可达 → 代理显式 **502 `bridge_unreachable`** → UI 显式回退，未冒充 live。
- 页面主文档均为 **200**（`page.goto` 最终响应），三条页面锚点 `#app` / `#map` / `#sourceBadge` 全部命中。

---

## 3. Snapshot 前置（B1.1 R1 后）

| 项 | 值 |
|---|---|
| 本地文件 | `modules/模块13_Homura-s-gun锚点契约/ui/data/real_snapshot.json` |
| sha256 | `83ce1a63e031f6466f073909987b26205748724fcb52734b58904a3db6a2fa14`（`83ce1a63…` ✔） |
| root | `sha256:6db48b4e3e1c42fceda1559592b8fd216f897d14707de27e054b4ba2524fc793`（`6db48b4e…` ✔） |
| counts.claims | 44（`documents=44`） |
| generated_at | `2026-11-19T11:36:31Z` |
| 经 8779 实际服务的 snapshot | GET `…/ui/data/real_snapshot.json` → **200**，root 同为 `sha256:6db48b4e…`，claims=44 |

> 不是只读本地文件：脚本另外从 **8779 实际服务面**取回 snapshot 并核对 root，证明页面消费的是 R1 修复后产物。

---

## 4. 桥 8781 当前 PID / 健康（只读）与 R3 抖动

**当前（11:55Z 收尾）**

| 项 | 值 |
|---|---|
| LISTEN owner | **PID 23408**（127.0.0.1:8781） |
| `/healthz` | 200，`version=EurekaU0Bridge/1.0`，`kernelChannel=up`，`kernelBaseUrl=http://127.0.0.1:23342`，`startedAt=1795089131103`，`bridgeCounters.accepted=131 / rejected=0` |
| `/api/hsg/snapshot` | **200** / `hsg-snapshot/v1` / `anchors=0` / `confirmed_empty=true` / `relations.state=none` |

**抖动时间线（W3 观测，非我启停）**

| UTC | 8781 `/api/hsg/snapshot` | 对应运行 |
|---|---|---|
| 11:52:16–11:52:30 | **200** 空 / confirmed_empty | `r1_after_green` → PASS 3/3 |
| 11:52:39–11:52:53 | **503** `madoka_inactive`（healthz 仍 200 / kernelChannel up） | `r1_after_red` → live BLOCKED；red 2/2 |
| 11:53:37–11:53:51 | **503** `madoka_inactive` | `r1_after_green_jitter` → **BLOCKED**（默认+502 PASS） |
| 11:54:04 左右 | 回到 **200** 空 | 复检 |
| 11:54:16–11:54:30 | **200** 空 | `r1_after_red_healthy` → red 3/3 |
| 11:55Z 收尾 | **200** 空 | 本报告 §4 |

> 抖动形态与 R3 记录一致：进程在、healthz 200、`kernelChannel=up`，但 eureka 特有面返回 `503 {"code":"madoka_inactive"}`。W3 **未启停、未翻模式**；抖动窗按 BLOCKED 保留（`r1_after_green_jitter/summary_green.json`、`r1_after_red/summary_red.json`）。

---

## 5. 器械自检（观测动作发生性断言）

| 自检项 | 结果 |
|---|---|
| 页面主文档 200 | 三态均 **200**（`main_status`） |
| `#sourceBadge` 命中 | 三态 `badgePresent=true`；static `hidden=true`，live/fallback `hidden=false` 且 `data-source-mode` 正确 |
| snapshot 请求真实发生 | 默认：`real_snapshot.json` 请求 + 200；live：`/api/hsg/snapshot` 请求 + 200；502：`/api/hsg/snapshot` 请求 + 502 |
| 8779 / 8783 自起 | `live_port_free_before=true` / `fallback_port_free_before=true`；记录 `live_serve_pid=9644`、`fallback_serve_pid=11664` |
| 端口释放 | `port_free_after={8779:true, 8783:true}`；无残留 |
| 死端隔离 | 8783 上游 = `127.0.0.1:18799`（无监听），未触碰 8781 |
| 0 claims 不误报 | live 空态 0 claims 是业务结果，由「真实 request + response 200 + 代理直读 200」承担仪器 |

---

## 6. 红先证

- **健康窗（`r1_after_red_healthy`）**：`ui.static_default` / `ui.prokaryon_empty` / `ui.prokaryon_502` 三态逐态断言反向期望，全部抛 `AssertionError` → **RED_PROOF_OK（3/3）**；含 snapshot root 字段的反向断言（`served root must carry 6db48b4e` 的错期望不成立）。
- **抖动窗（`r1_after_red`）**：live 态按 BLOCKED 跳过注入；其余 2 态 2/2 RED → **RED_PROOF_OK**（满足任务「至少 1 条」，未把 BLOCKED 写成红/绿）。
- 器械自检项不随 red 翻转，仍全部成立。

---

## 7. 残余（不静默）

1. **8781 抖动（R3 复现）**：200 ↔ `503 madoka_inactive` 在 ~2 分钟内往返；属共享桥/模式状态，不是本次 UI 变更引入，也不是 W3 启停。live 空态的 PASS 取自健康窗，抖动窗按 BLOCKED 保留；若需稳定 live 绿证，需桥侧稳定后再跑。
2. **真实 live 非空态未取证**：桥当前 `anchors=0 / confirmed_empty=true`；非空 anchors/relations 路径仍未覆盖。
3. **Cherry live 未测**：未启动 Cherry，未做 iframe + IDE jump 的 live 回读。
4. **fallback 分支**：按任务用死端复现网络失败（代理 502），未使用真实 503 上游；真实 8781 的 503 抖动窗口曾出现，但未作为 fallback oracle。
5. **probe_v3 未在本轮重跑**：本轮任务为 UI MDLT；默认静态回归由本 MDLT（44 / root / badge hidden）覆盖。

---

## 8. 边界合规与回滚

- 写面：仅 `test_reports/f37/hsg/verification/w3_probe_ui/**`（脚本 + evidence + 本报告）与临时文件；未改产品、测试、H14、public、current-note、f37 四锚、`.anchors`、`ui/data/real_snapshot.json`。
- 未改 `mdlt_ui_source.py`、`probe_v3.py`、W2 测试、`serve.py`、前端源码/dist。
- 对 8781 仅只读 GET（`/healthz`、`/api/hsg/snapshot`）；未启停 8781/R17/Cherry；未 POST refresh。
- 进程：8779/8783 自起自收；F40 `orphans.json` 无本套件残留。
- 回滚：删除本轮新增目录/脚本即回滚（无产品副作用）。

---

## 9. 复算入口

```text
# green（三态）
python test_reports/_harness/test_entry_adapter.py \
  --script test_reports/f37/hsg/verification/w3_probe_ui/mdlt_r1_after.py \
  --script-arg --mode --script-arg green \
  --script-arg --evidence --script-arg test_reports/f37/hsg/verification/w3_probe_ui/r1_after_green \
  --case-timeout-s 120 --whole-timeout-s 300 --approved-overrun \
  --approval-ref f37/w3-r1-after-mdlt \
  --evidence-dir test_reports/f37/hsg/verification/w3_probe_ui/r1_after_green --cwd d:/eureka_agent

# red-first
python test_reports/_harness/test_entry_adapter.py \
  --script test_reports/f37/hsg/verification/w3_probe_ui/mdlt_r1_after.py \
  --script-arg --mode --script-arg red \
  --script-arg --evidence --script-arg test_reports/f37/hsg/verification/w3_probe_ui/r1_after_red_healthy \
  --case-timeout-s 120 --whole-timeout-s 300 --approved-overrun \
  --approval-ref f37/w3-r1-after-mdlt \
  --evidence-dir test_reports/f37/hsg/verification/w3_probe_ui/r1_after_red_healthy --cwd d:/eureka_agent
```
