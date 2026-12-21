# Test3 Mock 回归清单（s0402 前端三重闸门 · T14 Batch 4）

> 执行时间：2026-09-03 03:25 – 03:44（Asia/Shanghai）
> 范围：cherry-studio-v1.9 renderer-browser 套件（11 files / 64 用例）+ idepanel mock 注入通道回归

## 一、Mock 注入通道回归（E7AdversarialBrowser + 既有 idepanel browser 测试共用面）

| # | Mock 通道 | 检查项 | 结果 |
|---|----------|--------|------|
| 1 | `window.api.idePanel.getGateState`（vi.fn） | gate 首拉锁定态（mocks.gateState.locked=true）→ 锁条 data-locked=true + 编辑器锁 tag（E9） | PASS（既有 IdePanelBatch3 锁态用例保持绿） |
| 2 | `window.api.idePanel.onGateChange`（push.gate 回调） | gate-change 电平推送（锁定帧）→ 渲染层锁切换（锁 tag 出现 + 保存按钮消失） | PASS（E7-A-UI1） |
| 3 | `window.api.idePanel.saveFile`（vi.fn 计数） | 锁定窗口全程 saveFile IPC 零调用（UI 防线）；锁定前 dirty 态保存按钮可渲染 | PASS（E7-A-UI1，toHaveBeenCalledTimes(0) 断言） |
| 4 | `window.api.idePanel.onTraceEvent`（push.trace 回调） | 同 event_id 帧双发 → 时间线单条目（渲染面重放零副作用） | PASS（E7-C-UI1 + 截图） |
| 5 | `window.api.idePanel.onTerminalEvent`（push.terminal 回调） | 同 event_id 帧双发 → 终端单命令块（文本恰好出现一次） | PASS（E7-C-UI2） |
| 6 | `window.api.idePanel.readFile / listTree / reveal / watchRoots` | 既有 E5 三态 / E14 多 root / E19 搜索 / E6 流式档用例回归 | PASS（IdePanelBatch3 12 用例 + IdePanel 既有用例全保持） |
| 7 | idePanelContext mock 注入通道（EC-7 上下文） | EC-7 四要素同屏既有用例回归 | PASS（IdePanel.test.tsx 保持绿） |

## 二、主进程侧 Mock 面（main 项目，Test1/Test2 已覆盖）

| # | Mock 面 | 检查项 | 结果 |
|---|--------|--------|------|
| 1 | `setGateStateSource` 注入（e7Adversarial.test.ts） | 非终态状态全枚举锁定 / fail-closed（源抛异常） / 锁域不串门（多 root） | PASS（A1/A4/A5） |
| 2 | IPC 直调（getHandler 直调 saveFile handler） | 绕过 UI readOnly 防线的对抗路径 → GATE_LOCKED 零写盘（磁盘字节级不变） | PASS（A1/A2） |
| 3 | `fingerprintFile` 真实磁盘 MD5（B 组） | baseHash 不符 → HASH_MISMATCH + 磁盘保留外部内容；缺省直写兼容；ENOENT → NOT_FOUND | PASS（B1-B4） |
| 4 | TraceAggregator deps 注入 | 整段序列重放两遍 → emit 零新增；fs 帧短窗幂等；bashCommands 记忆不受重放污染 | PASS（C1-C3） |
| 5 | fetch 路由 mock（saveAllOrder） | 慢 saveAll handler（200ms）→ prompt 时序断言（先 hooks 后 sendKernelPrompt）；失败降级不阻断 | PASS（D1/D2） |

## 三、渲染层 store Mock 面（jsdom，e7Replay.test.ts）

| # | Mock 面 | 检查项 | 结果 |
|---|--------|--------|------|
| 1 | fake timers（BATCH_WINDOW_MS 批窗） | trace 整段重放 → 条目/通知零新增 | PASS（C4） |
| 2 | 同上 | terminal 整段重放 → 帧零新增 | PASS（C5） |
| 3 | 同上 | 重放+新帧混合 → 仅新帧触发一次批通知 | PASS（C6） |

## 四、结论

- Mock 回归全项 PASS：三层 mock 面（主进程注入源 / IPC 直调 / 渲染层推送回调）行为与 Batch 2/3 落地机制一致，E7 对抗语义在 mock 层无漂移。
- A-UI 用例暴露并修复一处真实缺陷（IdeEditorPane gate effect 信号丢失竞态，详见变更文档第一章）——mock 立即 resolve IPC 放大了生产竞态窗口，修复后真红转绿。

状态：**PASS（已闭合）**
