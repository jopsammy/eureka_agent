# R9 T1 · REC/R-A 落盘与静态对账报告（9 个 A 类 domain 文件）

> 角色：R9 T1 **REC/R-A 叶**（`subagent_type=general`） | 日期：2026-10-27 | 工程根：`D:\eureka_agent`
> 写面：**仅** `modules/模块12_集群树可视化/src/domain/` 下指定 9 个 A 类文件 + 本报告 + `r_a_manifest.json`。
> 纪律声明：**未改** `src/view/**`、`src/domain/index.ts`、`clusterIso.ts`、`clusterIsoLayout.ts`、cherry、`public/`、`.trae/`、`AGENTS.md`；**未 build**；**未启停** dev/核/桥；**未触碰 `dist/`**；未用 `npm`/`pnpm` 直调。
> **本报告不宣称 domain 已恢复完成**，只报 9 个 A 文件的落盘事实与静态（文本级）对账。

---

## 一、冻结前置核对（写前 + 写后）

| 项 | 期望（RECOVERY_LOCK.md） | 写后实测 | 判定 |
|---|---|---|---|
| `dist/index.js` SHA-256 | `b95bc139eb45f212613ae83bf0482bcb07c40daa2ad3e62ad2de2a50c5e8732f` | 同值 | ✅ |
| `dist/index.js` 字节 | 474,121 | 474,121 | ✅ |
| `dist/` 文件数 | 44 | 44 | ✅ |
| `src/domain` 本小时被改文件 | 仅本次 9 个 | 恰为 9 个目标文件 | ✅ |

⇒ 冻结基线未漂移，恢复动作未外溢。

---

## 二、落盘结果（逐字恢复，零改写）

恢复方式：Python `open(..., encoding='utf-8', newline='')` 读入/写出；源文件先 `decode('utf-8', strict)` 并断言无 `U+FFFD`。全部 **字节级相等**（byte diff = 0，**无需换行归一**，LF-only、无 BOM），故“大小与 recovered 一致（差 0）”。

| # | 目标文件 | 源（`f27/r8/p/recovered/`） | 字节 | SHA-256 | U+FFFD | 字节相等 | 导出面（值/类型） |
|---:|---|---|---:|---|---:|---|---|
| 1 | `clusterIsoGeometry.ts` | `clusterIsoGeometry.ts__68ba13d86e3e` | 7,226 | `c7f8d63af889…880d7b0b` | 0 | ✅ | 17 / 6 |
| 2 | `clusterTree.ts` | `clusterTree.ts__f4669e5d17e3` | 23,662 | `06f2f78909c1…1720931f` | 0 | ✅ | 10 / 17 |
| 3 | `forest.ts` | `forest.ts__f6afd88aa835` | 14,741 | `a946bda05814…4b9b1249d` | 0 | ✅ | 6 / 11 |
| 4 | `governanceGroup.ts` | `governanceGroup.ts__d05ba254ce82` | 7,575 | `1af4f4e3a5e4…bed72a8cf` | 0 | ✅ | 4 / 5 |
| 5 | `identity.ts` | `identity.ts__78c2bbc18ee1` | 10,433 | `b3c3191ec47c…ec9598492b4` | 0 | ✅ | 17 / 7 |
| 6 | `labelSolver.ts` | `labelSolver.ts__2732e1cf0ded` | 10,745 | `c2f66bfe0435…8e310be188` | 0 | ✅ | 17 / 9 |
| 7 | `navPath.ts` | `navPath.ts__c46ac8cb9b74` | 7,469 | `6fc3ae749ec8…6ed03cc6` | 0 | ✅ | 10 / 6 |
| 8 | `turnArchive.ts` | `turnArchive.ts__be4d1b6ede89` | 10,941 | `074c412d5401…440f9f785` | 0 | ✅ | 4 / 4 |
| 9 | `turnTimeline.ts` | `turnTimeline.ts__a921115250a8` | 10,807 | `0cd3ff47ec54…3dfde091` | 0 | ✅ | 7 / 7 |

完整 SHA-256 / 逐文件元数据 → `r_a_manifest.json`（同目录）。
被覆盖的旧状态：9 个目标此前均为 36 B shim（`export * from '../../dist/index.js'`），现已替换为真实源。
文件尾完整：9/9 以 `\n` 结束，末行均为闭合花括号/语句（无截断）。

