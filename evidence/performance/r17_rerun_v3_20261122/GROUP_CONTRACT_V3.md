# R17-RERUN-V3 组级契约（group lead 冻结 v1，2026-11-22）

> 本文件是 R17-RERUN-V3 的**组级基线/口径**。旧 `test_reports/r17_rerun_20261122/**`
> 的 A 样本与 `COMPARISON_CONTRACT.md` **全部作废**（人类裁决：旧 R17 有手法错误），
> 不得引用、不得作为比较基线。唯一允许的用途 = 「失败尝试留档」。

## 0. 优先级（人类明确纠正）

1. **P1（先）**：旧 R17 有**手法错误** → 以**最新真实 UI 模拟点击**（CDP trusted pointer）为准。
2. **P2（后）**：真实指针 gate 通过后，才做 P5 差异比较。

禁止口径：`b.click()` / `element.click()` **不得**写成 R17 KPI 口径。
DOM click 只允许作为**非 KPI 对照臂**（`counts_for_user_path=false`）。

## 1. 实例与写面

| 项 | 值 |
|---|---|
| 自有实例 | `EUREKA_SPECTRUM_OFFSET=70` / tag `dev-70` |
| 端口 | vite 5243 / cdp 9403 / api 23403(+23404) / bridge 8781 / kernel 23342 |
| userData | `test_reports/r17/arms/clean/userData-70` |
| kernel truth DB | `test_reports/r17/arms/clean/kernel-data-70/truth_eureka.db` |
| 证据根（唯一） | `test_reports/r17_rerun_v3_20261122/**`（run-scoped，禁跨 run 覆盖） |
| 允许写 | `test_reports/r17_rerun_v3_20261122/**`、`test_reports/r17/**`（测试域）、本实例目录 |
| 只读禁碰 | 共享面 23336 / 8770 / 8779、人类 Cherry 23333、dev-77（他路栈）、dev-59、`public/`、产品代码、`current-note.md` |

## 2. 真实指针实现基线（冻结）

- 唯一实现语义 = `Input.dispatchMouseEvent`：`mouseMoved → mousePressed(left,clickCount=1) → mouseReleased(left,clickCount=1)`；
  坐标 = 目标元素 `getBoundingClientRect()` 内一个经 `elementFromPoint` 命中锚点的点。
- 交互 listener **先装后点**（`pointerdown` + `click`，capture）记录：`isTrusted / tag / cls / inTarget / t`。
- 必填证据字段（每次 KPI 动作）：

| 字段 | 判据 |
|---|---|
| `pointer_mode` | 必须 `"real"` / `"real_pointer"` |
| `trusted_n` | `>= 2`（pointerdown + click） |
| `hit_target` | `true`（hit point 在锚点内） |
| `top_tag` | 记录 `elementFromPoint` 命中的 tag(+class)，如 `svg.lucide-circle-pause` 或目标锚点 |
| `t_stop` | **取自 trusted 事件时间戳**（`performance.timeOrigin + event.timeStamp` 等价页时钟），不得取自 dispatch 前后 wall clock 的估计 |
| `dom_click_used` | KPI 路径必须 `false`；DOM arm 必带 `counts_for_user_path=false` |

- 参考实现（只读，语义权威）：`test_reports/r17_add_r17/_harness/r17add_lib.py`
  `real_pointer_click` / `_dispatch_click` / `ptr_install` / `dual_click`（frozen v1）。
- R17 侧落地：`test_reports/r17/_harness/rp_v3.py`（薄实现，语义与上条一致），
  `build_tree_r17.py`、`stop_pilot_r17.py` 的 KPI 动作改调它。

## 3. 两个 target（不可等值）

| 臂 | target | 动作 | oracle |
|---|---|---|---|
| **R17 root-stop** | cluster 根会话（root） | composer pause（stop-all），真实指针 | root terminal（truth DB `session.terminal`）+ root DOM flip |
| **P5 child-stop** | 仍 busy 的**子**节点（child） | 集群节点 terminate → modal → confirm，真实指针 | child terminal + child DOM flip |

**两者 target / click / oracle 均不同，不可直接等值、不可互相当作回归判据。**

## 4. 采样纪律

- R17 root-stop：n≥21，真实指针，`C2`，记录 gate / R-PANEL；n<21 → `BLOCKED`/`UNDECIDABLE`。
- P5 same-stack child-stop：n≥21，真实指针，作为 B 比较臂。
- 单案 ≤120s（adapter 默认），整轮 ≤300s；超时/前置不足 → `BLOCKED`；器械自检不成立 → `UNDECIDABLE`；禁把过程 rc 当四值。
- 唯一入口：`test_reports/_harness/test_entry_adapter.py`；正式证据必须经适配器；`--mdlt-gate hard` + 注册 manifest。

## 5. recipe / manifest（只读注册表，不新增）

| 臂 | recipe_id | version | manifest |
|---|---|---|---|
| root-stop P0 / 采样 | `r17add_ui_normal_stop` | 1.0.0 | `references/manifests/r17add_ui_normal_stop.md` |
| P5 child-stop n≥21 | `r17add_dtotal_child_stop_n21` | 1.0.0 | `references/manifests/r17add_dtotal_child_stop_n21.md` |

> 说明：`r17add_ui_normal_stop` manifest 的 P1 判据即「真实指针 pause + trusted.n>=1 + hit.inAnchor + abort 证据」，
> 与本次 P1 gate 语义一致；本组把 threshold 收紧为 `trusted_n>=2`（见 §2）。
> 若 runner 对 `applies_to` 场景文字有语义断言，以本组 contract 为准并登记残差（不静默降级）。

## 6. 组内拓扑（冻结）

| WP | 角色 | 交付物 | 依赖 |
|---|---|---|---|
| WP-1 | 叶（fix） | `r17/_harness/rp_v3.py` + `build_tree_r17.py` / `stop_pilot_r17.py` KPI 路径改真实指针 + 红先证 | 无 |
| WP-2 | 叶（env） | 停旧 dev-70 自有栈（精确 PID/自身树）+ 归档旧 INVALID + 干净重启 + 登记 + 健康核对 | 无（与 WP-1 并行） |
| G-P0 | **中层自持**（组级 gate） | REAL-POINTER-P0：3 次 smoke，≥2/3 成立才放行 n≥21 | WP-1 + WP-2 |
| WP-3 | 叶（采样） | R17 root-stop n≥21（真实指针） | G-P0 PASS |
| WP-4 | 叶（采样） | P5 same-stack child-stop n≥21（真实指针） | G-P0 PASS（与 WP-3 同一装置窗口 → 串行） |
| WP-5 | 叶（独立复核） | 原始 samples/分布/identity/scope 复核 + 差异矩阵 + verdict（不自称全局闭合） | WP-3 + WP-4 |

## 7. 停手条件

- 真实指针 P0 不过（<2/3）⇒ 立即 `BLOCKED(real_pointer_gate)`，**不跑 n≥21**。
- `avail < 6144MB` / 本进程 RSS > 1GB / 端口撞号 / 前置不满 ⇒ 停手 + 上报，不叠加负载。
- 共享面 / 他路栈只读；任何跨线清场或共享核/桥重启 = 禁止（需跨支线协同）。
