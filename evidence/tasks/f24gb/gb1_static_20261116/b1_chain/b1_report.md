# GB-B1 · 136 点五段链骨架 + 65 路径注册表 + 18 孤立路径 + 双向对账（静态）

> **角色**：f24 黄金基线支线 GB1 静态批 **组合叶**（GB-B1 WP）。
> **日期**：2026-11-16。**静态 only**：未启 dev / 未 live / 未 CDP / 未 subprocess / 未碰共享核 4096 / 桥 8770。
> **状态**：**未闭合（静态骨架完成）**。本文件**不宣称** GB1 / CP-GB-B / CP-GB-final / 136 / 基线可信闭合。
> **四锚/契约已读**：`spec.md`（§5.2/§5.3/§二 GB-I4/I5/I7/I13）、`checklist.md`（§一 C-GB-2/C-GB-3、§二 GB-B1/GB-RT1、§四、§八）、`topology.md`（§三 GB-B1/GB-RT1、§十一）、`GROUP_CONTRACT.md`；同读 `static_rescan_20261110/REPORT.md` §一/§三 + `counts_recompute.json`、既有 registry 三件 + `audit_points.py`、`cases.json`/`oracles.md`。

---

## 一、产物

| 文件 | 内容 |
|---|---|
| `build_b1_artifacts.py` | 从既有 registry（只读）重建本批产物 |
| `point_chain_skeleton.json` | 136 点五段链骨架（point / path / evidence / selfcheck / red_first / this_round_verdict） |
| `path_registry_65.json` | 65 路径规范化视图（id/group/script/entry/rings/status/isolated/f24_exec_state/time_wall） |
| `isolated_paths_18.json` | 18 条孤立路径逐条处置（disposition/reason/candidate_points/review/status） |
| `mapping_meta.json` | 映射来源与复核状态 |
| `audit_bidirectional.py` → `b1_audit.json` | 9 组双向断言，exit 0/1 |
| `time_wall.json` / `resources.json` | 墙值与资源峰值 |

来源 sha256（只读，未修改）：

- `point_registry.json` = `30d6fda73a26b2f557703170db580f3ceeeb9c974177d1c485abb533d199b995`
- `path_registry.json` = `9f2e595aa901dfffb1900ed6da222359ca090fd11850ce79518930d9c2986813`
- `isolated_paths.json` = `f2a4def72e9c317d06af0895430508179aab63bbd322e4f58f4611272d2b4396`

---

## 二、计数（事实源口径）

| 项 | 值 |
|---|---|
| 覆盖点 | **136 = 87(B) + 49(A+B)** |
| 点基线执行态 | **15 executed + 13 partial = 28**；**108 unexecuted**（禁止写成 1+15+13） |
| 触发路径 | **65 = 63 复用 + 2 新增**；分组 **B-01=9 / B-02=14 / B-03=11 / B-04=16 / B-05=15** |
| 孤立路径 | **18**（全部 `exemption`，待 R-05/GN-004 复核） |
| 被点引用的路径 | **47**；非孤立路径 47 条全部被引用；**未映射路径 = 0** |

> 15/13 为 **f24 历史基线执行态**，不是本轮 PASS；108 未执行、58 路径 `status=未执行`、7 路径 `status=待重跑`。

---

## 三、双向对账结论（`b1_audit.json`，32 checks 全 ok，exit 0）

1. 136 点 id 唯一；每点五段非空；`this_round` 全部 `none/not_run/unexecuted`，`this_round_verdict="未执行（不计 verdict）"`。
2. 65 路径 id 唯一；组计数 B-01=9/B-02=14/B-03=11/B-04=16/B-05=15。
3. **点→路径**：每条 chain.path id ⊆ 65 路径集合（unknown=[]）。
4. **路径→点**：65 路径全部「被 ≥1 点引用（47）」或「在 18 孤立清单」；**unmapped=0**。
5. **反向复算**：由点→路径重建路径→点，再回推点→路径，与原正向映射逐点一致（roundtrip bad=[]）。
6. 18 孤立唯一；disposition ∈ {extension_mapping, exemption}；reason/candidate_points/review/status 无空缺。
7. `mapping_source="f24-audit-constructed"`；`mapping_verified=false`（meta 与 skeleton 均为 false，未置真）。
8. 计数自校：136=87+49；28=15+13（且 15+13≠29）；65=63+2。
9. 与 `static_rescan_20261110/counts_recompute.json` 只做计数对照：`paths_total_65=true`、`points_total_136=true`、`paths_after` 合计 65、`points_coverage_after` 合计 136；分组以 `path_registry.json` 事实源核对一致（rescan 文件不含分组，故分组不采自 rescan）。

---

## 四、映射元信息与残余

- `mapping_source`：`f24-audit-constructed`（`selfcheck_audit.md §4.2 五条规则 + §4.5 逐 id 表`；B-00 无 id 级映射）。
- `mapping_verified=false`，basis = `R-05/GN-004 未复核`。
- 残余：
  - `mapping_verified=false`（待 R-05/GN-004）；
  - 18 孤立路径全部 `exemption`、`review=pending R-05/GN-004`；
  - 108 点未执行；58 路径未执行、7 路径待重跑。
- **未闭合项**：本批只建骨架，任何点/路径均无本轮执行证据；不得据此宣称 136/136。

## 五、复算命令

```powershell
python D:\eureka_agent\test_reports\f24gb\gb1_static_20261116\b1_chain\build_b1_artifacts.py
python D:\eureka_agent\test_reports\f24gb\gb1_static_20261116\b1_chain\audit_bidirectional.py
# exit 0；b1_audit.json.ok=true；failures=[]
```
