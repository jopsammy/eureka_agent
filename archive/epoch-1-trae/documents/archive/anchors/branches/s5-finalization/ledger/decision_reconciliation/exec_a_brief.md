# EXEC-A 执行简报 · F-01=A / C-01 / C-04

> 执行：EXEC-A（2026-11-09）。
> 授权：人类裁决 **F-01=A**（继续退役 f31 残余）、**C-01**（测试纪律红线：修/补登记/补红先证/重跑）、**C-04**（20 音资产入独立模块）。
> 边界（全程遵守）：**未碰 `public/**`、`current-note.md`、`DECISION_SHEET`；未跑 live；共享核/桥未动。**
> 性质：执行记录 + 证据索引。**不宣称 f31/CP6、f36、F35、S5/V6 任何整体闭合。**

---

## 一、裁决对齐（三段交接）

| 段 | 内容 |
|---|---|
| (1) 工程过程 | F-01：清点全景 → 快照 → 删孤儿 → 改 IPC/preload/store/migrate/死映射 → 静态验证。C-01：登记首跑 FAIL → 修判据 → 红先证 → 重跑。C-04：建模块15 → 迁资产/脚本/文档 → 改 catalog 接线 → 单测/静态验证。 |
| (2) 交接状态 | 三条**叶级动作均已完成**；但均**未越级宣称支线/阶段闭合**（见 §四）。 |
| (3) 最终结果 | F-01 静态 18/18 PASS（typecheck web/node = 0）；C-01 红先证 4/4 + 复跑 CONSISTENT；C-04 36/36 单测 + 静态 18/18。 |

---

## 二、三条状态

| 项 | 状态 | 关键结论 | 证据 |
|---|---|---|---|
| **F-01=A** | **执行完成（叶级）** | code/openclaw 残余已退役：删 6 孤儿文件、注销 17 个 IPC 成员 + preload 暴露、清死映射；`CodeToolsService.run()` 红线保留文件仅删调用方 | `test_reports/f31/f31a_removal_batch2/{snapshots_20261109,verify}/**`；[brief](../../../f31-architecture-audit/ledger/f31_a_removal_batch2_brief.md) |
| **C-01** | **补正完成（叶级）** | 首跑 MISMATCH 已登记；判据修正（R2 派生豁免 + R2↔R6 同态）；红先证两跑制成立；F40 重跑 CONSISTENT | `test_reports/f36/w6_r/{SBB_REGISTRATION.md, GN004_REVIEW_PACKET_C01.md, verify_redfirst.json, verify_evidence.json, f40/verify_redfirst, f40/verify3}`；[brief](../../../f36-kernel-independence/ledger/c01_sbb_redfirst_brief.md) |
| **C-04** | **执行完成（叶级）** | 20 音 + manifest + py 脚本 + README/设计理念/许可 入 `modules/模块15_音景资产/`；catalog 20 条静态导入改指模块15；音频字节不变 | `modules/模块15_音景资产/**`；`test_reports/f31/f31a_removal_batch2/verify_c04/**`；`test_reports/f35/w4p4/f40_run_c04/**`；[brief](../../../f35-ux-soundscape/ledger/c04_module15_migration_brief.md) |

---

## 三、改文件清单（按支线）

### F-01（cherry 本体，F-01=A 授权）
- **删除（6）**：`src/main/services/OpenClawService.ts`、`src/main/services/__tests__/OpenClawService.test.ts`、`src/main/services/utils/openClawParsers.ts`、`src/renderer/src/store/openclaw.ts`、`src/renderer/src/store/codeTools.ts`、`src/renderer/src/hooks/useCodeTools.ts`。
- **修改（16）**：`src/main/index.ts`、`src/main/ipc.ts`、`src/preload/index.ts`、`src/main/mcpServers/assistant.ts`、`src/main/services/urlschema/handle-navigate.ts`、`src/renderer/src/components/Tab/TabContainer.tsx`、`src/renderer/src/components/Icons/SVGIcon.tsx`、`src/renderer/src/pages/settings/DisplaySettings/SidebarIconsManager.tsx`、`src/renderer/src/pages/home/Messages/Tools/MessageAgentTools/NavigateTool.tsx`、`src/renderer/src/config/sidebar.ts`、`src/renderer/src/types/index.ts`、`src/renderer/src/i18n/label.ts`、`src/renderer/src/store/index.ts`、`src/renderer/src/store/migrate.ts`、`packages/shared/IpcChannel.ts`、`packages/shared/IpcChannel.js`。
- **保留（红线）**：`src/main/services/CodeToolsService.ts`（含 `run()`）+ `__tests__/CodeToolsService.test.ts`。

### C-01（f36 证据域）
- `test_reports/f36/w6_r/verify_evidence.py`（判据修正 + `--red-first-proof`）。
- 新增 `SBB_REGISTRATION.md`、`GN004_REVIEW_PACKET_C01.md`、`verify_redfirst.json`、`f40/verify_redfirst/**`、`f40/verify3/**`。
- 历史 `f40/verify/**`、`f40/verify2/**` **原样保留**。

