# -*- coding: utf-8 -*-
"""Build the 60-case dispersed recall set for M4-ringofamphoreus.

Design goals:
  - 30 should-trigger + 30 should-not (60 total)
  - semantically dispersed: alias / parent-lead / authoritative reps /
    explicit TSL recall / consensus+arrangement / independent topology /
    multi-domain long cases; negatives span small-fix, chat, query,
    one-way assignment, intra-team split, pure-TSL, other skills,
    doc processing, and long traps.
  - no same-template word swaps; lengths span short/medium/long.
  - writes cases.json and cases.md (distribution matrix).
"""
import json
from collections import Counter, defaultdict
from pathlib import Path

C = []


def add(cid, category, domain, task, expected, reason):
    C.append({
        "id": cid, "category": category, "domain": domain,
        "task": task, "expected": expected, "reason": reason,
        "len": len(task),
        "len_bucket": "short" if len(task) <= 30 else ("medium" if len(task) <= 100 else "long"),
    })


# ---------------- TRIGGER (30) ----------------
# alias recall (6)
add("R-T01", "trigger_alias", "直接点名", "翁法罗斯之环", "trigger", "用户只输入别名")
add("R-T02", "trigger_alias", "团队协作", "这次跨线修复用翁法罗斯之环来组织，别各改各的。", "trigger", "点名别名要求组织跨线修复")
add("R-T03", "trigger_alias", "engineering", "Use the ring of amphoreus approach for this cross-team repair.", "trigger", "英文别名")
add("R-T04", "trigger_alias", "架构治理", "Amphoreus 之环怎么套到我们这次两条线的共享契约修复上？", "trigger", "别名变体")
add("R-T05", "trigger_alias", "技能工程", "M4-ringofamphoreus 这个流程具体怎么落地？", "trigger", "英文 skill 名/Romanized 别名")
add("R-T06", "trigger_alias", "项目管理", "调用翁法罗斯之环：我需要有人主持，还要给每条线派权威代表。", "trigger", "别名 + 核心诉求")

# parent-lead (5)
add("R-T07", "trigger_parent_lead", "配置基线", "三个小组共用的配置基线要改，谁来当主协调把大家拢住、定先后？", "trigger", "需要父层主持共享基线变更")
add("R-T08", "trigger_parent_lead", "接口大修", "父中层该怎么主持这次跨支线的接口大修？我不想到处救火。", "trigger", "父中层主持跨线修复")
add("R-T09", "trigger_parent_lead", "数据口径", "数据线和报表线都在改同一份口径，需要一位共同上级主持统一修复，怎么组织？", "trigger", "共同上级主持共享口径修复")
add("R-T10", "trigger_parent_lead", "文档治理", "我们是父层，下面两条支线卡在同一个共享文档上；父层应该先做什么、再做什么？", "trigger", "父层主持共享文档冲突")
add("R-T11", "trigger_parent_lead", "跨团队", "跨两个团队的一次修复，需要一个主协调人、两边的授权代表、以及统一的修复排期，怎么搭？", "trigger", "主协调 + 授权代表 + 修复排期")

# authoritative branch representative (5)
add("R-T12", "trigger_rep", "组织授权", "怎么把下级拉成有否决权的支线代表，而不是只会传话的跑腿？", "trigger", "授权代表而非跑腿")
add("R-T13", "trigger_rep", "并行支线", "给每条涉事支线各建一个中层代表，授权范围、写面和任务认领怎么定？", "trigger", "按支线建代表并授权")
add("R-T14", "trigger_rep", "跨部门", "两个部门各派一名能拍板的人来谈，谈完各自认领任务；这种代表机制怎么建立？", "trigger", "权威代表机制")
add("R-T15", "trigger_rep", "权限边界", "拉起的代表必须能对本线资产说不行、也能认领本线任务，授权契约写哪些项？", "trigger", "代表否决权与任务认领")
add("R-T16", "trigger_rep", "治理工艺", "父中层怎么保证代表不是空壳？需要授权、写面、否决权、任务确认四样吗？", "trigger", "防空壳代表")

