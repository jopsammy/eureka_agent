# F3-A MDLT r3 报告（IpcChannel.js 同步修复 + UI 通道复跑）

> 执行叶：general（F3-A MDLT r3）。日期：2026-11-07。
> 委派契约：只写 `cherry-studio-v1.9/packages/shared/IpcChannel.js` + 一个守卫测试 + `test_reports/f26/f3_ui_only_20261107/mdlt_r3/**`；不改其他源码 / `public/`；**未重启/停止共享核 4096 与共享桥 8770**；未按名杀进程。
> 唯一测试入口：`test_reports/_harness/test_entry_adapter.py`（B1–B4 / 红先证 / 清理 / 通道 A 均经适配器；启动与 UI 就绪为 setup 步骤，各自内建代码级 deadline）。

---

## 一、结论速览（四值）

| 用例 | 四值 | 依据 |
|---|---|---|
| 修复：`IpcChannel.js` 同步 | **PASS** | 追加 `IpcChannel["EurekaApplyTier"] = "eureka:apply-tier";`；`.ts`/`.js` 枚举键集合完全一致（394/394，双向差集为空） |
| 守卫测试（shared） | **GREEN PASS / RED_OK** | `ipc-channel-sync.test.ts`：2 matched；红先证反事实（删 `.js` 行构造 stale）→ `stale_green=False / AssertionError` |
| 通道 A：main / renderer | **GREEN PASS / RED PASS** | main 14 passed / 1 skipped；renderer 17 passed / 1 skipped；两 project 红先证均 AssertionError |
| **B1** UI 三连切 + 默认审计 | **PASS** | `eurekaApplyTier_type=function`；sage→command→madness→sage DOM/HTTP 全对；审计新增 **3 行**、from/to 序列正确、ts 严格递增 |
| **B2** UI 进 madness + anchor 自动批准 | **PASS** | 事务 `accepted → question_asked → human_approved → dispatch_started`；`dispatch=Homura`；无本提交 question_card；U1 `source=规则引擎` + rationale 含`【疯狂档预授权】`；`oracle_b2=true` |
| **B3** UI 切回 sage + 人类裁决 | **PASS** | 事务仅 `accepted → question_asked`；`status=awaiting_human`；未派发；U6 `question_card` 命中本 submission；`oracle_b3=true` |
| **B4** 无/错令牌 | **PASS** | 无令牌 403 / 错令牌 403（均 `ModeControlForbidden`）；模式与审计均不变；`oracle_b4=true` |
| 清理 | **PASS** | 本实例五口全 FREE；共享桥 8770(11180) / 人类 Cherry 23333(16492) owner 前后不变；共享核 4096 **外部变更见 §六** |

---

## 二、`.js` 修复与构建来源调查

- 调查结论：`packages/shared` **无 package.json / 无独立构建脚本**；`.js` 为工作区内的编译产物（`git status` 显示所有同名 `.js` 均为 `??` 未跟踪）。`typecheck:node` 为 `tsgo --noEmit`，不产出 `.js`。
- 因此按委派要求**手工同步**（仅追加 2 行注释 + 1 行枚举），未改其他行：

```js
// F3-A（f26·2026-11-07）：UI 唯一模式通道——渲染层 → 主进程（读机器令牌）→ POST 桥。
// 与 IpcChannel.ts 的 EurekaApplyTier 保持同步（Vite 默认先解析 .js，缺此键会使 UI 通道失效）。
IpcChannel["EurekaApplyTier"] = "eureka:apply-tier";
```

- 同步校验（脚本比对）：`ts 394 / js 394`，`TS not JS=[]`，`JS not TS=[]`。
- 运行产物验证：本实例启动重建的 `cherry-studio-v1.9/out-offset-20000/main/index.js` 与 `preload/index.js` **均含** `eureka:apply-tier` / `EurekaApplyTier`；UI 实测 `typeof window.api.eurekaApplyTier === "function"`（B1 machinery）。

---

## 三、守卫测试

文件：`cherry-studio-v1.9/packages/shared/__tests__/ipc-channel-sync.test.ts`

- 断言 1：`.ts` 与 `.js` 都含 `EurekaApplyTier` / `eureka:apply-tier`。
- 断言 2：`.js` 产物包含 `.ts` 声明的每一个枚举键（防未来再次陈旧）。
- GREEN：`shared` project `2 passed`（适配器 run `20261107T014056Z_33192`）。
- 红先证：把 `.js` 中该行删去构造 stale 变体，反事实断言「stale 仍同步」→ `AssertionError`（`GUARD_RED_FIRST green=True stale_green=False expect_raise=True ok=True`，run `20261107T014115Z_31544`）。

---

## 四、通道 A 复跑（renderer / main）

