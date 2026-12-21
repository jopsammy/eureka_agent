# f37 W2 · V3.2 UI 接 Prokaryon snapshot（生产入口接线）

> 【强制召回块】本节点已逐字召回 `G0-zero-mask-meta-discipline-ritual`（Zero/lelouch）；本文件继续向下传递该召回块，未召回不得执行。
>
> 日期：2026-11-19｜角色：lelouch/Zero 下的 W2 生产 UI 接线叶/中层
> 结论：**W2 实现与机测完成；未宣称 W2 live 闭合**（真实桥当前为空、Cherry live 未跑、cherry 行 token 未取）。

---

## 1. 改面（仅必要文件）

| 文件 | 改动 |
|---|---|
| `modules/模块13_Homura-s-gun锚点契约/ui/serve.py` | 新增 `GET /api/hsg/snapshot` 只读代理：`fetch_hsg_snapshot(query, bridge_url)` + handler 路由；`--bridge-url` / `EUREKA_HSG_BRIDGE_URL`（默认 `http://127.0.0.1:8781`）；2s 超时；no-store；上游 5xx 原样透传；网络失败显式 `502 bridge_unreachable`。**修复 `_redirect_entry` 保留 query**（否则 `/?source=prokaryon` 302 后丢 query，生产入口失效）。默认 `SNAPSHOT` / `/api/summary` / `/api/refresh` 行为未改。 |
| `modules/模块13_Homura-s-gun锚点契约/ui/src/real_model.js` | 新增并导出 `adaptProkaryonSnapshot(payload)` + `PROKARYON_SNAPSHOT_SCHEMA`；把 `hsg-snapshot/v1` 保守投影为 `hsg-real-snapshot/v2` 形状（I/V/C 未知、S 由 `status` 映射、authority 不伪造、relations 显式、`views.constellation` 生成 anchor 节点/关系边）。 |
| `modules/模块13_Homura-s-gun锚点契约/ui/src/constellation.js` | 默认仍 `./data/real_snapshot.json`；`?source=prokaryon` 时 fetch `/api/hsg/snapshot`（透传 `session_id`）；空/503/网络失败三态；生产 source badge / as-of；demo 与 live 分离；prokaryon 下禁用静态 refresh（避免伪“系统已更新”）。 |
| `modules/模块13_Homura-s-gun锚点契约/ui/constellation.html` | 新增 `#sourceBadge` 元素与样式（static 默认隐藏；prokaryon / static-fallback 可见）。 |
| `modules/模块13_Homura-s-gun锚点契约/ui/react/src/components/HsgEntry.tsx` | 生产 iframe URL 改为 `http://127.0.0.1:8779/?source=prokaryon`；直接打开 `http://127.0.0.1:8779/` 仍是静态 B1（可比对）。 |
| `modules/模块13_Homura-s-gun锚点契约/ui/react/src/__tests__/dom.ui.test.tsx`、`dist.smoke.test.tsx`、`redfirst.h13a.test.tsx` | 仅更新 iframe URL 的 pinned 期望（旧 `8779/` → `8779/?source=prokaryon`）；`redfirst` 的 red 仍为 `8778/`。 |
| `modules/模块13_Homura-s-gun锚点契约/ui/dist/index.js`（及 d.ts） | 由 `ui` 现有 vite 库模式重建，使 Cherry 消费的 `@eureka/hsg-ui` 带上新 URL。 |
| `test_reports/f37/hsg/full_authorization/w2/**` | 新增：`adapter_probe.mjs`、`test_w2_ui_adapter.py`、`test_w2_serve_proxy.py`、`test_w2_ui_states.py`、`test_w2_hsgentry_regression.py`、`REPORT.md`、`evidence/**`。 |

**未改**：`public/`、`H14`（`test_reports/f37/hsg/h14/**`）、`.anchors/`、`current-note.md`、f37 四锚、核/桥代码、`probe_v3.py`、`ui/data/real_snapshot.json`。未启动/停止 8781、R17 dev、Cherry；对 8781 仅做只读 GET。

---

## 2. 数据流

```text
默认（无 source）:
  browser -> 8779/ -> 302 /modules/.../constellation.html
          -> ./data/real_snapshot.json (B1 v2, 44) -> UI（不变；probe_v3 默认口径）

显式 ?source=prokaryon:
  browser -> 8779/?source=prokaryon -> 302 保留 query -> constellation.html?source=prokaryon
          -> GET 8779/api/hsg/snapshot[?session_id=...]
          -> serve.py fetch_hsg_snapshot -> GET 127.0.0.1:8781/api/hsg/snapshot[?query]
          -> hsg-snapshot/v1
          -> adaptProkaryonSnapshot -> hsg-real-snapshot/v2 (source=prokaryon)
          -> UI anchors / relations / status / coverage + source badge/as-of
```

