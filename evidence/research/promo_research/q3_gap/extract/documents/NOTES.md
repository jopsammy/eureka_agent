# R4 · 变更档对账 + 早期（7/31–8/13）补漏 — NOTES.md

> 角色：Q3 缺口重抽 · 叶 R4（只读调研，唯一写面 = `test_reports/promo_research/q3_gap/extract/documents/`）
> 截止：2026-12-07｜对象：`.trae/documents/**`（2,560 md）＋ `decisions_final.json`（314）＋ `wave2/early`（11）＋ archive/agent 锚点
> 复算脚本（本目录）：`_analyze.py`（计数/日期/引用比对）、`_map.py` / `_map2.py`（工作项聚类映射）、`_evidence.py`（证据覆盖）、`_sample_absent.py`（分层抽样）、`_local_human.py`（局部决策行扫描）、`_build_output.py`（汇总 JSON）。
> 产出：`decisions_docs_early.json`（唯一结构化结论）；`_analysis*.json` / `_evidence*.json` / `_map*.json` / `_sample_absent_digest.txt` / `_local_human_candidates.txt`（过程证据）。

---

## 一、一句话结论

- **文档层非缺口**：2,560 md → 1,396 dated → 2,052 含人类标记（dated 1,154）→ 981 人类主导 = **316–409**（÷2.4–3.1）；314 ≈ 981÷3.13，与带**上缘基本重合（偏差 <1%）**，属抽样不确定性内。
- **朴素“漏项”不是决策漏项**：863 篇未直接引用 / 742 个 absent 簇，绝大多数是实施/修复/设计记录（把「人类裁决」当上下文引用）或同一决策子产物；30 篇分层抽样中 **0 条独立文档层决策被漏**。
- **唯一真实文档层缺席** = 2026-12-05 IDE 文件操作四项裁决（在飞未闭合，非历史漏读）。
- **早期 7/31–8/13 已被 314 覆盖（10 条）**；early 分片净新增落入窗口的 4 条（EARLY-01/03/04/11）均已并入 314；边界候选 0–3 条（多为 S1 集成期反馈，疑折叠），不为凑数单列。

---

## 二、对账方法（口径可复算）

### 2.1 文档计数口径（与 q3_gap 同位）
- `dated` = 文件名 `YYYYMMDD` 前缀；`human marker` = 正文同时命中「人类主体 × 决策动词」（正则同 `source_d_docs.py`），另计 `[V]`。
- 实测：`total_md=2560 / dated=1396 / human_mark_all=2052 / human_mark_dated=1154 / v_all=587 / v_dated=170`。
- 人类主导 dated 比例取 **0.85**（q3_gap 40 篇抽样的 23/27 dated 点估计）→ 981；`÷3.1 / ÷2.4` = **316 / 409**。
- **314 的等价比值 = 981/314 ≈ 3.13 docs/决策** —— 紧贴 2.4–3.1 带上缘，不与“缺口”矛盾。

### 2.2 引用比对口径（判断“漏项”）
- 取 314 全部 `source_main` basename 为“被直接引用的证据文档集”（distinct 296；含 current-note/ANCHORHISTORY 引用为裸名/锚点行）。
- 结果（`_analysis.json` / `_evidence.json`）：
  - dated 人类标记非快照文档 **1,120**；聚类为工作项 **1,112**；
  - 其中被某 314 条目 `source_main` 直接引用 **257**；**未被直接引用 = 863 篇**；
  - 与 **全部** 管线证据（wave2 各分片 + draft + final 的 source_main/aux，distinct 563 文档）比对：**742 个工作项簇从未作为任何决策证据**。
- **±3 天日期覆盖：orphan（附近无任何 314 条目）= 0** —— 不存在“日期上孤立、完全无对应决策”的文档簇。

### 2.3 抽样审计（把“未引用”判成决策/非决策）
- 从 742 absent 簇中按 **每月 6 篇 × 5 月**（确定性步长）抽 **30 篇**，读标题/status/前 40 行（digest 见 `_sample_absent_digest.txt`）。
- 分类结果：**agent 工作记录/子产物/上下文引用 26｜L3 微决策 3｜真实在飞决策 1｜独立文档层漏项 0**。
- 判据：
  - “上下文引用” = 记录里出现「人类裁决/批准」但指向**别处已计入**的决策（如 f13 D1–D12 由 Q3-S09-39 伞条目覆盖）；
  - “L3 微决策” = 单次选择/确认（例：2026-09-14「T4 做失败/取消独立标记」、2026-08-17「用户视作通过」）——按缺口分析归 **L3 层**，不属于“文档事件漏项”；
  - “在飞” = 决策真实但分支未闭合、未进 wave2 证据（2026-12-05 IDE 文件操作）。

---

## 三、Task 1 结论：文档层非缺口

| 项 | 值 |
|---|---:|
| md 总数 | 2,560 |
| dated | 1,396（8月115 / 9月257 / 10月408 / 11月487 / 12月129）|
| 人类标记（全 / dated） | 2,052 / 1,154 |
| 人类主导 dated 估计 | 981 |
| 文档层决策带（÷2.4–3.1） | 316–409 |
| 314 等价比值 | 3.13 docs/决策（带宽上缘）|
| 朴素未引用（篇 / 簇） | 863 / 742 |
| 抽样独立漏项 | **0** |
| 真实在飞未登 | **1**（2026-12-05 IDE 文件操作）|

