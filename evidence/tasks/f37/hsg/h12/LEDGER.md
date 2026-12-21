# H-12 · LEDGER（执行台账 / task_id 回填）

> 叶：f37 Homura-s-gun / W5 / H-12（迁移演练 + 收口材料）。
> 唯一写面：`test_reports/f37/hsg/h12/**`。
> 不宣称 W5 / F37 闭合；未提交 git；未写 `.anchors` / `public/` / 共享面；未跑 live；无可见窗。

## 一、Subagent 调度台账（rules-7）

| 字段 | 值 |
|---|---|
| `subagent_type` | `general`（本叶） |
| `description` | H-12 迁移演练 + 收口材料 |
| `actual_agent_id` | `ses_e7381ec6affe5ICK9j0SCxvgS1`（GL-0 于 2026-10-30 回填；source = task 工具返回） |
| `source` | `tasks.md` §一 回填值（GL-0 从 `task` 工具结果捕获；本叶自身无观察权） |
| `purpose` | legacy 86 迁移 dry-run、C-HSG 证据矩阵、人类活测前置、未闭合登记 |
| `second_location` | `test_reports/f37/hsg/h12/REPORT.md`（本台账 + REPORT 双落点） |
| `status` | **已回填**（`ses_e7381ec6affe5ICK9j0SCxvgS1`；GL-0 回填，本叶同 ID 续接） |
| 本叶是否拉起 subagent | **否**（无嵌套委派；未拉 GN-004，越级闭合归 GL-0 / G-HSG-2） |
| 人类信号 | 无新增裁决点；未执行项以 REPORT/清单上交 |

> 回填口径：拉起方看到 `task` 结果里的 `ses_...` 后，逐字写入本表 `actual_agent_id` 与 `tasks.md` H-12 行；本叶不虚构 ID。

## 二、上游 `task_id`（逐字引用自 `tasks.md`；非本叶捕获）

| 叶 | `task_id` | 用途 |
|---|---|---|
| GL-0 | `ses_e75f6807cffeJAGiXXsl0O6SnS` | 组级语义层 |
| H-00 | `ses_e75f3ebd1ffeKJ5iivQJFw1S6S` | 拓扑登记 |
| H-01 | `ses_e75dfe293ffe4Erlm0IAhDF9Me` | schema |
| H-02 | `ses_e755c51efffeadt2kYFjFtCCnv` | validator |
| H-03a | `ses_e74ed11a4ffeN2fa9wTQxboDNc` | Homura 规则 |
| H-03b | `ses_e74d62161ffeZrd7YpRKu09p7x` | 治理族工具能力 |
| H-04 | `ses_e75f3d01fffe61KBfHRm95Z6kN` | scope |
| H-05 | `ses_e75f3b07affeUXC9vd176Tw0Zb` | legacy 86 分类 |
| H-06 | `ses_e755c3a68ffe3bpvxDWf3l9B8P` | 提取 L0–L3 |
| H-07a | `ses_e74ed01afffeu4dLKhAev54BYn` | core |
| H-07b | `ses_e74ecf35fffeyvhFFC3JDqufu5` | 令牌/回滚/时效 |
| H-08 | `ses_e745bbb36ffeKWk5264hLagJRp` | 折叠 |
| H-09 | `ses_e74423ca4ffeXTtyWwKC0rcWHQ` | signal/views |
| H-10 | `ses_e73bbe7a6ffe3Qx6tLg1EfMAE7` | UI（tasks.md 已回填） |
| H-11 | `ses_e73a746d6ffe0ks171QZTDFudI` | 通道 A/B（tasks.md 已回填） |
| G-HSG-W1 | `ses_e75cc75d8ffeSn6oazaLmQ1y1p` | W1 审查 |
| G-HSG-W2 | `ses_e7530160dffev3yebArrVRqZDH` | W2 审查 |
| G-HSG-1 | `ses_e74b38780ffe7vIZzPWxgRaYbo` | W3 审查 |
| G-HSG-W3-H07 | `ses_e74b3789bffeMrlA55x32TAFsr` | H-07 审查 |
| G-HSG-W4 | `ses_e742919aaffevgDuAyKXPAdVYK` | W4 审查 |
| G-HSG-W5 | `ses_e737801bbffeZZOFa2S9StcNf9` | W5 机测闭档（r2 CAUTION-PASS） |
| G-HSG-2 | `ses_e734bc5eeffe0V0OkBTnhh4Dk1` | W5 T3（首轮 BLOCKED，待修复复审） |
| H-12 | `ses_e7381ec6affe5ICK9j0SCxvgS1` | 本叶（GL-0 回填） |

> 回填状态：`tasks.md` §一 已回填 H-10/H-11/H-12/G-HSG-W5/G-HSG-2 的 `ses_`；本表已同步。H-10/H-11 的原叶 LEDGER 仍可补写同一 ID（不改变本表结论）。

## 三、运行记录（本叶本地，均可复跑）

| 命令 | 返回 | 关键数字 | 用时 |
|---|---|---|---|
| `python test_reports/f37/hsg/h12/tools/migration_dryrun.py` | 0 | 86 claims / 86 tombstone / 86 reopen；byte restore equal；账本不变；red 6/6 | 1.7s |
| `python test_reports/f37/hsg/h12/tools/build_matrix.py` | 0 | 19 判据；14 通过 / 1 部分 / 1 未执行 / 3 未闭合；指标实体读取；checklist **19/19 一致、0 差异**；`matrix_red_first` 5/5 | <1s |
| `python test_reports/f37/hsg/h05/tools/seal_anchors.py --human-window DRYRUN-NOT-AUTHORITATIVE` | 0 | dry-run；`writes=[]`；**未 `--apply`** | <1s |

> P1-2 修复：`parse_checklist_status()` 取**最左显式状态词**（不再全文子串优先级）；`matrix_red_first.json` = 5/5 RED/GREEN；checklist **19/19 一致、0 差异**。

## 四、三值状态（本叶）

| 项 | 状态 | 说明 |
|---|---|---|
| 迁移 dry-run | **可恢复（字节级）** | 备份/恢复 hash 全等；账本不变 |
| 语义重入 | **fail-closed（符合预期）** | reopen 块 258 violations（86×3：BODYHASH/L-04/L-08） |
| 只读归因 940/995/20/6,498 | **已复算，未治愈** | CH-HSG-1 未批 |
| C-HSG 矩阵 | **14/1/1/3** | 通过/部分/未执行/未闭合；指标实体读取 |
| H-12 | **自测完成，未闭合** | GN-004 T3 / 人类签收 / 真实窗口未发生 |
| W5 / F37 | **未闭合** | 不得宣称 |
| R9 | **暂停** | 不代闭合 |

## 五、证据路径

- `REPORT.md`、`migration_dryrun.json`、`attribution.json`、`red_first.json`、`matrix_red_first.json`、`selfcheck.json`
- `integrity_before.json`、`integrity_after.json`
- `evidence_matrix.md`、`evidence_matrix.json`
- `human_live_checklist.md`
- `tools/migration_dryrun.py`、`tools/build_matrix.py`
- `tmp/anchors_sim`（恢复后 86）、`tmp/archived_sim`（86）、`tmp/backup`（86）、`tmp/ledger_sim/events.jsonl`（172）
