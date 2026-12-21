# E31 红归因锚（三件套 · popper-sword-coding 硬约束 3）

> 取证时刻：2026-09-30（实现前）；复算命令：`python d:\eureka_agent\evidence\T9N\e31\run_red.py`
> 原始输出：`red1_before.txt`（模块10）/ `red2_before.txt`（cherry renderer）/ `red3_before.txt`（cherry main 消费面对照·绿）

## defect_stack（缺陷栈——产品代码位置）

- `red1_before.txt:56-57`：`AssertionError: expected undefined to deeply equal { intent: true, accepted: true, …(4) }`
  → 栈根 = `modules/模块10_黑盒真相感知/src/ui/rendererReporter.ts:104-143` buildReport 改前不消费任何 promptSubmit dep（deps 集 L35-72 无该面）。
- `red1_before.txt:31+`（wiring 6 红）：probe 文件 `cherry .../utils/promptSubmitProbe.ts` 不存在；`blackboxHost.ts` 无 `readPromptSubmit`；`AgentSessionInputbar.tsx` 无 `noteIntent`；`messageThunk.ts` 无 `noteAccepted`；schema 无 `promptSubmit` 定义且 `const=1.5.0`。
- `red2_before.txt`：`Cannot find module '../promptSubmitProbe'`（import 失败整文件红）。

## log_line（系统侧可观测行为）

- `red1_before.txt:22`：`Tests 4 failed | 2 passed (6)`——**同文件降级容忍 2 用例绿**（readPromptSubmit 缺席/null → 不写键，改前行为即如此）→ 红非测试基建缺陷。
- `red1_before.txt:21`：`Test Files 2 failed (2)`。
- `red3_before.txt`：消费面（导出器）4 用例绿——add-only 字段对宽容导出链本就不破坏（基线对照）。

## state_snapshot（注入前后关键状态对照）

- 改前：`report().promptSubmit` = `undefined`（帧键集无该键）；`snapshot.schema.json` `meta.schemaVersion const = "1.5.0"`；`rendererProbe.properties` 键集不含 `promptSubmit`（additionalProperties:false 下消费方拒收该键——契约不承认）。
- 期望终态：dep 注入 → 帧含 promptSubmit；schema const=1.6.0 且 rendererProbe.properties.promptSubmit 定义在场；required 数组与 1.5.0 基线逐字一致。

## attribution_argument（归因论证）

本红的触发路径 = E24 判「当前不可判定」的观测面缺口本体（渲染层 prompt 提交行为在 上报链/契约/消费链 三层均无承载位）；三件套共同排除测试自身缺陷的解释（降级用例绿 + 消费面绿 + sanity 绿三重自证，红仅出现在「面应存在」的断言上）。

## 负例反事实断言（I8 负例红——实现后跑，见 run_negative.py）

- 负例A（强制不提交）：`probe.resetForTest()` 后断言 `snapshot()?.accepted === true` → **期望 AssertionError**（未提交不得报已提交）。
- 负例B（强制失败）：`noteIntent` + `noteFailed('http_500')` 后断言 `accepted === true` → **期望 AssertionError**（失败不得报成功）。
- 反事实测试文件（临时，不进仓库）：`counterfactual_negative.test.ts`——仅含上述两条期望失败的断言。
