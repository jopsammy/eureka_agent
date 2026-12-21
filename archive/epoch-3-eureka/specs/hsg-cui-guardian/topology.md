# hsg-cui-guardian · 结构面（topology.md）

## 〇、单元定义
把 HSG/CUI 从「实例内线程看护」重构为「共享 detached 守护 + ward」；一个通用引擎承载随核/无孤儿/单实例，两个薄适配器分别承载 HSG/CUI 语义。

## 一、工作图总览
- **根**：hsg-cui-guardian
- **分支（闭包单元）**：WP1 配置单点 / WP2 通用守护引擎 / WP3 两个 ward 适配 / WP4 start_dev+桥集成 / WP5 测试与证据
- **当前工作包层**：5 个

```mermaid
flowchart TD
  ROOT["hsg-cui-guardian"]
  WP1["WP1 guardian_config"]
  WP2["WP2 u0_aux_guardian 引擎"]
  H["WP3-HSG u0_hsg_standalone"]
  C["WP3-CUI u0_cui_standalone"]
  WP4["WP4 start_dev + 桥集成"]
  WP5["WP5 测试/证据"]
  ROOT --> WP1 --> WP2
  WP2 --> H
  WP2 --> C
  H --> WP4
  C --> WP4
  WP2 --> WP5
  H --> WP5
  C --> WP5
  WP4 --> WP5
```

拟委派树：
```
根：hsg-cui-guardian（中层 group lead）
 ├─ WP1+WP2（引擎，主控亲自；组级契约冻结源）
 ├─ 叶 HSG（u0_hsg_standalone + 单测）   [P]
 ├─ 叶 CUI（u0_cui_standalone + 单测）   [P]
 ├─ WP4 集成（主控亲自；共享写面 start_dev）
 └─ WP5 测试收口（主控亲自，整合）
```

## 二、从交付物反推拆点
- D1 引擎 → WP2；D2 HSG → WP3-HSG；D3 CUI → WP3-CUI；D4 集成 → WP4；D5 证据 → WP5。
- 冲突面：WP2 是两个叶的共享基线（必须先冻结）；WP3-HSG/CUI 写面不相交（两个独立文件+测试）；WP4 与 WP2/叶共享 `modules/模块0_核适配层` 目录但文件不相交（调度边）。

## 三、点级矩阵（六列）
| 点 | 写面 | 装置 | 依赖 | 验证批次 | 上下文 | 独立闭合判据 |
|---|---|---|---|---|---|---|
| WP1 | `guardian_config.py` | 无 | 无 | VB-1 | 可隔离 | 新增 `HSG_GUARD_PATHS/CUI_GUARD_PATHS/cui_data_dir/aux_thresholds` 且 `import guardian_config` 通过 |
| WP2 | `u0_aux_guardian.py` + `test_u0_aux_guardian.py` | fake clock/spawn | WP1 | VB-2 | 可隔离 | FC1–FC5 单测全绿 + 红先证 |
| WP3-HSG | `u0_hsg_standalone.py` + test | fake health | WP2 | VB-3 | 可隔离 | FC6 单测全绿 + 红先证 |
| WP3-CUI | `u0_cui_standalone.py` + test | fake status | WP2 | VB-3 | 可隔离 | FC7 单测全绿 + 红先证 |
| WP4 | `start_dev.py`、`u0_gb2_endpoints.py`、`u0_bridge_standalone.py`、`serve.py`、`u0_cui_producer.py` | 静态断言 + 隔离 | WP2/3 | VB-4 | 可隔离 | FC8/FC9 断言通过；旧函数保留 |
| WP5 | 证据 | pytest | 全部 | VB-5 | 整合 | FC10 两跑记录 |

## 四、冲突图
| 关系 | 点对 | 边型 | 处理 |
|---|---|---|---|
| 共享基线 | WP2 → WP3-HSG/CUI | 严格依赖 | 先冻结引擎接口再派叶 |
| 共享目录文件不相交 | WP3-HSG ↔ WP3-CUI | 调度边 | 文件级隔离，可并行 |
| 共享写面 | WP4 ↔ WP3 | 调度边 | WP4 在叶产出后集成 |
| 共享装置 | WP5 ↔ 全部 | 调度边 | 收口由主控串行 |

## 五、最大独立集
- {WP3-HSG, WP3-CUI} 可并行（文件不相交、依赖同一已冻结引擎）。

## 六、调度设计
1. 主控先写 WP1+WP2（冻结引擎接口）。
2. [P] 派 HSG/CUI 两叶（各自 launcher + 单测），逐字带强制召回块。
3. 主控集成 WP4，整合叶产出，跑 WP5。

## 七、逐点 brief（叶契约摘要）
- 叶 HSG：spawn `ui/serve.py --port <hsg_port> --bridge-url <resolved> --parent-pid <guard>`；健康 `/api/summary`；adopt 校验桥口；port 单点 guardian_config；单测覆盖 FC6。
- 叶 CUI：spawn `u0_cui_producer --bridge-url --workspace --data-dir <shared> --stop-file --parent-pid <guard>`；健康=进程活+`f1_status.json` 新鲜度；单测覆盖 FC7。

## 八、回退
- 引擎接口冻结后若叶不兼容 → 回退到 WP2 检查点，重派叶。
- start_dev 集成失败 → `EUREKA_HSG_LEGACY_SPAWN=1` / `EUREKA_CUI_LEGACY_SPAWN=1`。

## 九、证据落点
- 单测：`modules/模块0_核适配层/test_u0_*.py`；两跑记录：`.eureka/specs/hsg-cui-guardian/note.md`。
