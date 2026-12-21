---
timestamp: "2026-10-24 00:00:00"
issue_id: "模块0-20261024-W1β-G2-R2-3"
status: "已交付；未闭合（不自称闭合，待 lead / GN-004 / 人类裁决）"
related_files:
  - "d:/eureka_agent/cherry-studio-v1.9/src/renderer/src/pages/agents/components/TerminationModal.tsx"
  - "d:/eureka_agent/cherry-studio-v1.9/src/renderer/src/pages/agents/components/ReceiptDrawer.tsx"
  - "d:/eureka_agent/cherry-studio-v1.9/src/renderer/src/pages/agents/components/ClusterTreeCard.tsx"
  - "d:/eureka_agent/cherry-studio-v1.9/src/renderer/src/pages/agents/components/ClusterTreeCanvas.tsx"
  - "d:/eureka_agent/cherry-studio-v1.9/src/renderer/src/pages/agents/components/ClusterTreeNode.tsx"
  - "d:/eureka_agent/cherry-studio-v1.9/src/renderer/src/pages/agents/components/ClusterTreeIso.tsx"
  - "d:/eureka_agent/cherry-studio-v1.9/src/renderer/src/pages/agents/components/__tests__/R2TerminationAtomic.r2.test.tsx"
  - "d:/eureka_agent/cherry-studio-v1.9/src/renderer/src/pages/agents/components/__tests__/ClusterTreeActions.f27f.test.tsx"
  - "d:/eureka_agent/cherry-studio-v1.9/src/renderer/src/pages/agents/components/__tests__/R0RedF2ClickV103.r0red.test.tsx"
affected_modules: ["模块0", "模块8"]
---

# W1-β / G2 / R2-3「终止 UI」叶交付报告

> 角色：G2 组第 3 叶（general subagent）。**只做 R2-3；不自称闭合**（闭合由 lead / GN-004 / 人类裁决）。
> 权威输入：`test_reports/f27/r2r3/g2/GROUP_CONTRACT.md` §1/§2/§5/§6/§7 + `test_reports/f27/v10_3_contract/m13/contract.md` §2.2/§2.3/§4 C5/§5 + `test_reports/f27/redesign/v10.3-frozen/NOTES.md` §5/§6 + `design/v10.3-addendum.md` + 任务书（R2-3 叶）。
> 纪律：不改 `public/**`、`opencode/**`、`.trae/specs/**`、`AGENTS.md`、`current-note.md`、`vitest.config.ts`、`clusterTree.ts`、`subagentState.ts`；不重启共享核/桥/dev；不跑 MDLT/CDP/真机；不启 dev。

## 0. 三段交接

- **(1) 工程过程**：读组契约 + M13 契约（§2.2 十五字段 / §2.3 投影 / §5 C5 / §4 DOM 锚点）+ V10.3 冻结样张（`index.html:681-745` 弹层与回执）→ 读生产现状（hook / Card / Canvas / Node / Iso / Archive）与既有 5 个测试 → **先写测试**（`R2TerminationAtomic.r2`）→ **真 RED 取证**（临时回退四个生产文件到组前快照，跑出 15 failed / 3 passed；日志 `logs/RED_pre_impl.log`）→ 恢复改后文件（哈希复核 0 mismatch）→ 实现 `TerminationModal` / `ReceiptDrawer` / `NodeActionPanel` 控制器 / 画布与行视图接线 / VM 索引 → 重写 `ClusterTreeActions.f27f`（旧两步口径按 M13 退役）→ 删 `R0RedF2ClickV103` mock 的 `sendParentMessage` 键 → 回归 6 文件 + 3 个旁支文件 + `typecheck:web`。
- **(2) 交接状态**：本叶产出 = **已交付 / 未闭合**（三值口径：`未闭合`）。无阻塞项；残余见 §7（archive-level readOnly **当前不可判定**）。
- **(3) 最终结果**：生产改动 6 文件（2 新建 + 4 改造）；测试改动 3 文件（1 新建 + 1 重写 + 1 删 1 行 mock 键）。
  - `R2TerminationAtomic.r2`：**18/18 passed**。
  - `ClusterTreeActions.f27f`（重写）：**9/9 passed**。
  - 回归 `ClusterTreePanel.f27b1` / `ClusterTreePanelF6.f27f6` / `ClusterTreeArbitration.f27b6`：全绿（9 + 1 + 5）。
  - 必跑集 6 文件：**46 passed / 5 failed**；5 failed **全部是 `R0RedF2ClickV103` 已登记的「必红基线」**（R0RED-C6-01/C6-02/C2-01/C2-02/C2-03，见 `test_reports/f27/red/R0_RED.md` §2.3-2.4），非本叶引入；同文件 **R0RED-C2-04（父留言输入=0）由红转绿**（本条原 `current 1 → expected 0`）。
  - 旁支回归 `ClusterTreeStateIntegration.r1` + `ClusterTreeTrigger` + `ClusterTreeViewport.f27e`：24/24 passed。
  - `typecheck:web`：**exit 0 / 0 error**（R2-1 遗留的 3 处 `sendParentMessage` 类型错误由本叶清零）。

