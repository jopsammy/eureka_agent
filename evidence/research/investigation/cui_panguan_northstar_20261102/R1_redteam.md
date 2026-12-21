> 归属：R1 / 性质：设计研究，不构成闭合
> 证据等级约定：[实证]/[源码]/[推断]/[设计]/[不可判定]；本轮自跑一律标 [实证-合成]（内存模型，非产品运行期）
> 上级：GL-CUI-NS。本层不调用 question；遇人类裁决点返回闸门包。
> 写面：本目录（`_bench/red/`、`raw/red/`、本文件）。

# R1 红队：攻击面、失败形态与 fail-safe

## §〇 结论（一句话）

> 现设计的**正常路径**（守卫式回滚、CAS 提交序、I-S3 结构隔离、GC 宁停不误删）在合成判据上是成立的（5/5 RED 全部 AssertionError、5/5 GREEN 通过）；但**崩溃恢复、跨进程多写者、watcher 静默、bash 灾前点时序、GC 并发新引用、保留/发射口径**六处存在能让系统「静默丢数据 / 假 complete / 磁盘爆炸」的结构性缺口——它们不在投机层，而在**基线的边界**上。投机不是最大风险；**基线的时序假设**才是。

---

## §一 攻击面总表（A1–A10）

严重度：**S0** = 可静默不可逆数据丢失或整库不可恢复；**S1** = 高（假 complete / 大范围冲突 / 空间失控）；**S2** = 中（性能/可用性/需人工修复）。

