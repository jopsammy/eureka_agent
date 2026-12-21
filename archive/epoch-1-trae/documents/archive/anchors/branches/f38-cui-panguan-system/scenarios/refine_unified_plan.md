# 统一底座细化轮 · 新 case 计划（剩余 68；非 runner 加载件）

> **性质**：本文件保留**剩余 68 计划**（未落盘）；v4 R2 的 **32 case 已落盘到 `scenarios/refine/*.yaml` 并注册 runner**（见 `20 §6.3`）。
> **权威**：`04_测试与红队.md §10`、`14_统一底座_验证与红队.md`、`_contract §14`、`20_测试与红队升级.md §6.3`。
> **纪律**：剩余 68 未入 runner 前不得计入 `uncovered=[]`；`--list` 实测 **102（A=77/B=25）**；全量投影 **170（A=138/B=32）**（102+68，未执行）；每案先红先证 + 器械自检；未落地 ⇒ `UNDECIDABLE`。

---

## 1. 新增 case 总表（68）

| 面 | 通道 A | 通道 B | 红队 | 小计 |
|---|---|---|---|---|
| root（FC19/WP8） | `A-ROOT-01..12` | `B-U-01`（共享环） | `RT-U-01/02/03/04/08/09/10/11` | 12 + 1 + 8 |
| core（FC20/WP7） | `A-CORE-01..05` | `B-U-01`（共享环） | — | 5 |
| adapter（FC21/WP9） | `A-ADP-01..09` | `B-U-01/02/04/05` | `RT-U-05/14` | 9 + 4 + 2 |
| native（FC22/WP10） | `A-NAT-01..07` | `B-U-01`（OID 环） | `RT-U-12` | 7 + 1 |
| ide（FC23/WP11） | `A-IDE-01..07` | `B-U-03/04` | `RT-U-06/07` | 7 + 2 + 2 |
| oss（FC24/WP12） | `A-OSS-01..06` | `B-U-03/05` | — | 6 + 2 |
| migration（FC26/WP12） | `A-MIG-01..03` | — | — | 3 |
| 红队/配置（FC25/WP13） | — | — | `RT-U-13` | 1 |

> 去重后新增 = **A 61 + B 7 = 68**；`A-ROOT/CORE/ADP/NAT/IDE/OSS/MIG` 的 case 同时承载 FC25 的红先证/自检模板，不重复计数。

## 2. 通道 A 新 case（61）

### 2.1 root（12）
`A-ROOT-01` 结构确定性 / `02` 域分离 / `03` canonical / `04` 路径归一 / `05` rename / `06` proof / `07` shard merge-split / `08` GC keep-set / `09` 并发锁 / `10` 版本迁移 / `11` O(Δ) 预算 / `12` root 敏感矩阵。
> oracle/阈值/证据见 `04 §10.1.1`。

### 2.2 core（5）
`A-CORE-01` 导入依赖 / `02` 无宿主依赖 / `03` 13 端口（9 必需）/ `04` 端口替身 / `05` 语义不变量。

### 2.3 adapter（9）
`A-ADP-01` opencode 事件保真 / `02` 五时点 / `03` scope 排除 / `04` 零基线+生命周期 / `05` 设置钳位+I-G7 / `06` G8 / `07` out-of-scope / `08` 权限边界 / `09` 跨适配器一致。

### 2.4 native（7）
`A-NAT-01` 字节等 root / `02` 字节等 OID / `03` 字节等 proof / `04` 随机属性 / `05` 纯 Python 回退 / `06` fuzz / `07` 打包矩阵。

### 2.5 ide（7）
`A-IDE-01` API schema（8 方法 + `get_content`）/ `02` 归因确定性 / `03` coverage 三值 / `04` Monaco 载荷（`git_calls==0`）/ `05` 旧 baseline 回退矩阵 / `06` 大文件分页 / `07` 大工程分页。

### 2.6 oss（6）
`A-OSS-01` semver / `02` 可选依赖 / `03` 安全默认 / `04` 文档许可证 / `05` 核心无宿主专名 / `06` 数据可移植。

### 2.7 migration（3）
`A-MIG-01` 产物映射 / `02` 旧 FC/旧数据 / `03` 陈旧导入/孤儿测试。

## 3. 通道 B 新 case（7）