| project | 用例 | 结果 | 证据 |
|---|---|---|---|
| shared | `ipc-channel-sync.test.ts` | 2 passed | `channel_a/adapter_green/` |
| main | `EurekaModeControlService.test.ts` | 14 passed / 1 skipped | 同上 |
| renderer | `agentTier.test.ts` | 17 passed / 1 skipped | 同上 |
| main/renderer RED | 红先证 | `RED_FIRST_EXPECTED_FAILURE_OK[main|renderer]=True`, `RED_FIRST_ALL_OK=True` | `channel_a/adapter_red/` |

- 资源：child tree RSS max ≈ **415.7MB**（≤1024）；avail min ≈ **11573.5MB**（≥6144）；未申请重载例外。
- 墙：case 120s / whole 120s / step 30s / stall 30s；实际 13.25s / 9.04s。

---

## 五、MDLT r3（self-iteration suffix 0 / offset 20000）

- 实例：`self-iteration-20000`，复用 SI-0 数据（provider/model 已绑定）；start_dev launcher pid=27032；端口 vite **25173** / cdp **29333** / api **43333** / kernel **24096** / bridge **28770**。
- 启动：25.7s 四口就绪；`window.api.kernel.ensureReady()` 拉起 SI 核 24096（health 200）。
- 前置门（`preflight_pre.json` + `preflight_post.json`）：资源 11529.8 / 9076.2MB（≥6144）；五口领用前全 FREE；token 存在 len=43；审计目录 `.eureka/config` 存在且可写、**起始 0 行**；SI 核 env `EUREKA_BRIDGE_BASE_URL=http://127.0.0.1:28770`；madoka=eureka、`#/agents`、textarea>0、provider `Cherry-deepseek` hasApiKey、default_model=deepseek-flash。
- **审计固定默认路径** `.eureka/config/mode_switch.jsonl`（未设置 `EUREKA_MODE_AUDIT_PATH`）。

### B1（`evidence/b1_ui.json`，适配器 run `20261107T014334Z_20740`）

- 器械自检：CDP page `#/agents`；`[data-eureka-mode-tool]` 命中 1；`eurekaApplyTier=function`；起始 tier=sage。
- 三次真实点击：`sage→command→madness→sage`，每次 DOM `data-eureka-tier` 到达目标、桥 GET 返回对应契约档、审计每次 +1。

```json
{"ts":"2026-11-07T09:43:37.030851+08:00","from":"常规档","to":"指挥档","actor":"ui"}
{"ts":"2026-11-07T09:43:37.908469+08:00","from":"指挥档","to":"狂奔档","actor":"ui"}
{"ts":"2026-11-07T09:43:38.706487+08:00","from":"狂奔档","to":"常规档","actor":"ui"}
```

- `dom_transitions_ok / http_mode_ok / audit_delta_each_1 / audit_count_3 / audit_sequence_ok / audit_ts_increasing` 全 true；`verdict=PASS`。

### B2（`evidence/b2_madness.json`，适配器 run `20261107T014623Z_32140`）

- 进档：真实 UI 点击（首跑 sage→command→madness 已由 B1/首尝试证明；本轮成功 run 起始 tier=madness、桥 GET=狂奔档）。
- 注入器械自检：nonce 在 SI 核库可检索（`hits=1`，session `ses_edabe1044ffear7vmRygzlTXXR`）。
- 事务事件：`accepted → question_asked → human_approved → dispatch_started`
  - `human_approved.payload.decision=allow`，rationale 含 **【疯狂档预授权】**
  - `dispatch_started.payload.agent=Homura`，child_session=`ses_e4c505439ffer0V9hZ2D4ygbAn`
  - `card_present=false`（本 submission 无 U6 行）；U1 preauth 事件 6 条；`oracle_b2=true`
- 诚实留痕（测试器械缺陷 D-T2，非产品缺陷）：首跑因 SI-0 复用数据残留 r2 的 U6 卡片，`INJECT_JS` 误选卡片备注框（`ant-input` 而非聊天输入框）→ 提示词未发送（`UNDECIDABLE`，run `20261107T014344Z_30360`）。已把注入目标改为聊天输入框（placeholder 含「输入消息/Enter」）后复跑 PASS；证据 `evidence/diag_b2_fail.json`、`evidence/diag_dismiss.json`。

### B3（`evidence/b3_human.json`，适配器 run `20261107T014644Z_11980`）

- 进档：真实 UI 点击 `madness→sage`（clicks=1），桥 GET=常规档。
- 注入器械自检：nonce 在 SI 核库可检索（`hits=1`）。
- 事务：仅 `accepted → question_asked`，`status=awaiting_human`，`dispatched=false`。
- question_card：U6 `u6_awaiting_signals` 命中本 submission（question_id=`90b3b78f-...`）；`oracle_b3=true`。

