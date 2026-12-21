# f27 r4b · BEFORE / AFTER

> 日期：2026-11-03
> 变更档：`.trae/documents/20261102_模块12_CPV根呼吸口径修正.md`（改前 SHA256 见其 §五）
> 范围：仅 **模块12**（`CubeNode.tsx` + 测试 + `view/index.ts` 注释）。cherry 零改动（r4 已回滚干净）。

## 一、代码（`modules/模块12_集群树可视化/src/view/CubeNode.tsx`）

### BEFORE（r4 交付态，已作废）

```ts
// :472-480
/**
 * CP-V ③-01 / SUP-R9-01（r4 变体 A）：根 preparing 呼吸。
 * 振幅算式：running 基准 `scale(1.02) − scale(1.00) = 0.02`；×1.30 = 0.026 ⇒ `scale(1.026)`。
 */
const g4RootBreathe = keyframes`
  0%, 100% { transform: scale(1) }
  50% { transform: scale(1.026) }
`
```

```css
/* :646-654 */
&[data-r9-root-breathing='1'][data-iso-state='running'] .iso-right,
&[data-r9-root-breathing='1'] .iso-right {
  transform-box: fill-box;
  transform-origin: center;
  animation: ${g4RootBreathe} 3.2s ease-in-out infinite;
}
```

### AFTER（r4b）

```ts
// :469-472  既有 running 呼吸（未动，原样保留）
const g4BreatheRight = keyframes`
  0%, 100% { fill-opacity: .92 }
  50% { fill-opacity: 1 }
`

// :473-484  preparing = 同通道、只放大振幅
/**
 * CP-V ③-01 / SUP-R9-01（r4b 口径修正）：根 preparing 呼吸。
 * **只复用既有 running 呼吸参数**（设计正本 `CP_V_ERRATA.md:102`）：
 * - 通道 = 既有 `g4BreatheRight` 的 `fill-opacity`（不是新增 transform/scale 通道）；
 * - running 振幅基准 = 1 − 0.92 = **0.08**；×1.30 = **0.104**；
 * - 低位 = 1 − 0.104 = **0.896** ⇒ `0%,100% { fill-opacity: 0.896 } 50% { fill-opacity: 1 }`。
 */
const g4RootBreathe = keyframes`
  0%, 100% { fill-opacity: 0.896 }
  50% { fill-opacity: 1 }
`
```

```css
/* :650-658 */
/* R9 r4b：根 preparing 呼吸（SUP-R9-01 变体 A，振幅 ×1.30）。
   只复用既有 running 呼吸通道与参数（g4BreatheRight: fill-opacity .92→1，振幅 0.08），
   仅把振幅放大 ×1.30 ⇒ 0.08 × 1.30 = 0.104 ⇒ 低位 = 1 − 0.104 = 0.896；
   无几何新增 / 无新弧 / 无 transform-box / transform-origin / scale。 */
&[data-r9-root-breathing='1'][data-iso-state='running'] .iso-right,
&[data-r9-root-breathing='1'] .iso-right {
  animation: ${g4RootBreathe} 3.2s ease-in-out infinite;
}
```

### 差异表

| 项 | BEFORE（r4） | AFTER（r4b） |
|---|---|---|
| 呼吸通道 | `transform: scale`（**新增第二通道**） | **`fill-opacity`（既有通道）** |
| 振幅基准 | `g4SettleIn` 一次性 `scale(1.02)` = 0.02 | **`g4BreatheRight` `1 − 0.92` = 0.08** |
| 振幅 / 低位 | 0.026 / `scale(1.026)` | **0.104 / `fill-opacity: 0.896`** |
| `transform-box` / `transform-origin` / `scale` | 有 | **全部删除（彻底删除 scale 版）** |
| 既有 `g4BreatheRight`（running 规则 `:647-649`） | 存在的（被 preparing 覆盖动画属性） | **原样保留、未删未改；其它状态继续用它** |
| 周期 / 缓动 | 3.2s ease-in-out infinite | 不变 |
| `data-r9-root-breathing="1"` | 保留 | 保留（add-only，仅根 + preparing） |
| 几何 / 外环弧 / 第二指示器 | 无 | 无（不变） |
| `prefers-reduced-motion` | 全停 | 全停（不变，`:673-679`） |
| VM / 六桶 / stats | 未改 | 未改 |

## 二、测试（`src/__tests__/cpvRootBreathing.r4.test.tsx`）

| 项 | BEFORE（r4 oracle） | AFTER（r4b oracle） |
|---|---|---|
| 基准 | `1.02 − 1 = 0.02`（硬编码，取自一次性动画） | **从源码 `g4BreatheRight` 解析 `1 − 0.92 = 0.08`** |
| 期望 | `scale(1.026)` | **`fill-opacity` + 低位 `0.896`** |
| 通道约束 | 无 | **keyframes 必须不含 `transform` / `scale(`** |
| 规则块约束 | 无 | **preparing 规则块只挂 `animation`（无 transform-box/origin/scale）** |
| 反事实 | `scale(1.03)` 不存在 | **产品级两跑**：低位改 0.92 必红 / 删规则必红（`counterfactual_r4b.py`） |
| 用例数 | 3 | 4（新增「源码事实绑定」独立用例） |

## 三、注释与文档

| 文件 | 变更 |
|---|---|
| `src/view/index.ts:26-28` | 给 `deriveEntryBreathing` 导出加「已废弃、无消费者」注释（P2-3） |
| `test_reports/.../r3/IMPL_NOTES.md` | 文首加「已被 r4/r4b 回滚或替代」指针（P2-3） |
| `test_reports/.../r3/BEFORE_AFTER_R3.md` | 文首加「已被 r4/r4b 回滚或替代」指针（P2-3） |
| 四锚 + SUP_R9_DISPOSITION | append-only 追加 r4b 小节 |

## 四、证据

- RED：`r4b/RED_run.log`（exit=1 / 2 failed，00:25:33 → 00:25:36）
- GREEN：`r4b/GREEN_run.log`（exit=0 / 4 passed，00:26:22 → 00:26:25）
- 反事实：`r4b/CF_A_keyframes_092.log` / `r4b/CF_B_no_preparing_rule.log`（均 exit=1）
- module12 全量：`r4b/module12_vitest.log`（15 files / 213 tests passed）
- tsc：`r4b/tsc_module12.log`（exit=0）
- cherry：`r4b/cherry_tests.log`（10 files / 80 tests passed；2 files 当前不可判定）
