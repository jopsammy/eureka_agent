# D4 — W4-04 · 1200ms 语义澄清 + 1820ms 最坏陈旧上界（doc-only · 不改值）

> run = `20261125T184814Z`
> 判据来源 = 面 `face-checklist` §二 D4 行 + 父 `topology` §八 D4 brief + `checklist.md` §二 D4。
> **本项只文档化，不改变任何取值，不新增 sleep，不改代码。**（doc-only）
> EAS sha256（前后不变）= `C882ED87E23D757818C6F0CB9419BE53125F61B8FBC44DE77CEA1668761C5C37`

## 一、判据三点

| 判据 | 结论 | 证据 |
|---|---|---|
| 1200ms 语义澄清（mirror 有效期 vs 等待窗） | 已澄清（代码注释 `4267-4270` 原文本就写明） | 见 §二 |
| 不改值（常量 diff = 0） | **diff = 0**：改前 = `1200`，改后 = `1200` | `p0/value.json` → `diff_zero=true` |
| 1820ms 最坏陈旧上界文档化（可复算） | 已文档化：`1200 + 120 + 500 = 1820ms` | 见 §三 / `p0/value.json` → `expected_1820=true` |

## 二、1200ms 语义（引用代码行，逐字）

代码位置：`cherry-studio-v1.9/src/main/services/agents/services/EurekaAgentService.ts:4267-4274`

```
4267: /** mirror 最大有效期（ms）：seed 之后超过此时长 ⇒ 视为不权威 ⇒ 回退 coalesced 并重播种。
4268:  *  标定：confirm 循环 50ms×40 = 2000ms 预算（`STOP_CONFIRM_INTERVAL_MS`/`STOP_CONFIRM_ATTEMPTS`）；
4269:  *  取 1200ms = 预算 ×0.6（留 ≥1 次回退余量，防「无 idle 事件」场景循环内始终命中旧态），
4270:  *  且 1200ms ≫ ④b-2 实测 0.731s（b63k3）⇒ 正常停止周期内 mirror 保持权威（快路径生效）。 */
4271: const STOP_BUSY_MIRROR_MAX_AGE_MS: number = parsePositiveMsEnv(
4272:   process.env.EUREKA_STOP_BUSY_MIRROR_MAX_AGE_MS,
4273:   1200
4274: )
```

**语义结论**：`STOP_BUSY_MIRROR_MAX_AGE_MS = 1200ms` 是 **mirror 有效期（staleness 判定阈值）**，**不是固定等待窗、不是 sleep**。

- 消费点（唯一判据形态 `Date.now() - kernelBusyMirror.seededAt <= STOP_BUSY_MIRROR_MAX_AGE_MS`）：
  `EAS:4582`（`probeKernelBusyNearRealTime` mirror 权威判定）、`EAS:4721`、`EAS:9660`。
- 语义：seed 之后 **超过** 1200ms ⇒ mirror 视为不权威 ⇒ 回退 coalesced（真实核响应）并重播种；**在 1200ms 内**则 mirror 权威、走快路径（无 HTTP）。
- 标定：`STOP_CONFIRM_INTERVAL_MS(50) × STOP_CONFIRM_ATTEMPTS(40) = 2000ms` 预算 ×0.6 = 1200ms（`p0/value.json` 复算 `1200 == budget*0.6 => true`）。
- 「等待 / 轮询」语义在别处（stop-confirm 循环 `50ms × 40`），与 1200ms **无关**——不得混淆。

## 三、1820ms 最坏陈旧上界（推导可复算）

**命题**：停止确认链路中，一次 `busy→idle` 判定结果到达消费方的**最坏陈旧上界 ≈ 1820ms**。

**推导**（三段串接，可复算，见 `p0/value.json`）：

| 段 | 时长 | 来源（代码行） |
|---|---|---|
| ① mirror 有效期 | `1200ms` | `STOP_BUSY_MIRROR_MAX_AGE_MS`（`EAS:4271-4274`，默认 1200） |
| ② 主进程 coalesced 短 TTL | `120ms` | `STOP_BUSY_COALESCE_MS`（`EAS:199-206`，默认 120，注释 A 明示「最坏『陈旧 busy』延迟 ≤TTL」） |
| ③ 桥 500ms 微缓存 | `500ms` | 注释明示 `bypass 120ms 主进程 TTL + 桥 500ms 微缓存`（`EAS:4602` / `4665` / `4874`；fresh 时跳过，非 fresh 时命中） |

**合计**：`1200 + 120 + 500 = 1820ms`。

**语义**：mirror 最多陈旧 1200ms；过期回退 coalesced 时，主进程缓存最多再陈旧 120ms；该缓存快照本身源自桥，桥最多再陈旧 500ms。三段叠加即「mirror 权威窗口 + 两层缓存」的最坏陈旧上界。**这是上界（worst case），不是常态延迟**；正常停止周期内 mirror 权威、快路径生效（`1200ms ≫ 0.731s` 实测）。

## 四、不改值 / 冻结区说明（诚实登记）

- **常量取值 diff = 0**：`STOP_BUSY_MIRROR_MAX_AGE_MS` 保持 `1200`；未调大/调小；未新增 sleep。
- **代码注释未改（冻结区只读）**：`4267-4274` 落在 R15 冻结写面 `mirror_4243_4540` 内（`p0/frozen_regions.json`：`mirror_4243_4540 [4243-4540] sha256=E733A0...56B6`）。**D4 不修改该区段**，故「1820ms」的文档化落在本证据文档 + `p0/value.json`（而非代码注释内追加，避免破坏冻结区逐字不变）。1200ms 的「有效期非等待」语义原文本就已在 `4267-4270` 写明，无需追加。

## 五、验证方式（静态核对，无行为链）

- 常量：`grep -n STOP_BUSY_MIRROR_MAX_AGE_MS` → 默认 `1200`（`p0/static_forensics.md`）。
- 语义：`4267-4270` 注释明确「有效期非等待」+ 取值来源 + 实测对照。
- 推导：`p0/value.json` 复算 `worst_case_staleness_ms == 1820`。
- 冻结区：`4267-4274 ⊂ mirror_4243_4540`，D4 全程零写 ⇒ 逐字未变（P4 复核同哈希）。
