# URSL GN-004 回修批 · 证据摘要（2026-11-05）

> **性质**：回修执行证据；**不宣称 URSL 整体闭合**；不代 GN-004 / 人类签收。
> **人类裁决依据**：`.trae/documents/20261105_模块0_S5收尾待裁事项.md` §一（P3.2 A 追认）/ §二（P2c A 移出）。
> **变更档**：`.trae/documents/20261105_模块0_URSLGN004回修.md`。

## 一、逐项状态

| GN-004 项 | 处置 | 状态 | 关键证据 |
|---|---|---|---|
| **P0-1** cherry 未列名测试 | 测试迁至 `test_reports/ursl/p2c_ui_20261105/MessageMenubar.ursl.p2c.test.tsx`；删除 cherry 副本；runner 绝对 include + `server.fs.allow` | **完成** | `green_after_move.txt`（12 passed）；`self_check.json`（cherry_copy_absent=true） |
| **P0-2** runtime.py 无 F38 授权记录 | 人类 2026-11-05 A 追认；URSL spec §17.5 / checklist §22.1 / note P3.2 / topology T1 脚注 + F38 checklist/note 追加授权；**不改 runtime.py** | **完成** | `anchor_checks.json`；prod runtime md5 `f000db2741a927900859fe3f7fa43aa6` 前后不变 |
| **P1-1** tasks 缺 P3.2 台账 / 状态冲突 | 追加 tasks §二十一 P3.2 台账；§二 P2c/P3.2 行与 §十九/§二十一一致；task_id 写「主线程/执行叶不自报，由上级登记」 | **完成** | `anchor_checks.json` |
| **P1-2** RTO/SA 口径矛盾 + schema 旧描述 | P3.2 SUMMARY 改为「FC27-A/B warm-cache 由 F38 `test_cui_anti_disaster.py` 实测 PASS；cold RTO/550k、FC27 其余项未实测；drill `rto_ms/sa=null`；FC27 未闭合」；schema 改「未实测时 null / 不得伪造」 | **完成** | `p3_2_dr_20261105/SUMMARY.md`；`recovery_receipt.schema.json`；`anchor_checks.json` |
| **P1-3** DR-F1/F2 缺 pre-fix RED | 临时目录复制 `cui`（排除 native/缓存），还原两处旧行为，跑同一聚焦断言；production md5 前后一致 | **完成** | `prefix_red/prefix_red.json`（DR-F1 RED / DR-F2 RED）；`prefix_red/run1.txt`；`prefix_red/patch.diff` |
| **P1-4** P2c 只测投影/面板 | 迁移后文件追加真实 `MessageMenubar` 菜单行为 2 例：点击子菜单 → `Modal.confirm` → mock fetch 断言 `/undo` `/recovery` 路径与 intent 形状 | **完成** | 12 passed；`self_check.json`（real_menu_behavior_test_present=true）；`green_after_move.txt` |
| **P1-6** raw plan 结构合法但语义身份未校验 | 登记 ACCEPT-RISK（plan 必须来自受信 P2a 编译器；transport/DTO 只校验结构；raw plan 属未受信输入）；补当前行为断言 + 反检查；**不新增编译器/签名机制** | **完成** | `ACCEPT_RISK.md`；`accepted_risk_probe.py`；`accepted_risk_probe_output.txt` |
| **P1-7** 四锚顶部状态 stale | spec/topology/tasks/checklist 顶部各追加「当前执行态（2026-11-05）」一行；不改历史正文 | **完成** | `anchor_checks.json` |
| **P1-8** P4.1 计数多版本 | 当前基线统一为 `p2b_20261105/validate_result.json` 的 positive 25 / negative 45；旧计数（11/11、20/20、22/22、23/23、44/44 等）标「历史快照」 | **完成** | `anchor_checks.json`；`p4_1_contracts_20261104/SUMMARY.md` 顶部口径 |

