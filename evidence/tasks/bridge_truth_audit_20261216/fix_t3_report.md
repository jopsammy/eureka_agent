---
timestamp: "2026-12-16 21:56:00"
task: "T3 · 模块10 Blackbox BRG 桥态呈现清晰化（方案 A）"
status: "已完成（本叶闭合；未做 live reload / 像素级活测）"
related_doc: "d:/eureka_agent/.trae/documents/20261216_模块10_blackbox桥态呈现清晰化.md"
---

# fix_t3_report · 模块10 Blackbox 面板 BRG=IDLE 呈现清晰化

## 1. 改前问题（依据 `02_blackbox_truth_audit.md`）

- BRG=IDLE 是 N1 `/healthz` 200 + 近 10s 无核 SSE 事件的正确结果（`T_idle_ms=10000` 冻结契约）；IDLE = 在位未动，不是桥挂。
- 面板面③ 仅显示裸 `IDLE`（`label` 五态原名），272px 右栏单行 `nowrap` 下 `channel up / checked ...` 等 extras 被裁；外头链 tooltip 也未说明活动窗语义。

## 2. 改法（不改契约，最小稳定改动）

1. `src/shared/lexicon.ts`
   - 新增 `BRG_MEANING_LABEL = { ACTIVE: '在位·活跃', IDLE: '在位·空闲' }`。
   - 新增 `BRG_ACTIVITY_WINDOW_NOTE`（ACTIVE/IDLE = 近 10s 核事件活动窗，不等于桥存活；桥存活看 N1 /healthz 与 channel/checked），并挂入 `GLOSSARY['ACTIVE/IDLE 活动窗']`。
2. `src/ui/panelModel.ts`
   - `PanelBusRowView` 新增 `stateNote: string | null` 与 `priorityExtras: readonly string[]`。
   - 仅 BRG 的 ACTIVE/IDLE 赋予 `stateNote`；`priorityExtras` 取 `channel <val>`、`checked <Ns>[ (stale)]`（与 `extras` 同源取数、仅去 ` ago` 压缩长度）。
   - `state`（底层原值）、`label`（五态原名）、`extras`（全量原值）均不变；BRG UNKNOWN/FAILED 无注记无优先项。
3. `src/ui/panelLayout.ts`
   - `RIGHT_COL_FLEX` A 42→46 / B 30→29 / D 28→25（合计仍 100；复核收紧，见 §8）；新增 `PANEL_LAYOUT.brgRowPx = 26`、`RIGHT_COL_BUDGET` 与 `rightColAreaHeightsPx()`。
4. `src/ui/BlackboxPanel.tsx`
   - BRG 活动窗行两行渲染：首行 `◆ 桥 BRG ■ IDLE · 在位·空闲`（显式 `height:13, lineHeight:'13px'`）；次行 10px/12px 行高优先显示 `channel up · checked 3s · 4ms`；全量 extras/优先读数/活动窗释文/探于进 tooltip（可及）。
   - 非 BRG 行与其他 BRG 态保持原单行渲染；`data-blackbox="panel"`、零定时器/动效/禁用词纪律不变。
5. `src/ui/BlackboxChain.tsx`
   - hover tooltip 末尾追加 `BRG_ACTIVITY_WINDOW_NOTE` 活动窗说明（压缩映射/视觉不变）。
6. 测试同步更新
   - `src/ui/__tests__/panelModel.test.ts`：新增「BRG 桥态可读性」4 条（IDLE 注记/窄列两行宽度预算/ACTIVE 注记仅及 BRG/UNKNOWN·FAILED 不美化）。
   - `src/shared/__tests__/lexicon.test.ts`：新增 2 条（注记映射 + GLOSSARY 活动窗说明无禁用词）。

未触碰：`public/**`、`.eureka/**`、桥/核/其他模块、cherry `out/`、live 栈；`verdictCopy` 模板与 `compress` 三面词表未改（面③ `label` 仍五态原名，注记为独立字段）。

## 3. 红先证（先测后改）

修复前仅加测试运行：

