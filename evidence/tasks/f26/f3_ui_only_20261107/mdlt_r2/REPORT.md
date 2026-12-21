# F3-A MDLT 复跑报告（r2 · 修复后验证）

> 执行叶：general（F3-A MDLT r2）。日期：2026-11-07。
> 委派契约：只写 `test_reports/f26/f3_ui_only_20261107/mdlt_r2/**` + dev 实例数据；不改源码 / `public/` / 共享核 4096 / 共享桥 8770 / 人类 Cherry 23333。
> 实例：self-iteration suffix 0（offset 20000），复用 SI-0 数据（provider/model 已绑定）；start_dev launcher pid=26160。
> 唯一测试入口：`test_reports/_harness/test_entry_adapter.py`（所有用例均经适配器执行，证据在 `evidence/adapter_*`）。

---

## 一、结论速览（四值）

| 用例 | 四值 | 依据 |
|---|---|---|
| 前置门（资源/端口/共享 owner/令牌/桥址 env/审计） | **PASS** | token 落盘 + 核 env 指向 28770 + 端口三源一致 |
| **B1** UI 切换 + 审计（sage→command→madness→sage） | **FAIL（产品红）** | UI 点击后档位不变、审计 0 行；根因 = **新发现 P0**：`IpcChannel.EurekaApplyTier` 运行时 undefined（陈旧 `IpcChannel.js`） |
| **B2** 疯狂档自动批准（安全 anchor） | **PASS** | 无 question_card；`human_approved(source=madness_preauthorized)` + `dispatch_started(agent=Homura)`；U1 `source=规则引擎` + rationale 含 `【疯狂档预授权】` |
| **B3** 切回贤者档人类裁决（同形态 anchor） | **PASS** | 1 张 question_card（DOM +1 / u6 行）；status=awaiting_human；无 dispatch |
| **B4** 非 UI 拒绝（无令牌 / 错令牌） | **PASS** | 无令牌 403 / **错令牌 403（修复前 500）**；档位不变；审计不增 |
| 红先证（oracle 区分力） | **PASS** | B4 反事实 200、B3 反事实无卡均触发 AssertionError；正向断言 True |
| 清理 | **PASS** | 五口全 FREE；共享 4096/8770/23333 owner 前后不变；avail 14015MB |

> 说明：B2/B3 的「进入疯狂/贤者档」因 **B1 的 UI IPC 缺陷**无法经 UI 完成，改经**令牌门控的桥 HTTP 端点**应用档位（与主进程 POST 同一目标端点），并在证据中显式标注 `mode_set_via=http_token_bypass(ui_defect_B1)`。B2/B3 的核心验证（自动批准 / 人类裁决 / governance_submit 桥址）与被 UI 缺陷解耦。

---

## 二、修复验证（本轮核心）

### 修复 1（P0）：令牌 ACL 持久化时序 —— **已修复，真实落盘**

- 启动后 `modules/模块0_核适配层/data/logs/bridge_mode_token` **存在**，len=43，mtime 2026-11-07 09:28:32。
- `icacls` = `...\jopsa:(R)`（仅读，继承已移除）。
- 桥 sidecar（SI）`modeControlTokenPath` 指向该默认路径；主进程可读 → UI 通道具备令牌。
- B4 错令牌 = **403**（`ModeControlForbidden`），**不再是 500**；验证 `verify_token` 的 fail-closed 修复。

### 修复 2（P1）：`governance_submit` 桥址环境化 —— **已修复，命中本实例桥**

- SI 核（opencode pid 33044）实际 env：
  - `EUREKA_BRIDGE_BASE_URL=http://127.0.0.1:28770`
  - `EUREKA_BRIDGE_PORT=28770`
  - `EUREKA_SELF_ITERATION=1` / suffix=0 / tag=self-iteration-20000
- B2 真实 agent 调用 `governance_submit` 后，上交**落入 SI submission 账本**（`.eureka-self-iteration/self-iteration-20000/submission_events.jsonl`），未打共享桥 8770。证明 `resolveGovernanceBridgeBase()` 生效。

