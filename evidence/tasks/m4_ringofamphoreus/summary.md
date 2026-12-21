# M4-ringofamphoreus（别名：翁法罗斯之环）· 制作与召回实验总结

> **结论先行**：skill 双侧同文落盘（`.opencode/skills/M4-ringofamphoreus/` + `.eureka/skills/M4-ringofamphoreus/`）；description 末显式含「别名：翁法罗斯之环」；最终 60 组召回 **trigger 30/30 + not 30/30（60/60）**。该结果只证明 **description 召回表现**，不证明技能内容一般性已充分，也不替代"一次真实跨线实践"（见 §7 局限）。

## 1. 产物

| 项 | 值 |
|---|---|
| 双侧落点 | `.opencode/skills/M4-ringofamphoreus/`、`.eureka/skills/M4-ringofamphoreus/` |
| 双侧一致性 | 8 个文件 SHA256 一致（SKILL.md 字节相同） |
| 文件 | `SKILL.md`、`skill-canvas.md`、`references/01~06` |
| 别名 | description 末尾逐字：「别名：翁法罗斯之环」 |
| description 长度 | 981 字符（<1024） |
| description sha256 | `a9d3f3fbfde036ddae17e4605ede87bb31f672fd1938103fc9790772e35a3631` |
| body sha256 | `c3ab77bc29641b675c98416daab12b90980a82f48cb90b902fbab874b50b849e` |
| 制作流程 | 显式调用 `acp-skill-creator-6-1`（Skill 工具）+ 先写 `skill-canvas.md` |

## 2. 用例集（60 组）

- **30 should-trigger + 30 should-not**；语义发散、跨 18 类别、跨领域、跨长度。
- 长度桶：trigger = short 10 / medium 18 / long 2；not = short 18 / medium 8 / long 4。
- 用例：`cases.json`（机器）；`cases.md`（分布矩阵 + 清单）；由 `_tools/make_cases.py` 生成。
- trigger 覆盖：别名 6 / 父中层主持 5 / 权威代表 5 / 显式召回 TSL 4 / 共识与任务安排 4 / 独立修复拓扑 4 / 多域长场景 2。
- not 覆盖：单模块小改 4 / 闲聊·查询·解释·翻译 4 / 单向派活 3 / 组内分工 3 / **纯 TSL 协议细节 4** / 其他技能 4 / 文档处理 4 / 长负例 4。
- 每例 5 次独立请求；判据沿用冻结协议：trigger 需 5/5，not 需 0/5；解析失败即该例不通过。

## 3. 评测协议与唯一入口

- 唯一入口：`test_reports/_harness/test_entry_adapter.py`（F40）。所有正式跑均经适配器，未直跑。
- 模型：`deepseek-flash`；`base_url=https://api.deepseek.com/v1`；`temperature=0`；`max_tokens=2048`。
- Key：根目录 `deepseekapi.md`；评测器只打印 `key=***`，**key 未打印、未落盘**。
- 并发 `--workers 5`、`--runs 5`、`--max-seconds 250`；adapter `case 270s / whole 300s`（`--approved-overrun --approval-ref m4-ringofamphoreus-20261108`）。
- 判据读取：`<out>.summary`（非 adapter PASS 单独替代）。

## 4. 轮次与结果

| 轮次 | description | trigger | not | 合计 | 失败例 | adapter wall | 证据目录 |
|---|---|---:|---:|---:|---|---:|---|
| 基线 | desc@696 | 25/30 | 28/30 | 53/60 | T05,T19,T20,T26,T28,N15,N17 | 172.6s | `adapter_baseline/` |
| cand_v1 | desc@927 | 28/30 | 30/30 | 58/60 | T17,T20 | 135.9s | `adapter_cand_v1b/` + `adapter_cand_v1c/`（断点续跑） |
| cand_v2 | desc@966 | 30/30 | 30/30 | 60/60 | — | 135.9s | `adapter_cand_v2/` |
| **final（review 后）** | **desc@981** | **30/30** | **30/30** | **60/60** | — | **129.2s** | `adapter_final_v2/` |

- 基线失败原因分两类：①**漏召回**（问"流程怎么落地/各节点召回/独立拓扑/组级语义层"被模型判成纯咨询）；②**误召回**（纯 TSL 监听/锚点写法被拉进本技能）。
- 调优动作：把"应用/设计咨询也算触发""八节点召回口令/避免只在开头喊一句""协商拓扑≠修复拓扑/组级语义层"写进 description；同时保留"只问 TSL 协议条款（监听节奏/锚点节写法/阻塞唤醒）不触发"的排除项。
- final 与 cand_v2 差异：review 后补「使用时须并载 TSL」并精简措辞，description 966→981；重跑仍 60/60。

### 资源事件（如实记录）