```
python modules\模块10_黑盒真相感知\launcher.py pnpm exec vitest run src/ui/__tests__/panelModel.test.ts src/shared/__tests__/lexicon.test.ts
→ Test Files 2 failed (2) / Tests 6 failed | 45 passed (51)
失败点：stateNote undefined（期望 '在位·空闲'/'在位·活跃'）、BRG_MEANING_LABEL/BRG_ACTIVITY_WINDOW_NOTE undefined、priorityExtras undefined 等
```

修复后同命令：

```
→ Test Files 2 passed (2) / Tests 51 passed (51)
```

## 4. 全量验证（模块10）

| 命令（经 `launcher.py`） | 结果 |
|---|---|
| `pnpm test` | **39 files / 464 tests passed**（含 registry.contract、depDag、panelLayout 13、noPeriodicTimer） |
| `pnpm typecheck` | `tsc --noEmit` 零错误 |
| `pnpm build` | vite build 成功；dist/index.js 260.87 kB / index.cjs 175.84 kB；产物已含 `在位·空闲` / `在位·活跃` / `ACTIVE/IDLE 按近 10s` 与布局预算函数 |

> 首轮（21:54）全量为 459 tests；复核修复（22:23）在 `panelLayout.test.ts` 新增 5 条纵向预算断言后为 464 tests，全绿。

## 5. 文件 SHA-256（改前 → 改后）

| 文件 | 首轮改前 SHA-256 | 最终改后 SHA-256（§9 live 返修后） |
|---|---|---|
| `src/ui/panelModel.ts` | `DF35572C68F1B7764DBC99E0F76011F1649B75CC64F3D3B8B69C9E888E2AE922` | `E82C4B08D1D4F39EF2FABB656E5823FD2A0048AD587B52928C61A0ABF8A60284` |
| `src/ui/BlackboxPanel.tsx` | `88331BA7104231D4BCBCEBE7F99ADCED9B14FAB0FC21DF4E8666D15045BBC921` | `461764D3C0AEFB82677C9C0DF3621A1DD55009643788BA113859B2B78B8936F0` |
| `src/ui/BlackboxChain.tsx` | `328190B0B74A80E1CF20B2225B326AB1E527B831B1C1BDCD10513390115DF3F2` | `3BFD6E68587714D157278E60D0CED98C5D8D0F80B99B710B960599AC0DE3A616` |
| `src/ui/panelLayout.ts` | `F3CC914C0DBAE8EEDA4454CC466434279BE166699CC72DF1D9DB2BA6BA9D45E3` | `90B568C4DC22374E486868395A4F20FF16C31A4E5D531646F6C0F296F4501203` |
| `src/shared/lexicon.ts` | `0EC775E8BD63CDAB64441D869DC5A3F810DA17FF4464458114018323BFDD7AAA` | `E67A0304EFD0F10ECE6E1B368773E58D01D5AF299F2117AA71648AFDDEE342B4` |
| `src/ui/__tests__/panelModel.test.ts` | （改前未采样；新增 4 条断言） | `6A197C32A21A1BF112539E0E5E13BEFB31A4CBB6185DC4B61F77B5EDB4CFCD7E` |
| `src/ui/__tests__/panelLayout.test.ts` | `E2E17EC6002D3EBCCF3C370A34EC42F450B7F2D08A7E86E5DF29D03F5A7279EE` | `C94D07EA38534ACBBF69FC125AB8B3D02FA84E703BEAE8832721BA823206A2CB` |
| `src/shared/__tests__/lexicon.test.ts` | （改前未采样；新增 2 条断言） | `8FEA01218753453976C50BCC5BC01FB2EFA7B4D648A3B3C097E1FE6316CED2FA` |
| `dist/index.js` | `4469B41C19E35ACB621D2156B60179077C6DE0C0771B9ED3320FD1B9A2950B02`（253,927 B, 12-15 17:25） | `2EE8D9B20987A75686E6520C1E9283B4A5066C203587BDBCBA8FBC85910368E9`（262,736 B, 12-16 23:13） |
| `dist/index.cjs` | `8A314127534B7917BD9C6CCE0CC828C8DFDB70DEA8D9353D2825849E249E12FC`（171,855 B, 12-15 17:25） | `B443E1DE2EDADF641B8EFAA18B2D9CFCE1D21567C8BB415E802E6F0FEA431B82`（176,890 B, 12-16 23:13） |
| `dist/index.d.ts` | — | `F21AD4A98A72E7B31F9EF42B1C493379BD5474E4E79E045DE955F03F60E07AE2` |