| # | 攻击向量 | 预期失败形态 | 现设计防线（引用） | 防线缺口 | fail-safe（退化到基线） | 严重度 |
|---|---|---|---|---|---|---|
| A1 | 灾前点/受影响集预测错误（T1 漏报、P3 低精度、队列积压跳过） | RPO 承诺落空；真灾难路径无灾前点；降级静默 | M3 §3 S1 `p*=3.1e-4`；M3 §5.2 T1；M1 DC1/DC4 D3 | T1 recall 仅 0.45–0.65；`risk.pre` 与 bash 启动无同步屏障；超限「降级不阻塞」未定义可见性 | 无灾前点即 `undecidable-stop`，不得按周期点冒充；降级必须发 L2 + `warnings=[no_prepoint]` | S1 |
| A2 | watcher 无告警漏事件 / 事件流覆盖不足 | 假 complete；回滚漏路径；journal 缺 before/after | B16「路径级缺失 0，但无溢出告警」；M1 F9 周期全量 stat | 覆盖上界仅 88.5–91.8%（B19）；「未解释写」未纳入 `q_effect`；全量 stat 与 cp confidence 无绑定 | 每 cp 计算 `unexplained_writes`；任何非排除面未解释写 ⇒ `partial`；心跳缺口 ⇒ `undecidable` | S1 |
| A3 | kill 在半写/撕裂、同尺寸位翻转 | journal `after` 完整、disk 为前缀；verify 漏判；回滚把半写当「他人修改」 | M4 F3 `hash(disk)!=after`；M4 §3.3 verify deep 默认 true；M1 §4.1「complete≠无撕裂」 | 回滚守卫把「after 的干净前缀」误分类为 `modified-by-other` 并拒绝修复；recover 只对 `uncertain` 异步 verify；同尺寸损坏 size/mtime 无法发现 | 前缀检测单列 `half-write`：工具写从 journal 重物化，bash 未知效应标 `partial`；`complete` 前对 cp 触及路径做深度哈希（或 Merkle proof） | S0 |
| A4 | 崩溃：journal 有效尾 + root 未提交；intent 有 settle 无；blob 孤儿 | 恢复把尾部当已发布；随后截断 WAL → 证据消失；下一次崩溃静默丢写 | M4 §5.2 提交序 + crash 表；M4 §15.1 prepared 丢弃/前滚 | `recover()` 先 `tree.apply(tail)` 再 `truncate_journal_after(jseq)`，但**未发布 root**；有效尾被截断 | 有效尾 = `pending_tail`，**发布 recovery checkpoint（root）后才可截断**；只截断首个 CRC 坏记录之后；不能发布则保持 WAL 只读降级 | S0 |
| A5 | dev 5 进程同 worktree / 同路径并发 / epoch fencing 失效 / root rebase | 丢写、before 镜像错、回滚抹他人、脑裂双写 | M4 §15.4 单写者 + epoch；M4 §7.4 per-path + version CAS；M2 §8.3 journal | `Record` **无 epoch/prevJseq 字段**；epoch 校验是 check-then-append（TOCTOU）；`KeyedMutex` 仅进程内；dev 多写者未实现（U3） | 每记录写 `epoch+prevJseq`，恢复拒 stale/断链；跨进程 per-path OS 锁或 before-image CAS；lease 不确定 ⇒ 只读 | S0 |
| A6 | 恶意/失控 bash：`rm -rf`、`git reset --hard`、循环写、`find -exec rm`、编码风暴 | 灾前点来不及；快照库被一并删除；写风暴压垮 cp 队列 | M3 §5.2 T1 词法；M1 §2.1 quiesce 150ms；M3 §3 打点护栏 | T1 漏报（别名/脚本/`node -e`）；「intent 后、执行前」无同步保证；**store 路径未声明在 worktree 外**；无紧急 quiesce/磁盘闸 | T1 命中时 `risk.pre` 同步 ack 后才 spawn（≤20ms）；store ∉ scope 且只读/独立卷；事件率或磁盘阈值触发 quiesce；否则标 undecidable-stop | S0 |
| A7 | 投机污染：预取投毒、Bloom 假阳性跳过写、压缩预测错、缓存 label 伪造 | 假去重/丢 blob、conf 被抬高、错误 before | M3 §6.2 I-S3/I-S4/I-S6；§6.3 双点哈希；M2 §7.2「命中仍精确确认」 | 双点哈希只覆盖 pre-image 消费；Bloom「命中」若被当存在证据即丢 blob；压缩 blob 读回无哈希校验；M4 契约未强制 `predictedSet` 仅预取 | 任何去重跳过前必须精确 `has(oid)` + 可读；压缩读回验 `H(decompress)==oid`；`predictedSet` 只进预取，不得进回滚路径集 | S1 |
| A8 | GC：HEAD-only mark、mark/sweep 期间新引用旧 blob、租约过期竞态、失联方根未纳入 | 可达 blob 被删 → 不可恢复；双方互删 | M4 §3.4 根集 + grace + 两阶段；M4-c 15.4 脑裂双方 + 全成员 ack | 根集清晰但**缺 read-pin / 新引用登记**：GC 期间新 cp 引用一个「旧且未标记」的 blob 会被 sweep；gc 请求无 `pin/delay` 字段（M3 S5 无载体）；M2 §7.2 GC 后 Bloom 重建未定序 | mark 快照后发布的 cp 必须把其 blob 加入本代 pin（或 abort 重 mark）；rollback/verify 持 read-pin；失联方根全保留；不确定即停 | S0 |
| A9 | 空间爆炸：稀疏保留口径错、C=24/天 vs 60s 发射、集群双 CAS、intent 永挂 | 磁盘超预算；SA>1%；GC 追不上 | M2 P5（C=24/天，178 cp，SA 0.85%）；M3 §4.4（60s 发射 + 2–3h 热窗，估 1.15%）；M1 T8 ≤1% | **60s 发射 = 1440 cp/天，而 SA 表按 24 cp/天**；2–3h 全密（120–180 cp）已吃掉 178 总预算的大半；M1 的 ≤1% 与 M3 的 1.15% 互相矛盾；无 `E_STORE_FULL`/磁盘水位 | 发射与**留存 keep-set** 显式解耦并给出精确计数；SA 重算；磁盘水位 90% 停新 cp、保最后 root、禁删可达；intent TTL | S1 |
| A10 | 治理绕过：actor 自报、partial 当成功、f28 回落 v1 覆盖 | 未经 L3 的回滚；冲突被 UI 吞；降级路径抹他人 | M1 §4.5 回滚仅 L3；M4 `E_ROLLBACK_REQUIRES_HUMAN`；M4 §3.2 守卫；C1 已证守卫本身有效 | `actor` 是**自报字符串**，无不可伪造 token；`E_PARTIAL` 200/206 可被适配层当成功；**M4 §15.5 S2 回退点「f28 回落 v1」= 全树 checkout 覆盖（X3）**，fail-safe 自身不安全 | rollback 授权改为 U6/人类手势签发的单次 capability；partial 必须显式 `complete=false` 且适配层拒绝静默；服务不可用时**禁用 revert** 或走只读，绝不回落 v1 | S0 |

---

## §二 场景详述

### A1 预测错误：灾前点覆盖不到真灾难（S1）

**攻击**：把 `rm -rf` 写进脚本再调用（`bash build.sh`）、用别名 `ri -r`、或用 `node -e "fs.rmSync(...)"`。T1 词法 recall 目标仅 0.45–0.65（M3 §5.2），T2 才覆盖间接执行；M1 DC1 依赖「灾前点在 bash intent 后、执行前强制」。

**失败形态**：真灾难路径无灾前点 → RPO 从「≈0」退回最近 60s 周期点；若周期点也因队列积压延后，RPO 进一步扩大。更糟：M3 §3 写「超限即降级（不阻塞）」，但未说降级必须可见 → 治理层仍读 `complete`。

**现防线**：S1 `p*=3.1e-4`（ΔL=60s）说明「宁可多报」；T1 precision 目标 0.85；打点合并窗 2s、12 次/分。

**缺口**：
1. 经济判据只证明「打点便宜」，**不证明覆盖**；`p*` 小恰恰意味着可以无脑打，但打点必须发生在副作用前。
2. M4 §15.2 明确「执行体只入队即返回，不 await 捕获」——若 `risk.pre` 也走该异步通道，bash 可在 cp 发布前完成破坏。
3. M3 的「降级」没有结构化字段；M4 `CheckpointResult` 无 `degraded/prepoint_missing` 位。

