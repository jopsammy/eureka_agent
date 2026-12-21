# R9 T1 · REC/R-C 报告：3 个 C 类纯函数反拆（turnContinuation / time / workTime）

> 执行者：R9 T1 REC/R-C 叶（general） | 日期：2026-10-27 | 工程根：`D:\eureka_agent`
> 纪律：只写 `src/domain/{turnContinuation,time,workTime}.ts` + 本报告 + `r_c_parity.json`；未 build、未启停 dev/核/桥、未触碰 `dist/**`、未写 `src/__tests__`、未改 domain barrel。
> **不宣称 domain 全恢复**：本报告只声明上述 3 个 C 文件的落盘与逐函数差分等值。

---

## 一、反拆依据（只读，可复算）

### 1.1 冻结基线核对（写前 / 写后各一次）

| 项 | 值 |
|---|---|
| `dist/index.js` 字节 | 474,121 |
| `dist/index.js` SHA-256（写前） | `b95bc139eb45f212613ae83bf0482bcb07c40daa2ad3e62ad2de2a50c5e8732f` |
| `RECOVERY_LOCK.md` 登记值 | 同上（一致） |
| 写后复算 | 同上（未变，`dist` 零改动） |

### 1.2 权威文本位置（以实际文本为准）

| 文件 | 函数 | `dist/index.js` 行 | 备注 |
|---|---|---:|---|
| `turnContinuation.ts` | `GOVERNANCE_PUSH_PREFIX` / `isGovernancePushText` / `firstMainTextContent` / `isGovernanceContinuationMessage` / `isGovernanceSubagentContinuation` | 1225–1232 | 与 survey §1.2 第 15 行一致 |
| `workTime.ts` | `toMs` / `spanElapsedMs` / `computeWorkBreakdown` / `computeWorkTimeMs` / `computeTurnWorkTimeMs` | 1341–1371 | survey 记 1345 起（`toMs` 起于 1341） |
| `time.ts` | `pad2` / `toTime` / `formatClock` / `formatDuration` | 1456–1468 | survey 的 `44599` / `44778` 为**字符偏移**，非行号 |

### 1.3 导出面与 dist 一致性

以 `dist/domain/index.d.ts`（活跃导出面）与 `dist/index.js:14909` 的导出语句（134 项）为仲裁：

- 本批导出：`GOVERNANCE_PUSH_PREFIX`、`isGovernancePushText`、`firstMainTextContent`、`isGovernanceContinuationMessage`、`isGovernanceSubagentContinuation`、`formatClock`、`formatDuration`、`spanElapsedMs`、`computeWorkBreakdown`、`computeWorkTimeMs`、`computeTurnWorkTimeMs` —— 11 项全部在 dist 导出面内。
- **不导出**（与 dist 一致）：`MAIN_TEXT_BLOCK_TYPE`、`pad2`、`toTime`、`toMs`。已机械核对：`toMs` / `pad2` / `toTime` / `MAIN_TEXT_BLOCK_TYPE` 均**不在** dist 的 134 项导出列表中（仅 `GOVERNANCE_PUSH_PREFIX` 在）。
- 类型面（`ContinuationMessageLike` / `ContinuationBlockLike` / `ContinuationBlockLookup` / `WorkSpan` / `WorkTimeInput` / `WorkBreakdown`）按 `dist/domain/index.d.ts` 的 type 清单补齐，签名依据 dist 行为 + 现有消费者（`cherry .../ClusterTreeTrigger.tsx` 传 `{rootElapsedMs, children:[{startedAt,endedAt,running}], now}`）。

### 1.4 语义保留点（明确未“修正”）

- `time.ts`：`formatDuration(<1000ms) => null` **原样保留**（变更档 `20261025_模块12_动效工时与筛选文案.md` §四残余口径）；`ms < 0 || ms < 1e3` 两条判据同时保留。
- `workTime.ts`：任一 span 缺源 ⇒ **整体 null**（不跳过、不估算）；`computeTurnWorkTimeMs` 在 `childMs <= 0` 时 ⇒ **null**（无有效子工时不显示）。
- `turnContinuation.ts`：`firstMainTextContent` 命中 `main_text` 但 `content` 非字符串 ⇒ **立刻返回 null**（不向后继续找）；无 `blockOf` ⇒ null。

---

## 二、对账结果（dist 为最终仲裁者）

### 2.1 方法

