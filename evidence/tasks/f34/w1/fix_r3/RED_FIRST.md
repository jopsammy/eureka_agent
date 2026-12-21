# f34 守卫归因 + T3-1 严格收口 · 红先证（RED_FIRST）

- 叶：GL-S5-W1-INFRA / f34「守卫归因 + T3 严格收口」叶
- 时间：2026-11-03
- 方式：离线（无 dev / 无 CDP / 未连共享核 4096 / 未连桥 8770）
- 脚本：`red_first.py`（RED 两跑制：改前模拟 + 同一断言）；`run_vitest.py`（GREEN / 回归）

## 一、RED（改前模拟；同一批断言）

脚本先做**字节级备份**，再临时把两处产品代码退回改前形态：

1. `EurekaAgentService.resolveTerminalAttribution` → 恒返回 `human/cancelled/human_terminated`；
2. `F34EMainActionServer` 默认 handler → 不写 `options.driver`。

随后跑 `-t "T3-4"`（同一断言集）。实测（`RED_run.log`）：

```text
Tests  2 failed | 2 passed | 18 skipped (22)
FAIL  F34EMainActionServer > T3-4：guard 驱动源解析并以第 4 实参 driver 透传（缺省不写键）
      expected last "spy" call to have been called with [ 'ses_child', 'subtree', 'ses_root',
        { driver: 'guard' } ]
      Received: [ 'ses_child', 'subtree', 'ses_root', {} ]

FAIL  f34 T3-4：terminateClusterNode 按 driver 分支归因（真实模块） > guard ⇒ record/terminal 归因 guard/failed/arbitrated
      expected { …(15) } to match object { actor: 'guard', …(4) }
      - actor: "guard"        + actor: "human"
      - state: "failed"       + state: "cancelled"
      - cause: "arbitrated"   + cause: "human_terminated"
```

**判定**：`RED_REPRODUCED=True`；两条新断言在改前均以 `AssertionError` 失败 ⇒ 断言具备区分力（非恒真）。

## 二、防回归（同一 RED 运行内的 human 断言）

同一 RED 运行的汇总为 `2 failed | 2 passed`：通过的 2 条包含
`human 缺省 ⇒ record/terminal 仍 human/cancelled/human_terminated（防回归）`。
即改前模拟下 human 断言仍绿 ⇒ 红先证不是「把所有路径都弄红」。

## 三、GREEN（恢复改后文件，SHA256 校验）

脚本在 `finally` 中按字节还原，并逐文件比对改后 SHA256：

```text
# restored EurekaAgentService.ts -> 956E4A8E9F0F28E19970B6200E545BDD6D8C76ABF69E5A428AC52B122B5FA63D
# restored F34EMainActionServer.ts -> E1AE9941048870EAAD5E7E43B30F954B5AD8F8CA830D5F0CBA25C47A0C9ECFD1
RED_REPRODUCED=True HUMAN_GREEN=True => OK
```

GREEN 由 `run_vitest.py` 单独跑全文件（`GREEN_run.log`）：

```text
Test Files  1 passed (1)
     Tests  22 passed (22)
```

## 四、判据非恒真证据

- 同一脚本、同一断言：改前模拟 **2 failed**（driver 透传 + guard record）→ 改后 **22 passed**；
- 观测动作发生性：guard record 用例先断言 `childSessionCoordinator.stop` 被调用（停止链确实发生），
  再判 record 归因；driver 用例先断言默认 handler 实际收到 `driver:'guard'`；
- human 断言在改前/改后均绿 ⇒ human 路径未被本次改动破坏。

> 注：`RED_run.log` 中中文测试名的少量乱码来自 Windows 控制台代码页（子进程输出编码），
> ASCII 断言差异（`actor/state/cause` 与 `driver` 键）为权威证据，不受影响。
