# 修复 diff 摘要 + 红归因锚三件套

## 一、diff 摘要（仅摘要，不含大段代码）

### `src/main/services/agents/services/EurekaAgentService.ts`

1. `emitChildTerminalFrame`（F20 C2-1 幂等段）
   - `emittedChildTerminalFrames`: `Set<string>` → `Map<string,string>`（child → runToken）。
   - 新增常量 `TERMINAL_FRAME_LEGACY_RUN_TOKEN='__legacy__'`。
   - `EmitChildTerminalFrameInput` 追加 `runToken?: string`（可选，缺省 legacy）。
   - 幂等分支：`dedupKey=child+terminal` → `runToken = input.runToken ?? legacy`；`Map.get(child)===runToken` 命中即抑制；通过后 `Map.set(child, runToken)`（保持原「先解路由后占位」次序）。

2. 新增 `naturalSettleTerminalOf(terminalReason)`（紧邻 `mirrorTerminalEventOf`）
   - `completed→{succeeded}`；`failed|error*|model_*→{failed,reason:error}`；其余→`null`（fail-closed）。

3. `registerChildRelay` 订阅回调
   - 原：非 `subagent-start` 直接 `return`。
   - 新：`subagent-start` 分支保留；其后核终态观测——`mirrorTerminalEventOf(event)` → `naturalSettleTerminalOf(reason)` 命中则 `emitChildTerminalFrame({cause:'natural-settle', fallbackChannelId: parentCherryId, runToken:'ns:<seq>'})`；停止 reason 不发。

### `src/main/services/agents/services/__tests__/EurekaAgentService.terminalFrame.test.ts`
- 追加 `describe('A1 …')`（A1-RED completed / A1-RED failed / A1-GREEN interrupted）+ `describe('A2 …')`（A2-RED 同 child failed→cancelled / A2-GREEN run 维度）。共 +5 用例。

## 二、红归因锚三件套（popper-sword-coding）

```yaml
red_attribution_anchor:
  defect_stack:
    - "A1-RED: 'AssertionError: 自然完成必发恰一帧: expected [] to have a length of 1 but got +0'（terminalFrame.test.ts，改前）"
    - "A2-RED: 'AssertionError: 同 child+run 第二互斥终态必须被幂等拦截: expected true to be false'（terminalFrame.test.ts，改前）"
    - "产品代码锚：EurekaAgentService.ts emitChildTerminalFrame 旧 dedupKey=`${child}\\u0000${terminal}`（Set.has）⇒ failed 与 cancelled 各占一 key；natural-settle 仅类型联合（无发射点）"
  log_line:
    - "INVESTIGATION §4.2 / app.2026-12-10.6.log：ses_rtn5… L7981 terminal=failed + L7982 terminal=cancelled，同 atMs=1796875787938"
    - "同一 child 0 帧（自然完成 ses_437r2eoe… 核 terminal/completed 12:52:11，帧计数=0）"
  state_snapshot:
    - "改前：A1 自然终态 dispatch 后 parent 频道帧数=0（本 RED 实跑）"
    - "改前：A2 同 child 两次 emit ⇒ 2 帧（first=true, second=true，本 RED 实跑）"
    - "跨端：同 child 四通道 {failed,cancelled}（帧）/ failed（IPC）/ interrupted（核）/ idle（黑匣子）"
  attribution_argument: "红的触发路径 = emitChildTerminalFrame 旧 child+terminal 幂等键（允许互斥双发）+ 缺 natural-settle 发射点；测试走真实 GES dispatch / 真实 emitChildTerminalFrame，非 mock 镜像实现；改后同用例转绿（见 green_terminalFrame.txt），三件套排除测试自身缺陷。"
```

## 三、红→绿并排（关键行）

| 用例 | 改前（red_*.txt） | 改后（green_*.txt） |
|---|---|---|
| A1-RED completed | `expected [] to have a length of 1 but got +0` ✗ | ✓ passed |
| A1-RED failed | `expected [] to have a length of 1 but got +0` ✗ | ✓ passed |
| A2-RED failed→cancelled | `expected true to be false` ✗ | ✓ passed |
| A2-GREEN run 维度 | （改后新增）— | ✓ passed |
| KB-2b | ✗（改前既有） | ✗（改前既有，与本改动无关） |

证据文件：`fix/_runs/{baseline,red,green}_terminalFrame.txt`、`reg_main_batch.txt`、`reg_renderer_batch.txt`、`typecheck_node.txt`。
