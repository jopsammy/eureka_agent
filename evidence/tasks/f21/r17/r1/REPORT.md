# F21 R17 lane R1 REPORT —— DelegationDrilldownE2E ×2 修复

- **lane**：R17 批 · R1（4 红之一：`DelegationDrilldownE2E.test.tsx` ×2）
- **日期**：2026-10-11
- **变更档**：`.trae/documents/20261011_模块8_R17_E2E下钻修复.md`
- **结论**：**测试夹具保真缺口（fixture fidelity gap），非产品渲染循环**——已修夹具（订阅替身升级为生产同源 react-redux `useSelector`），断言零改。

## §一 根因链（file:line）

1. `AgentChat.tsx:232` → `useDelegatedSubagentBlocks(activeAgentId)`。
2. `hooks/agents/useDelegatedSubagentBlocks.ts:63-66` → `useAppSelector((state) => selectDelegatedSubagentBlocks(state, topicId), shallowEqual)`。
3. `selectDelegatedSubagentBlocks`（同文件 L18-33）= **每次调用新建数组**（F17 B3-P2 设计：元素引用稳定 + `shallowEqual` 保证不重渲——JSDoc L14-17）。
4. **生产（正确）**：`store/index.ts:156` `useAppSelector = useSelector.withTypes` → react-redux **9.2.0** `useSelector` → `useSyncExternalStoreWithSelector`（dist 源码引用行；equalityFn 判等 ⇒ 派生新数组被 shallowEqual 吸收 ⇒ 返回上次引用）⇒ 无循环。
5. **夹具（缺陷）**：`DelegationDrilldownE2E.test.tsx` 修前 mock 把 `useAppSelector` 实现为**裸** `React.useSyncExternalStore(subscribe, () => selector(state))`——丢弃 `equalityFn` + 无选择器记忆化 ⇒ 每次 `getSnapshot()` 新数组 ⇒ `Object.is` 判不等 ⇒ React「The result of getSnapshot should be cached」→ `forceStoreRerender` 无限循环 → `Maximum update depth exceeded` → `<AgentChat>` 崩树（消息区未渲染 ⇒ 首断言超时 `expected null not to be null`）。
6. **时序**：R10/W6 绿（旧 hook 订阅 entities map 稳定引用）→ B3-P2 收窄为派生数组（2026-10-09）激活缺失 → R11 G-B2 期起红；R13D/R15A/R15F 消融不涉此面 ⇒ 均仍红（与 R15R 归档一致）。

## §二 归因证据（三跑）

| 跑 | 动作 | 结果 | 文件 |
|---|---|---|---|
| RED | 修前复现 | 2 failed / 2 unhandled（`Maximum update depth exceeded`；2274ms） | `red_drilldown_repro.txt` |
| diagA | 临时替身 delsub 订阅面（运行后已回退，非修复） | loop 签名**全消失**（0 处）——归因坐实 | `diagA_stub_delsub.txt` |
| GREEN | 夹具修复后 | **2 passed / 0 unhandled**（337ms；rc=0） | `green_r17r1_drilldown.txt` |

## §三 修复（最小正确改动）

- 文件：`cherry-studio-v1.9/src/renderer/src/pages/agents/__tests__/DelegationDrilldownE2E.test.tsx`（仅此一件；+5 行净）。
- 内容：`@renderer/store` mock 的 `useAppSelector` → `react-redux` 真 `useSelector`（与生产 `store/index.ts:156` 同库同函数；Provider 已在 render 中在位）→ equalityFn/记忆化语义保真。
- 断言/点击链/替身边界零改（不宽松化）。
- SHA256：改前 `70291397A4997DA4942FD69946F9CF6A03919ABFC05AEF1D2191E2504DDD8543`（快照 `pre_snapshot/`）→ 改后 `39B2D7C1EA53AA85CDBFA4D9B646017382E8FFCE57EF7CD7D2214225215BC062`。

## §四 回归

- 族回归 11 文件（renderer-browser）：**115 passed / 3 failed / 0 unhandled**（`regression_family_r17r1.txt`）。
  - 3 failed 全属 `DelegationGroup.f18a5.test.tsx` = **既有登记红**（R11 登记档「暂登记留放用」；standalone 复跑同样 3 failed = `control_f18a5_solo.txt`）——R15R「剩余 4 红」清单中另一红点，**非本 lane、非本批引入，未触碰**。
  - 通过含：DelegationDrilldownE2E / AgentChat.test / SubagentBlock / DelegationNxMAdversarial / DelegationAbortBadge / AgentSessionMessages.snapshotLoop / Sessions.f21w6 / F20B6C1StopIntent / useChildSessions / useDelegatedSessions。
- typecheck（tsconfig.web.json，tsgo）：**rc=0 零输出**（`typecheck_web_r17r1.txt`）。

## §五 纪律与收尾

- §4.16：无窗子进程（creationflags 0x08000000）；单跑 ≤5min（实际 6.5~8.9s）；脚本内建 deadline 290s；**未启动 dev/核/桥**；无遗留进程。
- §4.13：器械自检（browser 正常拉起、DOM 实际渲染、点击链实测走通）；红先证两跑（RED→GREEN）+ 消融归因。
- live 验证：留收口批（三层下钻 + navChain 重定位真实例观感复核）。
- craft 候选（走 §11.3 通道再议）：「测试替身必须与生产订阅语义同源」——selector 订阅替身勿用裸 `useSyncExternalStore` 等价实现。