- `hsg-snapshot/v1` 的 `anchors[]` → `members[]`：`anchor_id/path/scope/claim_type/status/generation/origin/source_state` 保留；`I/V/C=unknown`；`S`：`closed|settled|已闭合 → settled`、`open|未闭合 → open`、其它（含 `declared`）→ `unknown`（不伪造闭合）。
- `relations.items[]` → `views.constellation.edges[]`（`kind=relation.type`；target 不在 anchor 集则计入 unresolved）；`relations.state=captured|none` 才写入 `relations` 块；`unavailable` 不写成 `none`，而是 `provenance.relations_state="unavailable"`，badge 显示“关系源不可用”。
- `status` / `coverage` / `session_id` / `confirmed_empty` 存入 `provenance`。

---

## 3. 默认 / 显式 source 与三态

| 入口 | 行为 |
|---|---|
| `http://127.0.0.1:8779/` | **默认静态 B1**（`./data/real_snapshot.json`，44 members）；`sourceBadge` 隐藏；`probe_v3` 默认断言不变。 |
| `?source=prokaryon` + 200 非空 | live：真实 anchors/relations/status/coverage；badge `生产 snapshot（live） · <source> · as-of …`。 |
| `?source=prokaryon` + 200 空 `confirmed_empty=true` | 0 claims，空态文案 **“生产 snapshot 确认空（0）”**；badge 同文案 + as-of；**不回退 H14 静态数据**。 |
| `?source=prokaryon` + 503 / 网络失败 / schema 错 | 显式错误 + **静态 B1 as-of 备用**；badge 含 **`static fallback` / `非 live`** 与诊断码（如 `HTTP 503（hsg_snapshot_unavailable）` / `Failed to fetch`）；不冒充 live。 |
| demo 关系 | prokaryon 下不加载 `relations_demo.json`；live 空态 badge 显示 `真实关系 0 · 暂无对象关系`，不把 demo 当真实关系。 |

---

## 4. F40 run / 证据

所有正式执行均经唯一入口 `test_reports/_harness/test_entry_adapter.py`；case/whole 均 120s、step 30s、stall 30s；`avail≥6144MB`；证据目录如下。

| 套件 | 模式 | F40 结果 | 证据 |
|---|---|---|---|
| adapter（`test_w2_ui_adapter.py` → `adapter_probe.mjs`） | green | PASS 1/1, exit 0, 0.55s | `evidence/adapter_green/**` |
| adapter | red（反事实） | PASS 1/1, exit 0, 0.56s；5/5 cases `RED_PROOF_OK` | `evidence/adapter_red/**` |
| proxy（`test_w2_serve_proxy.py`） | green | PASS 1/1, exit 0, 3.13s；5 tests OK | `evidence/proxy_green2/**` |
| proxy | red | PASS 1/1, exit 0, 3.13s；5/5 tests AssertionError | `evidence/proxy_red2/**` |
| UI states（`test_w2_ui_states.py`，8782） | green | PASS 1/1, exit 0, 4.69s；4/4 scenarios | `evidence/ui_green3/**` |
| UI states | red | PASS 1/1, exit 0, 5.24s；4/4 scenarios `RED_PROOF_OK` | `evidence/ui_red/**` |
| HsgEntry regression（`test_w2_hsgentry_regression.py`） | green | PASS 1/1, exit 0, 7.72s；3 files / 26 tests passed | `evidence/hsgentry_green3/**` |

**红先证要点**

- adapter：`empty_confirmed`、`nonempty_anchor_relation`、`static_b1_no_regression`、`rejects_non_v1`、`relations_unavailable_explicit` — red 模式逐案断言错误期望，5/5 抛 `AssertionError`。
- proxy：200 empty passthrough、503 passthrough、网络失败 502、静态默认不变、`/` 重定向保留 query — red 5/5 抛 `AssertionError`。
- UI：default static、prokaryon empty、prokaryon 503、prokaryon network — red 4/4 抛 `AssertionError`。
- HsgEntry：模块自带 `redfirst.h13a` 的 red/green 双跑通过（red 仍断言 `8778/`）。

**中间失败与器械问题（保留，不静默）**

- `evidence/ui_green` / `ui_green2`：首次发现 `serve.py` 302 丢 query，`?source=prokaryon` 被静态页吸收；已修 `_redirect_entry` 并复跑绿（`ui_green3`）。
- `evidence/hsgentry_green`：vitest 首次被 F40 判 `BLOCKED(resource_rss_high)`；改为单 worker/单 fork 后通过。
- `evidence/hsgentry_green2`：launcher 的 GBK stdout 编码导致打印失败（非产品红/绿）；加 UTF-8 reconfigure 后通过。

---

## 5. 真实桥只读核对