**fail-safe**：T1 命中 ⇒ `risk.pre` **同步 ack** 后再 spawn（18.6ms 可接受）；拿不到 ack ⇒ 该次操作标 `undecidable-stop`（灾后不得声称有灾前点）。非 T1 路径允许异步，但 cp 必须带 `warnings=[no_prepoint]` 并发 L2。

**可机判用例（未跑，需事件时序装置）**：
- GREEN：注入 `bash` 调用，服务在 spawn 前发布 cp；断言 `cp.published_at < child_pid_created_at` 且 `confidence=complete`。
- RED：把 cp 改为 spawn 后异步发布；断言「prepoint_before_spawn」→ 必须 AssertionError。

### A2 watcher 静默丢：无溢出告警下漏事件（S1）

**攻击**：在 2.2k/s 突发之外制造「慢而散」的外部写（IDE 保存、另一进程、脚本 append），或让 watcher 队列静默丢事件。B16 明确「无 error/ENOBUFS，但**无溢出告警**」；B19 事件流对写效果覆盖上界 88.5–91.8%。

**失败形态**：journal 缺该路径记录 → 回滚漏路径；但三维谓词只看工具写/已知 bash，故 `q_effect=1` → **假 complete**。

**现防线**：watcher 只作触发器；周期全量 stat（70k≈3.3s，M1 F9）；`unmatched_write_ratio≥0.5` 才触发 DC2。

**缺口**：
1. 「未解释写」没有硬不变量；ratio<0.5 的少量漏写不改变 confidence。
2. watcher 心跳/队列深度未纳入 `q_effect`。
3. 全量 stat 是异步的，可能晚于 cp 发布。

**fail-safe**：每个 cp 做 `dirty(watcher) \ journal` 差集；非 scope 排除面的差集非空 ⇒ `partial`（路径进 `uncertain`）；watcher 心跳缺口 ⇒ `undecidable`。周期 stat 只用于**事后降级**，不得升级 confidence。

**可机判用例（未跑）**：注入一次无 intent 的文件写并吞掉 watcher 事件；GREEN 断言 `cp.confidence != complete` 且 `uncertain` 含该路径；RED 版只检查 intent → 断言失败。

### A3 半写/撕裂：journal 完整、disk 前缀（S0）

**攻击**：在 `write()` 中途 kill -9；或写入同长度但位翻转的内容（SSD/传输损坏）。

**失败形态**：
- 前缀：`cur != after`，M4 §3.2 记 `modified-by-other` 冲突 → **灾后拒绝恢复**（本可修）；
- 同尺寸损坏：size+mtime 全对，浅校验通过 → **假 complete**。

**现防线**：`hash(disk)!=after` → `E_CONFLICT half-write`（M4 错误码有 reason 枚举）；verify deep 默认 true；M1「complete 不承诺物理层」。

**缺口**：
1. 恢复路径**没有区分**「他人写」与「自己半写」；前者应 conflict，后者应修复。
2. `recover()` 只对 `uncertain ∪ confidence != exact` 异步 verify；`complete` 的 cp 不做深度校验。
3. 若 `complete` 明确不承诺物理层，UI/治理可能把「逻辑完整」当「内容可用」——语义虽诚实，产品风险仍在。

**fail-safe**：`is_prefix(disk, after)` ⇒ reason=`half-write`；工具写从 journal/CAS 重物化 `after`，bash 未知效应 ⇒ `partial` + `uncertain`；返回 `complete` 前对 cp 触及路径至少做「哈希或 Merkle proof」校验，缺证据降 `partial`。

**已跑**：C2（见 §三）。RED 用 size-only 校验 → 同尺寸损坏漏报；GREEN 用 SHA-256 → 检出且不返回 complete。

### A4 崩溃点：有效 journal 尾 + root 未提交（S0）

**攻击**：在「journal fsync 之后、ROOT replace 之前」kill -9；重启。

**失败形态**：`recover()`（M4 §5.2）把 `reg.jseqHi` 之后的**有效**尾部 apply 到内存树，然后 `truncate_journal_after(jseq)`。此时：
- registry 仍指旧 root（未发布）；
- journal 有效记录已被截断；
- 若在下次 cp 前再次崩溃 → 这批写**既不在 root、也不在 journal** → 静默丢失。
此外，若把尾部当作已提交，会合成一个「没有 root 的已发布 cp」→ 假 complete。

**现防线**：crash 表（§5.2）说「journal 半写 → 截断上一条完整记录」「root 已 replace → 可用」；提交序在 §15.1 明确。

**缺口**：**「有效尾重放」与「坏尾截断」被同一 `truncate_journal_after` 处理**；没有 `pending_tail` 概念，也没有「先发布 recovery root 再截断」的顺序约束。

