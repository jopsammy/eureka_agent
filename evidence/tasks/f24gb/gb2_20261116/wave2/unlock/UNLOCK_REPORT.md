# GB2 Wave2 · L-A 解锁报告（fixture / preflight）

> 叶：L-A（fixture/preflight 解锁）｜组：f24-golden-baseline / GB2 Wave2｜日期：2026-11-18
> 边界：只交付「解锁」单元。**不宣称** B2 / RT2 / A2 / GB1 / 136 / 基线闭合。
> 唯一入口：`test_reports/_harness/test_entry_adapter.py`（全部正式执行/复跑/取证）。六值原样，`BLOCKED`/`UNDECIDABLE` 不改写为 PASS。

---

## 0. 一句话结论

| 项 | 结论 |
|---|---|
| U-1 fixture 模型绑定 | **DONE**：dev-45/46/47 `agents.model='deepseek:deepseek-flash'`，仅改 `agents.model` 单列，备份 md5 与原始 pre-bind 一致（`bind_audit.json` all_ok=true） |
| U-2 preflight stale | **DONE**：`preflight_runtime.py` 15 项 runtime 派生；绑定态 dev-45 **15/15 PASS**；未绑定态 **BLOCKED(instance_agent_model_unbound)**；红先证 pair_ok=true |
| live 红先证 nonce pair | **前提被证伪**：未绑定实例**照样**跑出真实 agent turn（非零 nonce）。`pair_ok=false`，并定位 Wave1「nonce 找不到」的真因 = 探针器械缺陷（D-T2） |
| 对 Wave2 的影响 | 模型绑定仍是**模型身份**约束（item 15 / 强制模型 ID），但**不是** agent turn 的前置条件；L-C 的 UND 归因需按本报告更正 |

---

## 1. 交付物索引（全部 `test_reports/f24gb/gb2_20261116/wave2/unlock/`）

| 文件 | 内容 |
|---|---|
| `model_bind_dev45.json` / `_dev46` / `_dev47.json` | 各实例 db path、md5 before/after、备份路径、rows before/after、model_set |
| `agents.db.before_model_bind_dev45/46/47` | 备份（md5 与原始 pre-bind 一致，见 §2） |
| `bind_audit.json` | 只读复核：备份=pre-bind 态、当前=绑定态、`updated_at`/`created_at` 未变、仅 model 列变 |
| `bind_summary.json` | 三实例汇总（all_bound=true） |
| `preflight_runtime.py` | 可复用 15 项 runtime 派生解析器（14 项逐项不变 + 第 15 项 `instance_agent_model`） |
| `preflight_runtime_45.json` | 绑定前 + 绑定后两阶段（含 15 项逐项结果、runtime 派生明细、复算命令） |
| `preflight_runtime_45_pre_bind.json` / `_post_bind.json` | 两阶段原始证据 |
| `preflight_red_first.json` | 15 项判据的红先证 pair（RED 3 条反事实 + GREEN 3 条 + 6 个反例） |
| `nonce_pair_dev45.json` | live 红先证：RED/GREEN 两阶段 + pair 判定 + finding |
| `nonce_red_dev45.json` / `nonce_green_dev45.json` | 两阶段原始证据 |
| `launch_offset.py` / `stop_offset.py` / `launch_dev45.json` / `stop_dev45.json` | 自建实例起停（stale sidecar 只读修正、按自身 PID 树精确清理） |
| `logs/dev-45.out.log|err.log` | 实例日志 |
| `adapter_runs/**` | F40 适配器逐案证据（result/time_wall/preflight/cmd/stdout/stderr/progress/resources/orphans） |
| `fixture_prepare` 回归 | `fixture_regression/red_first.json`（既有静态 pair 仍 PASS） |
| `diag_*.py` | 排障用只读 DOM 探针（非结论证据，保留以便复现） |
| `GROUP_CONTRACT.md` 对照 | 交付口径一致（六值 / 时间墙 / 资源门 / 清理纪律） |

---

## 2. DB 变更与回滚（三实例）

**变更**：`UPDATE agents SET model='deepseek:deepseek-flash' WHERE type='eureka'`（**仅 model 单列单行**）。

