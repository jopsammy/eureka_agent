# f27 WP-C（B2/IS2）证据：入口按钮 + 呼吸态 + 面板外壳

- 变更档：`.trae/documents/20261020_模块0_f27WP-C入口呼吸态与面板外壳.md`
- 被测：`cherry-studio-v1.9/src/renderer/src/pages/agents/components/ClusterTreeTrigger.tsx`
- 挂点：`.../pages/agents/AgentNavbar.tsx`（一处，I9）
- 测试：`.../pages/agents/components/__tests__/ClusterTreeTrigger.test.tsx`
- 装置：renderer-browser（真实 Chromium headless）；Python subprocess 调 `node.exe`，
  deadline 240s / 290s，无窗旗标 `0x08000000`（§4.15/§4.16）。

## 跑次与结论

| 跑次 | 文件 | 结果 | 说明 |
|---|---|---|---|
| run1 RED | `run1_red_browser.log` | exit=1 | 实现前：`Failed to resolve import "../ClusterTreeTrigger"`（模块缺席，RED 成立） |
| run2 GREEN | `run2_green_browser.log` | exit=0，**10 passed / 1 file** | 灰/呼吸 data-attr、点击开关、阈值边界、面板 C2 props、Entry 接线 |
| run3 红先证 | `run3_red_counterfactual_browser.log` | exit=1，**1 failed / 9 passed** | 反事实期望（idle→active + 期望呼吸点在场）→ `AssertionError: expected 'idle' to be 'active'` |
| run4 GREEN（复原） | `run4_green_restored.log` | exit=0，**10 passed / 1 file** | 红先证改动已复原后的确认跑 |
| typecheck web | `typecheck_web.log` | **exit=0**（2.3s） | `pnpm.cmd exec tsgo --noEmit -p tsconfig.web.json --composite false` |
| typecheck node | `typecheck_node.log` | **exit=0**（1.9s） | `pnpm.cmd exec tsgo --noEmit -p tsconfig.node.json --composite false` |

## 用例清单（10）

1. 探测格：改前顶栏 stub → 触发器锚点零命中（判据区分力；含器械自检）。
2. 未激活 → `data-cluster-tree-trigger="idle"` + 无 `[data-subagent-running]` + idle 点在场。
3. 活跃 → `data-cluster-tree-trigger="active"` + `[data-subagent-running="true"]`。
4. 点击 → `onToggle` 调用；`open` 映射 `aria-expanded` / `data-cluster-tree-open`。
5. 阈值边界（真实 `clusterActivity`，threshold=2）：running=1 → idle；running=2 → active。
6. 面板外壳默认占位：`data-cluster-tree-panel-placeholder="wp-b-pending"`。
7. 注入 `panelComponent` → 收到 C2 `{vm, layout, actions, onNavigate}`；`onNavigate` / `onClose` 透传。
8. Entry：无运行 → 灰；`subagentStateRegistry` 进入 running → 订阅驱动转呼吸。
9. Entry：点击开面板（占位体）→ 关闭按钮收起（`data-cluster-tree-open="false"`）。
10. Entry threshold=2：1 个 running 仍 idle，2 个 running 转 active。

## 器械自检（观测动作发生性）

- DOM 类：每案先断言目标锚点 `querySelector` 命中（`[data-cluster-tree-trigger]` /
  `[data-probe="panel"]` / stub 锚点），零命中案（探测格）是受控期望；
- 注入类：Entry 呼吸由真实 `subagentStateRegistry.apply(...)` 驱动（非 mock 恒真）；
- 判据区分力：run3 反事实断言实际失败（非恒真）。

## 未决点 / 风险（不自行闭合）

1. **呼吸阈值** = `[V]` 价值判断（暂定 `CLUSTER_ACTIVITY_DEFAULT_THRESHOLD=1`，over-threshold），
   待人类坐签③ / GN-004 + AskUserQuestion 双闸门。
2. **活动计数范围**：Entry 呼吸用 `runningSubagentIds()`（状态机注册表全量），未按根会话
   过滤（过滤需 DB 父子信息）。多 agent 并行时可能反映跨会话活动——待 WP-F/MDLT 或后续批裁定。
3. **WP-B 未落地**：面板为显式占位；WP-B 的 `ClusterTreePanel` 落地后经 `panelComponent`
   注入或替换默认占位。
4. 面板视觉（位置/宽度/造型）权威归 f30 收敛段；本工作包只保证可用与可机判。