> 历史中间态：首轮 21:54 `panelLayout B9DE878B…`/`BlackboxPanel 4FACE4B3…`/`dist AF022792…`；22:23 复核修复 `panelLayout 47E132EA…`/`BlackboxPanel 9337B524…`/`panelLayout.test B2F2F97E…`/`dist A065477A…`。**最终以上表 §9 值为准。**

## 6. 验收映射

- BRG=IDLE 可读为「在位·空闲」：✅ `stateNote='在位·空闲'`，面板首行 `IDLE · 在位·空闲`；底层 `state` 仍 `IDLE`、`label` 仍 `IDLE`。
- `channel up/checked` 在 272px 可见/可及：✅ 次行优先项（模型宽度预算测试 ≤ 256px）+ 全量 extras 在 tooltip；300px FULL 更宽。
- 纵向布局余量（复核 P0 修复）：✅ A/B/D 静态预算断言——A 实得 180.32 ≥ 必需 171（余量 9.32px，链线末行不被裁）；B 实得 113.68 ≥ 107（余量 6.68px，4 会话行完整）；D 实得 98.00 ≥ 85（余量 13.00px，3 网格行完整）；`brgRowPx=26 ≥ 13+12=25`。
- 其他成员不被误改：✅ 仅 BRG ACTIVE/IDLE 有 `stateNote/priorityExtras`，RND/APP/WCH 等保持原名。
- 契约未改：✅ 无 `public/**`/`.eureka/**` 变更；N1 `T_idle_ms=10000` 与五态/`compressRange` 原样。
- 红先证：✅ 修复前 6 failed → 修复后全绿。

## 7. 残余 / 未做

1. 未做 live reload / cherry `out/` 构建（主线程统一构建）；未做 CDP 像素级/截图验证（交人类活测或后续 MDLT 案）。
2. 未新增 `BlackboxPanel` React 渲染快照测试（本模块现无组件渲染测试面）；以 `panelModel` 视图投影 + `panelLayout` 静态断言承载，实际像素观感待活测确认。
3. N1 300ms 超时、BRG 活动源定义、`selfState.blackboxOnline` 退化等沿用 `02_blackbox_truth_audit.md` 已登记残差（需 s0601/人类裁决，本次不动）。
4. `RIGHT_COL_FLEX` 复核后为 A46/B29/D25、`brgRowPx=26`（首轮 A44/B29/D27 + 28 余量约 0px，已按 `05_p0_fix_verification.md` §4.3 最小收紧并加静态预算断言）；B 实得较首轮少 0（113.68 不变），D 较首轮少 2 份（—7.84px）但按 3 网格行保守仍余 13px；若活测需更大 D 可回调比例并重跑预算断言。

## 8. 复核修复记录（2026-12-16 22:23）

- **触发**：`05_p0_fix_verification.md` §4.3 独立复核指出首轮 A44/B29/D27 + `brgRowPx=28` 的 A 区内容 ≈172–173px vs 预算 172.48px（余量 ~0–1px），B/D 各少 ~3.92px，存在 `overflow:hidden` 裁切 A 区末行链线/主要行风险。
- **最小改动**：
  - `panelLayout.ts`：`RIGHT_COL_FLEX` A 44→46 / B 29（不变）/ D 27→25；`brgRowPx` 28→26；新增 `RIGHT_COL_BUDGET`（separators 2 / title 19 / padding 12 / aStdRows 6 / brgLines 25 / bMinRows 4 / dMinGridRows 3 / dGridRowPx 18 / minSlackPx 2）与 `rightColAreaHeightsPx()`。
  - `BlackboxPanel.tsx`：BRG 首行加显式 `height:13, lineHeight:'13px'`（次行 lineHeight 12px 不变）；BRG 首行/次行文案、tooltip、`extras`、面③五态原名均未改。
  - `panelLayout.test.ts`：新增 5 条静态预算断言（手算基线、A/B/D 余量 ≥2px、组件样式与预算常量咬合）。
