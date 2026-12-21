# hsg-cui-guardian · 执行面（tasks.md）

## 〇、状态标记约定
- 三值：`已闭合` / `未闭合` / `当前不可判定`；批次：`未开始` / `进行中` / `阻塞` / `已完成`。

## 一、任务总览
| 波次 | [P]组 | 成员 | 装置/约束 |
|---|---|---|---|
| A | A | WP1 配置、WP2 引擎 | 主控亲自；先文档后代码 |
| B | B1 | 叶 HSG、叶 CUI | 两文件不相交，可并行；共用冻结引擎 |
| C | C | WP4 集成 | start_dev 串行 |
| D | D | WP5 测试证据 | 收口；fake/临时目录，不触共享面 |

分配核对：A=2 + B=2 + C=1 + D=1 = 6（与 topology 五工作包 + 证据对应）。

## 二、工作包任务清单
### 波次 A
- [ ] **WP1**：guardian_config 增补。判据 FC5/FC8/FC9。回退：删除新增键。
- [ ] **WP2**：u0_aux_guardian 引擎 + test。判据 FC1–FC5。回退：WP1 检查点。

### 波次 B
- [ ] **WP3-HSG**：u0_hsg_standalone + test。依赖 WP2。判据 FC6。回退：重派叶。
- [ ] **WP3-CUI**：u0_cui_standalone + test。依赖 WP2。判据 FC7。回退：重派叶。

### 波次 C
- [ ] **WP4**：start_dev + 桥/CUI env 对齐 + 两 ward parent-pid。判据 FC8/FC9。回退：legacy 开关。

### 波次 D
- [ ] **WP5**：pytest 全跑 + 红先证两跑 + 证据。判据 FC10。

## 三、[P] 并行合法性依据
| 组 | 依据 |
|---|---|
| B1 | HSG/CUI 写面为两个独立 launcher 与两个独立测试文件，不相交；依赖同一已冻结引擎接口；无内部严格依赖。 |

## 四、逐次委派台账
| 阶段标签 | [P]组 | subagent_type | 任务包内容 | 上下文隔离 brief | 预期产物 | 第二落点 | 失败回退点 | actual agent id | 状态 |
|---|---|---|---|---|---|---|---|---|---|
| WP1+WP2 | — | 主线程内联 | 配置+引擎 | topology §七 | `guardian_config.py`、`u0_aux_guardian.py`、`test_u0_aux_guardian.py` | note.md | WP1 | 主线程（非 subagent） | 已完成 |
| WP3-HSG | B1 | general | HSG launcher+test | topology §七 | `u0_hsg_standalone.py`、`test_u0_hsg_standalone.py` | note.md | WP2 | ses_dbed46a96ffeESF3wzJ4vJWFop | 已完成 |
| WP3-CUI | B1 | general | CUI launcher+test | topology §七 | `u0_cui_standalone.py`、`test_u0_cui_standalone.py` | note.md | WP2 | ses_dbed406fdffe2wyq1D2v5cPyQJ | 已完成 |
| WP4 | — | 主线程内联 | 集成 | topology §七 | `start_dev.py` 等 | note.md | WP2 | 主线程（非 subagent） | 已完成 |
| WP5 | — | 主线程内联 | 测试证据 | topology §七 | 两跑记录 | note.md | WP4 | 主线程（非 subagent） | 已完成 |

## 五、任务依赖
- 外部：无（人类设计已拍板）。
- 内部严格：WP1 → WP2 → {WP3-HSG, WP3-CUI} → WP4 → WP5。
- [V]：V1（已过）、V2（交付前）。

## 六、双通道测试计划
| 工作包 | 通道 A（机械化） | 通道 B（活测） | 证据落点 |
|---|---|---|---|
| WP2 | fake 单测 + 红先证两跑 | 真实 detached 守护冒烟（隔离端口/临时目录，可选窗口） | `test_u0_aux_guardian.py` |
| WP3-HSG/CUI | fake 单测 + 红先证两跑 | 提示词/命令驱动 + 进程/健康机判（隔离端口，绝不打共享面） | 各自 test |
| WP4 | 静态断言 + 旧测回归 | 集成冒烟（隔离） | test_reports |

红线：器械自检成立才判 PASS；红先证两跑；两通道全绿才进人类活测。

## 七、追加批
| 批次 | 内容 | 前置点 | 产物/证据 |
|---|---|---|---|
| 追加1 | 已运行共享桥 env 收敛 | WP4 | accepted residual（需协同重启桥） |

## 八、交接（三段）
- (1) 工程过程：读现状 → 写变更档/四锚 → WP1 配置 → WP2 引擎 → 派两眼 → WP4 集成 → WP5 测试。
- (2) 交接状态：进行中；三值=未闭合。
- (3) 最终结果：待 WP5 填写。
