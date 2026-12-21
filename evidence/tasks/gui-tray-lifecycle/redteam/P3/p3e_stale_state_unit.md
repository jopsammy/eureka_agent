# P3(e) · stale-state（state 里 PID 已死）单元覆盖判定

- 角色：f48 红队 P1 代码级叶（只读）
- 判定对象：`cherry-studio-v1.9/src/main/services/EurekaInstanceCensus.ts` + `__tests__/EurekaInstanceCensus.test.ts`
- 结论：**部分覆盖（PARTIAL）** —— 核心后果已覆盖，生产 ESRCH→dead 映射与「纯 dead-only stale」夹具存在缺口。

## 一、存活判定逻辑（源码事实）

- `alive` = Electron 壳进程 `state.pid` 存活 **且身份可核验**；不是端口占用（Census.ts:8-11 注释 + `census()` 实现）。
- 壳死 → `probeShell` 在 `process.kill(pid,0)` 抛 `ESRCH` 时返回 `{state:'dead'}`（`createDefaultCensusDeps().probeShell`，Census.ts:379-396，ESRCH 分支在 384-386）。
- 壳 PID 存活但身份不匹配 → `unverifiable`（fail-safe），**绝不把「PID 存在」当 alive**（Census.ts:393-395 + `defaultVerifyShellIdentity` 288-302）。
- dead 候选：进入 `candidates`，但**不计入 `aliveTags`、不置 `hasUnverifiable`**（只有 `unverifiable` 置 true），见 census() 206-224。
- `selfIsOnly = aliveCount==1 && !hasUnverifiable && self∈alive && candidateSetComplete`（四条件 AND，Census.ts:228）；任一不满足 → `scope='multi'` → `sharedSurfacesKillable()`=false（258-260）。

## 二、已覆盖（有证据 test 名）

1. **self PID 死 → 不判 single → 共享面不杀**（后果链核心）：
   - `EurekaInstanceCensus.test.ts` `describe('四 RED 夹具的 GREEN 收口')` →
     **`② self∉alive → multi（非 single）`**（test.ts:76-88）。
   - 夹具：self probe=`{state:'dead'}` + dev-2 probe=alive；断言 `selfInAlive=false`、`selfIsOnly=false`、`scope='multi'`、`sharedSurfacesKillable(result)=false`。
   - 即：state 记录的壳 PID 已死 → 不作为 self alive → 不判单实例 → 共享面不入 kill 集（不杀错）。
2. **身份校验 / PID 复用防护**（fail-safe 方向）：
   - `defaultVerifyShellIdentity`：`不可核实：self 候选但 pid 与本进程/父进程均不匹配 → false`（test.ts:209-212）；`非 self 候选即使 pid 匹配也 false`（214-217）。
   - `createDefaultCensusDeps` 集成：`不可核实：... → probeShell=unverifiable 且 census=multi（绝不 single）`（test.ts:239-258，用 process.pid 存活 + dev.pid 无关值模拟「PID 活但身份不符」）。

## 三、缺口（未覆盖 / 仅间接）

1. **生产 `probeShell` 的 ESRCH→dead 分支（Census.ts:384-386）未被单元直接驱动**：
   测试全部以夹具**注入** `{state:'dead'}`，没有任何 test 把一个「真的已退出的 PID」喂给 `createDefaultCensusDeps().probeShell` 并断言 `state==='dead'`。即「state PID 已死 → 自动判 dead」的**判定映射**本身只在注入层面被信任。
2. **无「纯 dead-only stale」夹具**：test ② 保留了第二个 alive 实例（dev-2）。缺少「只有 self 一条记录且其 PID 已死 → aliveCount=0 → selfIsOnly=false → multi」的直测（该语义经四条件 AND 逻辑成立，但无直测钉住）。
3. **PID 复用**：身份不匹配→`unverifiable` 已覆盖（Census 288-302 / test 209-217、239-258），但「PID 被无关活进程复用、probeShell 走 alive 再判身份不符」在默认依赖集成层没有逐路径断言（现有测试以 process.pid 近似，覆盖度可接受）。

## 四、结论与建议

- 单元层面：**self-dead → 不 single → 共享面不杀** 的核心安全后果已由 `② self∉alive → multi` 钉住（PASS 部分）；身份校验 fail-safe 已覆盖。
- 缺口：ESRCH→dead 生产映射、dead-only stale 夹具无直测。
- **live 侧由 lead 用临时 state（真实已死 PID）覆盖**：不需要改产品代码；本次仅作只读判定。