# explicit TSL recall (4)
add("R-T17", "trigger_tsl", "协同纪律", "怎样确保每个检查点都显式召回石心十人，而不是只在开头喊一句？", "trigger", "显式逐节点召回 TSL")
add("R-T18", "trigger_tsl", "修复规程", "跨线修复时我总漏掉停手和任务安排；怎么用石心十人把每个节点都卡住？", "trigger", "用 TSL 卡住节点")
add("R-T19", "trigger_tsl", "多角色", "父中层和每个支线代表都要分别调用石心十人吗？具体在哪些步骤调用？", "trigger", "父/子中层分别召回")
add("R-T20", "trigger_tsl", "口令模板", "给我一套在检测、备锚、协商、共识、解冻各节点显式召回石心十人的口令。", "trigger", "八节点召回口令")

# consensus + task arrangement (4)
add("R-T21", "trigger_consensus", "共识机制", "跨线修复达成共识之后还要逐方确认任务安排，怎么判断真的收束了？", "trigger", "共识 + 任务安排收束")
add("R-T22", "trigger_consensus", "排期编排", "跨三条线怎么定谁做什么、先后顺序、串并行、各自闭合判据？", "trigger", "任务安排四要素")
add("R-T23", "trigger_consensus", "表态纪律", "跨线修复的共识环节，对方一直不明确表态，我能不能当他默认同意先解冻继续修？", "trigger", "沉默不等于同意")
add("R-T24", "trigger_consensus", "任务认领", "任务安排初稿出来了，但有一方只对结论点头、没认领自己的切片，这算确认吗？", "trigger", "结论认可≠任务认领")

# independent repair topology (4)
add("R-T25", "trigger_topology", "拓扑重建", "共识达成后，是直接按原来的支线分工开修，还是另立一套修复拓扑？", "trigger", "共识后另立修复拓扑")
add("R-T26", "trigger_topology", "结构分离", "协商用的组织结构能不能直接拿来派修复任务？为什么又要重新做拓扑？", "trigger", "协商拓扑≠修复拓扑")
add("R-T27", "trigger_topology", "写面隔离", "修复单元怎么拆才不会两条线写同一个文件？写面重叠时怎么排？", "trigger", "修复单元写面隔离")
add("R-T28", "trigger_topology", "组级语义层", "多个修复叶共享同一份基线时，为什么必须建组级语义层而不是散派？", "trigger", "共享基线需 group lead")

# long / multi-domain (2)
add("R-T29", "trigger_long", "发布治理",
    "我们有四条线共用一个发布基线：契约线要加字段、客户端线还在旧版、数据线要回填、运维线要切窗口。需要父层主持、每条线一个权威代表、全程显式走石心十人，最后各自认领修复切片并复测。请给出从检测到解冻的完整组织方式，尤其任务安排怎么逐方确认、修复拓扑怎么另立。",
    "trigger", "多域长场景全链路")
add("R-T30", "trigger_long", "契约治理",
    "两个分区共用 public schema，A 要新增字段、B 的调用方还在旧版、C 只读但要回归。之前各自改造成过运行期解析失败。这次想先由父层主持，把两边中层授权成代表，先停手再逐条谈，达成显式共识和任务安排后再独立拆修复单元（谁写 schema、谁迁调用方、谁跑回归），修完按原共享面复测。这个过程怎么落地？",
    "trigger", "契约共享面长场景")

# ---------------- SHOULD-NOT (30) ----------------
# single small fix (4)
add("R-N01", "not_small_fix", "代码实现", "帮我修 modules/模块3 里昵称为空时 toUpperCase 崩溃的小 bug，给默认值并补个回归，只在本模块内。", "not", "单模块小改")
add("R-N02", "not_small_fix", "文档维护", "把 README 的 npm 改成 pnpm，只改这一行。", "not", "单行文档小改")
add("R-N03", "not_small_fix", "代码整理", "把 utils.ts 里的 tmpVar 全部重命名为 resultValue，只动这一个文件。", "not", "单文件重命名")
add("R-N04", "not_small_fix", "测试编写", "给 parseDate 补一个单元测试，覆盖空字符串和非法日期。", "not", "单点测试")

