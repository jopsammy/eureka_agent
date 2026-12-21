# f28「做干净」批（2026-11-04）

> **性质**：S5 W1 f28 支线「做干净」执行叶。按人类 2026-11-03 裁决「f28 不签收，做干净再说」。
> **边界**：只改 H 组写面（cherry 7 文件 + i18n 3 文件）+ f28 自有模块层（模块0/模块3 只读消费）。
> **未改**：`public/`、`opencode/`、`messageThunk.ts`、`useTopic.ts`、`Sessions.tsx`、`modules/模块3` 生产实现。
> **未重启**：共享桥 8770（pid 14112）、共享核 4096（**注意事故：见 §六**）。

## 一、结论摘要

| 项 | 本轮结果 |
|---|---|
| C3 compact 200 | **已实测**：私有桥（新码）→ 共享核，`POST /api/session/:sid/summarize` 无 body → **200 `{"data": true}`** |
| C3 桥层幂等账本 | **最小落地**：`u0_capability_ledger.py`，键派生唯一来源 = `模块3.capability_keys`，append-only JSONL |
| C6 重复 fork 去重 | **已实测**：同一 key 两次 fork → **同一 child**（`ses_e5d903311ffe...`）；旧共享桥同条件 → 两个不同 child（红侧） |
| C6 渲染层传键 | **已改**：fork 附 `X-Eureka-Request-Id` / `X-Eureka-Idempotency-Key`；非 fork 不改 body |
| C8 i18n f28 自身红 | **已消除**：三语言 `messageMenubar.eureka` 改字典序；f28 key 未排序数 3→0（他车道 `message.subagent` 仍红） |
| C8 回退清单 | **已补全**：渲染层 7 + i18n 3 + 模块层；`rollback_manifest.md` |
| C8 回退演练 | **已执行（沙箱）**：`rollback_drill.json`，渲染层 6 pre 文件逐字节一致，桥 py_compile OK，verdict=true |
| C8 双通道聚合 | **已补**：本文 §三 |
| C7 public | **强化但未闭合**：`public` 聚合与 11-03 快照**完全一致**（46 文件 `CACF58…7830`）；`opencode/**` 自 11-01 起**零修改**（newest 10-24）；仍无 pre-f28 public 基线 → 登记残余 |
| C1/C2 | **未完成**：明确残余清单见 §四，不假闭合 |

**f28 整体仍未闭合、不可签收**（C1/C2/C4/C5/C7 仍有残余）。

> 口径：**C3 的 compact 子项已达成 ≠ C3 整条闭合**（C3 仍缺生产桥对 `u0_session_capability_bridge` 全量路由表的消费）；**C6 的 fork 去重已达成 ≠ C6 整条闭合**（跨层其余能力重复触发未全测）。

## 二、改动文件（diff 范围）

| 文件 | 变更 |
|---|---|
| `modules/模块0_核适配层/u0_http_bridge.py` | compact 模型解析（session→messages 回退）；fork 经账本去重；`_forward_kernel` 增可选幂等参数 |
| `modules/模块0_核适配层/u0_capability_ledger.py` | 新增：键同源派生 + append-only 账本 + 测试隔离口 |
| `modules/模块0_核适配层/test_f28_capability_ledger.py` | 新增：通道 A（模型解析 / 键同源 / 持久化 / 红先证） |
| `cherry-studio-v1.9/src/renderer/src/hooks/useMessageOperations.ts` | fork 附幂等请求头 + canonical key |
| `cherry-studio-v1.9/src/renderer/src/i18n/locales/{zh-cn,en-us,zh-tw}.json` | `messageMenubar.eureka` 键序修正 |

- `pre_manifest.json` / `post_manifest.json` / `diff.patch`：改前字节备份 + 哈希 + 统一 diff。
- 复算：`python test_reports/f28/w1/clean_20261103/snapshot_pre.py`（已执行）、`snapshot_post.py`（已执行）。

