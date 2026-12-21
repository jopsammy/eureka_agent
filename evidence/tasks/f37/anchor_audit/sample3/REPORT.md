# H-14 锚点样本三件 · 叶报告（sample3 · 机械头 + StateVector 双证）

- 角色：锚点样本三件叶（末级执行节点）
- 时间：2026-11-16T21:20:46+08:00（CST, +08:00）
- 范围：只改 3 个 h14 锚点文档的机械头；不改 `.eureka/.anchors`、`public/`、`.trae/specs/`、`current-note.md`、冻结样张、`hsg_snapshot.js`、产品代码
- 结论：**3 个样本的 `StateVector` 均等于期望值，且 validator 均 PASS；可交人类看“机械头正确 + 状态正确”的样本。** 不宣称全量 44 篇闭合；全量未复跑。

## 一、为什么本轮不再用 validator PASS 代替状态

上一轮（20:21:15）只修正了 evidence hash 并让 validator PASS——但三个文档的机械头仍是 `status=declared`、`asserted_status` 是长叙事文本，真实扫描链下 `V=unknown / S=open(1)`，**状态并未被正确表达**。validator 只证明 schema/evidence 合法，不证明 `(I,V,C,S)`。

本轮按 Homura 扫描链重算状态：

```python
from extractors.header_declared import extract_declared
from core.api import AnchorLeaf
from core.state_vector import StateVectorFolder
# content_hash = sha256(完整文档字节)（notary 派生；证明 C=complete）
# 组装 AnchorLeaf，from_leaves([leaf]).as_dict()
```

## 二、三文件修改前后（机械头 + StateVector）

| 文件 | claim_type / authority | status before → after | asserted_status before → after | StateVector before → after |
|---|---|---|---|---|
| `f37-homura-s-gun.md` | evidence / human | declared → **closed** | 长叙事 → **已闭合** | intact, unknown, complete, open(1) → **intact, valid, complete, settled** |
| `f27-agent-cluster-tree.md` | evidence / gn004 | declared → **declared** | 长叙事 → **pending** | intact, unknown, complete, open(1) → **intact, suspect(1), complete, open(1)** |
| `popper-sword.md` | closure / gn004 | declared → **closed** | `T1-T6 已闭合、T7 待人类终裁` → **已闭合** | intact, unknown, complete, open(1) → **intact, valid, complete, settled** |

- generation：f37 3→4、f27 3→4、popper-sword 2→3；`supersedes` 均指向自身 claim id（未变）；`asserted_at` 均为 `2026-11-16T21:20:46+08:00`。
- evidence hash 保持上一轮已修正的当前值；`body_hash` 全部未变（正文未动）。
- `popper-sword` 的 `family=craft` 仅为 UI 分类，`claim_type` 保持 `closure`，按已完成任务处理。

## 三、StateVector 实际值（真实链复算）

```json
{
  "f37-homura-s-gun.md":   {"I": "intact", "V": "valid",     "C": "complete", "S": "settled"},
  "f27-agent-cluster-tree.md": {"I": "intact", "V": "suspect(1)", "C": "complete", "S": "open(1)"},
  "popper-sword.md":       {"I": "intact", "V": "valid",     "C": "complete", "S": "settled"}
}
```

- 三份均 `state_vector_match = true`（与上级给定期望逐字相等）。
- `carrier=header`、`position_ok=true`；三份 `recomputed_body_hash == declared body_hash`，证明正文未被误改。

## 四、validator 结果（辅助证据，不作状态证据）

| 文件 | verdict | block | warn | 备注 |
|---|---|---|---|---|
| `f37-homura-s-gun.md` | PASS | 0 | 0 | L-06 note：supersedes 目标不在单文件集内，不判 |
| `f27-agent-cluster-tree.md` | PASS | 0 | 0 | 同上 |
| `popper-sword.md` | PASS | 0 | 0 | 同上 |

## 五、证据文件

| 证据 | 路径 |
|---|---|
| 修改前 StateVector（真实链） | `test_reports/f37/anchor_audit/sample3/state3_before.json` |
| 修改后 StateVector（真实链） | `test_reports/f37/anchor_audit/sample3/state3_after.json` |
| validator after（单文件 ×3） | `after_f37-homura-s-gun.json` / `after_f27-agent-cluster-tree.json` / `after_popper-sword.json` |
| 新旧字段与双证汇总 | `before_after.json`（schema v2） |
| 复算脚本（只读） | `C:/Users/jopsa/AppData/Local/Temp/opencode/hsg_state3.py` |

## 六、复跑命令

```powershell
# 真实扫描链（3 文件）
python C:/Users/jopsa/AppData/Local/Temp/opencode/hsg_state3.py `
  test_reports/f37/anchor_audit/sample3/state3_after.json `
  test_reports/f37/hsg/h14/documents/f37-homura-s-gun.md `
  test_reports/f37/hsg/h14/documents/f27-agent-cluster-tree.md `
  test_reports/f37/hsg/h14/documents/popper-sword.md

# validator 辅助
python "modules\模块13_Homura-s-gun锚点契约\validators\anchor_validate.py" `
  "test_reports/f37/hsg/h14/documents/<file>.md" --hash-scope all --timeout 60 --quiet
```

## 七、实际写过路径

1. `test_reports/f37/hsg/h14/documents/f37-homura-s-gun.md`（仅头块）
2. `test_reports/f37/hsg/h14/documents/f27-agent-cluster-tree.md`（仅头块）
3. `test_reports/f37/hsg/h14/documents/popper-sword.md`（仅头块）
4. `test_reports/f37/anchor_audit/sample3/state3_before.json`
5. `test_reports/f37/anchor_audit/sample3/state3_after.json`
6. `test_reports/f37/anchor_audit/sample3/after_f37-homura-s-gun.json`
7. `test_reports/f37/anchor_audit/sample3/after_f27-agent-cluster-tree.json`
8. `test_reports/f37/anchor_audit/sample3/after_popper-sword.json`
9. `test_reports/f37/anchor_audit/sample3/before_after.json`
10. `test_reports/f37/anchor_audit/sample3/REPORT.md`
11. `.trae/documents/20261116_模块13_锚点样本三件.md`

未写：`.eureka/.anchors/**`、`public/**`、`.trae/specs/**`、`current-note.md`、冻结样张/`hsg_snapshot.js`、产品代码。

## 八、残余（不隐瞒）

| id | 残余 | 状态 |
|---|---|---|
| R1 | `valid_until.dependency` 仍指向旧哈希（与修正后 evidence 不一致） | 未闭合（待上级/人类裁决） |
| R2 | 正文 §二 证据清单仍显示旧哈希（只改头，body_hash 未变） | 未闭合（按指令保留） |
| R3 | 全量 44 篇未复跑 | 未闭合（超出本叶范围） |

## 九、task_id / 子叶

- 本叶未拉起下级子代理；**`task_id`：无**（不适用）。

## 十、可否交人类看样本

**可以**：三个样本均满足「机械头正确（status/asserted_status/generation/supersedes/asserted_at）+ 状态正确（StateVector 与期望逐字相等）+ validator PASS」。但**不得**表述为「H-14 全量闭合」。