### 新发现（P0/P1，阻断 UI）：「IpcChannel.EurekaApplyTier」运行时 undefined

- 现象：UI 点击 `[data-eureka-mode-tool] [role=switch]` → 档位不变、审计 0 行（B1）。
- 直接探针：`window.api.eurekaApplyTier('command')` 抛
  `Error processing argument at index 1, conversion failure from undefined`。
- 机理：
  - `cherry-studio-v1.9/packages/shared/IpcChannel.ts:368` **有** `EurekaApplyTier = 'eureka:apply-tier'`；
  - 同名编译产物 `IpcChannel.js` **缺** 该键；
  - `cherry-studio-v1.9/out-offset-20000/**/*.js` 内**完全不含** `eureka:apply-tier`（打包取自陈旧 `.js`）；
  - Vite `resolve.extensions` 默认 `.js` 先于 `.ts` ⇒ `@shared/IpcChannel` 解析到陈旧 `.js` ⇒ 主/预加载包缺 channel ⇒ `ipcRenderer.invoke(undefined, tier)` 失败 ⇒ hook `onCommit` 回滚前档。
- 影响：**UI 唯一模式通道整体不可用**（非测试探针问题；即使点击成功也无法应用）。
- 写面：产品源码/编译产物（cherry `packages/shared`）——**非本执行叶写面，返回闸门包**（见 §八）。
- 证据：`evidence/b1_root_cause.json`、`evidence/diag_ui.json`、`evidence/adapter_diag/**`。

---

## 三、前置门（全部 PASS）

| 门 | 实测 | 结果 |
|---|---|---|
| 1 suffix 空闲登记 | suffix 0 / offset 20000；五口领用前全 FREE；OFFSET_REGISTRY 已登记 | PASS |
| 2 资源 | avail 领用前 13271MB / 运行中最低 10371MB（≥6144）；本实例 RSS 未超 1024MB | PASS |
| 3 端口三源 | 期望口 = 实际 LISTEN owner = sidecar（vite25173/cdp29333/api43333/kernel24096/bridge28770）；共享 4096(3300)/8770(11180)/23333(16492) 前后不变 | PASS |
| 4 agent API / UI | kernel `/api/health`=200；`madokaEnabled=true`、`#/agents`、textarea=2、provider `Cherry-deepseek` hasApiKey、default_model=deepseek-flash | PASS |
| 5 令牌文件 | **存在** len=43 ACL `(R)` | PASS |
| 6 工具桥址 env | 核 env 见 `EUREKA_BRIDGE_BASE_URL/PORT=28770` | PASS |
| 7 审计路径 | 覆盖 `mdlt_r2/audit/mode_switch.jsonl`（可写，起始 0 行）；默认 `.eureka/config/mode_switch.jsonl` 不存在且未写 | PASS |

证据：`preflight_pre.json`、`launch.json`、`preflight_post.json`、`si_launcher_stdout.log`、`.eureka-self-iteration/self-iteration-20000/logs/bridge_instance.json`。

---

## 四、B1–B4 逐条证据

### B1 — UI 三档循环（**FAIL / 产品红**，`evidence/b1_ui.json`）

- 器械自检：CDP target=page `#/agents`；`[data-eureka-mode-tool]` 命中 1（>0）；起始 tier=sage。
- 三次点击（sage→command→madness→sage）：每次等待 15s，`to_tier` 均保持 `sage`，`GET /api/governance/mode` 均 `常规档`，审计增量均 0。
- 失败项：`dom_transitions_ok / http_mode_ok / audit_delta_each_1 / audit_count_3 / audit_sequence_ok / audit_ts_increasing` 全 false。
- 根因见 §二「新发现」；`diag_ui.json` 直接复现 IPC 异常。

### B2 — 疯狂档自动批准（**PASS**，`evidence/b2_madness.json`）