**本叶无 `BLOCKED` 项。**（P2c live MDLT 仍因桥缺 `/undo` `/recovery` 端点保持 `BLOCKED(no_bridge_route)`，不在本回修范围；未报假绿。）

## 二、关键命令与结果

### P2c 迁移后 browser 测试

```text
python -X utf8 -c "...pnpm.cmd exec vitest run --config D:/eureka_agent/test_reports/ursl/p2c_ui_20261105/vitest.p2c.config.ts..."
→ rc=0；Test Files 1 passed；Tests 12 passed
```

证据：`p2c_ui_20261105/green_after_move.txt`。

### P2c 红先证 / 器械自检

```text
python -X utf8 test_reports/ursl/p2c_ui_20261105/red_first.py
→ red rc=1（6 failed / 12 tests）；green rc=0；red_first_ok=true

python -X utf8 test_reports/ursl/p2c_ui_20261105/self_check.py
→ pass=true（12/12、cherry copy absent、real menu test present、public manifest 11 files）
```

证据：`p2c_ui_20261105/red_first.json` / `red_output.txt` / `self_check.json`。

### P1-3 pre-fix RED

```text
python -X utf8 test_reports/ursl/gn004_fix_20261105/prefix_red/run_prefix_red.py
→ red_f1=true；red_f2=true；red_observed=true；
   production_runtime_md5 before=after=f000db2741a927900859fe3f7fa43aa6
```

`run1.txt` 关键输出：

```text
RED_DR-F1: AssertionError:
RED_DR-F2: AssertionError: head reverse delta lost after replay
RED_OBSERVED=2/2
```

> 说明：这是**修复前 RED**（临时副本还原旧行为），不是 post-fix green；生产 `runtime.py` 未被修改。

### P1-6 ACCEPT-RISK 当前行为断言

```text
python -X utf8 test_reports/ursl/gn004_fix_20261105/accepted_risk_probe.py
→ structural_gate=passes (violation=None)；counter_check_missing_object_rejected=true
```

证据：`accepted_risk_probe_output.txt`。

### 静态锚点校验

```text
python -X utf8 test_reports/ursl/gn004_fix_20261105/verify_edits.py
→ pass=true（29 checks）
```

证据：`anchor_checks.json`。

## 三、写边界与越界声明

- **允许面内写入**：
  - `.trae/specs/ursl-undo-semantics/**`（四锚 + note + contract schema 描述）
  - `.trae/specs/f38-cui-panguan-system/checklist.md` / `note.md`（仅 append 授权记录）
  - `.trae/documents/20261105_模块0_URSLGN004回修.md`
  - `test_reports/ursl/**`
  - cherry **仅删除**指定测试文件 `.../Messages/__tests__/MessageMenubar.ursl.p2c.test.tsx`
- **未写**：`public/**`、`modules/模块14_崔判官系统/cui/core/runtime.py`（不撤不改）、`current-note.md`、S5 四锚、`AGENTS.md`、其他 cherry 文件、module0/module3 生产代码。
- **未做**：git、起 dev、碰共享核 4096 / 桥 8770。
- **越界写入**：无。

## 四、未完成 / 残余（不属本叶可闭合）

1. URSL 整体、P3.2、FC27 仍 **未闭合**；需主线程 GN-004 + G2 + FC27 实测。
2. P2c live MDLT 仍 `BLOCKED(no_bridge_route)`（桥端点未实现）。
3. `runtime.py` 授权已追认，但本轮**未重跑** F38 全量回归（沿用 P3.2 的 290/113 证据；本轮未改 runtime.py）。
4. P4.1 历史证据 JSON 未改写（避免篡改历史）；仅在锚点与 SUMMARY 标注「历史快照」并统一当前基线 25/45。

## 五、下一步建议

1. 主线程查本 SUMMARY + `anchor_checks.json`，再拉 GN-004 复审。
2. GN-004 放行后，再处理 URSL 桥端点与 live MDLT。
3. `current-note.md` 由主线程 G2 closeout 更新（本叶只读）。
