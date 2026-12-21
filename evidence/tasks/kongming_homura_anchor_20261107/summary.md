# kongming 去 T1 / Homura 固定 / 锚点定位统一：静态审计

日期：2026-11-07

## 1. X4 三副本

| 副本 | T1 | Homura | GN-004 |
|---|---|---|---|
| eureka `.eureka` | 0 | 14 | 31 |
| eureka `.opencode` | 0 | 14 | 31 |
| native `.opencode` | 0 | 14 | 31 |

- 三副本 `SKILL.md` SHA256 一致：`93fd6e9386a45a8a...`。
- 参考文件统一为：`四锚规范.md` / `拆点与拓扑.md` / `生命周期与装配.md` / `自检视图.md`；旧 `T1自检视图.md` 已移除。
- X4 主流程含：`GN-004 独立审查` → `人类 [V]` → `点名 Homura 固定` → `进入执行`；固定完成前不得进入执行。

## 2. G3 审查仪器

- 三副本 `SKILL.md` SHA256 一致：`cb2537ad9003a423...`。
- 三副本均指向 X4 的「GN-004 审查前自检视图」；旧 `T1自检视图` 引用 = 0（历史 documents 除外）。
- G3 内部保留 T1 作为审查仪器内部类型；X4 不再暴露 T1。

## 3. 旧名 / 旧目录

- eureka `.eureka` / `.opencode` / native / 机械化 active 面旧名 exact-hit = 0（HISTORY / documents 历史保留不计）。
- native 旧目录 `kongming-spec-forge` / `gn004-eurekaspec-review` 已不存在。
- 机械化仓无 X4/G3 副本：本次按 no-op 记录，只同步 rules-1 锚点口径；不凭空新建产品 skill。

## 4. 锚点定位矩阵

统一口径：

- **草案**：`.eureka/specs/<task>/`（X4 J8 写区；规划执行者写）。
- **固定权威**：`.eureka/.anchors/specs/<task>/`（GN-004 + 人类 `[V]` 后，点名 Homura 固定；固定后以此为准）。
- **运行状态**：`.eureka/.anchors/state/`（Homura 唯一写域）。
- **其他锚点草稿**：`.eureka/.anchors/.anchor-drafts/`（规划四锚草案不进此区）。

已同步：

- `rules-0`：执行前必读标 draft / fixed；second location 保留 fixed。
- `rules-1`（eureka `.eureka` / `.opencode` / native / 机械化）：重入读四锚标 draft / fixed；J8 标草案 + Homura 固定；T1 清零。
- `rules-2`：四锚草案走 `.eureka/specs`（J8 例外），批准后点名 Homura 固定；产品落位矩阵写明。
- `rules-5`：`.anchors/specs` = fixed；`.eureka/specs` = draft；`.anchor-drafts` = 其他草稿；Homura 固定。
- `.eureka/.anchors/README.md`：specs = fixed；draft 指回 `.eureka/specs`；`.anchor-drafts` 排除四锚草案。
- `G2-homura-agentsmd-forge`：四锚指针段标 draft → fixed；三查清单同步。
- `X4` 四锚规范 / 生命周期 / 自检视图：草案 / 固定 / Homura 固定完成门同步。
- `eureka-migration` 对标物映射：`.eureka/specs` 标 draft + fixed。
- `.eureka/specs/_template` 三处审查记录字段：T1 → GN-004。
- `.eureka/README.md`：G3 标 GN-004；specs draft / fixed 说明。
- 注：`X4` 内部仍存在若干**非权威指针**只写 `.eureka/specs`（模板/产物指针）；其语义由 J8 与固定门约束，不构成双源。锚点路径证据只对 `rules/skills` 的权威口径声明「已标注」，不声称每个指针都带角色词。

## 5. 证据

- `static_audit.json`：逐文件 SHA256、T1/Homura/GN-004 计数、旧名扫描、锚点路径计数。
- `generate_static_audit.py`：生成脚本；计数口径 = 原始子串计数（`T1` / `Homura` / `GN-004` / `.eureka/specs` / `.eureka/.anchors/specs`）；旧名 = 词边界 regex，排除 `X4-` / `G3-` 前缀。
- 变更档：
  - `.trae/documents/20261107_模块0_kongming去T1与锚点固定口径统一.md`
  - `.eureka/documents/20261107_模块0_kongming去T1与锚点固定口径统一.md`
  - native `.trae/documents/20261107_模块0_kongming同步.md`
  - 机械化 `.trae/documents/20261107_模块0_锚点口径同步.md`

## 6. 未闭合 / 残余

- G3 内部 T1 术语保留（审查仪器内部），X4 不暴露。
- 机械化仓无 X4/G3，本次 no-op；若要求四仓都落产品 skill，需另行授权新增。
- 未做真实运行时冒烟；本次为静态口径与文本验证。
- 无改前快照 / 无 git 提交；`EC-1 = 当前不可判定`。
- GN-004 复核：CAUTION-PASS（HARD=0 / SOFT=5 → 终审剩余 1 项登记缺口已补）；可执行项已就地修复（related_files、三份 GN-004 §6.1、L1 门、静态生成脚本、模板/README/HISTORY、AGENTS §4.1.1 例外补登、HISTORY 更正、ANCHORSHISTORY §二）。
- 人类裁定残余：机械化仓 no-op 接受度；是否要求四仓都新增 X4/G3。