## 1. 改动清单（file:line）

| # | 文件 | 改动 | 关键行锚 |
|---|---|---|---|
| 1 | `components/TerminationModal.tsx`（**新建**，346 行） | 终止弹层：3 预设 + 自定义 + 无理由；scope；后果预览；错误；提交/取消（无二次确认） | `reasonOfPreset:43`、`terminationPreview:59`、`data-cluster-confirm:105`、`data-terminate-scope:120,128`、`data-terminate-preset:142`、`data-terminate-note:153`（`maxLength=120`）、`data-terminate-preview:165`、`data-terminate-error:168`（role=alert）、`data-terminate-confirm:176`、`data-terminate-cancel:184` |
| 2 | `components/ReceiptDrawer.tsx`（**新建**，219 行） | 回执抽屉：record 字段投影 + 证据列表 + 断言常量徽标；record 缺失 ⇒ unknown | `data-receipt:51,70`、`data-terminal-record-state="unknown":52`、`data-record-absent-unknown:58`、`data-receipt-kind="task_terminated":71`、`data-terminal-record:72`、`data-frame-id:73`、`data-receipt-field:85`、`data-receipt-evidence:90`、`data-evidence-kind/source:93-94`、`data-receipt-badge:102-103` |
| 3 | `components/ClusterTreeCard.tsx`（改造，254 行） | `NodeActionPanel` = 自含终止控制器（理由/说明/scope/busy/error/notice/record/recordAbsent/drawer/幂等键）；VM 索引 + 后代计数；回执入口 | `registerClusterVm:45`、`countDescendants:53`、`NodeActionPanelProps:72`、`NodeActionPanel:85`、`descendants:121`、`idempotencyRef 生成:138-139`、`reasonOfPreset 调用:141`、`terminateNode 单次调用:145-153`、`record 缺失 ⇒ unknown:158-162`、`data-receipt-open:210` |
| 4 | `components/ClusterTreeCanvas.tsx`（改造，285 行） | **删除两步 `sendParentMessage`**；弹层状态改由 `NodeActionPanel` 承载；按 vm 计算后代计数 | `import NodeActionPanel/countDescendants:26`、`NodeActionPanel 接线:142-151`、`descendantCount={countDescendants(vm, point.id)}:227` |
| 5 | `components/ClusterTreeNode.tsx`（改造，304 行） | fallback 行视图：删除重复内联 ConfirmBar 与**父留言输入**；复用同一 `NodeActionPanel` | `import NodeActionPanel:42`、`NodeActionPanel 接线:179-187` |
| 6 | `components/ClusterTreeIso.tsx`（改造，114 行） | 唯一改动：注册节点→VM 索引（供 fallback 行视图算后果预览 N；`ClusterTreeArchive` 不在本叶写面，故不改其 props） | `import registerClusterVm:26`、`registerClusterVm(vm):44` |
| 7 | `__tests__/R2TerminationAtomic.r2.test.tsx`（**新建**，476 行） | 新建判据套件（18 案，见 §4） | — |
| 8 | `__tests__/ClusterTreeActions.f27f.test.tsx`（重写，286 行） | M13 单步重写：保留入口域 4 条；删除父留言/部分成功；新增单步/错误/busy/回执 | — |
| 9 | `__tests__/R0RedF2ClickV103.r0red.test.tsx`（仅删 1 行） | 删 mock 的 `sendParentMessage` 键（R2-1 退役后 typecheck:web 报错） | `:58-60` → 现 `makeActions` 只含 `terminateNode` |

- 改后指纹（md5 / 行数）：见 §8。
- 未改：`useClusterTreeActions.ts`（R2-1 已交付）、`public/**`、`clusterTree.ts`、`subagentState.ts`、`ClusterTreeArchive.tsx`、`ClusterTreePanel.tsx`、`vitest.config.ts`。

