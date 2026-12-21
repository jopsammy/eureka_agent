# F17 R4 Batch B —— s0402 前端三重闸门（适配口径）

> 本工程（cherry/vitest）无 Streamlit/Playwright 独立入口，按任务口径适配为
> 「单测 → 浏览器项目（真 Chromium 组件级 E2E 位）→ Mock/回归清单」三关；
> live（真 dev 栈）部分按任务边界留 Batch C。
> Skill 声明的固定证据名在本目录以适配名落盘（`.trae/documents/test_reports/`
> 非本批写面；证据统一落 `test_reports/f17_r4/`，偏离登记于变更档）。

## Test1 单测（jsdom `renderer` 项目）

| 套件 | 结果 | 证据 |
|---|---|---|
| 新增 K-d 状态机 17 用例 + 2 探针用例 | 17 passed / 3 skipped(RED) | `../t1_kd_unit.log` / `../t2_kd_unit_red.log`（RED 反事实 3/3 AssertionError） |
| 新增 F1 单测 10 用例 | 10 passed / 2 skipped(RED) | `../t3_f1_unit.log` / `../t4_f1_red.log`（RED 2/2 AssertionError） |
| 新增路径2集成 + F2 对照 5 用例 | 5 passed / 2 skipped(RED) | `../t19_new_green_final.log` / `../t8_thunk_red.log`（RED 2/2 AssertionError） |
| 受影响既有面（thunk 全目录 + messageStreaming 全目录） | 19 files / 115 passed / 7 skipped | `../t16_cluster.log` |

## Test2 浏览器项目（`renderer-browser`，真 Chromium 组件级）

| 套件 | 结果 | 证据 |
|---|---|---|
| AgentSessionMessages 四套件（f19e4/f19e5/sb5Idempotency/snapshotLoop） | 4 files / 21 passed | `../t15_browser.log` |
| DelegationDrilldownE2E + historyPaging | 2 files / 6 passed | `../t17_browser_extra.log` |
| AgentChat.test.tsx | **pre-existing 环境级不可导入**（MermaidPreview TDZ / react-i18next 导出）——F19 既有登记（craft 候选①）＋改前基线 `test_reports/f19_live/e4_baseline_agentchat.log` 同签名；非本批引入 | `../t18_agentchat_solo.log`（solo 复现） + F19 基线 |

## Test3 Mock/回归清单（静态可跑部分）

- [x] `featureFlags` 消融开关三枚（turnSentinel / frameBudgetSentinel / deltaForceCommit）默认 ON、`off` 旁路——消融态未触碰生产路径（t16 消融用例钉定）
- [x] 收敛动作复用既有 fail-loud 通道（callbacks.onError）与既有错误块渲染——无新增 UI/契约
- [x] typecheck node exit=0 + web exit=0 | `../t13_typecheck_both.log`
- [ ] live 部分（真 dev 栈：X1/X2 注入复测、CDP 送显帧校准、F16 复核）→ **留 Batch C**（清单见变更档 §七）

## 结论

- 静态三关 = **PASSED（适配口径）**；live 关 = 未跑（按任务边界移交 Batch C）。
- 阻断项：无（AgentChat browser 不可导入为 pre-existing，非本批引入，附基线证据）。
