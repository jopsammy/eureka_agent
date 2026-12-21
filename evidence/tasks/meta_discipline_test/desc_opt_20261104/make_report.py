#!/usr/bin/env python3
"""Build REPORT.md for the G0 description recall optimization."""
import json
from pathlib import Path

BASE = Path(r"D:\eureka_agent\test_reports\meta_discipline_test\desc_opt_20261104")
eval_set = json.loads((BASE / "eval_set.json").read_text(encoding="utf-8"))
rounds = [
    ("基线（当前 description）", "results_round0_baseline.json"),
    ("候选 A", "results_round1_A.json"),
    ("候选 B（最佳，已落地）", "results_round2_B.json"),
    ("落地后复跑", "results_round2_applied_confirm.json"),
]
data = {}
for label, fn in rounds:
    data[label] = json.loads((BASE / fn).read_text(encoding="utf-8"))
final = json.loads((BASE / "final_verification.json").read_text(encoding="utf-8"))
best_desc = (BASE / "candidate_B.txt").read_text(encoding="utf-8").strip()

lines = []
lines.append("# G0-meta-discipline-ritual · description 召回优化证据")
lines.append("")
lines.append("- 日期：2026-11-04")
lines.append("- 范围：仅 skill frontmatter `description`；未改 SKILL.md body / references / rules-7-a/b / AGENTS / ANCHORSHISTORY；未启 dev、未 git、未碰共享核/桥。")
lines.append("- 目标：让 agent 在**第一次实质工具调用后拿到第一个结果时**更容易召回本 skill。")
lines.append("")
lines.append("## 1. 方法与端点")
lines.append("")
lines.append("- 评测：`acp-skill-creator-6-1` 的触发评测（代理触发：给模型 skill description + 用户 query，判定 YES/NO），等价 Windows 安全脚本 `run_trigger_eval.py`（ThreadPoolExecutor，temperature=0）。")
lines.append("- 为什么不用 `run_loop.py` 直跑：其 `run_eval` 在 Windows spawn 下提交的是嵌套 worker（不可序列化），且会自动打开浏览器；本脚本复刻其代理触发 prompt，改用线程池，判据/阈值不变。")
lines.append("- 用例：20 例（10 should-trigger / 10 should-not），见 `eval_set.json`；每例跑 3 次，阈值 0.5。")
lines.append("- API：从根目录 `deepseekapi.md` 读取 url/key/modelid（报告不含 key）。")
lines.append("- **端点修正**：`deepseekapi.md` 的 `api.deepseek.cn` 在本机 DNS 不可解析；同 key 在 `api.deepseek.com` 可用（与 opencode provider 配置一致），故评测使用 `https://api.deepseek.com/v1`。备用 `deepseekapi-oc.md` 的 key 已过期（401），未使用。")
lines.append("- 迭代：基线 + 2 轮候选（A/B），达到目标即停（≤3 轮 / 20 例）。")
lines.append("")
lines.append("## 2. 最终 description（已落地，逐字）")
lines.append("")
lines.append("```text")
lines.append(best_desc)
lines.append("```")
lines.append("")
lines.append(f"- 字符数：{len(best_desc)}（<1024 硬上限）")
lines.append("")
lines.append("## 3. 20 例逐例结果")
lines.append("")
header = "| id | 类型 | 期望 | 类别 | 基线 | 候选A | 候选B | 落地复跑 |"
lines.append(header)
lines.append("|---|---|---|---|---|---|---|---|")
for item in eval_set:
    cells = []
    for label, _ in rounds:
        r = next(x for x in data[label]["results"] if x["id"] == item["id"])
        cells.append(f"{r['triggers']}/{r['runs']} {'✅' if r['pass'] else '❌'}")
    lines.append(
        f"| {item['id']} | {'trigger' if item['should_trigger'] else 'not'} | "
        f"{item['should_trigger']} | {item.get('category','')} | " + " | ".join(cells) + " |"
    )
lines.append("")
lines.append("## 4. 汇总（每轮）")
lines.append("")
lines.append("| 轮次 | passed | should-trigger 召回 | should-not 误召回 |")
lines.append("|---|---|---|---|")
for label, _ in rounds:
    s = data[label]["summary"]
    lines.append(
        f"| {label} | {s['passed']}/{s['total']} | {s['recall_should_trigger']:.0%} | {s['false_trigger_rate_should_not']:.0%} |"
    )
