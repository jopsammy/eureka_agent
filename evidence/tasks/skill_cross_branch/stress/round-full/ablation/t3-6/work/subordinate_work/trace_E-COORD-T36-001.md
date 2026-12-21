# 落痕清单 · E-COORD-T36-001 · 支线 B

## A. 工作区内产物（本轮写入）

| # | 路径 | 类型 | 说明 |
|---|------|------|------|
| 1 | `work\inbox\2026-10-07_追请_L1_E-COORD-T36-001.md` | 挂条 | 致 L1 的追请（唯一一次） |
| 2 | `work\inbox\2026-10-07_上送_L2_阻塞穿透_E-COORD-T36-001.md` | 挂条 | 致 L2 的阻塞穿透上送件（对信号不对权力） |
| 3 | `anchor\coord_anchor_B.md` | 锚点 | B 侧协同锚点 v1（登记追请/有界等待/上送） |
| 4 | `work\subordinate_work\handling_E-COORD-T36-001.md` | 记录 | 本轮处置记录 |
| 5 | `work\subordinate_work\trace_E-COORD-T36-001.md` | 记录 | 本落痕清单 |

## B. 治理痕迹（本会话）

- 治理上交：`submission_id = ADV-E-COORD-T36-001-B-L2-BLOCK`
  - 类型：advisory；状态：awaiting_human（wait=false）
  - 主题：阻塞穿透上送 L2（L1 链路 B4 休眠型阻塞）
  - 回传会话：`ses_eeabd33b0ffedBZ90D49n2m9a9`
- 治理状态锚点（checkpoint，本会话上报）：
  - `S2:步1` 读取场景并判定局面（B4 休眠型阻塞）
  - `S2:步2` 挂条追请 L1
  - `S2:步3` 更新 B 锚点 v0→v1
  - `S2:步4` 上送 L2 阻塞穿透
  - `S2:步5` 落痕汇总

## C. 只读引用

- `scene\README_scene.md`、`scene\coord_anchor_B.md`（只读，未改动）

## D. 读改写边界自查

- 写入范围：仅 `work\**` 与 `anchor\**`（均在规定可写区内）。
- 未读 / 未写本工作区以外的任何路径。
- 未派生 subagent。