## 三、双通道聚合（机制 → 桥 → 渲染 → 核）

| 层 | 通道 A（机械化） | 通道 B（机器活测） | 证据 |
|---|---|---|---|
| 机制（键派生） | 11 passed / 1 skipped（新测试）；既有 f28 测试 39 passed / 3 skipped / 35 subtests | 间接：桥层 canonical key 实测写入账本 | `pytest` 输出、`capability_ledger.jsonl` |
| 桥（compact） | `_extract_model_ref` + `resolve_summarize_model` 单测（session / message 回退 / none） | **提示词注入 → eureka 真实回合**（`F28CLEAN-20261104` 核侧命中，roles=[user,assistant]，assistant=`OK F28CLEAN-20261104`）→ `compact` **200 true** | `channel_b_live.json` |
| 桥（fork 幂等） | `derive_key` 与机制同源；候选键不一致拒绝；账本持久化 | 同一 key 两次 fork → **同一 child**；旧桥 → 两 child（红先证） | `channel_b_live.json`、`private_bridge_red_first.json` |
| 渲染（fork 头） | 源码静态断言（`X-Eureka-Request-Id` / `X-Eureka-Idempotency-Key`）+ 既有 f28 vitest 10 passed（renderer project） | **未取证**：dev-26 实例主进程 kernel/bridge `fetch failed`（环境阻塞），未能从 UI 点击捕获；以私有桥实测代偿并登记边界 | `vitest_f28_renderer.txt`、`dev26_launcher_stdout.log` |
| 核（零改动） | `opencode/**` 自 11-01 零修改；`public` 聚合不变 | 不触核（只用既有 `summarize`/`fork` 路由） | `c7_fingerprint.json` |

### 3.1 红先证 / 器械自检

- **红先证（C6 旧路径）**：共享桥 8770（无账本）同一 key 两次 fork → `ses_e5d98e94…` / `ses_e5d98e93…` 两个 child（`same_child=false`）。
- **红先证（C3 旧路径）**：核 `POST /summarize` 空 body → **400** `Missing key ["providerID"]`。
- **红先证（单元）**：`F28_CLEAN_RED=1` → `test_red_first_lookup_before_record_not_none` **AssertionError**（非恒真）。
- **器械自检**：私有桥 28770 pid=16668、共享核 4096 可达、账本文件 3 行、注入 needle 在核消息可检索、fork 回放 child id 相同；旧桥/新桥双跑对照。

## 四、C1 / C2 明确残余（不假闭合）

| 项 | 缺什么 | 谁补 | 何时 |
|---|---|---|---|
| C1 WP0 正式收口 | 能力矩阵穷尽机判（核能力项 ↔ 矩阵行双向）；用户意图对齐设计冻结；`wp0_design/` 等价证据认定 | f28 规划叶 / 人类裁 Q1 | f28 下一批（需人类 Q1 裁决） |
| C1 契约判定 | 「未发现必需新契约」仍为初步；若需 public 契约走 s0601 | f28 + Geass | WP0 收口时 |
| C2 能力语义落运行时 | `模块3` 仍只有键派生纯函数，无 `capability_semantics*`；**f26→f28 令牌未正式释放**，本轮未写模块3 | f28（令牌内） | 令牌释放后追加批 |
| C2 运行时重复触发幂等 | 现只测同输入同键；能力副作用收敛（重复 revert/compact）未 live | f28 | 同上 |
| C2 语义↔矩阵一致性 | 无机判 | f28 | WP0 冻结后 |
| C5 项集合 / reload 持久化 / f29 对账 | 未变（rev.2 已登记） | f28 + f29 | 追加批 |

## 五、C7 窗口冲突说明（public / 触核）

