# L5 证据叶 · 摘要（给 GL-LIFE / L1–L4 / 独立核验）

- 日期：2026-11-13
- 角色：L5 evidence（故障注入 / 红先证 / 器械自检；只写证据，不写产品代码）
- 详细证据卷：`lifecycle/evidence/L5_EVIDENCE.md`；聚合：`lifecycle/evidence/result_matrix.json`
- 入口：`test_reports/_harness/test_entry_adapter.py`（8 案 + 1 次聚合全部经适配器，逐案证据目录）

---

## 1. 判定表

| 案 | 判定 | 红先证 | 器械自检 | 适配器 | wall | 关键实测 |
|---|---|---|---|---|---|---|
| journal_corrupt | PASS | ✓ | ✓ | PASS | 0.54s | 截断→torn+`CUI-E-306`+records 2/`valid_offset=640`；位翻转→records 1；strict→`CUI-E-301` |
| root_mismatch | **FAIL** | ✓ | ✓ | FAIL | 4.70s | 节点篡改/内容漂移显式失败（漂移恢复后 ok=True）；**ROOT 指针 1B 篡改 → state=ready、verify ok** |
| cas_missing | **FAIL** | ✓ | ✓ | FAIL | 4.70s | 节点缺失→`missing`+`CUI-E-202`；**blob 缺失时 verify 仍 ok、entries 仍列出**；写回 blob 后读取/verify 复原 |
| checkpoint_bad | **FAIL** | ✓ | ✓ | FAIL | 5.75s | 中间行损坏→`CUI-E-300`（正向）；**ghost root 静默 ready + revert_enabled=True**；**registry 丢失→seq 2→0 后从 1 重来**；写回 registry 后 head 复原（seq=2/root 一致） |
| overflow_semantics | PASS | ✓ | ✓ | PASS | 1.07s | 真实 reader 循环：溢出 `count==0` → overflow=0、丢 300 条；显式→STALE(rebaseline_required)→FRESH、lag=0 |
| concurrency | PASS | ✓ | ✓ | PASS | 3.15s | 同/跨进程第二写者 read_only+`CUI-E-216`；takeover_stale 恢复；sqlite 29 成功=29 行、1 次 typed `CUI-E-308` |
| crash_recovery | PASS | ✓ | ✓ | PASS | 1.07s | 未提交 kill→回滚 [1,2]；已提交 kill→[1,2,3]；两次 `integrity_check=ok` |
| reader_not_ready | **UNDECIDABLE** | ✓ | ✓ | PASS | 2.62s | 产品无 `not_ready` 契约（grep 0）；partial 重开 state=ready、entries=5；对照模型 half→拒读(CUI-E-900)/complete→400 行 |

计数：PASS 4 / FAIL 3 / UNDECIDABLE 1 / BLOCKED 0（8 案）。8/8 `judge_discriminating`、8/8 `machinery_all_passed`。
语义：**GREEN 不成立 = 产品契约被违反（FAIL）**；判据是否恒真由 RED 反事实单独证明（`judge_discriminating`）。

**每案恢复/正向证据**：journal→按 valid_offset 截断后前缀可读；root→工作区恢复后 verify 回 ok；cas→写回 blob 后读取/verify 复原；
checkpoint→registry 写回后 head 复原（seq=2/root 一致）；overflow→rebaseline 后 FRESH、lag=0；concurrency→takeover_stale 恢复写权；
crash→已提交存活/未提交回滚；reader→模型 complete 后放行 400 行。

**测试自身缺陷（D-T2/T3，已修正复跑，非产品红）**：① sqlite 连接跨线程 → 全部 `CUI-E-207`；② CAS 恢复误用解压原文而非落盘字节；
③ 02:59 一次 `BLOCKED(resource_avail_low)`（他路占用），资源回升后重跑成功。

---

## 2. Findings（9 条：high 5 / medium 3 / low 1）

