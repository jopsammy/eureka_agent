# F3 · Madoka 启闭机制取证（madoka_toggle_probe）

> 目的：证明 Madoka OFF 是**真实可达**的运行时状态，而非臆造。判据原文：F3 只作对照、不判缺陷（`face-checklist.md` FC6-F3）。
> 运行：`run-20261125T063817Z-23724`。证据：`discover.json` / `probe.json` / `sse_discovery.json` / `token_gate_probe.txt`。

## 一、机制定位（代码级，可复算）

| 面 | 落点 | 事实 |
|---|---|---|
| HTTP 入口 | `modules/模块0_核适配层/u0_http_bridge.py:5811-5812` | `GET /api/madoka/state`（读快照）＋ `POST /api/madoka/state`（切启闭），唯一 mutator |
| 令牌闸门 | `u0_http_bridge.py:6462-6490`（`_handle_set_madoka_state`） | POST 需 `X-Eureka-Mode-Token`；缺失/不符 → `403 ModeControlForbidden`，不改变状态 |
| 单一状态源 | `modules/模块3_控制面闸门/madoka_state.py` | `MADOKA_ON="eureka"` / `MADOKA_OFF="chatbox"`；默认 `enabled=True`；启闭只切层生效、不清会话 |
| 持久化 | `madoka_state.py`：`<模块3>/data/logs/madoka_state.json`（`EUREKA_MADOKA_STATE_PATH` 可覆盖）；审计 `madoka_state_events.jsonl`（`EUREKA_MADOKA_AUDIT_PATH` 可覆盖） | 落盘 + append-only 审计 |
| 令牌文件 | `modules/模块0_核适配层/u0_mode_control.py`：`EUREKA_MODE_TOKEN_PATH`（默认 `<模块0>/data/logs/bridge_mode_token`） | 桥启动 seed；UI 经桥读 |
| 门控消费 | `u0_madoka_gate.is_madoka_enabled()` → `bridge_rejection()`| eureka 特有面 503 `madoka_inactive`；仅 7 个「启闭本体/挂点」能力常驻可用 |

结论：启闭通道 = **`POST /api/madoka/state`（带模式令牌）**；可用。

## 二、装置（隔离，未触碰共享面）

- offset **68** + `EUREKA_ISOLATION=full`：vite **5241** / cdp **9401** / api **23401** / kernel **23404** / hsg **8847**；bridge 计划 8838。
- **8838 实测不可绑**（`WinError 10013`，`python socket.bind` 直接复现，非 netsh 排除段；同机偶发端口拒绝类），改用相邻可绑 **8839**（`EUREKA_BRIDGE_PORT=8839`）。
- 隔离重定向（防污染全局）：`EUREKA_MADOKA_STATE_PATH` / `EUREKA_MADOKA_AUDIT_PATH` / `EUREKA_MODE_TOKEN_PATH` / `EUREKA_MODE_AUDIT_PATH` / `EUREKA_MODE_STATE_PATH` → 全部指向本 run `kernel_side/`。
- **共享面 4096 / 23336 / 8770 / 23333 全程未触碰**；他路 offset 64（5237/9397/23397）未动。全局 `madoka_state.json` 复核：`enabled=true, revision=154`（未变）。

## 三、实际命令与响应（live）

### 3.1 基线读（ON）

```
GET http://127.0.0.1:8839/api/madoka/state
→ 200 {"data":{"enabled":true,"mode":"eureka","phase":"eureka","revision":0,
        "capabilities":{"total":43,"available":43,...}}}
```

### 3.2 切 OFF（带令牌）

```
POST http://127.0.0.1:8839/api/madoka/state
Header: X-Eureka-Mode-Token: <kernel_side/bridge_mode_token 内容，不落文档>
Body:  {"enabled": false}
→ 200 {"data":{"enabled":false,"mode":"chatbox","phase":"chatbox","revision":1,
        "actor":"ui","capabilities":{"total":43,"available":7,...}}}
```

### 3.3 复核（OFF）

```
GET http://127.0.0.1:8839/api/madoka/state
→ 200 {"data":{"enabled":false,"mode":"chatbox","phase":"chatbox","revision":1,...}}
```

### 3.4 令牌闸门负证（无令牌切 ON）

```
POST http://127.0.0.1:8839/api/madoka/state   (无 X-Eureka-Mode-Token)
Body: {"enabled": true}
→ 403 {"error":{"name":"ModeControlForbidden","message":"缺少或无效 X-Eureka-Mode-Token；madoka 启闭仅接受 UI 通道"}}
随后 GET → enabled=false（状态未被改动）
```

## 四、OFF 态发送链观察（供 F3 口径说明；非缺陷判定）

- `POST /api/session`（需 `agent`，缺失 → 内核 400 `EUREKA_BAD_REQUEST: agent 缺失`）与 `POST /api/session/:sid/prompt` 在桥侧**无 madoka 门**；OFF 态下 `agent=eureka` 仍可建会话并发提示词（实测）。
- 但 OFF 态能力快照仅 7/43 可用（`eureka-agent-routing` 等 eureka 特有面不可达）——即 **UI 的 eureka 路由**被关，**桥 API 层**仍可驱动内核。F3 的本轮采样因此走**桥 API + SSE**（口径见 `table.md` §方法）。

## 五、结论

**开关可用（live 已行使）**：ON→OFF 经令牌通道成功、复核 `enabled=false`、令牌闸门负证成立、隔离未污染全局状态。无 `BLOCKED(madoka_toggle_unavailable)`。