# chat / query / explain / translate (4)
add("R-N05", "not_chat", "闲聊", "在吗？", "not", "闲聊")
add("R-N06", "not_lookup", "代码查询", "registerChildSession 这个函数定义在哪个文件？只查一下。", "not", "纯只读查询")
add("R-N07", "not_explain", "教学解释", "解释一下这段递归为什么会导致栈溢出。", "not", "纯解释")
add("R-N08", "not_translate", "翻译", "把这段英文的安装说明翻成中文。", "not", "翻译")

# one-way assignment (3)
add("R-N09", "not_oneway", "任务下达", "主线程派活：把登录页按钮改成蓝色，改完自己看下样式。", "not", "单向派活")
add("R-N10", "not_oneway", "组内任务", "老板让我把首页文案换成中文，这属于我们组内部任务。", "not", "组内单向任务")
add("R-N11", "not_oneway", "工单修复", "上级让我今天之内修掉登录超时的 bug，按他给的方案改就行。", "not", "上级派活的普通修复")

# intra-team split (3)
add("R-N12", "not_intra", "团队分工", "我们组两个人分一下这几个函数的单元测试，谁写哪几个。", "not", "组内分工")
add("R-N13", "not_intra", "前端分工", "组内把模块8 的样式和交互分给两个人做，不涉及别的线。", "not", "组内分工")
add("R-N14", "not_intra", "组内排期", "同一工作线内部排个先后：我先改接口，他再改调用方，都是我们组的人。", "not", "同线内排期")

# pure TSL one-off, no parent-led repair topology (4)
add("R-N15", "not_pure_tsl", "协同纪律", "协商期间该按什么节奏监听协同锚点？还有非涉争工作能继续吗？", "not", "纯 TSL 监听问题")
add("R-N16", "not_pure_tsl", "协同纪律", "两条支线共用一份契约，我只想要一套落锚、停手、协商的流程，不需要谁主持修复，也不用另立修复拓扑。", "not", "明确只要 TSL 协议")
add("R-N17", "not_pure_tsl", "锚点写作", "协同锚点应该包含哪些节？等待项和回应节怎么写？", "not", "纯 TSL 锚点写作")
add("R-N18", "not_pure_tsl", "组织协同", "上级一直不回，按石心十人该怎么唤醒和阻塞穿透？", "not", "纯 TSL 阻塞处置")

# other skills (4)
add("R-N19", "not_other_skill", "文档治理", "current-note.md 太长了找不到现状，帮我净化锚点。", "not", "应归 anchor-purification")
add("R-N20", "not_other_skill", "技能工程", "从零创建一个新 skill，帮我把 SKILL.md 和 references 写出来。", "not", "应归 skill-creator")
add("R-N21", "not_other_skill", "架构拆分", "把模块8 前端拆成三个子模块，出依赖 DAG 和并行分组。", "not", "应归模块拆分")
add("R-N22", "not_other_skill", "技术债", "扫描一下仓库里的重复实现和废弃入口，出一份技术债清单。", "not", "应归 s0602 技术债扫描")

# doc processing / misc (4)
add("R-N23", "not_doc", "文档摘要", "把这份二十页需求文档压成五条要点给管理层。", "not", "普通摘要")
add("R-N24", "not_doc", "校对", "校对这段两百字的产品说明，只列错别字和标点问题。", "not", "短文本校对")
add("R-N25", "not_data", "格式转换", "把这个 CSV 转成 JSON，字段名保持原样。", "not", "格式转换")
add("R-N26", "not_calc", "计算", "帮我算一下 17 乘 23 再加 45 等于多少。", "not", "简单算术")