| ID | 严重度 | 一句话 | 案 |
|---|---|---|---|
| F-L5-01 | high | 32B ROOT 指针只校验长度，篡改后 attach 仍 ready、verify ok（`CUI-E-213` 在该路径不可达） | root_mismatch |
| F-L5-02 | high | `verify()` 只做 entry hash vs 工作区文件，不校验 CAS 内容可达性 → blob 缺失仍 ok | cas_missing |
| F-L5-03 | low | root 不可解析被归入 `decode_error` 且 `oid=null`，定位信息丢失 | root_mismatch / cas_missing |
| F-L5-04 | high | ghost root 重开静默 ready 且 `revert_enabled=True`（宣称可回滚） | checkpoint_bad |
| F-L5-05 | high | registry 丢失不回退 journal；seq 2→0 后新 checkpoint 从 1 重来（无 `CUI-E-307`）；journal 的 `reverse_delta` 已含重建所需 (root, seq) | checkpoint_bad |
| F-L5-06 | medium | registry 尾行不可解析按 torn-tail 静默丢弃（末条 checkpoint 可能被无告警回退） | checkpoint_bad |
| F-L5-07 | high | `count==0` 溢出被当正常读取 → 静默丢事件、overflow=0（`rdcw_watcher.py:214-216`） | overflow_semantics |
| F-L5-08 | high | 无 reader `not_ready` 契约（GAP-C4）；partial checkpoint 对读侧等价于完整 | reader_not_ready |
| F-L5-09 | medium | 中段位翻转导致连同后续完整帧一并截断（torn-tail 按设计；需在设计层显式声明） | journal_corrupt |

---

## 3. 对设计叶的直接输入

- **L1 状态机**：`ready` 目前兼收「root 不可解析 / partial / 正常」三态——建议显式区分 `QUARANTINED`（不可解析）
  与 `not_ready`（reader 侧半片）；本卷对两者都给了红先证判据（root_mismatch / checkpoint_bad / reader_not_ready）。
- **L2 灾难恢复**：F-L5-01/04/05/06/09 即「检测→隔离/重建→四值」的缺口；F-L5-05 指出可用的 journal 重建材料。
- **L4 对账/可观测性**：F-L5-02（verify 覆盖面）、F-L5-07（overflow ⇒ 强制 rebaseline，watcher-only 永不 FRESH）、
  F-L5-08（reader not_ready）；多写者部分**实测无静默丢写**，可作正向基线。
- **桥/契约**：F-L5-05 与 F-L5-07 都指向「单一证据源不足」——registry 需 journal 旁证、事件源需 FS 对账旁证。

---

## 4. 不可测 / 不可判定

- `reader_not_ready`（产品面）= **UNDECIDABLE**：无观测面（GAP-C4）；需设计落地 manifest status + reader 闸门后重测。
- 真实 RDCW 缓冲区溢出源：属概率时序（禁止 sleep 撞概率）；已用 fake kernel 驱动**真实 reader 循环** + 真实 FS 观测面取证，不冒充真实溢出实测。
- 冷缓存/断电级持久化、1e6+ 规模崩溃恢复：不在本叶时间墙内（见 GAP_REPORT §5）。

---

## 5. 执行与证据

- 适配器命令（每案一次，墙 `case=120 / whole=120`；任务建议 whole=300 因需 `--approved-overrun` 审批，改用更严格 120，已在证据卷 §1.1 登记）：
  ```text
  python test_reports/_harness/test_entry_adapter.py \
    --script test_reports/f37/drift/anchor-discovery/lifecycle/evidence/probe_<case>.py \
    --case-id <case> \
    --evidence-dir test_reports/f37/drift/anchor-discovery/lifecycle/evidence/runs/<case> \
    --case-timeout-s 120 --whole-timeout-s 120
  ```
- 证据：`evidence/results/<case>.json`（含 observations / red_first / machinery / attribution）、
  `evidence/runs/<case>/**`（F40 九件套，orphans 全 0）、`evidence/result_matrix.json`。
- 无窗、无 dev/live、无共享核桥重启、无 pip；CUI 只读 import + 临时 data_dir，未写 `modules/**`。
- 测试自身缺陷 3 项已登记（§1.6 明细）：sqlite 跨线程连接、CAS 恢复字节来源错、一次资源门 BLOCKED——均修正后复跑，未写成产品红。

---

## 6. 写面自证

已写：`lifecycle/evidence/**`（脚本 / `results/**` / `runs/**` / `result_matrix.json` / `L5_EVIDENCE.md`）、
`lifecycle/drafts/L5_evidence-summary.md`。
未写：`public/**`、`.eureka/**`、`.anchors/**`、`modules/**`、cherry、`.trae/rules/**`、根 `AGENTS.md`、
`current-note.md`、`f37-drift-repair/**`、`f37-homura-s-gun/**`、`lifecycle/drafts/L1–L4`、`lifecycle/verify/**`、
`report_lifecycle/**`。