---

## 三、导出面对账（`dist/domain/index.d.ts`）

`dist/domain/index.d.ts` = 值 114 项 + 类型 84 项（扁平 re-export 自 `../../dist/index.js`）。用正则解析两套导出名，与 9 文件的实际导出声明做交并。

- **9 文件合计覆盖：值 90 / 114，类型 72 / 84。**
- **9 文件导出 `⊆` d.ts 面**：除 `identity.ts` 的 2 个额外值外，**无一越界**（无多余值、无多余类型）。

### 3.1 覆盖缺口归属（24 值 + 12 类型 = 全部属于 8 个非 A 文件）

| 归属文件（非 A） | 未覆盖条目 | 级别 |
|---|---|---|
| `arbitration.ts` | `ARBITRATION_STATUSES`、`ARBITRATION_STATUS_LABELS`、`ArbitrationStatus`、`ArbitrationOverlay` | B |
| `clusterIso.ts` | （barrel，无独立新名） | B |
| `clusterIsoLayout.ts` | `layoutClusterIso` | C |
| `rootInput.ts` | `resolveRootInputIdFromMessages`、`selectRootInputIdFromState`、`RootInputMessageLike`、`RootInputMessagesStateLike` | B |
| `state.ts` | 值 8：`SUBAGENT_STATES`、`BASE_STATES`、`TERMINAL_STATES`、`SubagentStateError`、`deriveProjections`、`stateFromBlockStatus`、`coerceLegacyState`、`isTerminalState`；类型 2：`SubagentState`、`StateProjection` | B |
| `time.ts` | `formatClock`、`formatDuration` | C |
| `turnContinuation.ts` | `GOVERNANCE_PUSH_PREFIX`、`isGovernancePushText`、`firstMainTextContent`、`isGovernanceContinuationMessage`、`isGovernanceSubagentContinuation`、`ContinuationMessageLike`、`ContinuationBlockLike`、`ContinuationBlockLookup` | C |
| `workTime.ts` | `spanElapsedMs`、`computeWorkBreakdown`、`computeWorkTimeMs`、`computeTurnWorkTimeMs`、`WorkSpan`、`WorkTimeInput`、`WorkBreakdown` | C |

计数闭合：值 `2+0+1+2+8+2+5+4 = 24`；类型 `2+0+0+2+2+0+3+3 = 12` ⇒ **缺口与“非 A 文件”一一对应，9 个 A 文件的导出面本身无缺项**（且 9 文件值集合无重名：92 项导出 − `identity` 2 个额外值 = 90 项去重后覆盖数）。

### 3.2 `identity.ts` 的 2 个额外导出（见 W-1）

`colorForRole`、`visualMarkOf` —— 不在 `dist/domain/index.d.ts` 面内（dist 的扁平面无此二值），但 `src/view/subagentVisual.ts` 同名导出二者。属 `recovered` 源与 dist 面的**已知差异**，未改写。

---

## 四、阻断项

### B-1（阻断 · `governanceGroup.ts` 导入不可解析）

- 事实：`governanceGroup.ts`（源 `__d05ba254ce82`）导入
  `import { isGovernanceRole, normalizeAgentKey, safeResolve } from './subagentSpec'` 与
  `import type { SubagentState } from './subagentState'`。
  `modules/模块12_集群树可视化/src/` 下**不存在** `subagentSpec.ts` / `subagentState.ts`（全树已列：`src/domain` 18 + `src/view` 21 + `__tests__` 4 + `src/index.ts`）。
  ⇒ `tsc` 必报 `TS2307`；Vite dev 解析该 import 亦会失败（运行期 `Failed to resolve import`）。
- 与调研的**口径冲突（实测优先）**：`survey_module12_recovery.md` §1.2 #7 称 `__d05ba254ce82` `imports ./identity`（module12）、`__efc6e911de40` `imports ./subagentSpec`（cherry 变体）——**实测相反**：
  - `__d05ba254ce82` → `./subagentSpec` + `./subagentState`（cherry 语境命名）
  - `__efc6e911de40` → `./identity` + `./state`（module12 语境命名，两个模块均存在）