### B4（`evidence/b4_reject.json`，适配器 run `20261107T014700Z_7488`）

| 子项 | 期望 | 实测 | 判定 |
|---|---|---|---|
| 无令牌 POST | 403 | 403 `ModeControlForbidden` | PASS |
| 错令牌 POST | 403 | 403 `ModeControlForbidden` | PASS |
| 模式不变 | 不变 | 常规档→常规档 | PASS |
| 审计不增 | 不变 | 6→6 | PASS |

### 默认审计实际行（`.eureka/config/mode_switch.jsonl`，共 6 行）

| # | ts | from | to | actor | 来源 |
|---|---|---|---|---|---|
| 1 | 09:43:37.030851 | 常规档 | 指挥档 | ui | B1 |
| 2 | 09:43:37.908469 | 指挥档 | 狂奔档 | ui | B1 |
| 3 | 09:43:38.706487 | 狂奔档 | 常规档 | ui | B1 |
| 4 | 09:43:44.729886 | 常规档 | 指挥档 | ui | B2 首跑（进 madness） |
| 5 | 09:44:00.333259 | 指挥档 | 狂奔档 | ui | B2 首跑（进 madness） |
| 6 | 09:46:45.682718 | 狂奔档 | 常规档 | ui | B3（回 sage） |

- 快照：`evidence/audit_snapshot.json`（UTF-8 JSON 数组）。

---

## 六、清理与共享面（诚实登记）

- 方式：按自起 launcher PID 27032 `/T` 终止 + 按本实例端口 owner 精确补刀（均在本实例树/端口内；未按名）。
- 本实例五口 `25173/29333/43333/24096/28770` → **全 FREE**（`cleanup.json verdict=PASS`）。
- 共享桥 8770(pid 11180) 与人类 Cherry 23333(pid 16492)：**前后 owner 不变**，未重启/停止/替换。
- **共享核 4096 owner 在本次窗口内发生外部变更（非本叶所致）**：
  - 本叶启动前（09:42:18/09:42:22）：4096 = opencode **pid 3300**；
  - 清理时（09:47）：4096 = opencode **pid 9892**（create_time 09:45:01）；原 pid 3300 已被 Windows 复用为 `python test_reports/_harness/test_entry_adapter.py --script test_reports/f24gb/channelB/live/run_f13_offset.py ...`（create_time 09:45:27）。
  - 结论：变更发生在 09:45:01，来自其他并行支线（f24gb）的共享核替换；本叶未对 4096 执行任何 kill/restart（本叶 launcher 树与五口均不含 3300/9892）。清理脚本 pre/post 均为 9892，`shared_unchanged=true`。
  - 按 §4.15，属**外部共享面变更**，如实登记、不冒充「全程不变」。
- 资源：清理后 avail≈10871MB。

---

## 七、未闭合项 / 残余（如实登记）

1. **contract（Geass）真实写 `public/` live 验证：未测**（无 `public/` 授权）。
2. **共享桥 8770 未重启/未替换**（正确；旧进程仍在，未验证新码桥部署）。
3. **共享核 4096 外部变更**：窗口内由其他支线替换（pid 3300→9892），本叶未触碰，详见 §六。
4. B2 首跑失败为**测试器械缺陷 D-T2**（注入目标选错 textarea），已修正并复跑 PASS；不作为产品红。
5. 复用 SI-0 数据残留 r2 的 U6 待决卡片（DOM 计数含 1 张历史卡）；B2/B3 判据使用**本 submission 的 U6 行**，不受历史卡影响。

---

## 八、证据索引

| 证据 | 路径 |
|---|---|
| 通道 A GREEN / RED | `channel_a/adapter_green/**`、`channel_a/adapter_red/**` |
| 前置门（前/后） | `preflight_pre.json` / `preflight_post.json` |
| 启动 + owner | `launch.json` / `si_launcher_stdout.log` |
| B1 | `evidence/b1_ui.json` / `evidence/adapter_b1/**` |
| B2（首跑失败 + 复跑 PASS） | `evidence/adapter_b2/**`、`evidence/b2_madness.json`、`evidence/adapter_b2_retry1/**`、`evidence/diag_b2_fail.json`、`evidence/diag_dismiss.json` |
| B3 | `evidence/b3_human.json` / `evidence/adapter_b3/**` |
| B4 | `evidence/b4_reject.json` / `evidence/adapter_b4/**` |
| 红先证 | `evidence/adapter_red/**` / `evidence/red_oracle.json` |
| 默认审计快照 | `evidence/audit_snapshot.json`（源 `.eureka/config/mode_switch.jsonl`） |
| 清理 | `cleanup.json` / `evidence/adapter_cleanup/**` |
| OFFSET 登记 | `test_reports/instances/OFFSET_REGISTRY.md`（r3 领用 + 释放两行） |
