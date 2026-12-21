# f28 C4-b/C4-c 修复复测（dev-25 / offset 25）— 2026-11-03

- 承接：`test_reports/f28/w1/ui_live_20261103/`（组回执 `ses_e6195de06ffeizky7JXQk1lYkz`）
- 缺陷：UI revert/fork 把渲染层回合键 `round_msg_*` 直接交给核 → 核要求 `msg*` → 桥 502。
- 修复：`useMessageOperations.ts` 增加 `toKernelMessageId()`（剥 `round_` 前缀），`revert`/`fork` 回调统一归一；UI state / 展示 id 不变；`MessageMenubar.tsx` 未改（哈希前后一致）。
- 变更档：`.trae/documents/20261103_模块8_f28回滚分叉id归一修复.md`

## 三值判定

| 项 | 判定 | 证据 |
|---|---|---|
| **C4-b revert 端到端** | **已闭合**（本次复测） | UI 点击 → `POST /api/session/ses_e618ad858ffeKLC6Ek8nEEjfol/revert` body `{"messageID":"msg_19e8eebdc001F4gxhzGTojYuHu"}` → **200**；核侧消息集含该 id（`f28_fix_live.json#revert` / `#kernel_after_round`） |
| **C4-c fork 端到端** | **已闭合**（本次复测） | UI 点击 → `POST .../fork` body `{"messageID":"msg_19e8eebdc001F4gxhzGTojYuHu"}` → **200**，返回子会话 `ses_e6170c5f8ffeMlH621KjD0pntI`（`f28_fix_live.json#fork`） |
| C4-d compact 门控 | **已闭合（回归保持）** | fresh sage 菜单 `[revert,fork]`（无 compact，`sage_gating.json`）；sage `POST /summarize`=**403**；command 菜单含 compact 且桥 `self_compaction_exposed=true` |
| C5-a/C5-b Topics | **仍未闭合（本波未动）** | 数据源缺口；写面清单见文末 |

> 说明：无 reload 的档位切换后，MessageMenubar 的 compact 可见性可能滞后一帧（sage 菜单仍显示 compact）——**修复前的既有 UI 行为**，前一轮 `ui_live_20261103/f28_ui_live2.json` 的 `sage_menu_no_reload` 同样为 3 项；桥侧门控始终正确（403 / `self_compaction_exposed=false`）。fresh mount（reload 后）菜单为 `[revert,fork]`，与 C4-d 判定口径一致。

## 红先证（两跑）

```
python check_fix.py red     # 期望 rc=1，6 条反事实断言全部 AssertionError
python check_fix.py green   # 期望 rc=0，21/21 PASS
```

- RED：`red_first_RED.txt`（6 条反事实失败 → 判据非恒真）
- GREEN：`green.txt`（J1–J21 全 PASS，含 revert/fork 200、msg*、核侧 id 命中、compact 门控、reload 自检、三档观测）

## 器械自检

| 类 | 证据 |
|---|---|
| 注入类 | `f28_fix_live.json#self_check`：`needle_in_kernel_http=true`、`needle_in_kernel_db=true`、`needle_in_dom=true` |
| DOM 类 | `dom_message_anchor_hits=6`、`dom_menubar_show=1`、`capAnchors=2`（`dom_dump.json`） |
| reload 类 | `sage_gating.json#reload_check`：`timeOriginChanged=true`、`navTypeReload=true` |
| 点击可信性 | 网络录制到真实 `POST .../revert|fork`（postData 原文 + 桥响应体，非合成） |
| UI 缺陷形态对照 | `self_check.ui_round_id_observed=true`（UI 侧仍为 `round_msg_*`），而请求体为 `msg_*` |

## f26 回归（抽验）

- 三档均被观测：`tiers_observed=["command","madness","sage"]`（`f28_fix_live.json#tier_transitions`）。
- 桥字段一致：sage `self_compaction_exposed=false`、command/madness `true`；`review_court_active=true` 三档均在（`bridge_mode_sage/command/madness`）。
- UI `data-eureka-tier` 与 `localStorage eureka.mode.tier` 一致（`sage_gating.json`、`dom_dump.json`）。
- 结论：**三态 toggle / 三档未被本修复破坏**。

## 通道 A 回归

- `vitest run --project renderer`：`useMessageOperations.f28.test.ts` + `messageMenubar.f28.test.ts` → **2 files / 16 tests passed**（`vitest_channelA_renderer.txt`）。
- `tsgo --noEmit -p tsconfig.web.json`：仅 2 条**既有**测试文件错误（`R2C1DetailSafe.r2c1.test.tsx` 的 `ISO_DEPTH_FACTOR/ISO_SLOT_FACTOR`，与本修复无关），`useMessageOperations.ts` 零错误（`typecheck_web.txt`）。
- （`vitest_channelA.txt` 中的 renderer-browser "No test files found" 是 project include 不含这两个纯函数/静态测试文件，非代码失败。）

## 改动与回滚

- 变更文件：`cherry-studio-v1.9/src/renderer/src/hooks/useMessageOperations.ts`（+14/-0 语义行，diff 见 `diff.patch`）。
- 未改：`MessageMenubar.tsx`（前后 SHA256 相同：`341F360D…`）。
- 哈希清单：`pre/pre_manifest.json`（`58DD782C…` → `post_manifest.json` `EB637BAA…`）。
- 回滚：用 `pre/useMessageOperations.ts` 覆盖回原路径即可。

## 资源与清理

- 资源门：起 dev 前 avail **12.74GB**；启动后 **10.79GB**；复测期最低 **10.58GB**（均 ≥6144MB）。
- 本实例树 RSS 峰值观测 **1.84GB**（launcher 树，`resource_snapshot.json`）。
- 清理：`dev25_cleanup.json` — 自管 PID 精确停止（launcher 32272 + 树；未 /T、未按名）；5198/9358/23358 三口 closed；共享核 4096=30864 / 桥 8770=25880 / 人类 23333=3620 **前后 owner 不变**（未重启）。

## C5 / Topics 仍缺的写面区段（未授权，本波不动）

| 文件 | 行段 | 缺口 |
|---|---|---|
| `cherry-studio-v1.9/src/renderer/src/pages/home/Tabs/index.tsx` | `:123-128`（`<Topics ...>` 渲染点） | 未传 `getSessionState`（**明确不在 H 组授权内**） |
| `cherry-studio-v1.9/src/renderer/src/pages/home/Tabs/TopicsTab.tsx` | `:1-18` | wrapper 未接收/透传 `getSessionState` |
| `cherry-studio-v1.9/src/renderer/src/pages/home/Tabs/components/Topics.tsx` | `:72-82`（prop 类型 + `resolveTopicSessionState`）、`:612`、`:679-684`（徽标渲染） | 组件已实现，输入恒 undefined → 徽标不可达 |
| 数据源 | `R/hooks/useTopic.ts`（f29 共享命名链）邻域 | 无 topic→revert/fork 状态生产者；需与 f29 命名链协同设计 |

## 复算

```
python test_reports/f28/w1/ui_fix_20261103/check_fix.py red
python test_reports/f28/w1/ui_fix_20261103/check_fix.py green
```