## 2. UI 契约落实（逐条对照任务书 §2）

| 契约 | 落实 | 机判锚点 |
|---|---|---|
| 3 预设 + 自定义 + 无理由 | `TERMINATION_PRESETS`（`TerminationModal.tsx:33-39`）；无理由 = `none` | `data-terminate-preset="direction_drift\|insufficient_evidence\|human_withdrawal\|custom\|none"` |
| 自定义 ⇒ `human_note` + note ≤120 | `reasonOfPreset`（`:43-50`）+ `maxLength=120` + submit 侧 `slice(0,120)` | `data-terminate-note`（`maxlength="120"`） |
| 无理由 ⇒ `null` + `null` | `reasonOfPreset('none')` 直接返回 `{null,null}`（不伪造理由） | 断言 options |
| 预设可附可选说明（≤120） | 预设与 custom 共用同一 textarea；预设空文本 ⇒ `note=null` | 同上 |
| custom 空文本 ⇒ 提交禁用 | `TerminationModal.tsx:100` `confirmDisabled` | `data-terminate-confirm[disabled]` |
| 范围 `node\|subtree`，默认 subtree | `NodeActionPanel` 初始 `scope='subtree'`（`:96`），每次打开重置（`:110-119`） | `data-terminate-scope`、`aria-pressed` |
| 后果预览（node / subtree+N / 无后代） | `terminationPreview`（`:59-63`） | `data-terminate-preview` |
| 提交 / 取消 / 无二次确认 | 提交 ⇒ 一次 `terminateNode`；无任何二次确认层 | `data-terminate-confirm`、`data-terminate-cancel` |
| 稳定 `idempotencyKey` = `term:<nodeId>:<requestId>` | 首次提交生成 `term:${node.id}:<base36-time>-<rand>` 存 `idempotencyRef`，重试/双击复用（`:138-139,150`） | 断言两次调用同键（失败重试案） |
| 弹层根 `data-cluster-confirm="<nodeId>"` | `TerminationModal.tsx:105` | 旧锚点保留 |
| 错误 fail-loud（弹层保留可重试） | `error` 状态 → `data-terminate-error` role=alert；弹层不关闭 | 错误案断言 |
| 回执抽屉字段/证据/入口 | `ReceiptDrawer` + `data-receipt-open`（`ClusterTreeCard.tsx:210`） | 见 §1 行锚 |
| record 缺失 ⇒ unknown（不伪造） | `recordAbsent` 分支 ⇒ drawer 只渲染 `unknown`；不写 `cancelled/failed(human_aborted)` | `data-record-absent-unknown` |
| 只读/终态禁用（terminated / arbitrating / 无 actions） | 入口 `disabled`（`ClusterTreeNode.tsx:162`、`LabelLayer.tsx:96` 既有）；无 actions ⇒ 不渲染入口 | 零 IPC 案 |
| 零父 user message | 全树删除 `[data-cluster-message-input]`（Card / Node 两处）；动作面无 `sendParentMessage` | `[data-cluster-message-input]` count = 0 |

## 3. 先红后绿（两跑制 + 真 RED 取证）

### 3.1 真 RED（实现前）

- 方法：`rollback_drill.py apply` 把 4 个生产文件（Card/Canvas/Node/Iso）**临时**恢复为组前快照（`test_reports/f27/r2r3/snapshots/pre/g2/...`），跑新套件 → `logs/RED_pre_impl.log`；随后 `rollback_drill.py restore`，**4 文件 md5 全部复核一致（mismatch=[]）**。
- 结果：`15 failed | 3 passed (18)`。
  - 3 passed 全是「缺席/禁用」负判据（terminated 禁用、arbitrating 禁用、无 actions 无入口）——这些在生产**旧态已成立**，如实登记，不冒充「新判据全红」。
  - 15 failed 覆盖：预设映射 ×3、自定义 ×2、无理由、预览 ×2、回执 ×2、零父投递、fail-loud ×2、fallback ×2。
- 实现后同一套件：`18 passed (18)`（`logs/r2_termination_atomic.log`）。

### 3.2 判据内红先证（非恒真）