**fail-safe**：`tail_valid` 全部保留为 `pending_tail`；只有 CRC 坏尾之后才可截断；若重放，必须先 `publish(recovery_cp, root)` 成功，再截断已入 root 的记录；发布失败 ⇒ 只读降级，WAL 不动。

**已跑**：C5（见 §三）。RED = 把尾部当已发布；GREEN = head 不变、pending 保留、不合成发布点。

### A5 并发/多写者：dev 5 进程同 worktree（S0）

**攻击**：两个进程同时 checkpoint/rollback；或旧 writer 在 lease 被接管后继续 append；或两个写者对同一路径「读 before → 写 → journal」。

**失败形态**：
- 丢写：两写者各自以同一 before 为基线，后者覆盖前者，journal 的 `before` 链错；
- 回滚抹他人：回滚读到旧 before，守卫用 `cur==after` 判断，但 `after` 属于另一写者的中间态 → 误判；
- 脑裂双写：旧 epoch 仍 append，恢复时无法区分。

**现防线**：M4 §15.4「同 worktree 永不多写者 journal——epoch 独占创建」；旧 writer 收 `E_WRITER_FENCED` 即停；root version CAS；`KeyedMutex` 进程内。

**缺口**：
1. **M2 §8.3 的 `Record` 没有 `epoch` / `prevJseq`**——恢复无法识别 stale writer 的记录。
2. fence 是「append 前校验 current」，不是原子 compare-and-append；校验后、写入前被接管 → 旧记录仍落盘。
3. `KeyedMutex` 明确仅进程内（M4 §15.4），dev 5 进程同 worktree 的**同路径并发**无跨进程保护。
4. root rebase 只在 disjoint 时合并，f28 的「最近消息」在 DAG 分叉下无唯一 head 定义。

**fail-safe**：单写者 epoch 落盘（lease 文件独占创建）+ 每条记录带 `(epoch, prevJseq)`；恢复拒绝 stale epoch / 断链；跨进程 per-path 用 OS 文件锁或 `before` CAS；lease 不确定 ⇒ 只读；f28 明确单 head（或 UI 选 head）。

**已跑**：C1 证明「守卫写」能防覆盖（GREEN），RED 版无守卫会抹他人（见 §三）。多写者协议本身**未跑**（无实现，U3）。

### A6 恶意/失控 bash：灾前点来不及 + 快照库被删（S0）

**攻击**：
1. `bash cleanup.sh`，脚本内 `rm -rf src`（T1 词法可能只看到 `bash`）；
2. `rm -rf .`（若 store 在 worktree 内，连带删除 CAS/journal）；
3. `for i in {1..100000}; do echo x > f$i; done`（写风暴）；
4. `git reset --hard`（批量删除，不经工具写事件）。

**失败形态**：RPO 承诺失效；**恢复系统与被恢复对象同归于尽**；写风暴导致 cp 队列积压、GC 追不上、磁盘涨。

**现防线**：T1 清单（M3 §5.2）覆盖 `rm -rf`/`git reset --hard`/循环写；M1 DC1/DC4 定 D3/D4；M1 §2.1 有 quiesce 150ms、批量 4000 路径上限、L3。

**缺口**：
1. 灾前点与 spawn 无同步屏障（同 A1）。
2. **store 根路径从未被声明在 worktree 之外**（M2 §8 / M4 §7.1 只有 `<shared>/blobs` 占位）；`scope.exclude` 是逻辑排除，不防 `rm -rf`。
3. 无「事件率/磁盘水位 → 紧急 quiesce + 强制灾前点」的自动闸；M3 只有打点频率护栏，不是停止副作用。
4. 4000 路径/批需人类确认（L3）——大灾难时人类可能不在场，恢复停摆。

**fail-safe**：store 放 worktree 外独立卷并只读挂载/权限隔离；T1 同步灾前点；事件率 > 阈值或磁盘 > 90% ⇒ quiesce（暂停非治理写）+ 强制 cp + L2；大恢复的「人工确认」改为「预授权灾难模式」（人类一次性授权上限，超限再 L3）。

**可机判用例（未跑，需沙箱）**：复制 worktree + 伪 store；执行 `rm -rf` 子目录；GREEN 断言 store 完整且存在 `prepoint`；RED 把 store 放 scope 内 → 断言 store 存在失败。

### A7 投机层污染正确性：I-S3 与 TOCTOU 的真实边界（S1）

**攻击**：
1. 预取缓存返回**错误内容 + 正确 label**（投毒）；
2. Bloom 假阳性（0.93%）被当作「已存在」→ 跳过 blob 写；
3. 压缩率预测错 → 写入「以为可压」的 blob；读回不校验；
4. 投机请求带 `predictedSet`，下游误当回滚路径集。

**失败形态**：假去重 / 丢 blob / 恢复出错误内容 / 假 complete。I-S3 声称 `conf_Σ ≡ conf_B`。

**现防线**：M3 §6.2 I-S3「Σ 无 watermark 写接口」；§6.3 双点重算（`speculate()` + `rollback()`）；I-S4 提交唯一；M2 §7.2「Bloom 命中仍精确确认」。

