# 独立验证叶 · cascadeNewWindow delta 复核（续接）

verdict: PASS（cascade 基准改为「最近创建且存活会话」+ destroyed 回退，位置用例非恒真）

## 复跑计数（通道 A，Python→node）
- main: EurekaTuiLauncher.multi.test.ts + EurekaTuiLauncher.w41.test.ts → 14 passed / 1 skipped / 0 failed, RC=0
  （较上轮 12 passed +2 = 两条新位置用例：3-spawn 位置 + 关中间窗后重 spawn）
- 证据：verify2_main_delta.txt
- renderer-browser 本 delta 未改动（文件 mtime 未变），不重复跑。

## 独立对抗探针（自建 PosWin fake；5/5 PASS, RC=0；verify2_cascade_probe.txt）
A 三次 spawn → base[100,100] / [124,124] / [148,148]，全程 focus=0。判别点：旧「最早会话」基准第三窗会得 124，本实现得 148 → 非恒真。
B 关闭中间窗口(win2)后 spawn → 新窗 [172,172]。判别点：旧「最早」基准会得 124 → 非恒真。
C 回退边界①：Map 残留 destroyed 但未 closed 的会话 → 被跳过，基准回退到仍存活最近会话，新窗 [124,124]（若沿用 destroyed 基准会得 148）。
D 回退边界②：全部窗口 destroyed（未 closed）→ 不崩、setPosition 调用 0 次、保持默认 [100,100]（无基准不偏移）。
E 不改标题：级联从不调用 setTitle（所有窗口 setTitleCalls=0）。
注：探针源 `__tests__/__verifier_tmp__/verify_cascade_delta.test.ts` 跑后已删除（DELETE_OK，residual=0）。

## 实现核对（file:line）
- cascadeNewWindow L385-402：`all=[...sessions.values()]`；`prev=all[last]`；`while(prev && prev.window.isDestroyed()){ all.pop(); prev=all[last] }`；`if(!prev) return`；仅 getPosition/setPosition（typeof 守卫 + try/catch）。
- 只在**局部拷贝数组**上 pop，不 mutate sessions Map；空数组 `all[-1]=undefined` 安全返回。
- 无 setTitle / 无 focus / 无其他字段写入 → 无额外行为变化。

## 用例非恒真判断
- makeWindow 的 getPosition/setPosition 为真可变状态（`pos` 被 setPosition 原地更新，getPosition 实时读取）→ 断言钉住真实位置、非快照恒真。
- 两条新用例都以「新基准 last vs 旧基准 first」产生不同坐标（148 vs 124 / 172 vs 124），构成对旧语义的判别 → 非恒真。
- 小瑕（非阻断）：新用例 B 关闭中间窗后 s1 已被 teardown 移出 Map，故 `while prev.isDestroyed()` 回退分支并非由 B 直接命中；该分支由我的独立探针 C/D 覆盖（partial/all-destroyed）。结论：回退分支被实证，非仅声明。

## 授权边界
- delta 源码改动仅：EurekaTuiLauncher.ts(19:36:30) + __tests__/EurekaTuiLauncher.multi.test.ts(19:36:42)（+.tsbuildinfo 构建产物）→ 命中 AE 允许集。
- 禁改面未动：preload/index.ts(18:28) / main/ipc.ts(18:28) / EurekaWindowRegistry.ts(12-04) / LaunchTuiButton.tsx(12-01) / eurekaTuiLaunch.ts(19:25，上轮允许)。**无越界写入。**

## 残余（三值）
- 未闭合：通道 B / 真实 GUI live 仍未跑（真实 BrowserWindow.getPosition/setPosition 语义仅假窗口覆盖）→ 该运行期维度 UNDECIDABLE。
- 风险（非缺陷）：级联为「相对最近存活会话 +24」而非严格网格叠放；多窗连续关闭后可能坐标非等差，但不重叠、不影响多开正确性。
- 未发现新增缺陷 / 未发现标题或其它行为回归。