| dev | 备份 md5（= 原始 pre-bind） | 备份=pre-bind 态 | 当前 md5 | 当前 model | updated_at 保持 | 仅 model 列变 | 审计 |
|---|---|---|---|---|---|---|---|
| 45 | `9f068969a77d5e4b82f31aaf3a7bbdfc` | 是（model=''） | `b1bcf7ebbb4f44fa42c1dc2008f90472` | `deepseek:deepseek-flash` | 是 | 是 | AUDIT_OK |
| 46 | `d73bc8e7c055d3b631ab4ee1b701daeb` | 是（model=''） | `a3af50ec46f53791db329fb53056b4ae` | `deepseek:deepseek-flash` | 是 | 是 | AUDIT_OK |
| 47 | `753de2c76c2edc1b5b5db95310a906ff` | 是（model=''） | `6d63181cd3100331e66e793badd5580d` | `deepseek:deepseek-flash` | 是 | 是 | AUDIT_OK |

> **口径说明（重要，未静默）**：第一轮写入同时改了 `updated_at` → 渲染层 zod `z.iso.datetime()` 拒绝 → UI `Failed to list agents. Error: Not a valid Agents array.`（agents 页 textarea 消失）。第二轮为**修复**：只写 `model`，并把 `updated_at` 从备份恢复；`model_bind_dev*.json` 的 `db_before.md5` 是**修复轮入口** md5，故 `backup_md5_equals_before=false`；**备份与"原始 pre-bind"的一致性由 `bind_audit.json` 断言**（`backup_is_prebind=true`、`backup_md5` 即原始 pre-bind md5）。

**回滚**：`copy agents.db.before_model_bind_dev<N> → instances/dev-<N>/userData/Data/agents.db`（实例须先停）。回滚后 `agents.model=''` = 变更前态。

---

## 3. 前置门 15 项逐项机判（offset 45）

`preflight_runtime.py`：逐键读 `test_reports/runtime_ports_dev-45.json`（**每键独立**，不再整表回退）+ 实际 LISTEN owner 对账；kernel 取 runtime 值（23336），legacy 4096 仅作 runtime 缺失时的回退（`kernel_source` 显式记录）。14 项判据名与语义与 `live_window/preflight_offset.py` 一致；第 15 项为新增。

| # | 判据 | pre_bind（未绑定） | post_bind（已绑定） |
|---|---|---|---|
| 1 | instance_ownership | PASS | PASS |
| 2 | ports_match_spectrum | PASS | PASS |
| 3 | ports_owned_live | PASS | PASS |
| 4 | owner_matches_instance | PASS | PASS |
| 5 | human_cherry_untouched | PASS | PASS |
| 6 | kernel_api | PASS | PASS |
| 7 | agent_api | PASS | PASS |
| 8 | route_agents | PASS | PASS |
| 9 | textarea_ready | PASS | PASS |
| 10 | madoka_eureka | PASS | PASS |
| 11 | provider_model_key | PASS | PASS |
| 12 | avail_floor | PASS | PASS |
| 13 | probe_rss_under_1g | PASS | PASS |
| 14 | instance_rss_under_1g | PASS | PASS |
| 15 | **instance_agent_model** | **FAIL** | **PASS** |
| — | 聚合 | **BLOCKED / instance_agent_model_unbound** | **PASS（15/15）** |

- post_bind 实测：`elapsed_s=7.5`、`avail=9227MB`、probe RSS 43.4MB、instance RSS 475.2MB。
- 端口对账（post_bind）：vite 5218 / cdp 9378 / api 23378 / kernel 23336 / bridge 8770 全部 LISTEN，owner 与 runtime pid 一致；桥 `/healthz.kernelBaseUrl=http://127.0.0.1:23336` 与 runtime kernel 一致。
- 复算：
  ```powershell
  python test_reports/_harness/test_entry_adapter.py `
    --script test_reports/f24gb/gb2_20261116/wave2/unlock/preflight_runtime.py `
    --script-arg --offset --script-arg 45 `
    --script-arg --stage --script-arg post_bind `
    --case-id w2-la-preflight-45-postbind
  ```

---

## 4. 红先证

### 4.1 前置门判据红先证（`preflight_red_first.json`，纯静态、无 spawn）

| 侧 | 断言 | 结果 |
|---|---|---|
| RED-1 | 「绑定态必须**不**通过」→ 期望抛 AssertionError | raised=true（实际 ok=True） |
| RED-2 | 「未绑定态聚合必须 PASS」→ 期望抛 AssertionError | raised=true（实际 BLOCKED/instance_agent_model_unbound） |
| RED-3 | 「全绿聚合必须 BLOCKED」→ 期望抛 AssertionError | raised=true（实际 PASS） |
| GREEN-1 | 绑定态 → ok=True | passed |
| GREEN-2 | 全绿聚合 → PASS | passed |
| GREEN-3 | 未绑定聚合 → BLOCKED + 精确 reason | passed |
| 反例 6 条 | empty / NULL / 纯空格 → `_unbound`；错串 → `_mismatch`；混合行 → `_unbound`；无 eureka 行 → `_missing` | 6/6 passed |