**过度合并判定**：
- 事件粒度合并（同批多子选项折叠）是**冻结口径**（`METHOD §一`：319 子选项另记；`decisions_final.dedup` 58 合并组/130 成员）。逐条抽查未见“把**独立**决策错误压成一条”的实例：被伞条目吸收者（如 f13 D1–D12 → Q3-S09-39；S4.5 冷藏批 → Q3-008）原本即同批/同主题。
- 因此“文档层非缺口”成立；“书目被过度合并”的假说**未获得实证支持**。

**doc-layer 残余漏项清单（1 条，在飞）**：
- `DOCMISS-01` / 2026-12-05 / `20261205_模块8_IDE资源树文件操作协同.md:1189` —— 人类四项裁决（排序=C 等待隔壁支线 / 系统剪贴板=降级 IDE 内部 / 追加“资源管理器中显示” / 重命名=A）。status=进行中、契约 1.2.0 awaiting_human → 建议**闭合后补登**，不计为历史漏读。

---

## 四、Task 2 结论：早期 7/31–8/13 已被覆盖

- 窗口内 **dated 文档 49 篇 / 人类标记 41 篇**（正则过宽，参见 §六）。
- 314 中 **date ∈ [08-04, 08-13] 的条目 = 10 条**：
  EARLY-01(08-04 表现层基底) / EARLY-02(08-05 S0 闭合) / W2-202608-02(08-07 claudecode 铲除) / W2-202608-24(08-08 A3 桥接) / EARLY-03(08-11 真 Homura) / EARLY-04(08-11 U0 model) / EARLY-05(08-11 S2-b) / W2-202608-28(08-11 S1 闭合) / Q3-100(08-13 s2-continuity) / W2-202608-05(08-13 Homura 深化)。
- `wave2/early`（S0–S3a，08-03→08-21）净新增 7：**落入窗口的 EARLY-01/03/04/11 已全部并入 314**；EARLY-07/08（08-14）、EARLY-10（08-21）在窗口外。
- **边界候选（未单列，0–3 条）**：
  - 2026-08-07「Cherry API server 端口鲁棒性（23333 EADDRINUSE）」人类实测发现（`20260807_Cherry_API服务器端口鲁棒性.md:4`）；
  - 2026-08-07「Eureka 一键启动三点体验诉求」（`20260807_Cherry_Eureka一键启动.md:4`）；
  - 约 08-06/07「S1 spec 人类批准」（多篇 08-07 文档作为前置出现，无独立日期/原话）。
  - 处置：均为 **S1 集成期人类反馈**，疑被 S1 闭合（W2-202608-28）或 08-04 架构决策折叠；按“不为凑数硬加”不单列。
- **窗口净新增确认 = 0**。

---

## 五、存疑与诚实边界（显式登记）

1. **85% 是点估计**：来自 23/27 dated 抽样；若真实比例 82%，则 1,154×0.82 = 946 → ÷3.1 = 305，314 反而**高于**带；若 88% → 1,015 → ÷3.1 = 327。故 314 与文档层是**同量级**，非缺口；精确带宽依赖抽样比。
2. **HUMAN×VERB 正则过宽**：会把“待人类裁决”“请人类确认”“人类裁决过 X（上下文）”一并计入，故 2,052/1,154 是**上界**，真实“人类主导”应小于此；这也是 863/742 朴素差集偏大的主因。
3. **`Q3-095` date 为空字符串**（真实主题 = 2026-11 r16_6 支线）：任何按日期切片/字典序会把它误纳入最早窗口。**不影响 314 总计数，仅影响切片**，建议组 lead 修 date。
4. **document 证据比对只认 source_main/aux 的 basename**：同一决策可能仅由 spec / current-note / ANCHORHISTORY 承载，导致“文档未直接引用”被高估；40 篇抽样已证其不改变结论。
5. **2026-12-05 IDE 文件操作**：文档自述“契约 1.2.0 awaiting_human”，决策可能随后被推翻/调整；本报告按“在飞真实决策”登记，**不作 314 漏项追责**。
6. **未读全 863/742 篇**：只做 30 篇分层抽读 + 结构（orphan=0）+ 全量正则扫描（223 篇含局部决策行、167 篇含非“待裁”行）；若人类要求逐篇定罪，需另派叶全读。

---

## 六、复算命令（PowerShell，经 Python 调 node 无涉）

```powershell
$env:PYTHONIOENCODING='utf-8'
python -X utf8 D:\eureka_agent\test_reports\promo_research\q3_gap\extract\documents\_analyze.py
python -X utf8 D:\eureka_agent\test_reports\promo_research\q3_gap\extract\documents\_evidence.py
python -X utf8 D:\eureka_agent\test_reports\promo_research\q3_gap\extract\documents\_sample_absent.py
python -X utf8 D:\eureka_agent\test_reports\promo_research\q3_gap\extract\documents\_build_output.py
```

产物：`decisions_docs_early.json`（结论）＋ `_analysis*.{json,txt}` / `_evidence*.{json,txt}` / `_map*.{json,txt}` / `_sample_absent_digest.txt` / `_local_human_candidates.{json,txt}`（过程）。