每案末尾内联反事实断言（期望 `AssertionError`），至少覆盖：错误 reasonCode（`toBe('human_note')`）、错误 scope（`toBe('subtree')` when node）、错误证据条数（`toBe(1)`）、缺失 record 仍显示 state、已终止仍开弹层、动作面仍含 `sendParentMessage`、record 17 字段。
一次真实红先证失败即被发现并修正：`human_withdrawal` 预设案最初用 `toBe('human_withdrawal')` 作反事实（与真实值相同 ⇒ 不抛），日志 `logs/r2_termination_atomic.log`（首轮 1 failed）→ 改为 `human_note` 后转绿；这本身证明反事实断言有区分力。

### 3.3 器械自检

- 每个 positive 案在断言前先 `expect(anchor).not.toBeNull()`：`[data-cluster-node]` 命中 > 0、目标节点终止入口命中 > 0、`[data-cluster-confirm="<id>"]` 命中 > 0、`[data-terminate-preview]` / `[data-terminate-note]` / `[data-terminate-confirm]` 命中 > 0、`[data-cluster-iso="fallback-large"]` 命中 > 0。
- 未出现「锚点命中 0 却报产品红」的情形；RED 轮的失败全部落在断言（非 collect 期 / 非 0 命中）。

## 4. 测试矩阵

### 4.1 `R2TerminationAtomic.r2.test.tsx`（新建，18 案全绿）

| # | 案 | 判据 |
|---|---|---|
| 1-3 | 三预设 `it.each` | `terminateNode` 恰 1 次；`options.reasonCode` = 预设；`note=null`；`idempotencyKey` 匹配 `term:w1:`；成功后弹层关闭（无二次确认） |
| 4 | 自定义 | 空文本 ⇒ 提交 disabled 且零 IPC；输入后 `human_note` + note；`maxlength=120` |
| 5 | 自定义超长 | 150 字 ⇒ note 长度 120（不越界） |
| 6 | 无理由 | `reasonCode=null` + `note=null`；无说明输入 |
| 7 | 预览/scope | 默认 subtree ⇒ 含「1 个下游节点」；切 node ⇒ 「仅终止该节点」；提交实参 `'node'` |
| 8 | 预览无后代 | subtree 无后代 ⇒ 「将终止该节点」（不虚报 N） |
| 9 | 回执 | record 恰 15 字段；`data-receipt` 可见；frameId/actor/state/cause/confirmedAt/scope/note 正确；证据 2 条且异源；`user_messages_added: 0`；`data-receipt-open` 出现 |
| 10 | record 缺失 | `data-record-absent-unknown`=`unknown`；`data-terminal-record-state=unknown`；零 `data-receipt-field`；无 `task_terminated`；无 `human_aborted`；零父留言；动作面无 `sendParentMessage` |
| 11-12 | 终态/仲裁禁用 | disabled + 点击零 IPC + 不开弹层 |
| 13 | 无 actions | 无终止入口（零 IPC） |
| 14 | 零父投递 | 初始/弹层/提交后 `[data-cluster-message-input]` 均 0；`Object.keys(actions)===['terminateNode']` |
| 15 | rejection | `data-terminate-error` role=alert；弹层保留；无自动第二次 IPC；手动重试**同幂等键** |
| 16 | ok=false | 错误可见、弹层保留、无回执 |
| 17 | fallback 行视图直渲 | 同源控制器：零父留言、单步、回执可见 |
| 18 | fallback 大 N（Panel 路径） | `fallback-large` 下预览 N=1（VM 索引生效），反事实 N=2 必抛 |

### 4.2 `ClusterTreeActions.f27f.test.tsx`（重写，9 案全绿）

保留：非根有入口 / 根无入口 / 已终止禁用 / 点击不触发 NAVIGATE。
新增：单步预设提交（含无二次确认 + notice）、无理由、错误 fail-loud（弹层保留 + 无自动重发 + 幂等键复用）、busy 禁用、回执入口（`data-receipt-open` → 抽屉）。
删除（M13 退役，旧引文见 §5）：默认 node + 空留言零调用、有留言 + subtree 两步、部分成功、I6 路由红先证。

## 5. 旧测试反向锁：旧期望逐字引文（未静默删弱）

`ClusterTreeActions.f27f.test.tsx`（改前）中被删除的旧期望（逐字）：

