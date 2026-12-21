# f27 · 器械自检（Design 补齐批 · 2026-11-02）

> **纪律**：`AGENTS.md §4.13` 器械自检——「红/绿」只有在「观测动作确实发生」的前提下才等于被测对象的红/绿。本文件提交本次**观测动作发生性证据**。
> **范围**：静态锚点扫描 + 判据级合成帧；**无 live DOM**（未起实例），故产品运行态 = 当前不可判定。

---

## 一、观测动作是否真的发生

| 项 | 证据 | 判定 |
|---|---|---|
| 源码扫描 | `run_probe.py` 实扫 **1744 个** `.ts/.tsx`、**12,776,188 bytes**，得到 **173** 个唯一 `data-r9-*` / `data-cluster-*` token | 发生 |
| 文件面 | `modules/模块12_集群树可视化/src` + `cherry-studio-v1.9/src/renderer/src`（排除 `__tests__` / `*.test.*`） | 发生 |
| 脚本退出码 | `rc=0`；`results total=40 red=19 green=21 ok=40 failed=0`（唯一权威值） | 发生 |
| 负向对照 | `STATIC-RED-01/02/03/05` 实际抛 `AssertionError`（旧锚点生产 0；注入反向对照命中） | 判据能红 |
| 正向对照 | `STATIC-GREEN-01..07` 全通过（新锚点生产 >0） | 判据能绿 |
| 帧判据 | 11 个 `FRAME-RED-*` 全抛 `AssertionError`（`FRAME-RED-08` 抛 `Undecidable`，属采样不足的合法第三值）；10 个 `FRAME-GREEN-*` 全通过 | 算法非恒真 |
| 锚点表对账 | `verify_selfcheck.py` → `MATCH 27/27` | 表与 `probe_output.json` 可机械复算 |

> **不是零锚点假红**：所有正向判据依赖的 token 生产命中 >0（§二）；负向判据依赖的 token 生产命中 =0（§三）。

---

## 二、关键锚点命中数（生产 / JSX / 测试）

> 复算：`probe_output.json.anchors`（精确 token；`prod_jsx` 排除注释行）。

| 锚点 | 生产 | 生产 JSX | 测试 | 用途 |
|---|---:|---:|---:|---|
| `data-r9-ghost` | 4 | 2 | 21 | ghost 计数/身份 |
| `data-r9-ghost-visibility` | 3 | 1 | 5 | visible/removing |
| `data-r9-ghost-removal` | 1 | 1 | 0 | cancelled/timeout 原因 |
| `data-r9-intent-key` | 2 | 1 | 3 | per-intent 配对 |
| `data-r9-intent-child-kernel` | 1 | 1 | 0 | kernel id |
| `data-r9-pending-intents` | 1 | 1 | 2 | 常驻 pending |
| `data-cluster-node` | 13 | 12 | 163 | 真实节点宿主 |
| `data-r9-session-id` | 1 | 1 | 6 | 真实节点 id |
| `data-cluster-solver` | 1 | 1 | 0 | 根标记 |
| `data-cluster-state` | 2 | 2 | 13 | 九态 |
| `data-cluster-bucket` | 15 | 15 | 19 | 六桶 |
| `data-cluster-terminated` | 2 | 2 | 1 | 终止标记 |
| `data-cluster-stat-total` | 1 | 1 | 5 | 总数 |
| `data-cluster-stat-running` | 1 | 1 | 6 | running 桶 |
| `data-cluster-stat-terminated` | 1 | 1 | 5 | terminated 桶 |
| `data-cluster-stat-preparing` | 1 | 1 | 4 | 接入中（仅 pending>0） |
| `data-r9-root-phase` | 2 | 2 | 4 | 面板/触发器相位（**双宿主**） |
| `data-r9-entry-chip` | 2 | 1 | 1 | 入口 chip |
| `data-r9-entry-phase` | 2 | 1 | 9 | 入口相位（主判断器） |
| `data-r9-instance-id` | 2 | 1 | 10 | 复用实例 id |
| `data-r9-usage-count` | 2 | 1 | 8 | 使用次数 |
| `data-r9-usage-badge` | 2 | 1 | 10 | ×N 徽标 |
| `data-cluster-scene` | 5 | 5 | 2 | current/archive |
| `data-cluster-replay` | 1 | 1 | 10 | 回放模式（**精确 token**；`data-cluster-replay-active` 是另一个 token，不计入本行） |
| `data-cluster-action-error` | 1 | 1 | 0 | 错误动作代理 |
| `data-cluster-panel-root` | 3 | 2 | 17 | 面板存活代理（含 ReviewDrawer 引用） |
| `data-cluster-message-input` | 3 | **0** | 11 | 已退役；JSX 必须 0 |

> 上表由 `verify_selfcheck.py` 对 `probe_output.json.anchors` 逐行机械对账（输出 `MATCH 27/27`）；**任何行数漂移即对账失败**。表内计数口径 = `run_probe.py` 的精确 token 命中行数（非子串）；`prod_jsx` 排除注释行。

---

## 三、未实现锚点（负向对照）

| 锚点 | 生产 | 测试 | 证据 |
|---|---:|---:|---|
| `data-r9-node-kind` | **0** | 1（负向断言 `intentGhosts.r9.test.ts:393`） | `STATIC-RED-01` 抛 `AssertionError` |
| `data-r9-turn-visibility` | **0** | 0 | `STATIC-RED-02` 抛 `AssertionError` |
| `data-r9-error-boundary` | **0** | 0 | `STATIC-RED-03` 抛 `AssertionError` |
| `REAL_FADE_IN` / `realFadeIn` / `fadeIn` | **0** | 0 | 由源码 grep 复核；S2-C15 改 CSS 计算值 |

