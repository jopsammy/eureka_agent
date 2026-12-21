# f48 E3 · 控制端点与 TUI env 注入（fc12 故障源配套）

> 叶：E3（parent = W1 group lead）· 波次 W1/P1 · 判据承载：**FC10**（E3 为端点/故障源；FC11=E1、FC12=E2）。
> 本目录为 fc10 主证据的**故障源配套副本**；FC12 主承载 = E2（E3 仅提供端点/不可达故障源）。

## 1. 交付物

| 类型 | 文件 | 说明 |
|---|---|---|
| 新增 | `cherry-studio-v1.9/src/main/services/EurekaControlEndpoint.ts` | `127.0.0.1` + 随机空闲口 + token 鉴权 + descriptor 落盘 + `POST /control/system-quit` 回调 + test-hook 门控 |
| 新增 | `cherry-studio-v1.9/src/main/services/__tests__/EurekaControlEndpoint.test.ts` | 通道 A 单测（含 RED 反事实两跑） |
| 修改 | `cherry-studio-v1.9/src/main/services/EurekaTuiLauncher.ts` | **仅 env 注入区段**：`TUI_SANITIZE_ENV_KEYS` 增 `EUREKA_CONTROL_BASE_URL`/`EUREKA_CONTROL_TOKEN`；`buildTuiSpawnEnv(baseEnv, control?)` 注入三键；`spawn()` 解析本实例 control env |

## 2. M6 判定（必改/不改二值）→ **不改（N/A）**

**判据（spec §附录A.2 M6）**：若 N5 descriptor 路径需要父实例注入 per-instance tag/isolation → 必改；若可从既有 env 推导 → 不改并注明来源。

**结论 = N/A（不改）**，推导来源（实证）：

- `EurekaControlEndpoint` 的 `instanceTag` 经 `portSpectrum.instanceTag()` 读取 `process.env.EUREKA_INSTANCE_TAG`（缺省再按 offset 推导）。
- 该 env 由**子实例自己的** `start_dev.py` 注入：`build_instance_env` → `start_dev.py:3357 env['EUREKA_INSTANCE_TAG'] = tag` → `start_dev.py:5519 os.environ.update(env)` → Electron 子进程继承。
- `EUREKA_ISOLATION` 同样由子实例 `start_dev.py:3364` 在 full 档注入。
- 因此父侧 `EurekaInstanceLauncher.spawnInstance` 无需新增 tag/isolation 注入；descriptor 默认路径 `control-<tag>.json` 天然按实例分置。

> 故 `EurekaInstanceLauncher.ts` **未修改**（no-op），符合「不得停留可选含糊态」。

## 3. 端点不变量（实现事实）

- 只绑 `127.0.0.1`：`server.listen(0, '127.0.0.1')`；并在 listening 回调断言 `server.address().address === '127.0.0.1'`，否则 fail-loud 关闭。
- 端口：`listen(0)` 系统分配随机空闲口。
- 鉴权：`Authorization: Bearer <token>` 或 `x-eureka-control-token`；缺失/错误 → `401`（`timingSafeEqual` 定长比较）。
- 合法 `POST /control/system-quit` → 注入的 `onSystemQuit()` **恰好一次**；端点自身**不 kill**（kill 归 C2/C3）。
- 消费方未接线（无回调）→ `503 no_system_quit_handler`（诚实拒绝，不假成功）。
- 失败/不可达**不回调 kill**：`stop()` 后请求 reject，回调零调用（诚实返回）。
- descriptor：`{baseUrl,token,instanceTag,pid,schema:'eureka-tui-control/v1'}` 落盘；`stop()` 清理。
- 方法：`start()/stop()/getDescriptor()/getControlEnv()/getState()`。

## 4. 测试自省钩子门控证明（N5 / FC13 生产禁用纪律）

- 钩子路径 `GET /control/test/describe` 在请求期读取 `process.env.EUREKA_TEST_HOOKS === '1'`（可经 deps 覆盖）。
- 门控测试**不注入 dep**，直接切换真实 `process.env`：
  - `EUREKA_TEST_HOOKS` 未设 → `getState().testHooksEnabled=false` 且请求 → **404**。
  - `EUREKA_TEST_HOOKS='1'` → `testHooksEnabled=true` 且请求 → **200**（`{ok,testHooks:true,bindAddress:'127.0.0.1',...}`）。
- 结论：生产默认（未设 env）下测试钩子不可达（404），满足「不注册/404」。

## 5. 红先证（两跑制）

| 跑 | 命令（经 Python subprocess 调 node.exe） | 结果 |
|---|---|---|
| GREEN | `vitest run --project main src/main/services/__tests__/EurekaControlEndpoint.test.ts` | RC=0 · 14 passed \| 1 skipped |
| RED | 同命令 + `EUREKA_FC10_RED=1` | RC=1 · 1 failed（断言「无 token 应 200」→ 实际 401）\| 14 passed |

- RED 反事实：`expect(401).toBe(200)` 失败 ⇒ 判据能红（非恒真）。
- 默认（无 env）跳过 RED 用例 → 最终套件留 GREEN。
- 证据文件：`RED.log` / `GREEN.log`。

## 6. 覆盖的断言

无 token→401（不回调）；错 token→401（不回调）；正确 Bearer→200 且回调恰一次；自定义 header→200 且回调恰一次；非 POST→405（不回调）；`stop()` 后不可达且不回调 + descriptor 清理；无回调→503；test-hook 404/200 门控；M5 三键注入 + 父值消毒 + control 缺席不注入；仅绑 127.0.0.1 + 随机口 + descriptor 字段/落盘。

## 7. 漂移 / 约束记录

- **typecheck:node 项目级 RED，非 E3 引起**：`tsgo --noEmit -p tsconfig.node.json` 仅报 `src/main/services/EurekaInstanceCensus.ts`（C1 并发兄弟叶在写）语法错；E3 三文件（endpoint/test/launcher）**零 TS 错误**。见 `typecheck_drift.log`。按写面隔离，**未触碰** C1 文件。
- **0.0.0.0 访问负向探针**：Windows 下 `0.0.0.0` 关键字访问映射环回，不能作为「非 127.0.0.1 不可达」的可靠探针；改以绑定地址字符串断言（`server.address().address === '127.0.0.1'` + `descriptor.baseUrl` host）+ listen 显式环回为准。

## 8. 三值状态 / 未闭合项

- **E3 叶自身交付物 + 通道 A 证据 = 完成**；**三值 = 未闭合**（不得宣称全局闭合）。
- FC10 整链依赖后续波：E2（TUI control client，FC12 承载）+ E1（TUI 二选一，FC11 承载）+ C4（bootstrap 在 spawn 前 `start()` 端点）。
- 若 C4 未在 TUI spawn 前启动端点 → `getControlEnv()` 为 null → TUI 不注入控制 env（诚实：无系统退出路径），不伪造可用端点。