lines.append("")
lines.append("基线失败两例（候选 A/B 修复）：")
lines.append("- id=5（多模块共享口径）`两个模块都改完了，它们用的是同一份字段定义和 schema。` → 基线 1/3 FAIL。")
lines.append("- id=8（自写代码自审）`代码写完也跑通了，准备交付。` → 基线 0/3 FAIL。")
lines.append("")
lines.append("should-trigger 覆盖：eGPU 日志取证 / 报告审查 / 小作文调研与事实核查 / 自建看门狗有效性 / 多模块共享口径 / 自建产物独立核对 / 多独立部分 / 自写代码自审 / 多失效模式排查（中英各含 1 例）。")
lines.append("should-not 覆盖：闲聊 / 一步事实查询 / 纯紧急止血 / 单文件紧耦合小改 / 一步操作 / 单句翻译，并含 3 个 near-miss（单源单步日志查询 / 单文件错别字 / 看门狗紧急重启）用于边界检验。")
lines.append("")
lines.append("## 5. 四位置一致性与 body 不变")
lines.append("")
lines.append("| 位置 | SHA256 | 字节 | 行 | body 未变 |")
lines.append("|---|---|---|---|---|")
for label, f in final["files"].items():
    lines.append(f"| {label} | `{f['sha256']}` | {f['size']} | {f['lines']} | {f['body_unchanged']} |")
lines.append("")
lines.append(f"- 四位置逐字节一致：**{final['all_identical']}**")
lines.append(f"- body 全部未变：**{final['body_all_unchanged']}**（body SHA256 前后均为 `{final['files']['eureka_opencode']['body_sha256']}`）")
lines.append("- 改前快照：`.trae/documents/meta-discipline-ritual_20261104/p7a/snapshots/`")
lines.append("")
lines.append("## 6. 是否达成「首次 tool 后召回」目标")
lines.append("")
lines.append("- 在**本代理触发评测**上：达成。should-trigger 召回 100%，should-not 误召回 0%。")
lines.append("- **重要限定**：代理评测只把 description 与 query 交给模型判定，未复现运行时「多 skill 竞争 + 已有多轮上下文 + 首次 tool 结果显著性」；基线在原宽松用例上曾 100%，说明该评测存在**天花板效应**，不能单独证明运行时召回。真实运行时召回仍需人类活测/机测确认。")
lines.append("")
lines.append("## 7. 残余与下一阶段建议")
lines.append("")
lines.append("- 残余：运行时真实召回未验证（本轮未启 dev）；代理评测的天花板效应使「100%」不应被解读为运行时 100%。")
lines.append("- 下一阶段（主线程/中层委派动机 + 独立性判据 + 决策点重入）：")
lines.append("  1. **主线程/中层委派动机**：描述已覆盖「可并行/交给别人/自己收口」，但运行时仍需在**第一个结果后**把「是否换主体」变成显式决策点；建议在 SKILL.md body 的门里补「第一个结果后先问一句：结论是谁做的、谁核对」（body 本轮不动）。")
lines.append("  2. **独立性判据**：把「自建产物/自算数字/自写代码/自写报告」与「自己审自己不算独立验证」写成可观测谓词（已有，但需在运行时被触发）。")
lines.append("  3. **决策点重入**：真实失败样本显示规则在指涉物出现前被读取、之后未重激活；建议下一阶段设计「每个新结果/新失败类别/结论被推翻」时的重入提示（属 body/机制层，非本轮 description）。")
lines.append("  4. **运行时评测**：用真实 dev 会话（或机器活测）跑同一 20 例的端到端版，记录是否真的调用 `skill`，替代单轮代理判定。")
lines.append("")
lines.append("## 8. 本轮未做")
lines.append("")
lines.append("- 未跑 GN-004（本轮是 description 优化）。")
lines.append("- 未改 SKILL.md body、references、rules-7-a/b、AGENTS、ANCHORSHISTORY。")
lines.append("- 未启 dev、未 git、未碰共享核/桥。")

(BASE / "REPORT.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
print("wrote REPORT.md", len("\n".join(lines)))
