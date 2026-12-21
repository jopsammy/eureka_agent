# f28 rollback manifest（C7/C8 叶补全，2026-11-04）

> 本清单在 clean2 `rollback_manifest.md` 基础上补入本批（C2/C6/C45）文件；**保留既有 clean2 清单**。
> 回退 = 按 `pre_source` 恢复字节；新增文件回退 = 删除。证据：`rollback_drill_20261104.json`。

## 一、模块0（本批 C6）

| 文件 | pre SHA256 | post/current SHA256 | 回退动作 |
|---|---|---|---|
| `modules/模块0_核适配层/u0_capability_ledger.py` | `59FADEDC2AB9B5E9…` | `6D4CB66C765B52D9…` | restore pre |
| `modules/模块0_核适配层/u0_http_bridge.py` | `00B96B79253FB482…` | `52E1A2E31F567D8D…` | restore pre |
| `modules/模块0_核适配层/u0_session_capability_bridge.py` | `5D0B826B2A3A3A8D…` | `EE2F3255503D38CE…` | restore pre |
| `modules/模块0_核适配层/test_f28_capability_ledger.py` | `A793B661589A77CA…` | `2CF414B5FA44E86E…` | delete/restore prior (no byte backup; pre hash only) |
| `modules/模块0_核适配层/test_f28_cross_layer_idempotency.py` | `FD28C4CDE19E28F5…` | `C53E946CDD6BB0BE…` | delete/restore prior (no byte backup; pre hash only) |

## 二、模块3（本批 C2）

| 文件 | pre | post/current SHA256 | 回退动作 |
|---|---|---|---|
| `modules/模块3_控制面闸门/capability_semantics.py` | 不存在（本批新增） | `47BB33D395DB7AF2…` | delete (new file) |
| `modules/模块3_控制面闸门/test_capability_semantics.py` | 不存在（本批新增） | `3BB274FCA0C0F802…` | delete (new file) |

## 三、渲染层 H 组（clean2 6 文件 + 本批 2 文件；含 useTopicState）

| 文件 | pre SHA256 | post/current SHA256 | 回退动作 |
|---|---|---|---|
| `cherry-studio-v1.9/src/renderer/src/hooks/useTopicState.ts` | `65A8C7EBA030286A…` | `68DCD0900370B1F5…` | restore pre |
| `cherry-studio-v1.9/src/renderer/src/hooks/useMessageOperations.ts` | `D86474AB7C9D8028…` | `28D1832D68C73DEC…` | restore pre |
| `cherry-studio-v1.9/src/renderer/src/hooks/useTopic.ts` | `D940EF5CA5FB0904…` | `D940EF5CA5FB0904…` | no-op (unchanged) |
| `cherry-studio-v1.9/src/renderer/src/pages/home/Messages/MessageMenubar.tsx` | `341F360DB6754CAA…` | `341F360DB6754CAA…` | no-op (unchanged) |
| `cherry-studio-v1.9/src/renderer/src/pages/home/Tabs/components/Topics.tsx` | `6CD02CE4A4B99D6F…` | `6CD02CE4A4B99D6F…` | no-op (unchanged) |
| `cherry-studio-v1.9/src/renderer/src/pages/home/Tabs/index.tsx` | `C50448AB7C3608EC…` | `84D2AB865FAD079B…` | no-op this batch (clean2 delta) |
| `cherry-studio-v1.9/src/renderer/src/pages/home/Tabs/TopicsTab.tsx` | `6E60997E3E616F1D…` | `6F1DA5442003E66B…` | no-op this batch (clean2 delta) |
| `cherry-studio-v1.9/src/renderer/src/pages/agents/components/SessionItem.tsx` | `F78FF30CFB9AB530…` | `F53A0391611C246E…` | no-op this batch (clean2 delta) |

> `useTopic.ts` 全批零改动（SHA256 前后一致），列入清单仅为确认未被回退误伤。

## 四、i18n（3 文件）

| 文件 | pre SHA256 | current SHA256 | 回退动作 |
|---|---|---|---|
| `cherry-studio-v1.9/src/renderer/src/i18n/locales/zh-cn.json` | `83F1C49F366ECB27…` | `E79E06E073C84D31…` | restore pre (removes f28 keys only) |
| `cherry-studio-v1.9/src/renderer/src/i18n/locales/en-us.json` | `429A03D4FBFD0A3E…` | `9F01D89F45ACDAC7…` | restore pre (removes f28 keys only) |
| `cherry-studio-v1.9/src/renderer/src/i18n/locales/zh-tw.json` | `A418888A622FFECA…` | `7031D5175CBB61F4…` | restore pre (removes f28 keys only) |

> i18n 回退仅移除 f28 的 `messageMenubar.eureka` / `chat.topics.eureka`；不得删除整个命名空间。

## 五、既有 clean2 清单保留

- 模块0：`u0_http_bridge.py` / `u0_session_capability_bridge.py`（clean2 增量）；本批 C6 pre 已包含 clean2 后状态，故本清单的 pre 为**本批**改前字节。
- 渲染层：clean2 的 6 文件（MessageMenubar / useMessageOperations / Topics / Tabs index / TopicsTab / SessionItem）+ 删除 `useTopicState.ts`；本批 C45 仅再改 `useTopicState.ts` / `useMessageOperations.ts`。
- 模块0 既有测试：`test_f28_route_coverage.py` 等（本批未改，保留在 clean2 清单）。
- **不删** `u0_capability_exposure.py`（f26 产物）。