- `adapter_cand_v1/`：preflight `BLOCKED(resource_avail_low)`（avail 6116.5MB < 6144），未 spawn，wall 0.013s。非产品红。
- `adapter_cand_v1b/`：运行到 103.7s 时 `aborted=resource avail=6141MB`（距阈 3MB），已完成 202/300 run；**断点续跑** `adapter_cand_v1c/` 补完 98 run，最终 rc=0。非产品红，保留为诚实资源记录。

## 5. 指纹（可复算）

```text
final_desc sha256 = a9d3f3fbfde036ddae17e4605ede87bb31f672fd1938103fc9790772e35a3631
body sha256       = 5d591e044e32be99aa29d9f29f3876dbf4a0fb201e99b477d3e331b27257c5ff
cases sha256      = 7c82555a8f5ccaae775a3f9bbeec453cebca03a34ad049f6a19f8a902c04b87f
```

> **说明**：GN-004 review 后再改了 SKILL.md 正文（ref05/§六/§八/§九的测试纪律措辞），**description 未变**（仍是 a9d3…），故 final 召回结果继续有效；`final_results.description_sha256` 与当前 `final_fingerprint.desc_sha256` 一致。body 哈希更新为 5d591e…。

复算：`python -X utf8 test_reports/m4_ringofamphoreus/_tools/fingerprint.py --skill-md .opencode/skills/M4-ringofamphoreus/SKILL.md --out ...`

## 6. 独立审查（GN-004）

- 拉起：`task(subagent_type="GN-004")`，`task_id = ses_e47a92156ffebg6TRBregmiq12`。
- 结论：**警示放行（CAUTION-PASS），无 HARD、无 SOFT_BLOCK**；观察项 19（中 10 / 轻 9）。
- 已处置（P1/P2）：
  - R-2：步 7 若改 owner/顺序/写面 → 视同任务安排变更，按 I-12 二次逐方确认（SKILL §五/§六 + ref 04）。
  - C-1：节点 2 改为"父中层写锚点 v0；各方各自停手登记"，消除"代表写 v0"矛盾（SKILL §四 + ref 03）。
  - B-1：description 增"使用时须并载 TSL 并按节点召回"（981 字符）。
  - R-1：补"父中层本身是子代理 → 不得直接 question，闸门包逐级上送"（SKILL §七）。
  - G-1/M-2：ref 05 §三 改为"引用所在工程测试纪律，非本技能专属"，移除 STALL 等本仓口径。
  - M-1：版本行移除工作流编号，来源/案例移入 ref 06。
  - B-2：§一 增"TSL 直接回复出口三条件"不触发项。
- 未再跑第二轮 GN-004（CAUTION-PASS 且无 SOFT_BLOCK，按协议记录后放行）；上述修正可在下一轮 RT-01 回灌时复核。

## 7. 局限与未落（不得据此宣称达标）

1. **60 组实验只测 description 召回**，不测技能内容的执行有效性/一般性。`60/60` 不能被解读为"方法已充分"。
2. **证据独立性局限**：单模型（deepseek-flash）、`temperature=0`、每例 5 次≈确定性重复，不等于 5 个独立样本；部分 trigger 用例句式与 description 有构造性重合（GN-004 G-5/E-4）。
3. **一次真实跨线实践（B2-05 验收第 3 项）本次未执行**：本目录只有 skill 制作 + 召回实验，无真实 episode 执行证据（GN-004 E-6）。该闭环依赖与 RT-01 串接。
4. **加载面可索引性未实测**：未改 `.eureka/config/load-list.json`（属 f29）；skill 是否被运行期加载需另行确认。
5. **f25 落点登记未做**：本批只做双写落盘；如需 f25 登记/load-list，请由对应 owner 处理。
6. 资源曾两次触边（preflight 6116MB / 运行 6141MB）；已如实记录并断点续跑，非产品红。
7. `quick_validate.py` 对名称报 kebab-case 警告（`M4-ringofamphoreus` 含大写）；**与既有 `M4-tenstoneheartslaws` 相同**，属项目系列前缀约定，非本 skill 缺陷；名称按人类指定保留。

## 8. 证据清单

```text
test_reports/m4_ringofamphoreus/
  cases.json / cases.md
  _tools/{eval_trigger.py, skill_desc.py, fingerprint.py, make_cases.py}
  baseline_desc.txt / baseline_fingerprint.json / baseline_results.json / baseline_ckpt.jsonl
  cand_v1.txt / cand_v1_fingerprint.json / cand_v1_results.json / cand_v1_ckpt.jsonl
  cand_v2.txt / cand_v2_fingerprint.json / cand_v2_results.json / cand_v2_ckpt.jsonl
  final_desc.txt / final_fingerprint.json / final_results.json / final_ckpt_v2.jsonl
  final_pre_review_results.json      # review 前最终跑（desc@966）
  adapter_baseline/ adapter_cand_v1/ adapter_cand_v1b/ adapter_cand_v1c/ adapter_cand_v2/ adapter_final/ adapter_final_v2/
```
