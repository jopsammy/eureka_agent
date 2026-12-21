# E35 红归因锚（red_attribution_anchor，popper-sword-coding 硬约束 3）

对端 = 探针判读机制（确定性机制：错误语义分支判读 / 五态映射 / POST 执行白名单）。
红跑时间 = 2026-09-30 06:16-06:17（1.0.3 实现 + 1.1.0 测试先行）。

## ① 缺陷栈（红的失败输出原文 → 产品代码位置）

| # | 红输出原文（摘自 red_m10_e35.txt / red_cherry_e35.txt） | 指向的产品缺口 |
|---|---|---|
| 1 | `Cannot read properties of undefined (reading 'verdictRules')`（×6，判读组） | `probesRegistry.ts PROBES`（9 条）无 BRG-HIST-ERRSEM / BRG-ABORT-ERRSEM 条目——探针族缺席 |
| 2 | `expected null not to be null`（502 实测编排组） | 编排层从未调度该探针（`probesOfTier(3)` 过滤不到）→ `results` map 无行——调度缺席 |
| 3 | `expected undefined to be defined`（RUNTIME_PARAMS）+ `expected 'undefined' to be 'function'`（resolveEndpointTemplate）+ `resolve is not a function`（×2） | 机制面（顶层节 + 纯函数）未导出——契约承载缺席 |
| 4 | `expected "spy" to be called at least once`（POST 用例） | `executors.ts:32` `m[1] !== 'GET'` 白名单拒绝 POST → probe_self_failure(bad_endpoint)——执行体方法域缺席 |
| 5 | `expected { ok: true, latencyMs: 1, …(1) } to match object { ok: true, status: 200 }` + 404 同型 + 502 同型 | `executors.ts` 三应答路径不回填 `status`——expectStatus 判读的机械输入缺席 |
| 6 | 502 → ACTIVE 断言红（`reading 'verdictRules'` 系探针缺席的表现）；实现后若仍红则为 `verdict.ts` 无 expectStatus 分支（预期 502 落 `verdictRules.includes('http_5xx')`=false → UNKNOWN ≠ ACTIVE） | `verdict.ts verdictOf` 无 expectStatus 分支——**判读分支缺席（本批主对象）** |

## ② 日志行（红发生时序）

- red_m10_e35.txt：`Tests 18 failed | 2 passed (20)`，EXIT=1（06:16:44 首跑 / 06:17:17 复跑形态一致——确定性复现）。
- red_cherry_e35.txt：`Tests 3 failed | 17 passed (20)`，EXIT=1（06:17:20）。
- 通过子集恰为回归锚：模块10「旧消费者降级（零回归）」2 例 + cherry「PUT/DELETE 仍 bad_endpoint」「GET init 不变」等 17 例——**器械自身健康，红全部来自目标缺口**。

## ③ 状态快照（注入前后关键状态对照）

| 状态项 | 红（改前 1.0.3） | 期望绿（1.1.0） |
|---|---|---|
| PROBES.length | 9（无 BRG-* 两探针） | 11 |
| REGISTRY_VERSION | '1.0.3' | '1.1.0' |
| 无效 id 502 → 判读 | 探针不存在（无可判读对象）；实现后未上分支时 → UNKNOWN | **ACTIVE**（分支确证存活） |
| 无效 id 200 → 判读 | 不存在（2xx 恒 ok → ACTIVE 假绿形态风险——此即 D-T9B-1 复辟不可见的探针面缺口） | **FAILED**（fail-open 形态被判读——判别力反事实） |
| POST 端点 | probe_self_failure(bad_endpoint) | fetch(method=POST) 执行 → http_5xx+status=502 |
| ProbeOutcome.status | 缺席 | ok/5xx/4xx 三路径回填 |
| RUNTIME_PARAMS / resolveEndpointTemplate | 均缺席 | 四键在册 / fail-closed 纯函数 |

## 归因论证

本红的触发路径 = `probesRegistry.ts`（探针族缺席）+ `verdict.ts verdictOf`（expectStatus 判读分支缺席）+ `executors.ts:31-33`（POST 白名单）三处 1.0.3 实现的事实缺口；红跑中 19 个回归锚用例全绿（既有 9 探针判读、GET 行为、六条冻结映射）排除「测试自身写坏/器械失败」的解释——同一测试文件内新旧断言分流，红仅命中新增能力面。

## 反事实先行（popper-sword 判别力）

- **200-空 → FAILED** 用例 = fail-open 复辟形态的判读反事实：改前该形态若被探到只会走 executor ok 路径判 ACTIVE（假绿）——本批使 D-T9B-1 复辟在探针面**可见**。
- **502 → ACTIVE** 用例 = fail-closed 正确形态的确证判读：改前探针族缺席 = 形态无人看守。
- 杀核场景（核不可达 → 桥 502 fail-closed）：通道 A 由 502→ACTIVE 用例承载；通道 B 由 I7 活测（真桥无核独立起）原始 HTTP 取证承载（见 live_check 证据）。
