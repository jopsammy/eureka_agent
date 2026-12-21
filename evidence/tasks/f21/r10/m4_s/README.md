# F21 R10 M4-S 批证据包（缺快照预判 diffable + 会话改动清单降噪）

> 变更档：`.trae/documents/20261009_模块8_缺快照预判与清单降噪.md`（模块8-20261009-01）。
> 本目录 = M4-S 执行面证据（红绿两跑 / 受控回摆 / 回归 / typecheck / 器械探针 / 复算命令）。
> 硬约束遵守：**零 public/ 写入**（Geass 域）；**不重建 dist、不重启实例**（M4-C 收口统一）；
> 装置零可见窗（`creationflags=0x08000000`）；node 经 python subprocess；仅读写本支线证据域/源码面。

## 一、红先证（两跑 + 受控回摆）

| 阶段 | 文件 | 结果 |
|---|---|---|
| RED（cherry·最终版测试 vs 改前实现） | `red/red_m4s_session_baseline.txt` | **4 failed / 13 passed**（4 新用例全红，归因 = 响应无 diffable 字段：`expected undefined to be false/true`、`DIFFABLE_STAT_BUDGET 不存在`） |
| RED（module8·首跑） | `red/red_m4s_diffable_list.txt` | **8 failed / 8**（3 纯函数缺位 + 5 DOM：无 data-diffable / 自动打开不辨 diffable / 无提示 / 无拆分计数） |
| RED（module8·**最终版测试**受控回摆重证） | `red/red_m4s_diffable_list_final.txt` | **8 failed / 8**——首跑 RED 后测试夹具修正过选择器（`[data-kind]`→`[data-diffable]`），按 M3-B/M4-A 先例以回摆重证；swing 脚本自带指纹校验 + try/finally，恢复后终态指纹与改后逐位一致（见 `swing/`） |

红侧归因说明：新符号（`DIFFABLE_STAT_BUDGET`/`orderDiffEntries`/`isDiffNoisePath`）一律经
unknown-cast 可选访问——改前 collect 不炸，红全部来自行为断言（探针/判据自检纪律）。

## 二、GREEN（单文件转绿）

| 阶段 | 文件 | 结果 |
|---|---|---|
| GREEN（cherry·sessionBaseline 单文件） | `green/green_m4s_session_baseline.txt` | **17/17 全绿**（13 既有 + 4 新增 M4-S） |
| GREEN（module8·m4sDiffableList 单文件） | `green/green_m4s_diffable_list.txt` | **8/8 全绿** |

## 三、回归（全目录 / 全量 + 双 typecheck）

| 项 | 文件 | 结果 |
|---|---|---|
| cherry idepanel 全目录（solo） | `green/green_m4s_cherry_idepanel_suite_solo.txt` | **27 files / 295 tests 全绿**（rc 0） |
| cherry idepanel 首跑（与 module8 全量并行窗） | `green/green_m4s_cherry_idepanel_suite.txt` | 2 failed（均为 `idePanelBridge.test.ts` 防抖时序 flake——**M3-C 同款登记**：并发窗时序 flake，非本批引入） |
| cherry bridge 隔离复跑 | `green/green_m4s_bridge_isolated.txt` | **6/6 全绿**（flake 归因成立） |
| module8 全量 | `green/green_m4s_m8_full_suite.txt` | **35 files / 270 tests 全绿**（基线 34/262 ⇒ +1 文件/+8 用例） |
| cherry typecheck:node（tsgo） | `green/green_m4s_typecheck_cherry_node.txt` | **rc 0**（零诊断） |
| module8 typecheck（tsc --noEmit） | `green/green_m4s_typecheck_m8.txt` | **rc 0**（零诊断） |

## 四、契约联动状态（实测）

- **实测（2026-10-09 00:2x）**：`public/schema/ide_panel/ipc.schema.json` **未含 `diffable`**
  （`SessionDiffChangedEntry` 仍 `required:[path,kind]` + `additionalProperties:false`）⇒ 按任务书「未落」
  分支：**只登记「待 Geass 落盘」，本批零 public/ 写入**；`idePanelContract.test.ts` 未动（待落盘后补正负例，见变更档 §六）。