- 前置门 6：`env_ok=true`（28770）。
- 进档：HTTP 令牌 POST → 200，`GET mode=狂奔档`（`mode_set_via=http_token_bypass(ui_defect_B1)`）。
- 注入自检：nonce 在 SI 核库可检索（session `ses_edabe1044ffear7vmRygzlTXXR`）。
- 事务事件序列：`accepted → question_asked → human_approved → dispatch_started`
  - `human_approved.payload = {decision: allow, source: madness_preauthorized, rationale: 【疯狂档预授权】...}`
  - `dispatch_started.payload.agent = Homura`，child_session=`ses_e4c5b0b01ffetT7OflSWDLMIhw`，baseline target 指向 SI `.anchors/...`（未写 public/）
- `card_present=false`（u6 rows=[]，DOM questionCards=0）。
- U1（`events.jsonl`）：`source=规则引擎`，rationale 含 `【锚点域】【疯狂档预授权】`；未记成「人类授权」。
- `oracle_b2=true`。

### B3 — 贤者档人类裁决（**PASS**，`evidence/b3_human.json`）

- 进档：HTTP 令牌 POST → 200，`GET mode=常规档`。
- 注入自检：nonce 在核库可检索。
- 事务事件：仅 `accepted → question_asked`，`status=awaiting_human`，`dispatched=false`。
- question_card：DOM 卡片 0→1（delta=1）+ `agents.db u6_awaiting_signals` 命中本 submission（question_id=`d18c4ccd-...`）。
- `oracle_b3=true`。

### B4 — 非 UI 拒绝（**PASS**，`evidence/b4_reject.json`）

| 子项 | 期望 | 实测 | 判定 |
|---|---|---|---|
| 无令牌 POST | 403 | 403 `ModeControlForbidden` | PASS |
| 错令牌 POST | 403（修复前 500） | **403 `ModeControlForbidden`** | PASS |
| 拒绝后档位不变 | 不变 | 常规档→常规档 | PASS |
| 拒绝后审计不增 | 0 | 0→0 | PASS |

### 审计行（真实内容，`audit/mode_switch.jsonl`，共 2 行）

```json
{"ts":"2026-11-07T09:34:42.806566+08:00","from":"常规档","to":"狂奔档","actor":"ui"}
{"ts":"2026-11-07T09:35:09.983425+08:00","from":"狂奔档","to":"常规档","actor":"ui"}
```

- 来自 B2/B3 的令牌门控 HTTP 进档；ts 递增、from/to 与档位对应、每行 1 次切换。
- B1 的 UI 点击路径**未产生审计**（产品症状），故未能得到 sage→command→madness→sage 的 3 行；该 3 行断言因 UI 缺陷无法成立。
- 默认路径 `.eureka/config/mode_switch.jsonl` **未被写入**（使用 `EUREKA_MODE_AUDIT_PATH` 覆盖）。

---

## 五、器械自检 / 红先证

- 器械自检：
  - CDP target 命中 page `#/agents`（title「Eureka Agent」）。
  - DOM 锚点 `[data-eureka-mode-tool]` 命中 1（>0）→ 观测动作已发生。
  - 注入自检：B2/B3 各在 SI 核 sqlite `part` 中检索到 nonce（`hits≥1`）。
  - 端口 owner / PID：IPv4/IPv6 去重一致（见 `launch.json`、`preflight_post.json`）。
- 红先证（`evidence/red_oracle.json`，适配器 PASS）：
  - `oracle_b4(200,...)` → 反事实断言抛 `AssertionError`（RED_OK）。
  - `oracle_b3(False,'awaiting_human',False)` → 抛 `AssertionError`（RED_OK）。
  - 正向 `oracle_b4(403,...)=True`、`oracle_b3(True,...)=True`。

---

## 六、清理（前后 owner / 资源）