**缺口**：
1. **I-S3 是接口级证明，不是数据流证明**：只要某条路径把 Σ 的 `claims` 写进 cp 的 confidence/status，结构隔离就失效；M4 的 `CheckpointResult` 没有「conf 来源」字段可供审计。
2. 双点哈希只覆盖 **pre-image**；Bloom/压缩/`has(oid)` 不在其内。
3. `predictedSet` 已进入 `CheckpointRequest`（M4 §7/M3 §7 建议），但契约未禁止它进入 `rollback.paths`。

**fail-safe**：conf 计算函数只接受三个 watermark（签名层面）；cp 记录 `conf_source=watermark`；任何 dedup skip 前精确 `has(oid)` 且可读；压缩 blob 读回验哈希；`predictedSet` 字段加 `prefetch_only: true` 并在 rollback 入口拒绝。

**已跑**：C3（见 §三）。RED 版让 Σ 的 `claims=complete` 抬高 conf（AssertionError）；GREEN 版 conf 由 `q_effect=false` 决定为 `partial`，投毒缓存被双哈希拒绝 → CAS miss → `partial + uncertain`。

### A8 GC：可达 blob 被删 / 新引用旧 blob（S0）

**攻击**：
1. mark 只沿 HEAD（忽略保留的第二父）；
2. **mark 快照后**发布的新 cp 引用一个「旧且未标记」的 blob（跨会话复用/预热），sweep 时年龄已过 grace → 删除；
3. 失联方 root 未纳入；
4. rollback 正在读的 pre-image blob 被并发 GC；
5. 脑裂双方各自 GC。

**失败形态**：可达 blob 被删 → 目标 root 不可恢复（`E_BLOB_MISSING`，不可重试）；两侧互删 → 双输。

**现防线**：M4 §3.4 根集 = 保留 cp roots ∪ open intents ∪ 租约；两阶段 generation；grace 3600s；cluster 需 quorum/lease；M4-c 15.4 加 in-flight rollback + 脑裂双方。

**缺口**：
1. **grace 按对象年龄，不按引用年龄**——「老 blob 新引用」不受保护。两代观察也不能解决「mark 后新增引用」。
2. gc 请求无 `pin/delay` 字段；M3 S5 只有 `delay(oid)` 概念，无接口落地。
3. journal 中已结算记录的 `before` blob 若不属于任何保留 root（历史被稀释），是否可达未定义；若 rollback 需要它 → 缺失。
4. 无 read-pin（verify/rollback 打开 blob 期间）。

**fail-safe**：GC 代际屏障：mark 完成后到 sweep 前，任何新 cp 发布必须把其 blob 加入本代 pin（或触发 abort+重 mark）；rollback/verify 持 read-pin（引用计数/租约）；journal 可达性显式建模；不确定即停。

**已跑**：C4（见 §三）。RED = HEAD-only mark 删除 `B_shared`；GREEN = 保留第二父 + intent + lease，仅删 `B_garbage`。**「mark 后新引用」未跑**（需并发装置）。

### A9 空间爆炸：保留/发射口径 + 无磁盘闸（S1）

**攻击**：持续 60s 发射 + 近端全密；或格式化风暴使 Δ 从 3 涨到 50；或集群两个 CAS 命名空间；或 intent 永挂 pin 住 blob。

**失败形态**：SA 从 0.85% 涨到 >10%（70k），磁盘被历史吃满；GC 追不上；新 cp 因磁盘满失败 → 退回更早安全点。

**现防线**：M2 P5（N=90 / K=7 / zstd-9）；M2 §4.1 `C=24/天`；M3 §4.4「60s 发射 + 2–3h 热窗，SA 0.85→1.15%」。

**缺口（口径级）**：
1. **发射 ≠ 留存**已由 M3 Y2 承认，但 M2 的 SA 表仍按 **24 cp/天** 计；60s 发射 = **1440 cp/天**，差 60×。N=90 的 178 cp 若改成「近 1 天 60s 全密」= 1440 + 远端稀释 ⇒ ~1530 cp，**8.6×**，未压 SA ≈13.9%，直接击穿 ≤1%。
2. 即便按 M3 的「2–3h 全密」：2h = 120 cp、3h = 180 cp，已占 178 总预算的 **67–101%**，远端 90 天只剩极少点；M3 自估 1.15% 已**超过 M1 T8 的 ≤1% 硬阈值**——两中层数字互相矛盾。
3. M4 错误码表**无 `E_STORE_FULL`/磁盘水位**；`put` 失败时 checkpoint 行为未定义（可能 `E_INTERNAL` 重试风暴）。
4. 集群双 CAS / 误配共享根 ⇒ 去重失效，SA ×2 且 GC 无法跨命名空间安全。

**fail-safe**：保留 **keep-set 显式规划**（发射网格、热窗、稀释曲线分别给数），SA 按 60s 发射重算；磁盘水位 90% ⇒ 停新 cp、保最后 root、GC 提级、L2；100% ⇒ 只读；intent TTL；集群强制 clusterID 前缀 + 单命名空间校验。