---

## 四、观测类型与器械假红/假绿防线

| 观测类型 | 本次是否发生 | 假红/假绿防线 |
|---|---|---|
| DOM 类 | **否（无 live）** | 若下一批执行：每案先报目标锚点 `querySelector` 命中数 >0；命中 0 判「当前不可判定」而非产品红 |
| reload 类 | **否（无 live）** | 若执行：须同时验 `timeOrigin` 变化 + `nav_type=reload`（`D-3a'` 教训） |
| 注入类 | **否（无 live）** | 若执行：注入内容须在核侧可检索 |
| 进程类 | **否（未起实例）** | 若执行：目标 PID/端口 owner 与预期一致，IPv4/IPv6 全 owner 去重 |
| 静态类 | **是** | 扫描文件数/字节数 + 逐锚点命中数；负向对照证明能红；`STATIC-RED-05` 注入旧锚点→捕获（反向对照，证明扫描器非盲） |
| 合成帧类 | **是** | 11 组 RED（含 `FRAME-RED-08` 采样不足 → `Undecidable` 第三值）+ 10 组 GREEN；用例输入/期望固定可复算 |

---

## 五、实例与资源（本轮未起）

| 项 | 值 |
|---|---|
| 是否起 offset 24 | **否** |
| free 前（2026-11-02 开工） | **6,196,112 KB** = 6,050.9 MiB = **5.91 GiB** = 6.34 GB（十进制） |
| free 后（收尾） | **9,109,128 KB** = 8,895.6 MiB = **8.69 GiB** = 9.33 GB（十进制；未起实例，系统自然波动） |
| free 复审批收尾（2026-11-02 实测） | **8,717,696 KB** = 8,513.4 MiB = **8.31 GiB** = 8.93 GB（十进制；仍未起实例） |
| 共享核 4096 | **未连、未重启、未杀**（owner 34132，只读事实） |
| 共享桥 8770 | **未连、未重启、未杀** |
| baseline 9333 | **未连** |
| `OFFSET_REGISTRY.md` | **未写**（未领用实例，不需要 §15.7 append） |

> **单位口径（P0-4 修正）**：`Get-CimInstance Win32_OperatingSystem` 的 `FreePhysicalMemory` 单位是 **KB（KiB）**。上表同时给出 KiB / MiB / GiB / GB（十进制），避免 GiB/GB 混用。
> **资源门未用于起实例，仅作记录**：本批纯离线，未 spawn 任何实例；因此不依赖 6144MB 门判定。按 MiB 口径 6,050.9 MiB < 6,144 MiB（门未达）；按十进制 GB 口径 6.34 GB > 6.144 GB（门刚过）——规则未明确 MB 的进制，本批不据此宣称通过或失败。

---

## 六、产品代码零改动（hash 锁定）

| 文件 | SHA256（2026-11-02 收尾） |
|---|---|
| `modules/模块12_集群树可视化/src/view/ClusterIntentGhost.tsx` | `33b0d1b8d5e132f9ab98d7b81943d8aed7f82924da83351584b2eed940b10b0d` |
| `modules/模块12_集群树可视化/src/view/intentGhosts.ts` | `16bbea012bc6ffec2b7cf6c04d5ca01d2b95d3d8240ed7c2e93c260eab929ae4` |
| `modules/模块12_集群树可视化/src/view/ClusterTreeCanvas.tsx` | `a06182c82f94cc452af35c58cbaade08f6e22a4fbb6bb71589f6d156ca8185a0` |
| `modules/模块12_集群树可视化/src/view/ClusterTreePanel.tsx` | `5009ceee195faa6d107907d3c4d1fffe52d4646a06f11fed5228c99ec8f4fa75` |
| `modules/模块12_集群树可视化/src/view/rootPhase.ts` | `7de6fa230694f406dc5583113e21a6606a29b3d9dc48455d5e08594e8b09e67e` |
| `cherry-studio-v1.9/src/renderer/src/pages/agents/components/ClusterTreeTrigger.tsx` | `137a6dfbf22b4da4e8cd562353eee3efbf90b5acce9504e948647b100d77ee75` |

- `git status --porcelain -- modules/模块12_集群树可视化`：`??`（该目录在 git 中本来未跟踪）；`git diff --stat`：空。**本批未执行任何 git 写操作**。
- **复审修正批收尾复核（2026-11-02）**：上表 6 个文件 SHA256 重算**逐字一致**（零产品代码改动复核通过）。
- 上述 hash 作为下一批（若实现淡入/锚点）的**改前基线**。
- **rules-6 变更档**：本批**零产品代码改动**，不属于「问题修复/功能优化/小调整」的代码变更；故不新建 `20261102_模块12_*.md`。复审修正批仅对既有变更档 `20261101_模块12_CPV拆分.md` 做**元数据更正 + 附录 C 登记**（不涉及代码）。若下一批走路径 A 实现淡入/呼吸，必须先写变更档（四章 + frontmatter）再改代码。

---

## 七、结论

- 观测动作**确实发生**（静态扫描 + 注入反向对照 + 合成帧判定），不是「零锚点假红」。
- **19/19 RED 真抛预期异常**（18 个 `AssertionError` + 1 个采样不足 `Undecidable`）；**21/21 GREEN 通过**（`failed=0`）；唯一权威计数 = `total=40 / red=19 / green=21`。
- **锚点表机械对账**：`verify_selfcheck.py` 输出 `MATCH 27/27`（表 ↔ `probe_output.json.anchors`）。
- **无 live**：产品运行态三值 = **当前不可判定**；不得把本文件当产品绿证据。
- **零产品代码改动**；唯一静态预期红 = `S2-C15`（SUP-R9-05 淡入子项，产品实现缺口）。
