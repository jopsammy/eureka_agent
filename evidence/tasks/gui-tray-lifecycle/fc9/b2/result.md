# f48 W3 · B2 — FC9 结果（取消不 hide，TrayService 缺省接线）

- 点：`B2`
- 判据承载：`FC9`（选「取消」不隐藏、不退出、进程无变化）中的「取消不 hide + hidden 不变」单元语义
- 三值：**B2 通道 A 单测 = 通过（仅单测）**；**FC9 端到端 MDLT = 未闭合**

## 命令

```
node <cherry>/node_modules/vitest/vitest.mjs run --project main \
  src/main/services/__tests__/TrayService.hideWiring.test.ts
```

## 两跑制（红先证）

| 跑 | env | RC | passed / failed / skipped | 证据 |
|---|---|---|---|---|
| GREEN | （无） | `0` | 4 passed / 0 failed / 1 skipped | `GREEN.log` |
| RED | `EUREKA_B2_RED=1` | `1` | 4 passed / 1 failed / 0 skipped | `RED.log` |

RED 失败行（反事实，GREEN 下被 skip）：

```
FAIL main src/main/services/__tests__/TrayService.hideWiring.test.ts > RED 反事实（必须失败） > RED：取消应调用 registry.hideAll（反事实）
AssertionError: expected "spy" to be called at least once
```

## GREEN 覆盖（4 条）

1. 未传 hideAll/showAll：点「隐藏」经 `registry.hideAll`，hidden=true。
2. 隐藏后点「展开」经 `registry.showAll`，hidden=false。
3. 显式传入 hideAll 优先于 registry 缺省。
4. **取消**：确认框取消 → `registry.hideAll` / `showAll` 均未调用、hidden 不变。

## 回归

- 既有 `TrayService.eureka.test.ts`（A2）重跑：`GREEN.regression-a2.log`，RC 0，12 passed / 3 skipped（新增 registry import 未破坏 A2）。