**可机判用例（未跑，纯算术）**：输入 60s 发射 + 2h 热窗 + N=90，输出 keep-set 计数与 SA；GREEN 要求 ≤1%，RED 用 24/天 → 断言 SA≤1% 失败。这条能直接暴露口径矛盾，成本极低。

### A10 治理绕过：rollback 授权、partial 当成功、f28 降级覆盖（S0）

**攻击**：
1. agent 进程直接调 rollback，`actor="human"`（自报）；
2. 适配层把 `200 + confidence=partial + conflicts[]` 当成功；
3. 服务停机/升级时按 M4 §15.5 回退点「f28 回落 v1」——v1 `restore` 是整树 checkout（M4 X3），**覆盖他人写**。

**失败形态**：未经人类授权的不可逆回滚；冲突被 UI 吞；降级路径反而抹掉他人工作——**fail-safe 自己成为灾难源**。

**现防线**：M1 §4.5 回滚仅 L3；M4 §15.1 `E_ROLLBACK_REQUIRES_HUMAN`；M4 §3.2 守卫式；C1 证明引擎守卫有效；M1 §4.4 路径守恒。

**缺口**：
1. `actor` 是普通字段，无认证；工具进程可伪造。
2. `E_PARTIAL` 设计为 200/206「成功但覆盖不全」；消费方若不检查 `confidence`，就是静默假 complete。
3. **回退到 v1 = 放弃守卫**；M4 S2/S8 把它写成合法回退点，与「永不抹他人」冲突。
4. 路径守恒只写在 M1 文档，未要求服务端断言。

**fail-safe**：授权 = U6/人类手势签发的**单次 capability token**（绑定 session/cp/paths/过期），服务验签；partial 必须 `complete=false` 且适配层强制 ack；服务不可用时 **disable revert**（UI 明示）或走只读，绝不 v1 全树覆盖；服务端断言 `count(targets)==count(reverted)+count(skipped)+count(conflicts)`，不成立返回 `E_UNDECIDABLE`。

**已跑**：C1（守卫=GREEN，无守卫=RED）。授权/partial/降级未跑（需 API 装置）。

---

## §三 实测（5 个，全部 RED→GREEN）

**性质**：[实证-合成] 内存模型验证**判据本身**（是否符合设计承诺），不是产品实现验证。脚本：`_bench/red/redteam_cases.py`；结果：`raw/red/redteam_cases.json`；日志：`raw/red/redteam_cases.log`。

| 案 | 对应攻击 | GREEN（正向断言） | RED（反事实，必须 AssertionError） | 结果 |
|---|---|---|---|---|
| C1 | A5/A10 | 守卫式回滚：`cur==after` 才写回；`cur!=after` 记 conflict **不改盘**；`count(targets)==count(reverted)+count(skipped)+count(conflicts)` | 去掉守卫盲目写回 → 他人写被覆盖 | RED 命中 `third-party write was overwritten`；GREEN 通过 |
| C2 | A3 | 截断写（4000/10006 字节）与**同尺寸位翻转**均被 SHA-256 判 `disk!=after`；有 mismatch 时不得 `complete` | 用 size/mtime 判定 → 同尺寸损坏漏报 | RED 命中 `same-size corruption went undetected`；GREEN 通过 |
| C3 | A7 | `q_effect=false` ⇒ `conf=partial`，Σ 的 `claims=complete`/prefetch 命中**不改变** conf；投毒缓存 label 与内容双哈希失配 → 弃 cache、CAS miss → `partial + uncertain` | (a) 用 Σ claims 抬 conf；(b) 信任 cache label | RED 命中 `speculation lifted confidence`；GREEN 通过 |
| C4 | A8 | 根集含保留第二父 + open intent + lease ⇒ `B_shared/B_intent/B_lease` 全保留，仅 `B_garbage` 被扫 | 只标记 HEAD、忽略第二父/intent/lease | RED 命中 `reachable blob was swept`；GREEN 通过 |
| C5 | A4 | 崩溃在 root 提交前：head 仍为 `R1`，不合成已发布 cp，journal 尾保留为 pending | 把重放的尾部当已提交并发布 | RED 命中 `recovery synthesized a published checkpoint`；GREEN 通过 |

**器械自检**（证明观测动作确实发生，而非恒真判据）：
- 每条 RED 的 `AssertionError` 文本与预期信号逐字匹配（`signal_hit=true`，5/5）。
- 观测规模非零：`C2_full_len=10006`、`C2_torn_len=4000`；`C4_blobs=5 / marked=4 / swept=["B_garbage"]`；`C3_q_effect=false / base_conf=partial / poison_len=16`；`C5_registry=1 / pending=1`；`C1_records=3`。
- 单案墙钟 0.013–0.135ms，总 `elapsed_s=0.000`（纯内存，无 I/O，远低于 240s deadline）；未 spawn 进程、未触碰共享资源。
- **边界**：判定的是「判据是否能红/绿」，**不证明产品实现满足该判据**；真实 `verify`/`recover`/GC 需在施工 S1/S3/S6 用同一断言做产品级红先证。