```ts
// 旧 mock（含退役键）
interface ActionsMock extends ClusterTreeActions {
  terminateNode: ReturnType<typeof vi.fn>
  sendParentMessage: ReturnType<typeof vi.fn>
}
const makeActions = (): ActionsMock => ({
  terminateNode: vi.fn().mockResolvedValue({ ok: true, state: 'failed', scope: 'node' }),
  sendParentMessage: vi.fn().mockResolvedValue({ delivered: true })
})

// 旧「默认 node 域 + 空留言」
expect(q('[data-cluster-scope="node"]')?.getAttribute('aria-pressed'), '自检：默认作用域 = node').toBe('true')
expect(actions.terminateNode).toHaveBeenCalledWith('w1', 'node')
expect(actions.sendParentMessage, '空留言 = 无投递（I6）').not.toHaveBeenCalled()

// 旧「有留言 + subtree」（两步）
fireEvent.change(q('[data-cluster-message-input]') as HTMLElement, { target: { value: '下游已停止，供参考' } })
expect(actions.terminateNode).toHaveBeenCalledWith('w1', 'subtree')
expect(actions.sendParentMessage).toHaveBeenCalledWith('root', '下游已停止，供参考')
expect(actions.terminateNode.mock.invocationCallOrder[0]).toBeLessThan(
  actions.sendParentMessage.mock.invocationCallOrder[0]
)
expect(q('[data-cluster-action-notice]')?.textContent).toContain('留言')

// 旧「部分成功」
actions.sendParentMessage.mockRejectedValueOnce(new Error('bridge down'))
expect(text).toContain('终态')
expect(text).toContain('留言')
expect(text).toContain('bridge down')
expect(actions.sendParentMessage).toHaveBeenCalledTimes(1)

// 旧「I6 路由红先证」
expect(actions.sendParentMessage).toHaveBeenCalledWith('root', 'note')
expect(() => expect(actions.sendParentMessage).toHaveBeenCalledWith('w1', 'note')).toThrow()
```

**退役依据**：M13 §2.2.3 退役表 —— `sendParentMessage`「旧两步父留言动作/通道：**退役、终止路径禁止**」（替代 = 同一 record + 结构化投影，R-M13-01）；H2=E 单原子事务；`ClusterTreeActions` 动作面键只有 `terminateNode`（contract §4.1）。`GROUP_CONTRACT.md` §5 明列「父线程零 user message：UI 无 `[data-cluster-message-input]`；动作面不含任何 parent-message 键」，故旧两步判据不可能保留为绿。
保留类旧判据在重写后**仍逐字成立**（非根入口、根无入口、已终止禁用、不 emit NAVIGATE），未见弱化。

另：`R0RedF2ClickV103.r0red.test.tsx` 仅删 mock 的 `sendParentMessage` 键（旧行：`sendParentMessage: async () => ({ delivered: false, reason: 'empty' })`），**未改任何断言**；该文件 5 条红基线失败为 R0-2 已登记必红项（`R0_RED.md` §2.3/§2.4），非本叶引入。

## 6. 运行记录（证据）

| 场景 | 命令（实参） | 结果 | 日志 |
|---|---|---|---|
| 真 RED（实现前） | `vitest run --project renderer-browser ... R2TerminationAtomic.r2.test.tsx` | 15 failed / 3 passed | `logs/RED_pre_impl.log` + `.meta.json` |
| 新套件 GREEN | 同上 | **18 passed** | `logs/r2_termination_atomic.log` |
| f27f 重写 GREEN | 同上（f27f 文件） | **9 passed** | `logs/f27f_actions.log` |
| 必跑 6 文件 | 同上（6 文件） | 46 passed / 5 failed（全为 R0-2 必红基线） | `logs/green_required.log` |
| 旁支回归 | StateIntegration + Trigger + Viewport | 24 passed | `logs/regression_extra.log` |
| 类型 | `tsgo --noEmit -p tsconfig.web.json --composite false` | **rc=0 / 0 error** | `logs/typecheck_web.log` |
| typecheck 基线（改前） | 同上 | rc=2 / 3 error（R2-1 遗留 `sendParentMessage`） | 已由本次清零（基线记录于本报告 §1） |

> 运行器：`wp-3/run_vitest.py` / `wp-3/run_typecheck.py`（Python subprocess + `creationflags=0x08000000`，deadline 300s，均无窗）。

## 7. 残余 / 不可判定

