# f37 Homura-s-gun · W4 汇总（GL-0）

> 日期：2026-10-30
> 范围：W4 = H-08 星座折叠 → H-09 signal_api/views；前置 P2-4/P2-6/P2-7 口径。
> 状态：**W4 已闭合（CAUTION-PASS 级；P0=0、P1=0）**；G-HSG-W4 r4 终审通过；W5 未启动；F37 未闭合。

---

## 一、三段交接

### (1) 工程过程

1. GL-0 定 W4 P2 口径（root 单源 / from_leaves 活跃集 / signal 权限域）。
2. H-08 串行交付；GL-0 复核 131/131。
3. H-09 串行交付；GL-0 复核 119/119。
4. G-HSG-W4 首轮 CAUTION-PASS P0=0、P1=2；r2 复审 P1=3（新增 push 多原因、registry 模板）。
5. H-08/H-09 同 ID 修复；G-HSG-W4 r3→r4 复审通过，P0/P1=0。

### (2) 交接状态

- **W4 = 已闭合（CAUTION-PASS）**。
- **W5 = 未启动**。
- **F37 = 未闭合**。

### (3) 最终结果

- H-08：`core/fold.py`、`core/fold_epoch.py`；131/131、fold_replay 60/60、red_first 15/15。
- H-09：`signal_api/**`、`views/**`；119/119、push 4 边界、pull 5 视图、red_first 16/16。
- 变更档：`.trae/documents/20261030_模块13_星座折叠与信号API.md`。

---

## 二、task_id

| 叶 | task_id | 状态 |
|---|---|---|
| H-08 | `ses_e745bbb36ffeKWk5264hLagJRp` | 叶级 PASS；P1-1/P2-2/P2-4 已修 |
| H-09 | `ses_e74423ca4ffeXTtyWwKC0rcWHQ` | 叶级 PASS；P2-1/P2-3/P1-1/P1-2/P1-3 已修 |
| G-HSG-W4 | `ses_e742919aaffevgDuAyKXPAdVYK` | r2 CAUTION-PASS（P0=0、P1=3）→ 待 r3 |

---

## 三、W4 P2 口径

- **P2-6 root**：`anchor root` = 叶子 `(content_hash, generation, scope, status)` 的 Merkle 根；H-08/H-09 只复用 H-07a `MerkleDAG`，无第二根。
- **P2-7 from_leaves**：输入活跃叶子集（当前世代；旧世代 superseded/archived）；I6 仅在 S 应用；不传已折叠状态。
- **P2-4 signal 权限**：`check` 走 `check_with_evidence`；`quorum_ok` 绑定 capability/scope 域（读注册副本过滤）。

---

## 四、复核结果

- H-08 `run_h08.py` → **131/131 PASS**；fold==replay **60/60**；red_first **15/15**。
- H-09 `run_h09.py` → **119/119 PASS**（r2 后 **114/114**）；push 4 边界；pull 5 kind×depth；red_first **15/15**。
- 关键修复：
  - authority `none/system_auto/rule_engine` 的 closure/evidence → `authority:insufficient` critical，卡 attention，不落 OK；
  - registry 不可读 → `scope:registry_unavailable` critical + 专用模板；
  - push 多原因不抛异常（authority gate 优先，保留其他 critical）；
  - quorum 域过滤读注册副本，伪造/跨域拒绝；
  - views 包/扁平双模式导入。
- 键数字：h08 131/131、h09 119/119、fold 60/60、push 4、pull 15、red 15+16。

---

## 五、未闭合项 / 下一步

- **W4 已闭合**：G-HSG-W4 r4 P0=0、P1=0；W5 未启动。
- P2 残余（不阻断叶级，随 W5/H-11/H-12 处置）：H-07 P2-2/P2-15/P2-16；四层工具残余；spec §6.3 工具通道形态；C-HSG-16 live 边界归 H-11。
- **W5 不启动**；H-10 建议在 W4 闭合后启动（H-10 直接消费 push 卡，需 P1 清零）。
- 边界：未写 `public/`、`.anchors/`、共享核/桥/b7；未跑 live；未提交 git。
