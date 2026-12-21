# anchor-alignment 组级包 · 范围与契约（SCOPE）

> 定位：**组级对齐包（group-level alignment package），非全局闭合**。本包只证明「135 篇锚点机械头合法（block=0）+ A/B 证据 hash 与真实文件对齐 + C 语义核查零改动完成」，不等于任务闭合、不等于 H-14f / F37 人类签收。
>
> 强制召回：本包执行节点已显式加载 `G0-zero-mask-meta-discipline-ritual`（Zero/lelouch）；向任何子节点派发时委派 prompt 逐字包含强制召回块并要求继续向下传递。

---

## 一、范围：135 = A5 + B86 + C44

| 组 | 名称 | 文件数 | claims | 路径根 |
|---|---|---:|---:|---|
| A | F701 四锚 + note | 5 | 5 | `.eureka/.anchors/specs/F701_eureka-prokaryon/`（spec.md / topology.md / tasks.md / checklist.md / note.md） |
| B | legacy S2 锚点文档 | 86 | 86 | `test_reports/f37/hsg/new_standard/documents/` |
| C | H-14 语义锚点 | 44 | 44 | `test_reports/f37/hsg/h14/documents/` |
| **合计** | — | **135** | **135** | — |

INVENTORY_135.json（脚本生成，非手写）：`total=135`，`by_group={A:5,B:86,C:44}`，`by_status={closed:30, declared:18, archived:86, unverified:1}`。

---

## 二、三组定义

- **A 组（F701）**：F701_eureka-prokaryon 任务四锚（spec / topology / tasks / checklist）+ note 的 anchor-header。基线 2 处 `claims[0].evidence[1].hash` 与真实文件不一致（L-03），需按真实文件字节对齐 `evidence.hash`。
- **B 组（legacy 86）**：`new_standard/documents/` 下 86 篇 legacy 锚点文档（全部 `status=archived`、`generation=2`、`provenance=legacy`）。基线 8 篇（S2_步1..8）`claims[0].evidence[0].hash` 与真实 `.anchors/S2_步N.json` 不一致（L-03），需对齐。
- **C 组（H-14 44）**：`h14/documents/` 下 44 篇语义锚点，`provenance` 全为 `declared`。基线机械头 0 violation / 0 block（PASS），本组**只做语义核查（状态/证据/关系/漂移候选）**，**零改动**。

---

## 三、组级契约（唯一写面）

1. **唯一写面** = A/B/C 指定文档**顶部 anchor-header JSON 块**。
2. **A/B 只对齐 `evidence.hash`**：按真实文件重新计算 sha256 并回填声明值。
3. **C 只做语义核查，零改动**：不写任何 C 文档。
4. **禁止改**：正文 / `body_hash` / `status` / `authority` / `generation` / `supersedes`（以及 `valid_until`、`relations`、`asserted_at` 等其他 header 字段）。
5. **不跑 dev / live**：本包不启动 dev 栈、核、桥、UI，不执行通道 B（MDLT）。
6. 所有改动仅限 header 内指定字段；正文残留与语义残余一律「上报不改」。

---

## 四、验收口径

- 分组 + 135 总数 **validator block 归零**：
  - A：`block=0`（基线 2 → 0）
  - B：`block=0`（基线 8 → 0）
  - C：`block=0`（基线 0 → 0，零改动）
  - ALL：`files=135 claims=135 violations=0 block=0 warn=0 verdict=PASS`
- 三组各自 validator PASS，且 ALL 合跑 PASS。
- 语义核查（C）完成 44/44，漂移候选逐条登记。

---

## 五、方法注记

- **validator 默认 `--max-files` 上限 64**；86 / 135 批必须显式 `--max-files 400`（并 `--max-claims 400`），否则会被上限截断，不得据此宣称全量通过。
- validator JSON 亦带 `--max-bytes 2097152`、`--timeout 120`（单跑墙 120s）。
- 复跑命令（示例，路径以实际安装位置为准）：
  ```
  python val_group.py A post
  python val_group.py B post
  python val_group.py C post
  python val_group.py ALL post
  ```
  底层等价：
  ```
  python <modules>/validators/anchor_validate.py <paths...> --json-out <out.json> --max-files 400 --max-claims 400 --timeout 120
  ```
- 原始基线快照（`_baseline_A.json` / `_baseline_B.json` / `_baseline_B.log.txt` / `_baseline_C.json`）已归入 `_raw/`（移动，不删除）。

---

## 六、三个 Homura 子会话 task_id（逐字）

| 组 | subagent_type | task_id |
|---|---|---|
| Batch A | Homura | `ses_e081628feffewgyLJTdpOmJ2cJ` |
| Batch B | Homura | `ses_e0811648affe3sukrL5P0QEMyP` |
| Batch C | Homura | `ses_e080540feffe4XP7z6t7pCI1kX` |

> 台账口径：task_id 由拉起方从 task 工具返回结果逐字捕获；本包（scribe 叶）只读登记，不改动锚点文档、不写 current-note。

---

## 七、输入源（只读）

- `C:\Users\jopsa\AppData\Local\Temp\opencode\anchor_tools\out\` 下：
  `VALIDATION_A_post.json` / `VALIDATION_B_post.json` / `VALIDATION_C_post.json` / `VALIDATION_ALL_post.json`、
  `HASH_A_pre.json` / `HASH_A_post.json` / `HASH_B_pre.json` / `HASH_B_post.json`、
  `DIFF_SUMMARY.txt` / `MTIMES.txt` / `C_DIGEST.txt` / `C_REL_CHECK.txt` 等。
- `alignment/_raw/`：原始基线快照。
- `INVENTORY_135.json`：`make_inventory.py` 只读扫描 135 篇 header 生成。

---

## 八、三段交接

- **(1) 工程过程**：读取只读输入 → 脚本生成 INVENTORY_135.json → 写 A/B/C 分组报告与 CHANGES/DRIFT JSON → 聚合 VALIDATION_AFTER.json → 写组级总报告。
- **(2) 交接状态**：**已闭合**（本组级包范围内）。三组报告、变更清单、漂移候选、总报告、inventory、validator 聚合均落盘于 `alignment/`。
- **(3) 最终结果**：A/B/C/ALL validator 全部 PASS、block=0；A 改 2 字段、B 改 8 字段、C 零改动；残余 8 条见 `ALIGNMENT_GROUP_REPORT.md` §七。**全局闭合：否**（本包为组级对齐包）。
