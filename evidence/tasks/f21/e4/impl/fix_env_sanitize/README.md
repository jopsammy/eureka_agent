# F21 E4 缺陷修复证据：regular 分支 env 消毒缺口（fix_env_sanitize/）

> 缺陷：E5 批实读发现——`buildRegularSpawnEnv` 原实现仅删 2 键（EUREKA_SELF_ITERATION /
> EUREKA_INSTANCE_TAG），父实例 per-service 口等实例态变量泄漏进子实例 env；
> `runtime_ports.py:136-141` per-service 口 env 优先 ⇒ 子 regular 实例解析到**父实例端口**
> ⇒ fail-loud（端口冲突）。证据链：`start_dev.py:257` → `runtime_ports.py:136-141` →
> `buildRegularSpawnEnv`。
> 修复（2026-10-05）：regular 分支复用 E5 消毒范式——`INSTANCE_STATE_ENV_KEYS` 全族 25 键
> （与 `buildSelfIterationSpawnEnv` 同一清单）消毒后注入最小 2 变量。
> 变更档：`.trae/documents/20261005_模块0_E4多开产品内入口.md` 追加「缺陷修复」段。

## 红先证两跑（同一判据 · 红先证全案强制）

判据 = E4 套件新增 describe「regular spawn env 全族消毒」（3 用例：per-service 口零泄漏纯函数 /
全族 25 键零泄漏纯函数 / spawnInstance process.env 直击类行为）。

| 跑 | 文件 | 结果 | 红点（归因 = 产品缺陷，非器械） |
|---|---|---|---|
| RED（实现=修复前） | `red_main.txt` | exit=1，3 failed \| 22 passed | `EUREKA_VITE_PORT expected '5173' to be undefined`（纯函数+类行为两案）+ `EUREKA_SELF_ITERATION_SUFFIX expected '3' to be undefined`（全族）——泄漏在档，判据有区分力 |
| GREEN（实现=修复后） | `green_main.txt` | exit=0，25/25 passed | — |

复算命令（cwd = `cherry-studio-v1.9`，node 经 Python subprocess）：
`node node_modules/vitest/vitest.mjs run --project main src/main/services/__tests__/EurekaInstanceLauncher.f21e4.test.ts`

## 回归

- `regression_e5_main.txt`：E5 main 套件 **16/16** ✓（self-iteration 分支零触碰）
- `regression_typecheck_node.txt`：`tsgo --noEmit -p tsconfig.node.json` **exit=0 零错** ✓
- E4 main 套件既有 22 用例全绿（含原 2 个消毒用例——其语义被全族消毒吸收后仍成立）✓

## diff

- `diff_EurekaInstanceLauncher.patch`：`buildRegularSpawnEnv`（现 :206-227）消毒改全族循环 +
  JSDoc 更新；`.orig` = 修复前快照
- `diff_f21e4_test.patch`：测试文件尾部追加「缺陷修复」describe（3 用例）；`.orig` = 追加前快照

## 触面声明

只触 `EurekaInstanceLauncher.ts` regular 分支 env 构造处（buildRegularSpawnEnv）+
`EurekaInstanceLauncher.f21e4.test.ts`（追加用例）。self-iteration 分支 / 其他文件零触碰；
未真 spawn；23333 未触碰。
