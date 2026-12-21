---
timestamp: "2026-09-26 21:05:00"
issue_id: "模块8-20260926-02"
status: "已完成"
related_files:
  - "d:/eureka_agent/cherry-studio-v1.9/src/main/services/idepanel/watcher/client/utilityProcessHost.ts"
  - "d:/eureka_agent/cherry-studio-v1.9/src/main/services/idepanel/idePanelIpc.ts"
  - "d:/eureka_agent/cherry-studio-v1.9/src/main/services/idepanel/__tests__/watcherHostDualForm.test.ts"
affected_modules: ["模块8", "cherry(cherry-studio-v1.9) 主进程 idepanel/watcher"]
---

# 模块8：修复 utilityProcessHost.seedFingerprint 吞错致 readFile 降级路径生产层断裂（f13 T9-A.6b）

> 转置说明：本档由批内白名单落点的 evidence 变更档
> [a6b_change_doc.md](file:///d:/eureka_agent/.trae/documents/f13-infra-sweep/evidence/T9A/a6b_change_doc.md)
> 按 rules-6 模板转置而来（GN-004 T9-A 批收口审查观察项 O-2，T9-A.7 执行）；
> 原件保留为历史证据（rules-6 §三 版本归档），内容与本档一致。

## 第一章：问题分析

### 问题现象
A.5 MDLT（证据 `a6_a5_mdlt_result.json`，overall_pass=false）：
杀 watcher 宿主进程（pid 22684）后——
- listTree 降级正常：`degraded={capability:'watch'}` + warn 锚行在场；
- readFile 降级断裂：返回 ok 但 `degraded=null`（应含 `capability:'fingerprint-seed'`），
  warn 锚行 `ide-panel readFile degraded: ...` 缺失。

### 影响范围
生产形态（UtilityProcessHost，G-5 接线后）下 IDE 面板 readFile 的降级可见性：
宿主失败时用户无任何降级提示，指纹基线未建属静默降级（禁静默降级契约被违反）。
InProcessHost 形态不受影响（无吞错层）。

### 根因分析（file:line）
`utilityProcessHost.ts:112-117`：

```ts
seedFingerprint(path: string): void | Promise<void> {
  if (disposed) return
  return client.seedFingerprint(path).catch((e) => {
    log(`[utilityProcessHost] seed-fingerprint 失败（不静默）：${String(e)}`)
  })  // ← catch 返回 undefined → rejection 被吞，调用方永远 resolve
}
```

因果链：宿主死 → `watcherHostClient.sendControl` reject（`watcherHostClient.ts:315` 子进程
不在运行态 / `:321` ack 超时）→ utilityProcessHost `.catch` 吞掉（log 但不 rethrow）
→ `idePanelService.seedFingerprint`（idePanelIpc.ts:249-251，干净透传层）resolve
→ `idePanelIpc.ts:308-316` try/catch 永不触发 → 无 degraded 标记、无 warn 锚行。

对照组证明注入/观测器械有效：watchRoot 路径（listTree）无吞错层，同窗同注入下降级正常。

A.5 单测为何未抓到：单测注入 mock 位于服务接缝（`vi.spyOn(idePanelService,'seedFingerprint')
.mockRejectedValueOnce(...)`），mock 透传而生产实现吞错——mock 行为与生产分叉（镜像 mock
反模式变体），单测绿而生产路径断裂。

## 第二章：修复方案

### 方案描述
`utilityProcessHost.seedFingerprint`：catch 中 log 留痕后 **rethrow**，使失败可透传到
idePanelIpc 的降级 catch。最小单点改动，宿主正常时行为零变化（ack ok 路径不进 catch）。

### 替代方案及否决理由
- 去除 catch 包装（直接 return client.seedFingerprint(path)）：否决——丢失
  「不静默」log 锚行（GN-004 OV-2 失败必须显式留痕）。
- 连带给 expectWrite 也透传：否决——saveFile 路径（idePanelIpc.ts:363-368）写盘成功在
  expectWrite 之前且无降级分支，透传会把「已写盘成功」反转为 IO_ERROR，属行为劣化；
  expectWrite 吞错语义保留并在注释中显式登记分叉理由。
- idePanelService 中间层（idePanelIpc.ts:249-251）：勘察确认无吞错，不改。

### 风险评估
- 既有测试连带：已全量检索 __tests__/，无任何测试钉「seedFingerprint 失败时 resolve」
  的吞错行为（watcherHostDualForm ④ 为 ack ok 成功路径，不受影响）→ 无 Guardrail ⑥ 放宽问题。
- 生产行为：仅 readFile 降级路径从「静默无标记」变为「有 degraded 标记 + warn 锚行」——
  这正是 A.5 修复的期望语义；正常路径零变化。

## 第三章：实现步骤

- [x] 1. 单测级红：watcherHostDualForm.test.ts 新增 describe「utility 形态 seedFingerprint
      失败透传」——FakeNackChild 对 seed-fingerprint 回 ack ok=false（确定性注入，无窗口常量），
      断言 host.seedFingerprint rejects.toThrow；改前预期 FAIL（resolve undefined）
      → `a6b_red_vitest.txt`
- [x] 2. 修 utilityProcessHost.ts:112-117（catch 内 rethrow + 注释更新）
      → `a6b_green_vitest.txt`（同套件转绿）
- [x] 3. typecheck + 全量 main 套件对账（基线 a5_green_full_idepanel_suite.txt）
- [x] 4. 重启 dev 复跑 A.5 MDLT 案卷 → `a6b_a5_mdlt_result.json` overall_pass=true
- [x] 5. fresh accept 复跑 → `a6b_fresh_accept.json`

## 第四章：预期效果

### 验证方式
- 单测：注入 ack ok=false → rejects.toThrow('...')（改后）；log 锚行在场；
  expectWrite 仍 resolve（吞错语义保留的反向钉定）。
- MDLT：杀宿主 → readFile `degraded={capability:'fingerprint-seed'}` + warn 锚行
  `ide-panel readFile degraded: watcher host unavailable, fingerprint seed skipped`。

### 回滚方案
还原 utilityProcessHost.ts 的 catch 块（git 单文件 revert 或手动还原 4 行），
测试文件新增 describe 块可独立删除，无其他耦合。

## 最终结果（修复后回填）

- **源码改动**：`utilityProcessHost.ts` seedFingerprint catch 内补 `throw e`（+3 行注释），
  文件头注释同步修正失败语义分叉说明；`idePanelService` 中间层勘察确认干净，零改动；
  expectWrite 吞错保留（反向钉定用例在场）。
- **测试改动**：`watcherHostDualForm.test.ts` 新增 describe「utility 形态 seedFingerprint
  失败透传（T9-A.6b 修复钉定）」1 用例（FakeNackSeedChild 协议忠实拒绝回执注入）。
- **红→绿**：RED `a6b_red_vitest.txt`（1 failed/10 passed，「promise resolved "undefined"
  instead of rejecting」）→ GREEN `a6b_green_vitest.txt`（11/11 passed）。
- **typecheck 对账**：`a6b_green_typecheck.txt` 44 错 = 基线 `a5_green_typecheck.txt` 44 错，
  逐文件分布全同，零新增（存量 tsgo 环境债，唯一差异为 utilityProcessHost.ts 同一既有
  @watcher-host 解析错误行号 19→22，因头注加行）。
- **MDLT 收口**：`a6b_a5_mdlt_result.json` overall_pass=**true**（修复前 a6 版为 false）：
  判据2 readFile degraded={capability:'fingerprint-seed'} 在场、判据3 readFile warn 锚行
  在场、判据1/5 PASS、判据4 附带观测不阻断。
- **全量回归**：main idepanel 247 tests（246 过 + 1 层二存量红，较基线 246 仅 +1 本钉定
  用例且为绿）；renderer 146 失败文件集与 A.4 postfix 完全一致（无新增无消失）；
  模块8 55 过/9 失败/2 文件与基线全同。详见 `test_reports/f13_t9a6_closure.md`。
- **经验教训**：① 服务接缝 mock 透传而生产实现吞错 = 镜像 mock 反模式变体——跨进程宿主
  层的失败语义必须在最低协议层（假 fork 拒绝回执）钉定，不能只在服务接缝 mock 钉；
  ② seed/expect 两路失败语义分叉必须成对评审——透传不是普适正确，saveFile 无降级分支
  的路径透传反而劣化。
