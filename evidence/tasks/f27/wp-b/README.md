# f27 WP-B（B2/IS2）· 集群树可视组件 · 证据索引

> 叶范围：只写 `ClusterTreePanel.tsx` / `ClusterTreeNode.tsx` + browser 组件测试。
> 判据：spec §四 F1（整树可视 + 低调统计）/ F2（点进 `NAVIGATE_SUBAGENT` + 完整 `navChain`）。
> 状态：**执行叶已交回**（未自称闭合；检查点 = CP2，由主线程/GN-004 裁决）。

## 一、改动文件（产品代码 / 测试 / 登记）

| 文件 | 说明 |
|---|---|
| `cherry-studio-v1.9/src/renderer/src/pages/agents/components/ClusterTreePanel.tsx` | 新建：面板（整树渲染 + 统计行 + 默认导航） |
| `cherry-studio-v1.9/src/renderer/src/pages/agents/components/ClusterTreeNode.tsx` | 新建：节点行（role 查表视觉 + 状态桶） |
| `cherry-studio-v1.9/src/renderer/src/pages/agents/components/__tests__/ClusterTreePanel.f27b1.test.tsx` | 新建：browser 组件测试（9 案） |
| `cherry-studio-v1.9/vitest.config.ts` | 登记 renderer-browser include（与 WP-C/WP-E 同批追加，仅追加行） |

## 二、测试命令与结果（Python subprocess 调 node.exe；240s deadline + 无窗旗标）

| 跑次 | 命令 | 结果 |
|---|---|---|
| RED 先证 | `python test_reports/f27/wp-b/run_vitest.py run1_red_counterfactual.log --testNamePattern 红先证` | **exit=0**；Test Files 1 passed；Tests **2 passed / 7 skipped**（反事实断言如期 `AssertionError`） |
| GREEN 全量 | `python test_reports/f27/wp-b/run_vitest.py run2_green_browser.log` | **exit=0**；Test Files 1 passed；Tests **9 passed / 0 failed** |

覆盖：整树渲染（DOM 节点数 = VM 节点数）+ 根=主会话 + 状态桶（running/completed/blocked/terminated/unknown）+ 统计行 `data-*` 与 VM `stats` 一致；点击深层节点 `navChain=[root,w1,w1a]`；点击根 `navChain=[root]`；宿主 `onNavigate` 接管时组件不 emit（防双发）；仅根 / 完全空树 / 孤儿碎片边界；两案红先证。

## 三、typecheck

| 命令 | 结果 |
|---|---|
| `python test_reports/f27/wp-a/run_typecheck_web.py test_reports/f27/wp-b/typecheck_web.log`（复用既有 tsgo web runner） | **exit=0**（无输出；`tsconfig.web.json` 全量） |

## 四、偏差 / 未决（交主线程裁决）

1. **`actions` 字段本期未消费**：C2 冻结含 `actions`，但 F3/F4（节点终止 / 上级留言按钮）归 WP-D；本期只做 F1/F2，故 `actions` 保留签名、不渲染动作按钮（不扩权、不自造确认 UI）。
2. **`onNavigate` 签名取 `(id: string)`**：C2 未冻结其签名；按同批 WP-C 外壳 `ClusterTreePanelProps` 对齐。语义 = **宿主接管导航**（提供时不 emit，避免双发）；缺省时组件自行 emit `NAVIGATE_SUBAGENT`。
3. **图例/几何风造型 `[V]` 未过门**：本期实现一套「先序缩进树行 + 低调统计」（非图形画布）。WP-B brief 要求「出多套呈人类选」——多套图例与人类裁决仍待 BV 双闸门，本叶不得自判。
4. **测试登记改 `vitest.config.ts`**：renderer-browser project 使用显式 include 清单（非通配），新增 browser 测试必须登记；与 WP-C/WP-E 同批追加、无覆盖。
5. **文案**：组件内中文常量（locales 文件不在本叶写面；对齐 `RunningPulse` E19 裁决②先例）。