`pair_ok=true`，`negatives_ok=true`（复算：`python .../preflight_runtime.py --red-first`）。

### 4.2 live nonce pair（`nonce_pair_dev45.json`）

- 器械：真实 UI 注入（native setter + `Input.insertText` + Enter）+ 核侧 `/session` 与 `/session/:id/message` 扫描。
- **RED（未绑定，`intentional_red_first=true`，门仅 item 15 不过）**：注入成功（composer 键入→清空），扫描 1 个会话，**nonce 命中 1（assistant 1）** → **RED_NOT_CONFIRMED**（前提「未绑定 → nonce 0」被证伪）。
- **GREEN（已绑定）**：同一探针 → 新会话 `ses_gvbtexedcxpmhetyoclnlx7q`，用户+assistant 各 1 次 nonce，**命中 1** → **GREEN_CONFIRMED**。
- `pair.ok=false`：负对照不成立（RED 也是 1），故该 pair **不得**用作"绑定解锁 turn"的判别器。

**三条必须上报的发现（比 pair 本身更重要）**

1. **D-T2 器械缺陷（Wave1 UND 的真因）**：`live_common.kernel_sessions()` 只接受裸 JSON 数组，而 prokaryon 核 `GET /session` 返回 `{"sessions":[...]}` → 静默 `[]` → `find_nonce_sessions` 永远扫 0 个会话。Wave1 的「核侧找不到 nonce」**不是** fixture 阻塞的证据。本叶已在 `nonce_pair.scan_nonce()` 改为方言感知读取，并输出 `instrument_readable`（不可读 → UNDECIDABLE，绝不写 0）。
2. **U-1 前提更正**：`agents.model=''` 时，注入仍然产生真实 agent turn（内核配置默认模型执行）。因此绑定买到的是**模型身份**（强制 `deepseek:deepseek-flash`、item 15、渲染层会话继承），**不是**「turn 能否发生」。→ Wave1 的 fixture 根因归因需按此更正。
3. **会话复用 409（L-C 必读）**：某会话一旦 `terminal`，UI 仍把后续发送指向它 → `HTTP 409 EUREKA_SESSION_TERMINAL（终态后不可再 prompt）`，且用户消息只进本地视图、不落核。探针必须先取得**全新会话**：真实指针点击 `添加会话`（必须落在 `<button>` 上并派发 mouse 事件；`element.click()` 无效），或用 F5 reload 后先点 `添加会话`。本叶已在探针内固化该前置，并输出 `fresh_session.attempts`。

live pair 复算（两段）：
```powershell
python test_reports/_harness/test_entry_adapter.py `
  --script test_reports/f24gb/gb2_20261116/wave2/unlock/nonce_pair.py `
  --script-arg --offset --script-arg 45 `
  --script-arg --stage --script-arg red_unbound `
  --script-arg --preflight-json --script-arg test_reports/f24gb/gb2_20261116/wave2/unlock/preflight_runtime_45_pre_bind.json `
  --script-arg --intentional-red-first --case-id w2-la-nonce-red