**复算命令**：

```powershell
python -u "D:\eureka_agent\test_reports\investigation\cui_panguan_northstar_20261102\_bench\red\redteam_cases.py"
Get-Content "D:\eureka_agent\test_reports\investigation\cui_panguan_northstar_20261102\raw\red\redteam_cases.json"
```

---

## §四 Top 5 最危险缺口（按「静默数据丢失 / 假 complete / 磁盘爆炸」）

| 排名 | 缺口 | 失败后果 | 最小 fail-safe |
|---|---|---|---|
| **1** | **A4 恢复截断有效 WAL 尾**（M4 §5.2） | 有效写既不在 root 也不在 journal → 二次崩溃后**静默丢失**；或合成假发布点 | 有效尾 = `pending_tail`；先发布 recovery root 再截断；只截 CRC 坏尾；发布失败则只读 |
| **2** | **A5 跨进程多写者无记录级 epoch/prevJseq**（M2 §8.3、M4 §15.4） | 同 worktree 5 进程：丢写、before 错、回滚抹他人；dev 即真实场景 | 每条记录带 `epoch+prevJseq`；恢复拒 stale/断链；跨进程 per-path 锁；lease 不确定即只读 |
| **3** | **A2+A3 假 complete**（M1 §4.1、M4 §3.3） | watcher 静默漏写 + 同尺寸损坏 + 异步 verify → 治理层收到 `complete`，恢复时才发现缺数据 | `complete` 前对 cp 触及路径做深度哈希/Proof；`unexplained_writes`/心跳缺口强制 `partial`/`undecidable`；异步 verify 只能降级 |
| **4** | **A6 bash 灾前点无屏障 + store 在 worktree 内**（M3 §5.2/M1 §2.1/M4 §6） | `rm -rf` 在 cp 发布前完成；甚至把 CAS/journal 一并删除 → **无灾可救** | T1 同步 ack 再 spawn；store 移出 scope 且只读/独立卷；事件率/磁盘触发 quiesce |
| **5** | **A9 发射/留存口径矛盾 + 无磁盘闸**（M2 §4.1 vs M3 §4.4 vs M1 T8） | 60s 发射按 24/天建模 → SA 低估约 8.6×；M3 的 1.15% 已越 M1 的 ≤1%；盘满无 fail-closed | keep-set 显式计数并重算 SA；磁盘 90% 停新 cp；`E_STORE_FULL`；intent TTL |

> A10（授权伪造 / partial 当成功 / 回落 v1 覆盖）不在这三类排序内，但**严重度同为 S0**：它是「唯一能绕过人类闸门」的路径，见 §五-5。

---

## §五 对 M1–M4 的具体修正建议

