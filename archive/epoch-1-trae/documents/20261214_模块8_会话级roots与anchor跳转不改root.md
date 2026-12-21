---
timestamp: "2026-12-14 21:30:00"
issue_id: "模块8-20261214-WPA-01"
status: "已完成"
related_files:
  - "d:/eureka_agent/modules/模块8_IDE协同面/src/idePanelStore.ts"
  - "d:/eureka_agent/modules/模块8_IDE协同面/src/__tests__/resolveIdeRefPath.test.ts"
  - "d:/eureka_agent/modules/模块8_IDE协同面/src/__tests__/idePanelStore.test.ts"
affected_modules: ["模块8"]
---

# 会话级 roots 重建与 anchor_doc 跳转不改 root（WP-A）

## 第一章：问题分析

### 问题现象

1. `idePanelStore` 的 roots 在切换会话时只增不减，上一会话 roots 残留。
2. `requestJump` 对 `source === 'anchor_doc'` 同样执行 `addRoot(ref.repoRoot)` 并会改写 roots，随后导致写回会话 `accessible_paths`。
3. 目标不在当前工程仓根内时没有失败反馈。

### 影响范围

- 模块8 `idePanelStore.ts`（roots 管理、requestJump、路径解析）。
- 渲染层同步 hook（通过 setRoots 重建 roots）。

### 根因分析

- roots 管理只有 `addRoot/removeRoot`，没有「按会话整组重建」入口。
- `requestJump` 未区分 `chat_ref` 与 `anchor_doc` 的 root 语义，也未做仓内前缀校验。

## 第二章：修复方案

1. 新增 `setRoots(roots)`：归一化 + 去重 + 保序重建 roots，activeRoot 失效时回退首根；根集合不变时不 emit。
2. 新增 `isIdePathWithinRoots(path, roots)`：按归一化路径前缀判断（Windows 大小写不敏感）。
3. `requestJump`：
   - `anchor_doc`：不调用 `addRoot`；仍可用 `repoRoot` 仅做相对路径解析；解析后必须落在当前 roots 内，否则抛错且不改 reveal/open/probe；
   - 其他来源保留既有 `repoRoot` addRoot 行为。
4. 更新注释与测试（含 `resolveIdeRefPath.test.ts`、`idePanelStore.test.ts`）。

### 替代方案

- 仅在同步 hook 中过滤 roots：store 层仍可能被其他入口写入污染，否决。
- `anchor_doc` 静默忽略仓外目标：无失败反馈，否决。

### 风险评估

- `anchor_doc` 仓外抛错会经既有 HsgEntry try/catch 转为 `{ok:false, reason:'jump_failed'}`，行为可控。
- 无 roots 时 anchor_doc 一律视为仓外失败，需要调用方先建立根（符合「当前根内定位」）。

## 第三章：实现步骤

- [x] 写变更档（本文件）
- [x] 修改 `idePanelStore.ts`
- [x] 更新/新增模块8 测试
- [x] 重建模块8 dist
- [x] 跑模块8 测试并回填结果

## 第四章：预期效果

- 验证方式：模块8 vitest 跑 `resolveIdeRefPath.test.ts`、`idePanelStore.test.ts`、相关 roots 测试全绿。
- 回滚方案：仅模块8 store 代码与测试改动，回退对应文件即可。

## 第五章：最终结果

### 实际修改

- `idePanelStore.ts`：新增 `setRoots`（归一化/去重/保序重建 + activeRoot 回退 + 无变化不 emit）、`isIdePathWithinRoots`（`.`/`..` 折叠 + 大小写不敏感前缀判定）；`requestJump` 对 `anchor_doc` 不 `addRoot(repoRoot)`，目标不在当前 roots 内抛错且不修改状态/不 emit。
- 测试：`idePanelStore.test.ts` 更新 anchor_doc 用例并新增 setRoots 用例；`resolveIdeRefPath.test.ts` 新增 anchor_doc 仓内成功/仓外失败/不锁定仓外 repoRoot/无 roots 失败用例。
- 产物：`modules/模块8_IDE协同面/dist/` 已重建。

### 测试命令与结果

- `node.exe node_modules/vitest/vitest.mjs run src/__tests__/resolveIdeRefPath.test.ts src/__tests__/idePanelStore.test.ts src/__tests__/idePanelRootsNormalize.test.ts`（cwd=模块8）
  → **3 files / 48 tests passed, RC=0**。
- `node.exe node_modules/vite/bin/vite.js build`（cwd=模块8）→ **RC=0**。

### 未闭合 / 残余

- 未做 GUI 通道 B 活测；不宣称全局闭合。

## 收口记录（2026-12-14 · WP-A 显式空根对齐轮）

- 本轮模块8 源码与测试无改动；协作侧 `agentWorkspace`/`Sessions`/`SessionService` 已修正为「活动会话显式空根 → 未选工程仓、不回退 agent 默认」，与模块8「删最后 root → roots=[] / anchor_doc 不增 root」一致。
- 复跑模块8 相关测试：`resolveIdeRefPath / idePanelStore / idePanelRootsNormalize` → **3 files / 48 tests passed，RC=0**。
- 残留：人类 GUI 活测未发生；未宣称全局闭合。
