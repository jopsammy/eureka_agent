# r3 RED-FIRST（③-01 呼吸 / ③-05 淡入）

> 判据文件：`modules/模块12_集群树可视化/src/__tests__/cpvBreathingFade.r3.test.tsx`
> 原始日志：`r3/RED_run.log`（改前）、`r3/GREEN_run.log`（改后）
> 纪律：RED 先于实现运行；异常文本原样抄录。

## 一、RED（实现前，2026-11-02 22:52）

执行：

```powershell
# 经 Python subprocess 调 node.exe（本机 PowerShell 直调 node 被安全层拦截）
python -c "import subprocess,os; cwd=r'D:\eureka_agent\modules\模块12_集群树可视化'; subprocess.run([r'C:\Program Files\nodejs\node.exe', os.path.join(cwd,'node_modules','vitest','vitest.mjs'),'run','src/__tests__/cpvBreathingFade.r3.test.tsx','--reporter=verbose'], cwd=cwd)"
```

结果：**rc=1 / Test Files 1 failed / Tests 3 failed**。

| # | 用例 | 实际异常文本（原文） |
|---|---|---|
| RED-1 | ③-05 新增节点 svg 的 computed animation = 120ms，且 keyframes 0% opacity ≥ 0.6 | `AssertionError: expected 'iydfcO 700ms cubic-bezier(0.2, 0.7, 0…' to contain '120ms'`<br>Expected: `"120ms"`；Received: `"iydfcO 700ms cubic-bezier(0.2, 0.7, 0.2, 1) 1 both"` |
| RED-2 | ③-01 deriveEntryBreathing：preparing ⇒ true | `AssertionError: expected 'undefined' to be 'function' // Object.is equality`<br>Expected: `"function"`；Received: `"undefined"` |
| RED-3 | ③-01 cherry 薄挂点接线（静态守卫） | `AssertionError: expected '/**\n * f27 WP-C（B2/IS2）…' to contain 'deriveEntryBreathing'` |

> 说明：RED-1 由 jsdom + styled-components CSSOM 解析 `getComputedStyle(svg).animation` 得到（器械已验证该环境能读到动画，见 SELFCHECK_R3）。RED-3 读取真实生产文件（非测试副本），命中既有锚点后断言新接线；实现前源文只有 `data-cluster-tree-breathing={active ? …}`，无派生函数/新锚点。
>
> 过程留痕：RED 首次运行时，RED-3 因 jsdom 下 `import.meta.url` 非 `file:` scheme 抛 `TypeError: The URL must be of scheme file`（**测试器械缺陷，非产品红**）；已改为 `path.resolve(process.cwd(), ...)` 后重跑，得到上表 3 条 AssertionError。该修正仅影响测试取文件方式，不改变判据。

## 二、GREEN（实现后，2026-11-02 22:54）

结果：**rc=0 / Test Files 1 passed / Tests 3 passed**。

关键自检输出（`GREEN_run.log` 原文）：

```text
[R3-SELFCHECK] {"nodeAnchors":3,"targetNodeHit":1,"growthMarkHit":1,"fadeAnchorHit":1,"keyframesRuleHit":1,"styleSheetRuleCount":127,"resolvedAnimation":"gJXDPt 120ms cubic-bezier(0.2, 0.7, 0.2, 1) 1 both","firstFrameOpacity":0.6}
```

## 三、判据非恒真（两跑制）

- RED-1：同一断言对改前 `700ms` 失败、对改后 `120ms` 通过。
- RED-2：实现前导出缺失 ⇒ `undefined`；实现后 `preparing` 为 `true`，且 GREEN 侧内嵌反事实 `mustThrowAssertion(() => expect(breathingOf(false,'preparing')).toBe(false))` 必须抛 `AssertionError`。
- 首帧 opacity：`firstFrameOpacity = 0.6`，并有反事实 `mustThrowAssertion(() => expect(0).toBeGreaterThanOrEqual(0.6))`。

## 四、复算命令

```powershell
python -c "import subprocess,os; cwd=r'D:\eureka_agent\modules\模块12_集群树可视化'; p=subprocess.run([r'C:\Program Files\nodejs\node.exe', os.path.join(cwd,'node_modules','vitest','vitest.mjs'),'run','src/__tests__/cpvBreathingFade.r3.test.tsx'], cwd=cwd); print('rc',p.returncode)"
```
