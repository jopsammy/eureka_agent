# F34 · B2 · G0（取消原因地基）机测证据

> 日期：2026-10-20 ｜ 执行范围：`packages/schema/src/cancel-reason.ts`（新增）、`packages/core/src/background-job.ts`、`packages/opencode/src/background/job.ts`、`packages/core/test/background-job.test.ts`
> 运行环境：bun 1.3.14（Windows；PowerShell 直调 `bun` 可用，未触发 node.exe 拦截）
> 采集方式：`python run_logged.py <cwd> <log> bun ...`（stdout+stderr 合并落盘，子进程 300s deadline；单次均在 ~0.3s 量级）

## 一、红先证（RED）

| 轮次 | 文件 | 变异 | 命令 | 结果 |
|---|---|---|---|---|
| RED-1（**改前，未实现**） | `RED_1_preimpl_cancel_reason_as_any.log` | 测试用 `(jobs.cancel as any)(id, { reason })` 绕过改前一元签名，证明运行期 metadata **无** `cancelReason` | `bun test test/background-job.test.ts`（cwd=`packages/core`） | **5 pass / 1 fail**（EXIT 1）——`cancel records reason in metadata` 在 `expect(cancelled?.metadata?.cancelReason).toEqual(reason)` 处 `Received: undefined` |
| RED-2（改后，判据区分力） | `RED_2_postimpl_absence_judgement.log` | 「无 reason 保留原 metadata」用例临时改为**带 reason** cancel，保留 `not.toHaveProperty("cancelReason")` 断言——证明该判据非恒真 | 同上 | **5 pass / 1 fail**（EXIT 1）——收到实际 cancelReason 对象；随后已还原 |
| RED-3（改后，判据区分力） | `RED_3_repeat_cancel_keeps_first.log` | 「重复 cancel 保留首因」用例反事实期望写成 `toEqual(second)`——证明「非 running 分支不覆盖既有 reason」判据非恒真 | 同上 | **6 pass / 1 fail**（EXIT 1）——实收 `first`（`hung/60000/arbiter`），期望 `second`；随后已还原为 `toEqual(first)` |
| RED-4（改后，schema 契约钉） | `RED_4_schema_pin_counterfactual.log` | 首版契约钉用 `toEqual`；反事实输入 `{...reason, source:"bogus"}` → decode 抛 `SchemaError: Expected CancelReason.Source, got "bogus"` | 同上 | **6 pass / 1 fail**（EXIT 1）；该轮同时暴露 `toEqual(branded)` 的 TS 重载冲突 → 断言形式改为 `expect(() => decode(...)).not.toThrow()`（见 RED-4b） |
| RED-4b（改后，**终态断言形式**） | `RED_4b_schema_pin_not_to_throw.log` | 终态断言 `expect(() => decode(cancelled?.metadata?.cancelReason)).not.toThrow()`，反事实改为 decode `{...reason, source:"bogus"}` | 同上 | **6 pass / 1 fail**（EXIT 1）——`not.toThrow` 在 `source` 非法时炸（`Pointer path ["source"]`）；随后已还原 |

- RED-1 日志开头混有 PowerShell 对 `2>&1 | Tee-Object` 的 `NativeCommandError` 包装噪声（mojibake 行），断言本体与 `5 pass / 1 fail` 计数完整可读（第 110 行 `+ undefined`）。

## 二、绿（GREEN，依时序）

| 轮次 | 文件 | 命令 | 结果 |
|---|---|---|---|
| GREEN-1（实现后首跑） | `GREEN_1_core_cancel_reason.log` | `bun test test/background-job.test.ts`（cwd=`packages/core`） | **6 pass / 0 fail**，412 expect() calls（EXIT 0） |
| GREEN-2（还原 RED-2 变异后） | `GREEN_2_final_core_test.log` | 同上 | **6 pass / 0 fail**，412 expect() calls（EXIT 0） |
| GREEN-3（追加「重复 cancel 保留首因」并还原 RED-3 后） | `GREEN_3_final_core_test.log` | 同上 | **7 pass / 0 fail**，414 expect() calls（EXIT 0） |
| GREEN-4（加入 schema 契约钉，`toEqual` 形式） | `GREEN_4_final_core_test.log` | 同上 | **7 pass / 0 fail**，415 expect() calls（EXIT 0）；**但 core typecheck 因 `toEqual(branded)` 重载冲突红** → 断言改为 `not.toThrow` |
| GREEN-5（还原 RED-4b、断言改 `not.toThrow`，**终态**） | `GREEN_5_final_core_test.log` | 同上 | **7 pass / 0 fail**，415 expect() calls（EXIT 0） |

## 三、typecheck（`bun typecheck` = `tsgo --noEmit`，均从包目录运行）

| 包 | 文件 | 结果 |
|---|---|---|
| `packages/schema` | `TYPECHECK_schema.log` | EXIT 0 |
| `packages/core` | `TYPECHECK_core.log` / `TYPECHECK_core_final.log` / `TYPECHECK_core_final2.log` / `TYPECHECK_core_final4.log` | EXIT 0 / EXIT 0 / EXIT 0 / EXIT 0（终态） |
| `packages/core`（`GREEN-4` 的 `toEqual(branded)` 形式，已废弃） | `TYPECHECK_core_final3.log` | **EXIT 2**：`TS2769 ... Type 'string' is not assignable to type '"hung" \| "interrupted"'`（触发断言形式改写，见 RED-4/4b） |
| `packages/opencode` | `TYPECHECK_opencode.log` | EXIT 0 |

## 四、覆盖点与边界

- 覆盖：running→cancelled 分支写 `metadata.cancelReason`（五字段逐键 + 整对象相等）；既有 metadata 键（`durable`）保留；无 reason 时键不出现；`get()` 快照同样可见；**非 running 分支不覆盖既有 reason**（重复 cancel 保留首因）；**写入值可被 `CancelReason.Info` 解码**（契约钉，非法 `source` 会被拒）。
- 未覆盖（按 G0 范围留待后续）：HTTP/父 task 侧消费者（G1/G2）；`hangWindow` 关联（G1）；schema 包内独立的 contract 测试文件（避免越出 G0 文件白名单）。