1. **M4 §5.2 `recover()`（P0）**：`truncate_journal_after(jseq)` 只允许截断「首个 CRC 坏记录之后」；有效尾保留为 `pending_tail`；若重放，必须先 `publish(recovery_cp, root)` 并 fsync 目录项，再截断；加不变量 `journal.max_valid_jseq ≥ registry.head.jseqHi`（否则 `undecidable`）。
2. **M2 §8.3 `Record` + M4 §15.4（P0）**：`Record` 增 `epoch: u64`、`prevJseq: u64`；append 用 lease 文件独占 + 原子 compare-and-append；恢复拒绝 stale epoch / `prevJseq` 断链；`E_WRITER_FENCED` 后旧写者**立即停止所有写**（含 journal）；跨进程同路径用 OS 文件锁或 `before`-CAS，不依赖进程内 `KeyedMutex`。
3. **M4 §3.3 verify / §15.1 confidence（P0）**：`complete` 前对 cp 触及路径做深度哈希（或 Merkle proof），不得只依赖异步 verify；`Mismatch.kind` 增 `disk!=after`（同尺寸）与 `half-write`；异步 verify 只允许把 `complete` **降级**，不允许升级。M1 §4.1 的「complete 不承诺物理层」保留，但产品返回必须带 `verified_paths` 覆盖声明。
4. **M1 §2.1/§4.1 + M4 §3.2（P0）**：回滚守卫增加 `is_prefix(disk, after)` 分类为 `half-write`：工具写从 journal 重物化 `after`（修复），bash 未知效应标 `partial + uncertain`（不冒充 conflict/不静默跳过）；服务端强制路径守恒断言。
5. **M1 §4.5 + M4 §3.2 + §15.5（P0，治理）**：`actor` 改为 U6/人类手势签发的**单次 capability**（绑 session/cp/paths/TTL），服务验签后才执行；`E_ROLLBACK_REQUIRES_HUMAN` 按 token 判定；`partial` 返回必须显式 `complete=false`，U0/f28 适配层不得把 200 当成功；**删除「f28 回落 v1」这条 fail-safe**（v1 全树 checkout 覆盖他人，M4 X3），改为禁用 revert 或只读，并更新 S2/S8 回退点与错误码（`E_ROLLBACK_UNAVAILABLE`）。
6. **M2 §4.1 + M3 §4.4 + M1 T8（P0，空间）**：发射网格（60s）与**留存 keep-set** 分离建模，给出「热窗时长 × 稀释曲线 → 保留点数 → SA」的显式公式与数值；按 60s 发射重算 N=90（当前 24/天口径低估约 60×）；若 SA>1%，减密度而不是放宽阈值；在 M4 错误码/配置中加 `E_STORE_FULL`、磁盘水位 90% 停新 cp、intent TTL。
7. **M3 §6.2 I-S3/I-S5 + M4 §3.4（P1）**：I-S3 加数据流断言（conf 函数只接受三 watermark；cp 记录 `conf_source=watermark`）；任何 dedup skip 前必须精确 `has(oid)` 且可读（Bloom 仅负缓存）；压缩 blob 读回验 `H(decompress)==oid`；GC 增 `pin(oid) / delay(oid)` 与 read-pin，mark 快照后发布的 cp 必须把其 blob 加入本代 pin 或 abort 重 mark；`predictedSet` 在 rollback 入口显式拒绝。
8. **M3 §3/§5.2 + M1 DC1/DC4（P1）**：T1 命中时 `risk.pre` 同步 ack 后才 spawn（≤20ms），拿不到 ack ⇒ `undecidable-stop`；「超限降级」必须结构化可见（`warnings=[no_prepoint]` + L2），不得静默；store 根路径显式声明在 worktree 之外并排除/只读；事件率或磁盘阈值触发 quiesce。
9. **M4 §4 错误码 + M2 §8.1（P1）**：补 `E_STORE_FULL`、`E_HALF_WRITE`、`E_PIN_LOST`、`E_ROLLBACK_UNAVAILABLE`；`put/get` 内容哈希校验（写后读回、损坏 quarantine）；`E_PARTIAL` 的 HTTP 语义改为不可被默认为成功（206 + `complete=false`）。
10. **M4 §3.1/§3.2 + M1 §4.4（P2）**：`expectedRoot` 在集群/多写者模式下**必填**；checkpoint DAG 的 fork 需显式 head 选择（f28 单 head）；`GcRequest` 增 `pins[]/delay[]`；`checkpoint` 结果增 `degraded[]`（prepoint_missing/watcher_gap/store_full）供治理消费。

---

## §六 未判定与器械自检

**未判定（本层无法在本轮判定）**：

1. **watcher 真实静默丢率**：B16 只给「≤50k 路径/2.2k/s 无 error/ENOBUFS」，但明确**无溢出告警**；长时高频外部写下的真实丢失率 [不可判定]。
2. **dev 5 进程真实并发**：多写者协议未实现（M4 U3），本层只验证守卫逻辑，不验证协议。
3. **真实掉电下的 root/目录 fsync 持久性**（M4 U7）与 NFS/SMB 上 `rename` 原子性 [不可判定]。
4. **GC「mark 后新引用旧 blob」竞态**：需并发装置（mark 与 cp 发布交错），本轮未跑；C4 只覆盖 mark 根集错误。
5. **保留/发射口径的真实 keep-set**：M2 的 24/天 vs M3 的 60s 未合并；SA 的 8.6× 估算是**算术外推 [推断]**，非实测。
6. **f28/U6 授权载体改造的可行性**：涉及跨支线契约（f28 归属方、U6），本层不裁。
7. **产品级 verify/recover/GC 行为**：本轮 5 案均为内存判据模型，**不是产品运行期证据**；产品级红先证须在施工 S1/S3/S6 重跑同一断言。

**器械自检**：见 §三（RED 信号逐字命中、观测规模非零、运行时远低于 deadline、无进程/共享资源）。**未伪造任何产品级绿**；本轮所有结论中，只有 §三 5 案是 [实证-合成]，其余是 [设计]/[推断]。

**GN-004**：本层未自行发起；按规则由拉起方/GL-CUI-NS 在合适时机处理。本文件**不宣称闭合**。

---

## §七 证据索引

| 类别 | 路径 |
|---|---|
| 本文件 | `test_reports/investigation/cui_panguan_northstar_20261102/R1_redteam.md` |
| 实测脚本 | `_bench/red/redteam_cases.py` |
| 实测结果 | `raw/red/redteam_cases.json`、`raw/red/redteam_cases.log` |
| 组级契约 | `M0_contract.md` |
| 语义/阈值 | `M1_semantics.md` §2/§3/§4/§10 |
| 存储/GC/SA | `M2_storage.md` §3/§4/§7/§8/§9 |
| 投机/隔离 | `M3_speculation.md` §2/§3/§4/§6 |
| 架构/崩溃/集群 | `M4_architecture.md` §3/§4/§5/§7/§15 |
| 人类裁决 | `.trae/documents/20261102_模块0_崔判官系统裁决与北极星方向.md` |