1. **archive-level readOnly = R3/R4 集成，当前不可判定**（任务书 §2.3 要求显式标注）：本叶仅以 `node.terminated===true` 作只读代理（入口 disabled），**未**接入归档/历史只读 VM（`body[data-readonly]` 属 C3/R3 范围，`DOM-SCENE-READONLY` 仍 missing）。
2. **真机/MDLT 未跑**（本叶明确禁跑）：弹层与抽屉的视觉/交互观感（位置、遮挡、380 面板溢出）未经真实 dev 实例验证；DOM 层判据已绿 ≠ 真人观感通过。
3. **无 actions ⇒ 入口不渲染（而非渲染后 disabled）**：`LabelLayer.tsx` / `ClusterTreeNode.tsx` 既有 `canAct` 语义决定；`LabelLayer` 不在本叶写面。行为等价（零 IPC、不开弹层），但与任务书「disabled」字面存在表述差异，如实登记。
4. **弹层定位为节点内绝对定位**（沿用旧 ConfirmBar 的 `top:27px;left:0`）：iso 节点 `NodeWrap` 为 0×0 锚点，宽 320px 的弹层在窄面板（380）可能溢出画布——经 CSS `position:absolute` 不撑开布局，真机观感待 R4/MDLT 复核。
5. **回执抽屉关闭后入口按钮位置**同一绝对定位约束（同上）。
6. **`registerClusterVm` 在 `useMemo` 内做幂等登记**（副作用式索引）：仅为 fallback 行视图补 N（`ClusterTreeArchive` 不在写面）；若 R4 重构把 vm 直接传入行视图，可移除该机制。
7. **`error` 只在弹层内呈现**：若弹层已关闭后出现异常（当前路径不存在），无外层错误面。
8. **R0RedF2ClickV103 的 5 条必红基线仍在**（C6 点击聚焦开卡 2 条 + C2 图例/glyph/材质 3 条）：属 R4/C2-C6 范围，本叶不触碰。

## 8. 回退快照与回退指令

- 组前快照（可完整回退）：`test_reports/f27/r2r3/snapshots/pre/g2/cherry-studio-v1.9/src/renderer/src/pages/agents/components/{ClusterTreeCard,ClusterTreeCanvas,ClusterTreeNode,ClusterTreeIso}.tsx`（`MANIFEST.json` 含 sha256）。
- 本叶改后备份：`wp-3/rollback/post/**` + `wp-3/rollback/POST_MANIFEST.json`（md5/size）；`rollback_drill.py restore` 可自校验复原（本次演练 mismatch=[]）。
- 新建文件回退 = 删除 `TerminationModal.tsx` / `ReceiptDrawer.tsx` / `R2TerminationAtomic.r2.test.tsx`。
- 改后指纹（md5 / 行数）：

| 文件 | 行数 | md5 |
|---|---|---|
| `TerminationModal.tsx` | 346 | `fc6aaadd11f1d30963d40304aeae67ea` |
| `ReceiptDrawer.tsx` | 219 | `c04b4611a4c477a094abc908c3047f36` |
| `ClusterTreeCard.tsx` | 254 | `10eb07ddf0a686642453f4c9278f74da` |
| `ClusterTreeCanvas.tsx` | 285 | `140efc83fa730d673e7074bab950d1a3` |
| `ClusterTreeNode.tsx` | 304 | `33437a94e4cbab53ec321d12c28f7e59` |
| `ClusterTreeIso.tsx` | 114 | `03282767c52a5f8ae8a102c4145dde44` |
| `__tests__/R2TerminationAtomic.r2.test.tsx` | 480 | `e3aa16e7fac9370a2710ffdf0c93303b` |
| `__tests__/ClusterTreeActions.f27f.test.tsx` | 286 | `06ccf422c3a79ec9bec0782816604f50` |
| `__tests__/R0RedF2ClickV103.r0red.test.tsx` | 183 | `67513619f1936f1c752ac080e6acd8b4` |

> 注：生产 6 文件 md5 已由 `rollback_drill.py restore` 复核（mismatch=[]）；两份测试文件 md5 取磁盘现行最终版。

## 9. 是否需 lead 裁决

**无阻塞裁决项**。需 lead 知悉/可裁的三点：
1. `R0RedF2ClickV103` 的 5 条必红基线仍红（既有登记，非本叶引入）——是否在 G2 汇总中作为「预期红」计列。
2. 「无 actions ⇒ 入口不渲染（非 disabled）」与任务书字面的差异（§7-3）是否接受。
3. `registerClusterVm`（VM 索引）作为 fallback N 的过渡手段（§7-6）是否保留至 R4 重构。