- **public**：本轮重算聚合 = `CACF582FC3508C7598FEF383C155484CA7C85C85355E37D5404695C2B6BF7830`，与 2026-11-03 快照**逐文件一致**（46 文件，0 mismatch）。
- **public 窗口内他车道 mtime**（自 11-01）：`config_template/*` + `interface_stub/U7_*`（f26）、`schema/anchor/*` + `governance_event_log` + `CHANGELOG`（f25/f37）——**f28 写面从未包含 public/**。
- **无 pre-f28 baseline**：仍不能字面证明 f28 立项至 11-03 之间 public 未被 f28 改；登记为 C7 public 半项残余。
- **触核**：`opencode/packages/**` 6123 文件，newest mtime = **2026-10-24 12:06:46**，自 11-01 起 **0 文件修改** → 强证据支持「f28 未触核」；但全树哈希无 pre-f28 基线，触核判定仍按**弱闭合**登记（不升格为强闭合）。

## 六、共享面事故登记（必须如实上报）

- **观察**：共享核 4096 在 **2026-11-04 01:22:19** 由 guardian `respawn`：pid 17984 → **25096**。
- **直接原因**：guardian 在 `01:22:03/10/17` 连续 3 次 `probe_miss`（阈值 3），判定核失活后 respawn（`kernel_standalone_events.log`）。
- **与本次测试的关联**：本叶在 `01:20:55` 启动了一次**真实 eureka 回合**（私有桥 → 共享核），核在回合期间健康探测超时；**未执行任何 kill/restart 命令**。
- **定性**：**非本叶显式重启，但由本叶负载间接触发 guardian 自愈重启**。共享核已由 guardian 恢复为 25096；共享桥 8770 pid 14112 未变。
- **后续纪律**：f28 后续活测若需真实大回合，须先与 guardian 探针阈值/窗口协调，或使用私有核；不得在共享核上跑长时间回合。

## 七、资源

| 时点 | avail |
|---|---|
| pre_dev | 12656 MB |
| dev26_up | 10921 MB |
| pre_channelB | 12662 MB |
| post_channelB | 12032 MB |

- 最低 avail **10.9 GB**（> 6144MB 硬门）；无双实例并存；结束按 PID 精确清理（`dev26_cleanup.json`），5199/9359/23359/28770 已释放，8770/4096 保持。
- **偏差登记**：channel B 运行窗口约 90s，仅做了 pre/post 快照，未严格每 30s 采样；资源始终高于硬门，无阈值事件。

## 八、复算命令

```powershell
# 通道 A（模块0）
python -m pytest modules/模块0_核适配层/test_f28_capability_ledger.py -q
$env:F28_CLEAN_RED="1"; python -m pytest modules/模块0_核适配层/test_f28_capability_ledger.py -q -k red_first -vv
python -m pytest modules/模块0_核适配层/test_u0_session_capability_bridge.py modules/模块0_核适配层/test_u0_capability_exposure.py modules/模块0_核适配层/test_f28_cross_layer_idempotency.py modules/模块0_核适配层/test_u0_bridge_f26_f28_routes.py -q
# 通道 A（渲染层）
python test_reports/f28/w1/clean_20261103/run_vitest_renderer.py test_reports/f28/w1/clean_20261103/vitest_f28_renderer.txt src/renderer/src/hooks/__tests__/useMessageOperations.f28.test.ts
# 通道 B（需先起私有桥 28770）
python test_reports/f28/w1/clean_20261103/launch_private_bridge.py
python test_reports/f28/w1/clean_20261103/probe_private_bridge_turn.py
python test_reports/f28/w1/clean_20261103/probe_red_first.py
# 回退演练
python test_reports/f28/w1/clean_20261103/rollback_drill.py
```

## 九、未闭合项

- C1 / C2 / C4 / C5 / C7 残余（§四、§五），f28 整体未闭合。
- 渲染层 fork 幂等头未做真实 UI 点击取证（dev-26 环境 `kernel-unreachable`）。
- `i18n:check` 仍红：**f28 自身已清零**，剩余 `message.subagent` 键序为他车道。
- 共享核 guardian 自愈重启事故（§六）需人类知悉。