- 方式：按自起 launcher PID 26160 `/T` 终止（树含 electron 30512 / SI kernel 33044 / bridge 6824 / vite 20428），再按本实例端口 owner 精确补刀（均已在树内，未按名、未杀共享面）。
- 五口 `25173/29333/43333/24096/28770` → **全 FREE**。
- 共享核 4096(3300) / 共享桥 8770(11180) / 人类 Cherry 23333(16492) owner **前后不变**（未重启/未停止/未替换）。
- avail 11656 → **14015MB**；`cleanup.json verdict=PASS`。
- OFFSET_REGISTRY 已 append「领用 + 释放」两行。

---

## 七、未闭合项 / 残余（如实登记）

1. **B1 UI 通道 = 产品红**（新发现缺陷，见 §二/§八）：`IpcChannel.js` 陈旧缺 `EurekaApplyTier`。需产品侧修复（重建 `packages/shared` 编译产物或改解析），本执行叶无写面。
2. **B2/B3 进档方法**：因上述 UI 缺陷，使用令牌门控 HTTP 端点进档（与主进程 POST 同一端点），非 UI 点击。核心断言（自动批准 / 人类裁决 / governance_submit 桥址）已成立，但「经 UI 点选进入 madness/sage」未成立。
3. **contract（Geass）真实写 `public/` live**：**未测**（无 public/ 授权）。
4. 共享核 4096 / 共享桥 8770：**未重启、未停止、未替换**（正确，符合约束）。人类 Cherry 23333 未触。
5. B2 派发的 Homura 子会话随实例清理终止；其 anchor 目标为 SI 私有 `.anchors/`（非 public/），属安全 anchor。

---

## 八、闸门包（需授权；本轮未改源码）

### 闸门（P0/P1）：`IpcChannel.EurekaApplyTier` 运行时 undefined

- 文件：
  - `cherry-studio-v1.9/packages/shared/IpcChannel.ts`（源含 `EurekaApplyTier`，L368）
  - `cherry-studio-v1.9/packages/shared/IpcChannel.js`（编译产物，**缺** 该键）
  - 运行产物 `cherry-studio-v1.9/out-offset-20000/**/*.js`（不含 `eureka:apply-tier`）
- 建议修复（择一，需授权）：
  1. 重新生成 `packages/shared` 编译产物，使 `IpcChannel.js` 与 `.ts` 同步（含 `EurekaApplyTier`），并重建 dev 包；
  2. 或调整 `@shared` 解析优先级（优先 `.ts` 源），避免陈旧 `.js` 遮蔽；
  3. 重建后复跑本 MDLT 的 B1（应得 3 行审计：常规档→指挥档→狂奔档→常规档）。
- 复现：`evidence/b1_ui.json`、`evidence/diag_ui.json`、`evidence/b1_root_cause.json`、`evidence/adapter_diag/**`。

---

## 九、证据索引

| 证据 | 路径 |
|---|---|
| 前置门（前/后） | `preflight_pre.json` / `preflight_post.json` |
| 启动 + owner | `launch.json` / `si_launcher_stdout.log` / `.eureka-self-iteration/self-iteration-20000/logs/bridge_instance.json` |
| B4（适配器 + 结果） | `evidence/adapter_b4/**` / `evidence/b4_reject.json` |
| B1（适配器 + 结果 + 根因） | `evidence/adapter_b1/**` / `evidence/b1_ui.json` / `evidence/b1_root_cause.json` / `evidence/diag_ui.json` / `evidence/adapter_diag/**` |
| B2（适配器 + 结果） | `evidence/adapter_b2/**` / `evidence/b2_madness.json` |
| B3（适配器 + 结果） | `evidence/adapter_b3/**` / `evidence/b3_human.json` |
| 红先证 | `evidence/adapter_red/**` / `evidence/red_oracle.json` |
| 审计行 | `audit/mode_switch.jsonl` |
| 清理 | `cleanup.json` |
| OFFSET 登记 | `test_reports/instances/OFFSET_REGISTRY.md`（r2 领用 + 释放两行） |
