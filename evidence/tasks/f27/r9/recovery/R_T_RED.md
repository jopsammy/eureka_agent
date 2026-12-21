# R9 T1 · REC/R-T 红侧证据（RED）

- 日期：2026-10-27
- 叶：R9 T1 REC/R-T（`subagent_type=general`）
- 被测文件：`modules/模块12_集群树可视化/src/__tests__/domainParity.r9.test.ts`（41）、`.../turnTimelineWorkTime.r9.test.ts`（22）
- 判据形态：**反事实期望开关**（`R9_RT_RED=1`）。开关只替换测试内的期望值（`expectedGreen(green, red)`），**不改产品代码、不改 domain、不改 dist**。

## 一、为什么 RED 用开关而不是"实现缺失"

R9 子集（A/B/C 类）已在 R_B/R_C 与 lead 的修正中落盘，`src/domain` 不再是 shim ⇒ 无法用"模块缺失"复现采集期红（那是 R1/R3 时代形态）。
本叶采用的等价两跑制：

| 跑次 | 配置 | 目的 |
|---|---|---|
| RED | `R9_RT_RED=1` | 把每条判据的期望换成反事实值 ⇒ 若判据真有区分力，必须失败 |
| GREEN | 不带该 env | 真实期望 ⇒ 必须全绿 |

另外文件内保留**独立反事实用例**（`mustThrowAssertion` + `expect(1).toBe(2)` ⇒ 期望 `AssertionError`）与**差分管线自检**（把 dist 侧函数换成另一函数 / 置空，必须报差）。

## 二、RED 实跑

```powershell
$env:PYTHONIOENCODING="utf-8"
$env:R9_RT_RED="1"
python D:\eureka_agent\run_pnpm.py --dir "D:\eureka_agent\modules\模块12_集群树可视化" `
  exec vitest run src/__tests__/domainParity.r9.test.ts src/__tests__/turnTimelineWorkTime.r9.test.ts `
  --reporter=json --outputFile=C:\Users\jopsa\AppData\Local\Temp\opencode\rt_red.json
Remove-Item Env:\R9_RT_RED
```

| 项 | 值 |
|---|---|
| rc | **1** |
| 套件 | 16 describe / **15 failed** |
| 用例 | 63 总 / **55 failed** / 8 passed |
| 逐文件 | `domainParity.r9.test.ts` 41（39 failed）/ `turnTimelineWorkTime.r9.test.ts` 22（16 failed） |
| 墙钟 | **3.19s**（≪5min，AGENTS §4.16） |

### 2.1 RED 期仍通过（且应通过）的 8 条

| 用例 | 为何不随开关变红 |
|---|---|
| `反事实：故意错期望必须抛 AssertionError`（×2，两文件各一） | 其期望本身就是 AssertionError；与环境开关无关 |
| `RED 开关本身可观测`（×2） | 只在 `expectedGreen(false, true)` 下成立；GREEN 跑为 false |
| `幂等：同一输入两次规划逐字相同` | 纯函数幂等，不依赖期望翻转 |
| `空输入：无边界 / 无 child，窗口不可判定` | 真实语义在 RED 下不变（无期望翻转点） |
| `formatClock：同一时刻不同时区表示逐字相同` | TZ 无关等价，两跑均成立 |
| `工时判据能红：故意把 null 期望成 0 必须抛错` | 断言"必须抛错"，本身不翻转 |

## 三、代表性失败（证明判据真有区分力）

```
FAIL domainParity.r9.test.ts > R9 parity · time + workTime > formatDuration：<1000 ⇒ null、1000 ⇒ 00:01 …
AssertionError: expected null to be '00:00'

FAIL domainParity.r9.test.ts > R9 parity · state > stateFromBlockStatus：关键映射取值
（RED 侧 `writing → spawning` 反事实）

FAIL domainParity.r9.test.ts > R9 parity · clusterTree + forest > buildClusterTree：…
（RED 侧 diff 期望 `buildClusterTree :: __red_counterfactual__`，实得 `[]`）

FAIL turnTimelineWorkTime.r9.test.ts > R9 跨回合 · 工时 > root 边界 0 / 999 / 1000 / 负数
AssertionError: expected 999 to be null
```

## 四、结论

- 63 条判据中 **55 条被开关证实可红**；其余 8 条按设计不随开关翻转（上表逐条给出理由）。
- 差分管线另有器械自检：同函数对同函数报等（0 diff）、把 dist 侧换成 `formatClock` 必报差、函数缺失不得静默判等。
- 因此 GREEN（63/63）**不是恒真判据的产物**。
