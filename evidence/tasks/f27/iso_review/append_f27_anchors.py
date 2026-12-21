from pathlib import Path

ROOT = Path(r'D:\eureka_agent\.trae\specs\f27-agent-cluster-tree')

tasks_add = """

---

## 2026-10-21 人类视觉裁决与等轴测落地（追加批，append-only）

> 人类裁决：图例选 **几何画布**，但概念改为 **Eukaryon 工程进展树 D1 风格**（极简/克制/同画风/高信息密度）；呼吸 **active**（后续优化效果）；F6 **C1-strict**；F3/F4 行内确认条 **批准**，按最终形态适配；C-2-B 主进程动作桥；C-1 严格判定。

| 项 | 状态 | 证据 |
|---|---|---|
| 等轴测纯布局 `clusterIso.ts` | 完成（通道 A） | `src/renderer/src/services/subagent/clusterIso.ts`；label collision solver；root = solver apex |
| 产品组件 `ClusterTreeIso.tsx` | 完成（通道 A） | `src/renderer/src/pages/agents/components/ClusterTreeIso.tsx`；大 N 显式回退行视口 |
| Panel 载体切换 | 完成 | `ClusterTreePanel.tsx` 选择 iso 载体；导航/动作语义不变 |
| 12 节点 380px 样张 | 完成 | `test_reports/f27/iso_review/screenshots/product_iso_380_final.png`；静态参考样张 `iso_380.png` |
| 标签不重叠判据 | 完成（红先证） | `clusterIso.test.ts` 3 passed；产品预览断言 11 labels no overlap |
| 呼吸 active | 保留现役 active；效果优化待新样张 | `ClusterTreeTrigger` |
| F6 C1-strict | 已裁；产品 WP-E 全路径仍未闭合 | 阈值待 WP-E 接入后复测 |
| F3/F4 视觉 | 行内确认条保留；等轴测标签内动作入口已接 | Actions 9 passed |
| 380px 产品实机 / 通道 B MDLT | **未闭合** | 需 dev + 真实集群 + 截图/操作 |

**已跑验证（2026-10-21）**：typecheck:web RC 0；f27 browser 合并 3 files / 21 passed（Panel 9 + Actions 9 + Iso 3）。
**未闭合**：呼吸 active 动效优化、WP-E viewport 接入 Panel、380px dev 实机、通道 B MDLT、B6 F34 联动、GN-004 T2。
"""

checklist_add = """

---

## 2026-10-21 人类视觉裁决回执（CP-V 部分）

| 项 | 裁决 | 状态 |
|---|---|---|
| 图例造型 | 几何画布 → 改为 Eukaryon D1 等轴测（极简/克制/同色/高密度；空间与图例传递信息；solver core 呈现） | 人类已裁；产品组件已落 |
| 呼吸态 | active（效果后续优化） | 人类已裁；现役 active |
| F6 阈值 | C1-strict | 人类已裁；WP-E 全路径待复测 |
| F3/F4 视觉 | 行内确认条批准，按最终形态适配 | 人类已裁；动作 9 passed |
| CP-V 双闸门 | 人类视觉裁决已获；GN-004 对等轴测落地的独立审查未跑 | **未闭合（缺 GN-004）** |

**产品证据**：`test_reports/f27/iso_review/screenshots/product_iso_380_final.png`；`clusterIso.test.ts` 3 passed（含标签不重叠与红先证）；Panel/Actions 18 passed。
"""

note_add = """

---

## 2026-10-21 视觉裁决与等轴测落地记录

- 人类裁：几何画布改为 Eukaryon D1 等轴测；呼吸 active；F6 C1-strict；F3/F4 行内确认条；C-2-B。
- 实现：`clusterIso.ts`（tidy tree + 等轴测投影 + 标签碰撞求解 + root solver apex）；`ClusterTreeIso.tsx`（暗色 iso 面板、SVG rails、立方体状态、动作入口、大 N 行视口 fallback）；`ClusterTreePanel.tsx` 切载体。
- 验证：typecheck:web 0；Panel 9 + Actions 9 + Iso 3 = 21 passed；产品 380px 截图在案；11 个标签两两不重叠。
- 未闭合：呼吸 active 动效优化、WP-E 接入、380px dev 实机/通道 B MDLT、B6、GN-004 T2。
"""

for path, text in [(ROOT / 'tasks.md', tasks_add), (ROOT / 'checklist.md', checklist_add), (ROOT / 'note.md', note_add)]:
    current = path.read_text(encoding='utf-8')
    if '2026-10-21 人类视觉裁决' not in current and '2026-10-21 视觉裁决' not in current:
        path.write_text(current.rstrip() + text, encoding='utf-8')
        print('appended', path)
    else:
        print('skip', path)