- **手算/断言结果**（`mainPx=394`，2 条 1px 分隔线后 free=392）：
  - A：392×46/100 = 180.32；必需 = 12+19+6×19+26 = 171；余量 **9.32px** ≥2。
  - B：392×29/100 = 113.68；必需 = 12+19+4×19 = 107；余量 **6.68px** ≥2。
  - D：392×25/100 = 98.00；必需 = 12+19+3×18 = 85；余量 **13.00px** ≥2。
- **验证**：
  - 定向：`python modules\模块10_黑盒真相感知\launcher.py pnpm exec vitest run src/ui/__tests__/panelLayout.test.ts src/ui/__tests__/panelModel.test.ts src/shared/__tests__/lexicon.test.ts` → **3 files / 64 tests passed**。
  - 全量：`pnpm test` → **39 files / 464 tests passed**；`pnpm typecheck` 零错误。
  - 构建：`pnpm build` 成功；`dist/index.js` 260,873 B / `dist/index.cjs` 175,837 B；只读 UTF-8 检索确认 dist 含 `在位·空闲`、`在位·活跃`、`ACTIVE/IDLE 按近 10s` 与新预算导出。
- **改后 SHA-256**：
  - `src/ui/panelLayout.ts` `47E132EA116716B17B953B7F96E05F4D81E0D8A00C0A827E1BF6D3FB01B16EE8`
  - `src/ui/BlackboxPanel.tsx` `9337B5247B6E61669C9207F42B6489300BD5E17EEB443E65EAAC47DBAD476C6D`
  - `src/ui/__tests__/panelLayout.test.ts` `B2F2F97EDDA6F1240C8631656F5FA05BDC8A93C8B5987DB0F409B9183BAB53A6`
  - `dist/index.js` `A065477AAB00E41D9BFE7328BBAAB9F94C1C897EA93804F8886D34C06115872D`
  - `dist/index.cjs` `80BD057116EF599432294CDC10E682A1CB2A3B1E6A4649844685692B168551FC`
- **边界**：未改契约、数据语义、其他成员状态、cherry `out/`；未 reload live。live 像素级观感仍未做（UNDECIDABLE，交人类活测）。

## 9. Live 复核返修（2026-12-16 23:13 · 依据 `07_live_verification.md` §4b FAIL）

### 9.1 实测基线（独立复核，作为验收基线）

- 272px 右栏、720×480、A/B/D flex 46/29/25、主区 392：实得容器 A=175.8 / B=115.2 / D=101.0（与 content-box 公式 `外层 = padOuter + (392 − 3×padOuter) × share` 完全吻合；旧 padOuter=12 时 = 12+356×share）。
- **根因 1**：`AreaTitle` 实际两行 35.2px（line-height 17.6）+ margin 4 = **39.2px**，静态预算误记 19px；A 链线末行被裁（链线行底超 9.4px/文字裁 6.4px），D 第 3 行被裁 5px，B 仅 3 完整行 + 第 4 行 7px。
- **根因 2**：D 网格每格实际行高 17.6px + row-gap 4×2=8（3 行=60.8），预算漏算 gap。
- **根因 3**：预算函数按 `392×share` 算外高，未计 content-box padding 从份额中扣除的差异。

### 9.2 最小修复

1. **`AreaTitle` 强制单行稳定**（`BlackboxPanel.tsx`）：
   - 根样式显式 `height/lineHeight: 18px`、`marginBottom: 4`、`flex:'none'`、`whiteSpace:'nowrap'`、`overflow:'hidden'`；标题占高固定 **22px**（目标 18–20 单行）。
   - 标题/计数/时刻分列：左组 `flex:1; minWidth:0`；标题 `flex:none`；计数 `textOverflow:ellipsis`（首段始终保留重要计数）；时刻 `flex:none`。
   - 右栏 A/B/D 使用 `compact`：标题显示「区码 · 中文名」（`A · 链位`/`B · 语环`/`D · 模块`），时刻仅 `HH:MM:SS`；完整标题+计数+「采于」挂 `title` tooltip（hover 可及，不藏重要计数）。
   - 左侧 C/E 保持完整标题（非 compact），同样受单行保护。