### C-04（模块15 + f35 接线）
- 新增 `modules/模块15_音景资产/**`（README、DESIGN_PHILOSOPHY、THIRD_PARTY_NOTICES、requirements、manifest、scripts/gen_soundscape.py、assets/audio 20 WAV）。
- 修改 `cherry-studio-v1.9/src/renderer/src/services/soundscape/catalog.ts`（20 条 `?url` 导入 → 模块15）。
- 删除 cherry `src/renderer/src/assets/audio/f35/**`、`scripts/f35/gen_soundscape.py`、`scripts/f35/requirements-f35.txt`（迁出，避免双源）。

---

## 四、未落 / 不宣称（显式，非沉默）

### F-01
1. **不宣称** f31 闭合 / CP6 闭合 / P1 67 项整体闭合。
2. `CodeToolsService.ts`（含 `run()`）作为不可达孤儿文件**保留**（红线不解禁）；未申请解红线。
3. 未跑 live / electron-vite 全量 build；仅 typecheck + 结构校验。
4. 两处描述性注释仍提 `OpenClawService`；shared `types.ts` 小节标题与 locale 残留字符串未清（非 imports/types）。
5. `store/migrate.ts` 133/195/197 改 no-op（保留版本键）。

### C-01
1. **不宣称** f36 闭合或产品绿；本补正只修判据/纪律。
2. 形式 ack（f27 R9 / f34 T2/T3 / 桥 owner / f37 无在飞动作）**仍未具备**——需人类/owner 补齐或书面豁免，未伪造。
3. GN-004 本体**未在本叶执行**；已给复审包 `GN004_REVIEW_PACKET_C01.md`。
4. 首跑 verifier 修改前无字节级快照（据首跑输出重建差异，不声称有 diff）。

### C-04
1. **不宣称** F35 闭合；**人类逐音听感/默认 100%/chatbox 品牌泄漏（W9）未做，执行者不代批**。
2. 集成/UI 静态类型未重跑（沿用 f35 既有 `BLOCKED(resource)` 状态）。
3. i18n 面板文案仍 literal。

---

## 五、F40 / 证据索引

| 证据 | 路径 | 结果 |
|---|---|---|
| F-01 静态校验（F40） | `test_reports/f31/f31a_removal_batch2/f40_verify_f01_rss1536/**`（run `20261108T163048Z_8776`） | PASS（18/18；typecheck web/node=0） |
| F-01 静态校验（直跑副本） | `test_reports/f31/f31a_removal_batch2/verify/summary.json` | `all_ok=true` |
| F-01 改前快照 | `test_reports/f31/f31a_removal_batch2/snapshots_20261109/SHA256_MANIFEST.json` | 22 文件 |
| C-01 红先证（F40） | `test_reports/f36/w6_r/f40/verify_redfirst/**`（run `20261108T162402Z_11608`） | PASS 4/4 |
| C-01 复跑（F40） | `test_reports/f36/w6_r/f40/verify3/**`（run `20261108T162405Z_24092`） | PASS，`CONSISTENT` |
| C-04 f35 单测（F40） | `test_reports/f35/w4p4/f40_run_c04/**`（run `20261108T162711Z_18472`） | PASS 36/36 |
| C-04 静态校验（F40） | `test_reports/f31/f31a_removal_batch2/f40_verify_c04/**`（run `20261108T163133Z_24468`） | PASS（18/18；20/20 哈希一致） |

> **F-01 F40 资源口径（诚实登记）**：`verify_f01.py` 内含 `typecheck:web/node`（tsgo），进程树 RSS 超默认 1024MB。
> 首次 F40 尝试因静默 >30s 判 `STALL`（已补 heartbeat），再因 RSS 判 `BLOCKED(resource)`；随后按
> **§4.13「重载测试运行器例外」** 以 `--rss-limit-mb 1536 --approval-ref EXEC-A-F01-static-20261109` 复跑得 **PASS**。
> 两次未过均为**器械/资源口径**（非产品红），未改判据、未放宽断言；证据目录全部保留。

---

## 六、wall / 纪律

- **未跑 live**；未起 dev 实例；共享核 4096 / 桥 8770 / 人类 23333 **未触动**。
- F40 case wall：C-01 红先证 0.556s、复跑 0.537s；C-04 f35 单测 3.114s——均 ≤120s。
- 无固定长轮询、无无界循环；F-01 为静态编辑 + typecheck（无测试装置）。
- 总交互 wall：约 13 分钟（含读锚/清点/快照/编辑/验证），单次命令均未超墙。

---

## 七、接续入口

1. **C-01**：人类/owner 补形式 ack 后，交 GN-004 T3 复审（以复审包为输入）。
2. **F-01**：若后续要彻底删 `CodeToolsService.run()`，须重开 `AGENTS §4.2` 红线裁决（另案，本叶未做）。
3. **C-04**：交人类 W9 逐音听感审批；如需多语言/集成类型，另批。
4. **G2**：本简报不写 `current-note`（子代理/执行叶只读）；全局 closeout 归主线程。
