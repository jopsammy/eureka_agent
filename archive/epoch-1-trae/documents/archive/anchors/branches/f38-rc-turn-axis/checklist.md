# f38-rc-turn-axis · checklist（证据面）

> 闭合判据 → 独立证据映射；硬闸门；盲审；停手条件。

---

## 一、G0–G5 证据映射

| Gate | 判据（可机判） | 独立证据 | 状态 |
|---|---|---|---|
| **G0** | 回合/边界/五时点/d/arms/特征/样本/止损冻结；冻结时间 + SHA256 | `RC_PREREG.md` + `RC_PREREG.freeze.json` + `AMENDMENT-01` | **PASS** |
| **G1** | 离线 vs 真实侧特征：tools/checkpoint/事件类型；KS/卡方/分箱阈值预注册 | `RC_ALIGN.md` + `align/RC_ALIGN.json` + 特征 JSONL | **未闭合**（model-conditional；tools KS p=1.6e-146、checkpoint p≈0；ESS=40.8；turn/write/bash NOT_ALIGNABLE） |
| **G2** | `p_turn`、`p_cap` 有 CI；边界发生≠捕获；partial/undecidable 计入分母或显式降级 | `offline/rig/rig_measurements.json` + `RC_OFFLINE.json` + `RC_E2E.json` + F40 | **PASS**（p_turn 0.875 [0.875,0.8892]；p_cap 均值 0.931；E 分母含 not-run/partial） |
| **G3** | d=10 A0 点估计与 Wilson 下界 ≥0.90；给 A0/A1/A2 | `RC_OFFLINE.json` + `RC_REPORT.md` | **model-conditional pass**（A0 0.9558 [0.9392,0.9653]；A1 0.9613；A2 0.9601；G1 未闭合→非真实九成） |
| **G4** | d=1/2/5/30 曲线 + CI（不强制九成） | `RC_OFFLINE.json` + `RC_REPORT.md` | **已报告**（d=1 A0 0.8376/A1 0.9507/A2 0.9041；d=2 0.9395/0.9594/0.9535；d=5 0.9539/0.9613/0.9601） |
| **G5** | 1/2/10 回合回滚感知安全；无真实人类 → `未验证` | `RC_HUMAN.md` + `human/RC_HUMAN.json` | **未验证（NOT_RUN）** |

---

## 二、硬闸门（任一不成立即不得宣称对应结论）

1. 所有正式执行均经 F40 适配器，且证据九件套齐（`result/time_wall/preflight/cmd/stdout/stderr/progress/resources/orphans`）。
2. 代码级墙：case ≤120s、whole ≤300s、step/stall ≤30s；无墙/超墙 = P0，停手。
3. 离线样本 ≥200/臂/档；d=10 与 d=1/2/5/30 分列。
4. `C_d` 必须按 `A_d × B_d` 报，禁止用 `p_turn` 冒充。
5. 共同失效必须测：相邻边界损坏、污染后再 checkpoint、延迟发现；不得假设独立。
6. 七/七只写“场景通过”，不得写“九成”。
7. 人因未触达真实人类 → `NOT_RUN/未验证`，不得伪造。
8. 不碰共享面 8770/23336/23333/4096。
9. 不改算法/产品代码；写面仅 spec/报告/证据/变更档。
10. 每个 claim 必须回链到数字 + CI + 证据路径。

---

## 三、红先证 / 器械自检（证据轮必填）

- 任何新增判据（CI 计算、安全点判定、对齐阈值）必须先证明**能红**（反事实断言失败），再证明**能绿**。
- 器械自检：观测动作确实发生（rig 实际创建 checkpoint / 注入确实改变状态 / 特征文件非空且行数匹配）。
- 自检不成立 → 该案 `UNDECIDABLE`，不得报产品红/绿。

---

## 四、停手条件

- `p_turn < 0.70` → 停在“捕获/边界缺陷”结论，不加投机点。
- 特征不齐且无法重加权 → 停外推，标 `model-conditional`。
- 共同失效下 d=10 不稳定（CI 跨 0.90 且宽） → `UNDECIDABLE`。
- 资源不足 / 预算到 / 共享面风险 → 停，报 `当前不可判定`。
- 任何叶超墙或证据缺失 → 停该叶，回退重派，不静默补写。

---

## 五、盲审点

- H 人因数据由人类侧提供；GL 不得代填。
- 关键数字（C_d、CI、p_turn/p_cap/p_rb）由 GL 从 JSON 独立复算一遍，与叶报告交叉核对；不一致以 JSON + 复算为准并登记。

---

## 六、执行结果与独立复算（GL）

- 所有正式执行经 F40：
  - O-rig：`offline/rig/f40/20261119T100929Z_baseline30` 等 6 案 PASS。
  - O-sim：`offline/sim/f40/20261119T103627Z_arms` 3/3 PASS；`.../20261119T103944Z_merge_fix` PASS。
  - O-sim 敏感性：`offline/sim/f40/20261119T110514Z_sens` 2/2 PASS；`.../20261119T110533Z_sens_merge` PASS。
  - E：`e2e/f40/20261119T_e2e_final` 10/10 PASS；merge PASS。
  - A：`align/f40/align_final` PASS。
- 独立复算（F40 case `gl-audit` PASS）：`C_d = A_d × B_d`，全 15 格 `max|A×B−C| = 0`；E 场景通过 10/10；A 的 tools KS/中位数比与 `RC_ALIGN.json` 一致（D=0.7144、比 0.4286）；mirror/freeze 哈希一致。证据：`test_reports/f38/rc_20261119/gl_audit/{GL_AUDIT.json,f40/gl_audit/}`。
- 证据九件套齐；无 orphan；无共享端口触碰。
- **未闭合项**：G1 特征对齐；G5 人因；E 生产会话轨迹；A2 d=1 稳健性；共同失效联合加压。