# 同上，把 --stage 换成 green_bound、--preflight-json 换成 ..._post_bind.json、去掉 --intentional-red-first
```

---

## 5. 资源

| 指标 | 值 |
|---|---|
| 成功案 avail_min | **8133.8MB**（green r7） |
| 全量 avail_min | 6120.4MB（red r4，触发 `BLOCKED(resource_avail_low)`，未 spawn 成功/已被 kill） |
| 探针 child RSS max | 128.0MB（远低于 1024MB；未用 2048 重载例外） |
| 适配器 RSS max | 29.2MB |
| F40 `--mem-cleaner` | 启用 3 次（r2/r3/r4），均 `relieved=false`（+0~244MB），**未替代资源门** |
| 手动纾困（一次性、非测试内） | `WinMemoryCleaner.exe /StandbyList` + `/WorkingSet`：avail 6.27GB → 9.18GB → 12.6GB，此后各案稳定在 8.1~12.6GB |
| 时间墙 | 单案 ≤120s（实际最长 68s）、stall 30s、step 30s；探针内建整轮墙（preflight 110s / nonce 105s）与 `finally` 清理 |

> 背景：本机 28.4GB / 并行有 4 个 `opencode.exe` 会话（~4.3GB）+ `Memory Compression` ~1.9GB，avail 长期在 6.1~6.9GB 徘徊，是 r2/r3/r4 触 `resource_avail_low` 的直接原因；**未放宽任何资源门**。

---

## 6. 共享面与清理

| 共享面 | 进入前 | 退出后 |
|---|---|---|
| 共享核 23336 | pid 9712 | pid 9712（未重启/未替换） |
| 共享桥 8770 | pid 28480 | pid 28480（只读 attach；sidecar 仅本地只读副本） |
| 人类 Cherry 23333 | pid 19856 | pid 19856（未触碰） |
| dev-58 / dev-64 | 未触碰 | 未触碰 |

- 清理：`stop_offset.py` 只按 `launch_dev45.json`（launcher pid）+ `runtime_ports_dev-45.json`（runtime pid）树 `taskkill /PID <pid> /T /F`；三次 stop 均 `own_ports_all_free=true`、`pids_still_alive=[]`、`shared_unchanged={23336:true,8770:true,23333:true}`（见 `stop_dev45.json`，最后一次为终态）。
- **dev-45 已释放**（当前未运行，端口 5218/9378/23378 无监听），交 L-C 重新 boot。
- 适配器逐案 `orphans.json` 均无孤儿（`conhost` 例外由适配器自行归类）。

---

## 7. 残余 / 阻塞（owner + 最小下一步）

| # | 项 | 状态 | owner | 最小下一步 |
|---|---|---|---|---|
| R-1 | Wave1「fixture 阻塞 turn」归因 | **需更正** | GB2 lead / L-C | 采用本报告 §4.2 发现 1/2：UND 归因为 D-T2 器械缺陷；fixture 绑定按"模型身份"口径重述 |
| R-2 | 会话复用 409（terminal 会话吞掉后续 prompt） | 已知陷阱 | L-C | 每次注入前走 `open_fresh_session` 逻辑（`添加会话` 真实指针点击 / reload）；`nonce_pair.py` 已实现，可直接复用 |
| R-3 | 核会话列表/镜像方言不一致（`{"sessions":...}` vs 裸数组） | PRODUCT_GAP 候选 | L-B / 产品侧 | 后端 `EurekaAgentService` 日志已示 `kernel session list payload shape invalid`；属查询面判定，交 L-B 登记（不伪造，不新增产品端点） |
| R-4 | 渲染层 `Not a valid Agents array` 对 `updated_at` 极敏感 | 已知陷阱 | 全体 | 任何 fixture 写 DB **只改目标列**，勿写非 ISO `updated_at`；`bind_audit.py` 可作回归 |
| R-5 | 内存余量在门线上（6.1~6.9GB 波动） | 环境风险 | L-C | 起实例前先 `/StandbyList` + `/WorkingSet`；并行 2 offset 前先测 avail；持续 <6144 → 降单实例 |
| R-6 | `model_bind_dev*.json` 的 `db_before.md5` 语义 | 已说明 | lead | 以 `bind_audit.json` 为准（`backup_md5`=原始 pre-bind） |

---

## 8. 交 L-C 的消费契约

1. **前置门**：`preflight_runtime.py --offset <N> --stage post_bind` 必须 **15/15 PASS**；任一失败 → 不注入（`instance_agent_model_*` 直接 `BLOCKED`）。
2. **模型**：`deepseek:deepseek-flash`（三实例已绑定；DSB 纪律：真实 provider 模型 ID 固定 `deepseek-flash`）。
3. **每次注入前取新会话**：terminal 会话会以 409 吞掉 prompt（R-2）。
4. **核侧读数**：用方言感知读取（本叶 `scan_nonce()` 或等价实现），**不要**再用只接受裸数组的 `kernel_sessions()` 判"nonce 不存在"。
5. **资源**：先纾困再起实例；单案 ≤120s；超门即 `BLOCKED`。

---

## 9. 状态声明

- 本叶交付 = 「fixture 模型绑定 + 15 项 runtime 前置门 + 红先证 + 器械纠偏」。
- **未宣称**：GB2 / B2 / RT2 / A2 / GB1 / 136 / 基线可信闭合。
- `RED_NOT_CONFIRMED` 与 `pair.ok=false` 为**如实结论**，不改写为绿。