2. **布局/间距按实际 CSS 重算**（`panelLayout.ts`）：
   - `RIGHT_COL_FLEX` 维持 A46/B29/D25（sum 100）。
   - 右栏 A/B/D padding 由 `'6px 8px'` 收紧为 `'5px 8px'`（`rightColPadYPx=5`/`rightColPadXPx=8`，内容宽仍 256px）。
   - `D` 网格显式 `lineHeight: 18px`、`gap: '4px 10px'`（`dGridRowPx=18`/`dGridRowGapPx=4`），使 D 3 行高确定为 3×18+2×4=62。
   - `rightColAreaHeightsPx()` 改用 **content-box 实测公式**（`free = 394−2−3×padOuter`；`outer = padOuter + free×share`）：padOuter=10 → free=362 → **A 176.52 / B 114.98 / D 100.50**。
   - `RIGHT_COL_BUDGET` 改为真实 CSS 字段：`areaPadOuterPx=10`、`titleBlockPx=18+4=22`、`aNormalRows=5`、`aChainRows=1`、`brgLinesPx=25`、`bMinRows=4`、`dMinGridRows=3`、`minSlackPx=2`。
3. **测试断言**（`panelLayout.test.ts`，14 tests）：单行 title 假设（18→22，旧 39.2 反例）、A 必需 172（10+22+5×19+26+19）、B 必需 108（10+22+4×19）、D 必需 94（10+22+3×18+2×4）、实得 176.52/114.98/100.50 → 余量 **4.52 / 6.98 / 6.50px ≥2**；静态断言组件消费 `rightColTitlePx`/`rightColPadY*`/`dGridRowPx`/`dGridRowGapPx`、nowrap/ellipsis/compact 与 BRG 13+12≤26。

### 9.3 验证结果（本叶）

| 命令（经 `launcher.py`） | 结果 |
|---|---|
| `pnpm exec vitest run panelLayout / panelModel / lexicon` | **3 files / 65 tests passed** |
| `pnpm test` | **39 files / 465 tests passed** |
| `pnpm typecheck` | `tsc --noEmit` 零错误 |
| `pnpm build` | 成功；`dist/index.js` 262,736 B（23:13）、`dist/index.cjs` 176,890 B；UTF-8 只读检索确认含 `在位·空闲`、`ACTIVE/IDLE 按近 10s`、`rightColTitlePx`、`compact` |

- 改后 SHA-256：`panelLayout.ts 90B568C4DC22374E486868395A4F20FF16C31A4E5D531646F6C0F296F4501203`；`BlackboxPanel.tsx 461764D3C0AEFB82677C9C0DF3621A1DD55009643788BA113859B2B78B8936F0`；`panelLayout.test.ts C94D07EA38534ACBBF69FC125AB8B3D02FA84E703BEAE8832721BA823206A2CB`；`dist/index.js 2EE8D9B20987A75686E6520C1E9283B4A5066C203587BDBCBA8FBC85910368E9`；`dist/index.cjs B443E1DE2EDADF641B8EFAA18B2D9CFCE1D21567C8BB415E802E6F0FEA431B82`。
- **语义/文案保持**：BRG 两行（首行 `IDLE · 在位·空闲`、次行 `channel up · checked Ns · Xms`、BRG 行高 26 首行 13+次行 12）、tooltip、面③五态原名、`extras` 原值、`stateNote`/`priorityExtras` 均未改；契约未改；其他成员状态未改。
- **残余**：未改 cherry `out/`、未 reload live；实际 DOM 几何（scrollHeight≤clientHeight、文字 rect 不越界）须由主线程统一重建 cherry + 重载后复验。B 区 30 行仍按既有 `overflow:hidden` 截断（前 4 行完整 + 第 5 行部分可见为既有滚动策略）。
