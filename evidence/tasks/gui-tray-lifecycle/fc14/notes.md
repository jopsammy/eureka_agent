# f48 C1 · FC14 证据与口径（EurekaInstanceCensus）

> 叶 C1（parent = W1 group lead）。只读锚点原文后执行；不写 state、不 kill、不按进程名匹配。
> 变更档回指：`.eureka/.anchors/specs/f48-gui-tray-lifecycle/{spec,topology,tasks,checklist,note}.md`。

## 一、口径（逐字，与 topology §六(a) / §九 C1 brief 一致）

- **alive** = 该实例 Electron 壳进程 `state.pid` 存活且身份可核验；**不是**端口占用。
  - 残留 child 持端口但壳死 → `dead`；壳活端口未绑 → `alive`；身份不可核实 → `unverifiable`。
- **selfIsOnly = (aliveCount==1 && !hasUnverifiable && self∈alive && candidateSetComplete)** —— 四条件 AND。
  - **禁止仅凭 `aliveCount==1` 判单实例**；任一条件不满足 → `scope='multi'`（失效安全：视作有他实例）。
- **isolation** 主判 = `state.isolation`；env/tag/offset 交叉核对，冲突记 `WARN`（以 state 为准）。
- **ownership**：`dev` 恒 owned；`bridge/hsg/kernel` 当且仅当 `rec.owned==true` 且 PID 经端口 owner 校验 → owned，否则 shared/unverifiable。
- **共享面可入 kill 集**：`sharedSurfacesKillable = (scope==='single' && isolation==='shared')`（仅此时；multi 或 SI 一律不可杀）。

## 二、实现与写面

| 文件 | 类型 | 说明 |
|---|---|---|
| `cherry-studio-v1.9/src/main/services/EurekaInstanceCensus.ts` | 新增 | `census(deps)` 纯逻辑 + `sharedSurfacesKillable` + `createDefaultCensusDeps`（生产薄接线） |
| `cherry-studio-v1.9/src/main/services/__tests__/EurekaInstanceCensus.test.ts` | 新增单测 | GREEN 基线 + 四夹具 GREEN 收口 + isolation/ownership + M4 |
| `cherry-studio-v1.9/src/main/services/EurekaRuntimeManager.ts` | 修改（仅新增只读方法） | `resolvedUrl()` / `describeOwnership()`，位于 `status()` 邻近；不改生命周期语义 |

- 写面严格命中 brief 三文件；未写 `public/`、`.eureka/**`、`current-note.md`、`cherry-write-surface.md`、`modules/**`、claudecode。
- 证据落点（本目录）：`RED.log` / `GREEN.log` / `result.json` / `notes.md`。

## 三、红先证两跑（命令经 Python subprocess 调 node.exe）

命令（工作目录 `D:\eureka_agent\cherry-studio-v1.9`）：

```
python -c "import subprocess,sys; r=subprocess.run([r'C:\Users\jopsa\AppData\Local\Programs\nodejs\node.exe', r'node_modules/vitest/vitest.mjs', 'run', '--project', 'main', r'src/main/services/__tests__/EurekaInstanceCensus.test.ts', '--reporter', 'verbose'], capture_output=True, text=True, encoding='utf-8', errors='replace'); ..."
```

| 跑次 | 测试期望 | 结果 | 证据 |
|---|---|---|---|
| RED | 四夹具反事实断言「应判 single=true」 | **RC=1，4 failed / 7 passed（恰为四夹具）** | `RED.log` |
| GREEN | 四夹具正确期望 single=false / multi | **RC=0，11 passed / 11** | `GREEN.log` |

- 四夹具逐条（RED 失败 → GREEN 通过）：① `hasUnverifiable=true`；② `self∉alive`；③ `candidateSetComplete=false`；④ `aliveCount==2`。
- 最终测试文件只保留 GREEN 断言；`RED.log` 留证。详见 `result.json`。

## 四、其他检查

- `tsc --noEmit`（目标文件）：RC=0（语法/类型解析干净）。
- `oxlint --deny-warnings`（两个新增文件）：0 warnings / 0 errors。
- `oxlint` 对 `EurekaRuntimeManager.ts` 报 1 个**既存**错误（`:710` `op!.waiters` 多余非空断言），非本叶改动行；按写面纪律未顺手修（超出「仅新增只读方法」边界）。

## 五、漂移记录

1. **A.7 测试落点**：按任务指定选项①，单测落 cherry `__tests__`（`EurekaInstanceCensus.test.ts`），未走 `test_reports` 自管。
2. **additive 扩展（未破契约）**：核心输出仍含 `{aliveCount,isolation,ownership,selfIsOnly}`；另加 `scope/hasUnverifiable/selfInAlive/candidateSetComplete/aliveTags/candidates/warnings` 诊断字段与 `sharedSurfacesKillable()` 谓词，用于满足 checklist「共享面不入 kill 集」断言与 C2 消费；`createDefaultCensusDeps` 为生产薄接线，纯逻辑 `census(deps)` 不受影响。
3. **默认 prober 保守**：`createDefaultCensusDeps` 在无 `verifyShellIdentity` 时把「PID 存在但身份不可核」判 `unverifiable`（fail-safe，绝不把 PID 存在当 alive）；端口 owner 解析亦需注入。真实接线归 C2/执行期。
4. **命令输出编码**：PowerShell 控制台 GBK 直接 print 含 Unicode 的 vitest 输出会 `UnicodeEncodeError`；改为「先写文件再打 ascii 摘要」，不影响测试结论（RED/GREEN 日志为完整 UTF-8）。

## 六、未闭合 / 残余（不宣称闭合）

- **仅通道 A 单测级 FC14 GREEN**；C2（ExitOrchestrator）消费、通道 B（MDLT 真实多实例注入）、组 lead 验收、GN-004 / 人类 `[V]` 均未做。
- **真实壳身份校验**（cmdline / 启动时间）与**跨平台端口 owner 解析**未在默认依赖内实现；缺省 `unverifiable`（安全但会让生产默认判 multi）。需 C2/执行期注入 `verifyShellIdentity` + `lookupPortOwner`。
- 多实例 / SI 真实夹具未跑（属 C2/C3/C4 与 live 批范围）。
- 三值：C1 单测证据 = `FC14 通道A GREEN`；工作包与全局 = **`未闭合`**（本叶不越级宣称闭合）。