1. 同一 node 进程内同时加载 **冻结 dist** 与 **本地 TS 文件**（本地文件经 module12 自带的 `typescript` `transpileModule` 落临时 ESM；`./governanceGroup` 依赖在临时目录指向 **dist 导出的 `governanceFamilyOf`**，即 A 类文件、非本叶范围）。
2. dist 含 view 代码（`styled-components`/React 顶层调用）无法在裸 node 直接加载 ⇒ 仅对 4 个**外部 UI 依赖**（`react`、`react/jsx-runtime`、`react-dom`、`styled-components`）用 loader 替身；**domain 代码本身零替身**，对账对端是真实 bundle 导出。
3. 判据：返回值（含 `null`/`NaN`/`Infinity` 规范化）或抛错 `Error(name: message)` 的规范化 JSON 全等。

### 2.2 结果

| 项 | 值 |
|---|---|
| 用例总数 | **159** |
| 等值 | **159** |
| 差分 | **0** |
| 产物 | `test_reports/f27/r9/recovery/r_c_parity.json`（36,274 B，UTF-8，U+FFFD = 0） |

逐函数用例数：

| 文件 :: 函数 | 用例数 |
|---|---:|
| `time.ts :: formatClock` | 13 |
| `time.ts :: formatDuration` | 25 |
| `turnContinuation.ts :: GOVERNANCE_PUSH_PREFIX` | 1 |
| `turnContinuation.ts :: firstMainTextContent` | 14 |
| `turnContinuation.ts :: isGovernanceContinuationMessage` | 9 |
| `turnContinuation.ts :: isGovernancePushText` | 11 |
| `turnContinuation.ts :: isGovernanceSubagentContinuation` | 13 |
| `workTime.ts :: spanElapsedMs` | 13 |
| `workTime.ts :: computeWorkBreakdown` | 20 |
| `workTime.ts :: computeWorkTimeMs` | 20 |
| `workTime.ts :: computeTurnWorkTimeMs` | 20 |

### 2.3 边界覆盖

- 时间：`0 / 1 / 999 / 999.9 / 1000 / 1001 / 1999 / 59999 / 60000 / 3600000 / 7d`；`null` / `undefined` / 字符串 / 布尔 / `NaN` / `±Infinity` / 负值；非法日期、仅日期、带时区偏移、epoch。
- 空集与单元素：`children: [] / null / 非数组`；`blocks: [] / null / 缺失`；`blocks` 非字符串 id。
- 跨区间：两个子 span（2000ms + 5000ms）跨区间求和；`running` 分支与 `endedAt` 分支分别覆盖。
- 无效时间：`startedAt` 缺失/空串/非法；`endedAt` 缺失/非法；`endedAt < startedAt`（负跨度 ⇒ null）；`running !== true`（含 `1`）走 `endedAt`。
- 语义边界：根耗时 0 / 负数 / `NaN`；子工时合计 0（`computeTurnWorkTimeMs => null`）；`totalMs === 0`；命中 `main_text` 但 content 非字符串（⇒ null）与空字符串（⇒ `''`）；`role` 大小写敏感；抛错 lookup（两侧同抛 `Error: boom`）。

### 2.4 器械自检（红先证，两跑制）

| 跑次 | 配置 | 结果 |
|---|---|---|
| RED | 对本地 `time.mjs` 注入变异 `ms < 1e3 → ms < 1e4` | `diff = 3`（`1000/1001/1999` 处 dist=`00:01` vs local=`null`）⇒ 判据**非恒真** |
| GREEN | 无变异 | `159/159` 等值，`diff = 0` |

> 变异只落在临时转译产物，源文件未被修改；自检同时证明「加载到的是可被改变的行为」而非空壳模块（`functions_covered` 11 项全部实际调用）。

---

## 三、产出文件

| 文件 | 字节 | U+FFFD |
|---|---:|---:|
| `modules/模块12_集群树可视化/src/domain/turnContinuation.ts` | 2,347 | 0 |
| `modules/模块12_集群树可视化/src/domain/time.ts` | 1,778 | 0 |
| `modules/模块12_集群树可视化/src/domain/workTime.ts` | 3,026 | 0 |
| `test_reports/f27/r9/recovery/r_c_parity.json` | 36,274 | 0 |
| `test_reports/f27/r9/recovery/R_C_REPORT.md` | 本文件 | 0 |

定向类型检查（**非全量 tsc**）：对上述 3 个文件单独跑 `tsc --noEmit --strict --skipLibCheck`（cwd = module12）⇒ **3 文件自身 0 错误**；仅报出 2 条**非本叶范围**的 `TS2307`（见 §四-3）。

---