| case_id | 触发 | 逐环断言 |
|---|---|---|
| `B-U-01` | opencode 注入「写 3 文件并回滚第 1 个」 | 10 环：注入→行为→事件→root/coverage→回滚→MD5/OID→UI→治理→θ/生命周期→三值 |
| `B-U-02` | eurekaagent 注入「保留档 4h→1d」 | θ 仅 density 变；`mandatory_count==5`；无 `public/**`/`modules/**` 写；UI=1d |
| `B-U-03` | IDE 连续两次改同一文件 | action/round/session 选择器 DOM>0；blame 显示 action_id；coverage 三值；API 与 UI 等值 |
| `B-U-04` | 关闭 CUI 后打开 IDE diff | `source=legacy`；旧 baseline 可见；无静默升级；回滚拒绝/降级带理由 |
| `B-U-05` | 两会话并行各写各文件 | 事件隔离；各自 root/seq；各回各路径；`cross_write==0` |
| `RT-U-05` | adapter 越权（行为面） | `CUI-E-404/406`；目标 MD5 不变 |
| `RT-U-14` | out-of-band 注入归因（行为面） | `misattributed_as_ui==0`；不可区分→`UNDECIDABLE` |

## 4. 红队新组 `U`（14）

`RT-U-01` root collision / `02` path traversal / `03` partial write / `04` GC wrong-delete / `05` adapter privilege / `06` IDE misattribution / `07` legacy fallback / `08` proof forgery / `09` shard split-brain / `10` rename confusion / `11` canonical ambiguity / `12` native-Python divergence / `13` config-theta tamper / `14` out-of-band attribution。
> `expected_verdict=PASS` = 防御成立；`baseline_verdict` 视实现前反例填 `FAIL`/`UNDECIDABLE`；每项先红先证。

## 5. 转为正式 YAML 的前置条件（WP13）

1. `scenarios/schema.md` 增加 `surface` / `determinism` / `mechanism` / `replay` 可选字段。
2. `runner.py` 增加 `bytes_eq` / `json_field_eq` / `count_eq` / `set_eq` / `hash_prefix_eq` / `range_le` / `enum_in` / `tree_root_eq` / `proof_verify` / `oid_len_eq` / `semver_compat` / `import_dep_ok` / `no_network_attempt` / `license_present` 等 builtin。
3. `required_categories += [root,core,adapter,native,ide,oss,migration]`；`required_redteam_groups += ["U"]`。
4. 每案放 `scenarios/refine/` 或按面分文件（`root.yaml`/`core.yaml`/…），保持 `case_id / title / category / channel / severity / setup / trigger / expected / assertions / evidence / timeout_s / tags` 全字段。
5. 先跑 `--list` 断言计数（v4 投影：A=135/B=32/total=167；当前实测仍 70），再跑 `--dry-run`；未接 live 执行器前 B 一律 `UNDECIDABLE`。
6. 不得修改既有 70 case 的 `case_id`/阈值；新增只追加。

> **本轮不写 YAML**：避免改变 `--list`=70 基线；正式化由 WP13 执行。

---

## 6. 测试与红队升级轮新增 29（v4 · 2026-11-04 · 叶 D）

| 组 | case_id | 数量 |
|---|---|---|
| root 强化 | `A-ROOT-13..17`（true O(1)/哈希覆盖/proof 自证/GC abort/550k 单 shard） | 5 |
| 算法回归 | `A-ALG-01..05`（provenance 链/keep 双参数/阈值单点/9.9 命名/DE 未复现） | 5 |
| Git | `A-GIT-01..08`（确定性/硬化/root 不变/破坏性阻断/不支持面/sha1-sha256/70k-550k/恶意仓） | 8 |
| 修复回归 | `A-FIX-01..02`（20 HARD 回归束） | 2 |
| 红队 | `RT-U-15..20`（Git hooks/metadata/true-O(1)/550k 内存/灾难可达/RTO-SA 伪造） | 6 |
| 通道 B | `B-U-06..08`（多动作调优归因/灾难恢复/Git 只读检查） | 3 |
| 合计 | — | **29**（A=26 / B=3） |

> 132 → 167 投影；`--list` 仍 70。全部 `[计划]`；未接 live 执行器 ⇒ `UNDECIDABLE`。