- 处置：按本叶指令（“取 `__d05ba254ce82`，勿用 `__efc6e911de40`”）与“不得擅自改写”纪律，**原文落盘、未改 import**。是否改用另一变体或就地改 import（2 行）属源码选型裁决，**上报 lead，不在本叶自裁**。
- 影响面：仅 `governanceGroup.ts` 一个文件；其余 8 个 A 文件的 import 全部可解析（其中 `./arbitration`、`./state`、`./turnContinuation` 目前仍是 shim，但可解析且指向冻结 bundle）。

---

## 五、警告（非阻断）

- **W-1 语义双源**：`identity.ts` 的 `visualMarkOf`/`colorForRole` 与 `src/view/subagentVisual.ts` 同名实现并存。恢复期可共存（不影响编译），但此后须二选一，否则渲染标记/配色出现两套口径（survey §1.2 #8 已预判）。
- **W-2 仍依赖 shim**：`clusterTree.ts` → `./arbitration`、`./state`；`turnTimeline.ts` → `./turnContinuation`。三者仍是 36 B shim（经 `dist/index.js` 取值），因此 **9 个 A 文件目前尚不能脱离冻结 bundle 独立编译/运行**；其类型在 shim 态退化为 `any`（dist d.ts 亦为 shim 形态）。
- **W-3 循环引用形态**：`clusterIsoGeometry.ts` → `./clusterTree` 为 **type-only** 导入，`labelSolver.ts` → `./clusterIsoGeometry` 为值导入；无运行期环（值依赖方向 `labelSolver → clusterIsoGeometry`，反边仅类型）。

---

## 六、未做事项与判定边界

未做（不在本叶授权）：B 类 5 文件、C 类 4 文件、`domain/index.ts` barrel、6 个丢失测试的重建、`tsc`/typecheck 实跑、`build`、行为级 parity 对账（与 `dist` 逐函数差分）、通道 A/B 任何执行。

判定边界：
- 本报告结论仅到 **文本级/导出面级静态对账**（字节相等 + 导出名集合比对 + import 可解析性）。
- **未做语义对账**：`recovered` 源是否等于“事故前最后一版”仍未独立证实（survey §6-2 未闭合项不变）。
- 因此 9 文件状态记为 **`RESTORED-STATIC-OK`**（落盘正确），而 **不是** “domain 恢复通过”；解冻条件（16/18 + parity + 通道 A + tsc 不新增）**未触及**。

---

## 七、复算命令（只读）

```powershell
$code = @'
import os,hashlib,json
root=r"D:\eureka_agent"
mod=os.path.join(root,"modules",[d for d in os.listdir(os.path.join(root,"modules")) if "12_" in d][0])
print(hashlib.sha256(open(os.path.join(mod,"dist","index.js"),"rb").read()).hexdigest())
m=json.load(open(os.path.join(root,"test_reports","f27","r9","recovery","r_a_manifest.json"),encoding="utf-8"))
for f in m["files"]:
    p=os.path.join(root,f["target"].replace("/","\\")); b=open(p,"rb").read()
    print(f["target"].split("/")[-1], len(b), hashlib.sha256(b).hexdigest()==f["sha256_target"], b.decode("utf-8").count(chr(0xFFFD)))
'@
$code | python -
```

（本机 `node.exe` 直调被安全层拦截，故一律经 Python 做文件校验；未使用 `py_compile`，校验方式为上表 `python -c` 等价脚本。）

---

## 八、结论

1. **9/9 A 类文件已逐字落盘**，字节与 `recovered` 完全一致，`U+FFFD=0`，文件尾完整，`dist` 与冻结锁一致。
2. **导出面：9 文件零缺项、零越界**（唯一越界为 `identity.ts` 的 2 个已知额外值 W-1）；d.ts 其余 24 值 + 12 类型缺口全部归属 8 个非 A 文件。
3. **1 个阻断项 B-1**（`governanceGroup.ts` 的 `./subagentSpec`/`./subagentState` 不可解析，且调研对两变体的描述与实测相反）——原样落盘、待 lead 裁决。
4. **不宣称 domain 恢复完成**；解冻判定留给 R9 lead 在 parity + 通道 A + tsc 后进行。