## 四、残余风险与交接项

1. **C 类 = 反拆重写，非原源**：值与导出面逐函数等值，但**注释文本/局部变量名不是原文件原样**（bundle 已剥离注释）。若后续需与原源逐字节对照，只能以行为对账为准。
2. **类型为重建**：`dist` 无任何真实 `.d.ts`（`dist/domain/*.d.ts` 均为 37 B shim，`index.d.ts` 仅 re-export），故 `Continuation*` / `Work*` 类型依据 dist 行为与消费者用法重建。字段一律 `unknown`（与 `turnTimeline.ts` 恢复版同风格），**不影响运行期行为**，但原始字段可空性/命名细节无法从现存证据证实。
3. **跨叶依赖（非本叶缺陷）**：`turnContinuation.ts` 依赖 `./governanceGroup` 的 `governanceFamilyOf`。当前 `src/domain/governanceGroup.ts`（A 类，由其他叶落盘）仍 import `./subagentSpec` / `./subagentState`——module12 现名应为 `./identity` / `./state`，故该文件自身会报 `TS2307`。**本叶未改它**；其修正属该文件归属叶。`isGovernanceSubagentContinuation` 的对账以 **dist 的 `governanceFamilyOf`** 为对端，wrapper 语义（`!== null`）已等值验证；待 governanceGroup 修好后应在集成回归中复跑一次。
4. **`toMs` 为内部 helper**（dist 导出面不含）：未导出，其行为经 `spanElapsedMs` / `computeWorkBreakdown` 全量覆盖；若后续测试需直接驱动 `toMs`，须以 `spanElapsedMs` 间接断言，不得为测试新增导出。
5. **`formatClock` 时区敏感**：对账在同一进程同一 TZ 下进行；跨机器复跑若 TZ 不同，`formatClock` 的绝对字符串会随本地时区变化（两实现仍应彼此等值）。
6. **未覆盖**：`src/__tests__`（R-T 负责）；domain barrel（`src/domain/index.ts` 仍指向 dist，由 barrel 恢复叶处理）；`clusterIsoLayout`（C 类，不在本叶）；构建加固与全量 `tsc=0`（后置批）。

---

## 五、复算命令

```powershell
# 1) dist 基线（须与 RECOVERY_LOCK 一致）
python -c "import hashlib,pathlib; p=pathlib.Path(r'D:\eureka_agent\modules\模块12_集群树可视化\dist\index.js'); print(p.stat().st_size); print(hashlib.sha256(p.read_bytes()).hexdigest())"

# 2) 差分对账（159 例；写 parity JSON）
$env:PYTHONIOENCODING="utf-8"
python -c "import subprocess; r=subprocess.run(['node',r'C:\Users\jopsa\AppData\Local\Temp\opencode\r9_rc_parity.mjs'],capture_output=True,text=True,encoding='utf-8'); print(r.returncode); print(r.stdout[-800:])"

# 3) 红先证（变异跑，期望 diff>0 且 rc=0）
$env:R9_MUTATE="1"
python -c "import subprocess,os; r=subprocess.run(['node',r'C:\Users\jopsa\AppData\Local\Temp\opencode\r9_rc_parity.mjs'],capture_output=True,text=True,encoding='utf-8',env=dict(os.environ,R9_MUTATE='1')); print(r.returncode); print(r.stdout[-800:])"
Remove-Item Env:\R9_MUTATE

# 4) 3 文件定向类型检查（非全量）
python -c "import subprocess; base=r'D:\eureka_agent\modules\模块12_集群树可视化'; a=['node',base+r'\node_modules\typescript\bin\tsc','--noEmit','--strict','--skipLibCheck','--moduleResolution','bundler','--module','esnext','--target','es2022','--types','node',base+r'\src\domain\turnContinuation.ts',base+r'\src\domain\time.ts',base+r'\src\domain\workTime.ts']; r=subprocess.run(a,capture_output=True,text=True,encoding='utf-8',cwd=base); print(r.returncode); print(r.stdout)"
```

> 注：对账 harness 位于 `%TEMP%\opencode\`（工作区外），仅 R9 一次性使用；`test_reports/f27/r9/recovery/r_c_parity.json` 为证据正本，不依赖 harness 留存。

---

## 六、状态声明

- 3 个 C 类文件：**已落盘**，与冻结 dist 逐函数差分 **159/159 等值**，红先证成立。
- `domain` 全恢复：**未宣称**（本叶仅 3 个 C 文件；其余 A/B/C 文件与 barrel、测试不在本叶范围）。