- 2026-11-19T10:12:52Z 前后对 8781 只读 GET：
  - `GET /api/hsg/snapshot` → 200, `schema=hsg-snapshot/v1`, `source=d2`, `anchors=0`, `confirmed_empty=true`, `relations.state=none`（与任务基线一致）。
  - 期间一次瞬时 `503 {"error":{"code":"madoka_inactive"}}`；随后恢复 200。已用该 503 形状覆盖 UI fallback 路径。
- `serve.fetch_hsg_snapshot("", "http://127.0.0.1:8781")` 复算：`status=200 / schema=hsg-snapshot/v1 / source=d2 / anchors=0 / confirmed_empty=True / relations.state=none`。
- 未对 8781 做任何写操作；未启动/停止桥/核/dev/Cherry。

---

## 6. HsgEntry 落地与 token

- `cherry-studio-v1.9/src/renderer/src/pages/agents/components/HsgEntry.tsx` 属 `cherry-write-surface.md` **E 组（f37 host，只读避让）**；本叶**未取得 cherry 行 token，未硬改**。该文件本身只是 `@eureka/hsg-ui` 的薄挂点，不含 iframe URL。
- 真实 iframe URL 在 `modules/模块13.../ui/react/src/components/HsgEntry.tsx`（W2 写面），已改为 `http://127.0.0.1:8779/?source=prokaryon`，并重建 `ui/dist/index.js`；Cherry 经 alias 消费 dist，无需改 cherry 行。
- **待确认项**：若上级要求“cherry 文件必须出现该行”，需先取 §4.2.1 E 组 token；当前留为待确认，不硬改。

---

## 7. 未闭合 / 残余

1. **真实 live 非空态未取证**：桥当前 `anchors=0 / confirmed_empty=true`，无法在真实桥上展示非空 anchors/relations；非空路径由 adapter + UI mock 机测覆盖，未冒充真实 live。
2. **Cherry live 未测**：未启动 Cherry，未对 iframe + IDE jump 做 live readback；W2 未宣称 live 闭合。
3. **cherry 行 token 未取**：见 §6。
4. **relations.state=unavailable 的卷宗文案**：adapter 不伪造 `none`，badge 显示“关系源不可用”；但卷宗内沿用 v2 既有文案“0 条对象关系（v2 未声明关系）”，属既有显示限制（不阻断）。
5. **默认静态回归**：`probe_v3` 未在本轮以 8779 复跑（8779 当前无监听，且任务要求不占 8779）。默认静态由 adapter 的 `static_b1_no_regression`（44 claims / path / opt-in pin）与 UI 的 `ui.static_default`（8782，44 claims）覆盖；未修改 `probe_v3` 的任何断言。
6. **`serve.py` 代理未在 8779 常驻进程上验证**：代理函数与 handler 在 8782/临时端口验证；8779 常驻实例未重启（不触碰他线）。

---

## 8. 回滚

按文件级回滚，不涉及数据契约/迁移：

1. `ui/serve.py`：删除 `fetch_hsg_snapshot` / `DEFAULT_BRIDGE_URL` / `BRIDGE_URL` / `--bridge-url` / `/api/hsg/snapshot` 分支；恢复 `_redirect_entry` 为仅 `Location: PRODUCT_PATH`。
2. `ui/src/real_model.js`：删除 `PROKARYON_SNAPSHOT_SCHEMA` / `adaptProkaryonSnapshot` 及其私有 helper。
3. `ui/src/constellation.js` + `constellation.html`：恢复默认静态 boot（`loadSnapshot` 直返 data）、删除 `sourceMode/sourceNotice/sourceBadge` 与 prokaryon 分支。
4. `ui/react/src/components/HsgEntry.tsx` + 三个 `__tests__` 的 URL 期望：恢复 `http://127.0.0.1:8779/`；重新 `vite build` 生成 `ui/dist/index.js`。
5. 删除 `test_reports/f37/hsg/full_authorization/w2/**`（或保留证据、不参与产品）。
6. `ui/data/real_snapshot.json`、H14、public、`.anchors`、`current-note` 均未改动，无需回滚。

---

## 9. 纪律声明

- 全部正式测试经 F40；红先证两跑；器械自检含 UI 锚点命中（`.claim`/`#sourceBadge`/`#emptyFamilySub`）与真实桥只读核对。
- 时间墙：单案 120s / 整轮 120s / step 30s / stall 30s；实测最长 7.72s；`finally` 只回收本套件自己的 `serve.py --port 8782` PID、Playwright browser 与临时句柄。
- 未启动/停止 8781、dev、Cherry；未写 H14/public/.anchors/current-note/f37 四锚；未把 `hsg-snapshot/v1` 的空结果写成“H14 无锚点”；未把静态 B1 冒充生产 live。