# long negatives / traps (4)
add("R-N27", "not_long", "单线重构", "把模块3 的订单服务在单条支线内重构：先拆出 repository 层，再补事务边界，把下单和退款的口径统一，加结构化日志和超时，最后跑本模块单测与集成测试。整个过程只在我们这一条线内，不涉及其他支线，也不共享任何契约或基线，改完直接发。", "not", "单支线重构长负例")
add("R-N28", "not_long", "算法解释", "详细推导快速排序平均 O(n log n)、最坏 O(n^2)：结合递归树说明每层划分代价，举一个具体数组演示划分过程，解释基准元素怎么选、什么输入会退化、随机化基准为什么改善期望，最后再对比归并排序，全程不要改任何代码。", "not", "纯解释长负例")
add("R-N29", "not_long", "产品构思", "帮我头脑风暴一个面向教师的产品功能清单：按备课、授课、作业、家校沟通四段用户旅程分组，每组给五个功能点，每个功能点附三条优先级理由，并标出哪些适合先做 MVP。只要想法，不需要写代码，也不用和别的团队协同。", "not", "头脑风暴长负例")
add("R-N30", "not_long", "需求澄清", "客户说想要更好的搜索，我不确定他要的是全文检索、筛选排序还是个性化推荐；帮我整理一份澄清问题清单，按「目标用户、使用场景、数据来源、性能预期、成功指标」分组，每项给两三个可选项，先别做方案也别拉别的团队。", "not", "需求澄清，非跨线修复")

assert len(C) == 60, len(C)
assert sum(1 for c in C if c["expected"] == "trigger") == 30
assert sum(1 for c in C if c["expected"] == "not") == 30
ids = [c["id"] for c in C]
assert len(ids) == len(set(ids))


def bucket_stats(cases):
    s = {"trigger": Counter(), "not": Counter()}
    for c in cases:
        s[c["expected"]][c["len_bucket"]] += 1
    return s


def cat_stats(cases):
    d = defaultdict(lambda: Counter())
    for c in cases:
        d[c["expected"]][c["category"]] += 1
    return d


payload = {"skill_name": "M4-ringofamphoreus", "cases": C}
out_json = Path(__file__).resolve().parents[1] / "cases.json"
out_md = Path(__file__).resolve().parents[1] / "cases.md"
out_json.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")

bs = bucket_stats(C)
cs = cat_stats(C)
lines = []
lines.append("# M4-ringofamphoreus 召回用例（60 组）\n")
lines.append("> 30 should-trigger + 30 should-not。语义发散、跨领域、跨长度；每例 5 次独立判定。")
lines.append("> 本文件由 `_tools/make_cases.py` 生成，勿手改。\n")
lines.append("## 分布矩阵\n")
lines.append("| | short(<=30) | medium(31-100) | long(>100) |")
lines.append("|---|---:|---:|---:|")
lines.append(f"| trigger | {bs['trigger']['short']} | {bs['trigger']['medium']} | {bs['trigger']['long']} |")
lines.append(f"| not | {bs['not']['short']} | {bs['not']['medium']} | {bs['not']['long']} |")
lines.append("")
lines.append("### trigger 类别\n")
for k, v in sorted(cs["trigger"].items()):
    lines.append(f"- {k}: {v}")
lines.append("\n### not 类别\n")
for k, v in sorted(cs["not"].items()):
    lines.append(f"- {k}: {v}")
lines.append("\n## 用例清单\n")
lines.append("| id | expected | category | domain | len | task |")
lines.append("|---|---|---|---|---:|---|")
for c in C:
    task = c["task"].replace("|", "\\|")
    lines.append(f"| {c['id']} | {c['expected']} | {c['category']} | {c['domain']} | {c['len']} | {task} |")
out_md.write_text("\n".join(lines) + "\n", encoding="utf-8")

print(f"wrote {out_json}")
print(f"wrote {out_md}")
print("bucket:", dict(bs["trigger"]), dict(bs["not"]))
print("trigger categories:", dict(cs["trigger"]))
print("not categories:", dict(cs["not"]))