- **治理查询**：`F21:M4:contract-minor-01` 经 bridge 实测 = `status=unknown / 未找到上交记录`
  （`governance_query` 工具同结果）——提交号在治理台账未见落账（新发现，呈主线程）。
- **类型桥接**：cherry 侧 `@ide-panel/governance` 投影指向模块8 `dist/*.d.ts`（本批禁重建）——cherry 侧
  以局部结构类型承载 `diffable`（返回对象含字段、类型面 assignable）；M4-C dist 重建后自然收敛。

## 五、器械探针

- `scripts/probe_stat_nul.py`：`fs.promises.stat` 对含 NUL 路径 → `CAUGHT name=TypeError code=ERR_INVALID_ARG_VALUE`
  （可被 try/catch 捕获——「stat 异常按 false」用例的可行性依据；stdout 见复算命令节）。

## 六、复算命令（本批全部）

```
python test_reports/f21/r10/m4_s/scripts/probe_stat_nul.py
python test_reports/f21/r10/m4_s/scripts/run_cherry_vitest.py <out> src/main/services/idepanel/__tests__/sessionBaseline.test.ts
python test_reports/f21/r10/m4_s/scripts/run_m8_vitest.py <out> src/__tests__/m4sDiffableList.test.tsx
python test_reports/f21/r10/m4_s/scripts/run_cherry_vitest.py <out> src/main/services/idepanel
python test_reports/f21/r10/m4_s/scripts/run_m8_vitest.py <out>
python test_reports/f21/r10/m4_s/scripts/run_typecheck_cherry_node.py <out>
python test_reports/f21/r10/m4_s/scripts/run_typecheck_m8.py <out>
python test_reports/f21/r10/m4_s/scripts/swing_red_final.py
```

## 七、presnap 指纹（改前）与改后指纹

| 文件 | 改前（presnap/） | 改后 |
|---|---|---|
| cherry `sessionBaseline.ts` | `2F58951C5BBF96459E82C20A1699B1F6CAC2A4554383C092495480EFAAA0945B` | `1E561B71864A8962B299E98C32486005A27418AF982577E31029DF4831F3EDDA` |
| cherry `sessionBaseline.test.ts` | `8789D1940F298B2B33F310B2731A10FC6D2FD1803E120277EDF211B229A1113B` | `EBB79232E17B00D69FDA5F8B347536294EC84C6D584397722FDE5DC50A3E56FB` |
| module8 `IdePanel.tsx` | `644077F13D0DAD5356293E678F61A0FBB2DDA4440BA2D13AEFB66AF50DC4FB24`（= M4-A 态） | `5751550B6CBB0C53F8AA5ABA42AEB0A87EE4166A2EE487F226CD65F3409BBD18` |
| module8 `types.ts` | `C12D4362ED41245ECB6FE53A9EFC30A1EB8B6AEFDE3B802542933670374AF786` | `D841ADF20B6633515DA34902C4284BF5CBCF99C75B346CB33CBB6D0504A50EB1` |
| module8 `m4sDiffableList.test.tsx`（新增） | — | `359D15D6F8453D0BFB9DD3688F063C9744575072401361D3DAC62BDCC46DF23E` |

## 八、残余与新发现

1. **契约待落盘**：`diffable` 字段 Geass 未落盘 + 治理台账未见 `F21:M4:contract-minor-01`（呈主线程核对提交链路）；
   落盘后补契约正负例（变更档 §六 清单）。
2. **M4-C 收敛项**：dist 重建后 cherry 侧局部结构类型可收敛为直接投影（登记核验）。
3. **口径登记**：存量基线（baselineId=会话 id）下 `added` 仍为 true（diff 素材不依赖快照根）——与
   任务书「存量基线 → 全部 false」字面存在读法分歧，按语义一致性裁定并双处留痕（变更档 §2.5；请主线程知悉）。
4. **flake 登记**：cherry `idePanelBridge.test.ts` 防抖时序在并行重负载窗下 2 红（隔离 6/6 绿 + solo 全绿）——
   与 M3-C 同款登记，非本批引入；未触碰该文件。
5. **i18n 键**：新增 3 键（`diffListTitleDiffable`/`diffItemNoBaseline`/`diffNoDiffableHint`）走内联 defaultValue
   （与既有模式一致）；zh-cn/en-us 资源未补（建议收口批补 + 既有 M4-A 2 键遗留一并处理）。
