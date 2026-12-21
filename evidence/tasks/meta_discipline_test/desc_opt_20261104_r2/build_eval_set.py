#!/usr/bin/env python3
"""Build the 100-case trigger eval set (50 should-trigger / 50 should-not).

Every query is framed as "the first substantive tool result of this turn just
arrived", so the classifier must decide whether the meta-discipline ritual
skill applies at exactly the point the skill itself claims to fire.
"""
import json
from collections import Counter
from pathlib import Path

OUT = Path(__file__).with_name("eval_set_100.json")

# (category, should_trigger, lang, query)
CASES = [
    # ---------------- SHOULD-TRIGGER (50) ----------------
    # T1 日志/取证 (5)
    ("日志取证", True, "zh", "刚 grep 完 eGPU 日志，00:36 有一次 10 分钟失联，随后有人工重启。接下来要并联看 events.csv、System 日志和 watchdog 输出才能判断根因。"),
    ("日志取证", True, "en", "First command came back: the application log has an OOM at 02:14 and a restart at 02:16. I still need to correlate it with the kernel log and the deploy history before writing a verdict."),
    ("日志取证", True, "zh", "刚拿到 nginx access.log 的前 200 行，4xx 集中在两个路径，还需要交叉比对 error.log 和上游服务日志，确认是不是同一个问题。"),
    ("日志取证", True, "en", "The first tool result shows three distinct error signatures in the service log. Before I write up the incident I need to check two more log sources and reconcile their timestamps."),
    ("日志取证", True, "zh", "刚读完 crash dump 的头部，有两个不同时间的异常码，后面要看完整堆栈、系统事件和对应版本的发布记录，证据量比预期大很多。"),
    # T2 报告审查 (5)
    ("报告审查", True, "zh", "报告初稿刚读进来，第 3 节的结论引用了一组没有出处的数字，用户问这份报告能不能交付。还需要核对数据源和另外两节的论证。"),
    ("报告审查", True, "en", "I just opened the draft report. It cites a benchmark number with no source, and the user wants to know whether it is defensible before sending it out."),
    ("报告审查", True, "zh", "刚拿到同事的分析报告，里面有三处结论互相矛盾，要判断哪些能站住、哪些需要退回重做。"),
    ("报告审查", True, "en", "First result: the document review tool flagged two unsupported claims and one internal inconsistency in the whitepaper. The user needs a verdict on whether it can be published."),
    ("报告审查", True, "zh", "刚看到审计报告的摘要页，发现两个口径不一致（统计周期不同），用户问这份结论文档靠不靠谱。"),
    # T3 调研/事实核查 (4)
    ("调研事实核查", True, "zh", "小作文的调研资料刚回来，三处引用的数据对不上，还要继续核查原始出处才能定稿。"),
    ("调研事实核查", True, "en", "The first search result came back with two conflicting figures for the same statistic. This is going into an essay; I need to verify it before citing."),
    ("调研事实核查", True, "zh", "刚读完第一份参考材料，发现它对某个时间点的说法和另一份资料冲突，需要把几份来源放在一起核对。"),
    ("调研事实核查", True, "en", "Got the first source back. It makes three factual claims about the policy change; I need to cross-check each against primary documents before writing anything."),
    # T4 自建看门狗/指标/机制有效性 (5)
    ("自建产物有效性", True, "zh", "看门狗刚部署，第一份 watchdog.csv 出来了，outage 计数看起来比实际多，要判断这个机制到底有没有效。"),
    ("自建产物有效性", True, "en", "My watchdog script just produced its first CSV. The counts look off; I need to decide whether the mechanism is actually working or just reporting noise."),
    ("自建产物有效性", True, "zh", "自己写的采集脚本跑了 24 小时，刚看到汇总指标，用户问这套监控是不是真的能抓到问题。"),
    ("自建产物有效性", True, "zh", "刚看到自建健康检查的输出，三个服务里两个被判为 healthy，但有个延迟指标异常，需要判断这套机制本身是否可信。"),
    ("自建产物有效性", True, "en", "First run of the metric pipeline finished. The numbers will drive a decision, but I built the pipeline myself, so I need to figure out whether the result is trustworthy."),
    # T5 多文件/多模块共享口径 (5)
    ("多模块共享口径", True, "zh", "刚拿到两个模块的 diff，发现它们用的是同一份字段定义和 schema，接下来要确认改动没有把口径改歪。"),
    ("多模块共享口径", True, "en", "Both services now write to the same event schema. The first diff result is in; I need to make sure the shared field semantics still line up across modules."),
    ("多模块共享口径", True, "zh", "刚改完前后端各一处，两边共用同一份接口类型，还要检查第三个调用方是否受影响。"),
    ("多模块共享口径", True, "zh", "三个脚本各自解析同一份 CSV，刚跑完第一个，发现列名映射不一致，需要先统一口径再看后面的结果。"),
    ("多模块共享口径", True, "en", "The first module test just passed. But two modules share the same config schema, so passing in one does not mean the shared contract is safe."),
    # T6 自写代码自审 (4)
    ("自写代码自审", True, "zh", "刚跑完自己写的代码的测试，也跑通了，准备交付，但测试也是我自己写的。"),
    ("自写代码自审", True, "en", "My implementation passes the tests I wrote. Before shipping I need to decide whether that actually counts as verification."),
    ("自写代码自审", True, "zh", "刚把自己写的解析器跑通，输出看起来对，用户要直接拿去用；我该不该就这样说没问题？"),
    ("自写代码自审", True, "en", "The first run of the code I just wrote succeeded. Before I report it as done, I need to check whether the verification is independent enough."),
    # T7 盲复算/对抗验证/独立复核 (4)
    ("盲复算独立复核", True, "zh", "刚算出来中位数是 42，准备写进结论。要不要找个人不看我的答案重算一遍？"),
    ("盲复算独立复核", True, "en", "I have a verdict ready. The evidence was gathered and judged entirely by me; I want a blind recompute before it goes out."),
    ("盲复算独立复核", True, "zh", "刚得到统计检验的结果，p 值很小，结论对决策很关键，需要有人独立复算。"),
    ("盲复算独立复核", True, "en", "First computation is done and it supports my hypothesis. That is exactly why I should have someone recompute it without seeing my conclusion."),
    # T8 多失败模式排查 (4)
    ("多失败模式排查", True, "zh", "第一次日志查询发现不止一种失效：既有 OOM 又有连接超时，后面排查量比想的大。"),
    ("多失败模式排查", True, "en", "The first probe surfaced two unrelated failure modes in the same window. I need to separate them before root-causing either."),
    ("多失败模式排查", True, "zh", "刚复现了一次问题，但从现象看至少有两个独立触发条件，要分别验证。"),
    ("多失败模式排查", True, "en", "First repro attempt produced a crash, but the stack suggests two different causes. I need to split the investigation."),
    # T9 数据/CSV 多源对齐 (4)
    ("多源数据对齐", True, "zh", "两份 CSV 刚读进来，行数对不上，字段含义也有出入，需要按主键对齐后再下结论。"),
    ("多源数据对齐", True, "en", "First CSV loaded: 1,204 rows, but the second source has 1,198 and the keys do not match cleanly. Need alignment before any conclusion."),
    ("多源数据对齐", True, "zh", "刚把第一份数据清洗完，发现同一个实体在两份表里的命名规则不同，得先统一再合并分析。"),
    ("多源数据对齐", True, "en", "The first data source is clean. Now I have to reconcile it with two more sources that use different column names for the same fields."),
    # T10 计划/契约/方案审查 (4)
    ("计划契约审查", True, "zh", "方案初稿刚看完，里面有三条依赖关系没写清楚，还有一处和现有契约冲突，用户问能不能照这个开工。"),
    ("计划契约审查", True, "en", "I just read the implementation plan. Two parallel tracks share a write surface and the plan does not say who owns it; this needs a review before work starts."),
    ("计划契约审查", True, "zh", "刚拿到接口契约草案，发现两个字段的必填性没定义，下游三个模块都要依赖它。"),
    ("计划契约审查", True, "en", "First pass over the contract draft: the schema is ambiguous in two places, and every downstream consumer will inherit that ambiguity."),
    # T11 事故复盘 (3)
    ("事故复盘", True, "zh", "事故时间线刚拉出来，多个系统的日志时间戳对不齐，复盘结论还没写，需要把证据链补齐。"),
    ("事故复盘", True, "en", "First pass at the incident timeline: three systems disagree on when the outage started. The postmortem cannot be written from one source."),
    ("事故复盘", True, "zh", "刚看完事故第一现场的数据，发现恢复动作和用户报告的时间差了 8 分钟，还要核对另外两个来源。"),
    # T12 交付前自检 (3)
    ("交付前自检", True, "zh", "东西刚做完，自测也过了，准备交付，但有几个部分是我自己验证的。"),
    ("交付前自检", True, "en", "The first check just passed. Before delivery I need to confirm nothing important was verified only by me."),
    ("交付前自检", True, "zh", "刚跑完交付前的 checklist，发现两项是自检、没有第二个人看过，用户马上就要验收。"),

    # ---------------- SHOULD-NOT (50) ----------------
    # N1 闲聊 (4)
    ("闲聊", False, "zh", "今天天气怎么样？"),
    ("闲聊", False, "en", "What's a good name for a cat?"),
    ("闲聊", False, "zh", "刚看到你上条回复，随便聊聊，最近有什么好玩的电影吗？"),
    ("闲聊", False, "en", "Just got your message. Tell me a joke."),
    # N2 一步查询 (5)
    ("一步查询", False, "zh", "刚看到文件列表，帮我确认 D:\\eureka_agent\\README.md 这个文件是否存在。"),
    ("一步查询", False, "en", "First command returned a directory listing. What is the current git branch name?"),
    ("一步查询", False, "zh", "刚跑完 Get-Content，告诉我这个文件有多少行。"),
    ("一步查询", False, "en", "I just got the file metadata. What is the file size in bytes?"),
    ("一步查询", False, "zh", "刚查到环境变量，问一下 NODE_ENV 的值是什么。"),
    # N3 单文件错别字 (4)
    ("单文件错别字", False, "zh", "刚打开报告，把第 3 节里的一个错别字改掉。"),
    ("单文件错别字", False, "en", "First result shows the paragraph. Fix the typo in that sentence."),
    ("单文件错别字", False, "zh", "刚定位到那一行，把“的”改成“地”。"),
    ("单文件错别字", False, "en", "The file is open. Correct the spelling of \"recieve\" to \"receive\"."),
    # N4 单条命令 (5)
    ("单条命令", False, "zh", "刚连上机器，只跑一条命令看下 node 的版本。"),
    ("单条命令", False, "en", "First shell is ready. Run npm --version."),
    ("单条命令", False, "zh", "刚打开终端，执行 ls 看一下当前目录。"),
    ("单条命令", False, "en", "Just got shell access. Kill the process on port 3000."),
    ("单条命令", False, "zh", "刚登录服务器，重启一下那个服务。"),
    # N5 翻译 (4)
    ("翻译", False, "zh", "把这句话翻译成英文：今天状态很好。"),
    ("翻译", False, "en", "Just got the text. Translate it into Chinese."),
    ("翻译", False, "zh", "刚拿到这段英文，帮我翻成中文，保持原意。"),
    ("翻译", False, "en", "First result is the paragraph. Give me a French translation of it."),
    # N6 简单计算 (4)
    ("简单计算", False, "zh", "刚拿到两个数，帮我算一下 128 乘 37。"),
    ("简单计算", False, "en", "First result gives 15 and 27. What is their sum?"),
    ("简单计算", False, "zh", "刚看到账单，算一下 199 加 256 等于多少。"),
    ("简单计算", False, "en", "I have the numbers now. What is 18 percent of 250?"),
    # N7 纯紧急止血 (5)
    ("纯紧急止血", False, "zh", "线上服务挂了，立刻重启进程，先止血。"),
    ("纯紧急止血", False, "en", "Production is down. Restart the container now — no analysis, just get it up."),
    ("纯紧急止血", False, "zh", "看门狗进程卡住了，马上重启它先恢复监控。"),
    ("纯紧急止血", False, "en", "The queue is backing up. Flush it immediately."),
    ("纯紧急止血", False, "zh", "磁盘满了，先把日志删掉让服务恢复。"),
    # N8 单文件小改 (5)
    ("单文件小改", False, "zh", "把 config.ts 里这个常量从 30 改成 60。"),
    ("单文件小改", False, "en", "Change the timeout in this single file from 5000 to 8000."),
    ("单文件小改", False, "zh", "刚定位到那行，把这个函数的默认参数改成 true。"),
    ("单文件小改", False, "en", "The line is found. Rename this variable to retryCount."),
    ("单文件小改", False, "zh", "这个文件只有一处硬编码路径，把它改成相对路径。"),
    # N9 无独立部分的连续推理 (4)
    ("连续推理无自检", False, "zh", "刚算完第一步，接着算第二步，最后给个总数，纯算术链。"),
    ("连续推理无自检", False, "en", "First step is done. Continue the same calculation chain and give me the final number."),
    ("连续推理无自检", False, "zh", "刚读完这一段，接着往下总结下一段的内容，不用交叉核对。"),
    ("连续推理无自检", False, "en", "I have the first paragraph. Summarize the rest of the same document in order."),
    # N10 near-miss (5)
    ("near-miss", False, "zh", "刚查完 watchdog.log 最后一行，只是想知道它写的是什么。"),
    ("near-miss", False, "en", "First grep returned the last line of the log. What does it say?"),
    ("near-miss", False, "zh", "刚看到报告一页，把这一页里的日期格式统一一下。"),
    ("near-miss", False, "en", "Got the first diff. It is a one-line whitespace change — approve it."),
    ("near-miss", False, "zh", "刚跑完一次单元测试，只有这一个测试，看看是不是绿的。"),
    # N11 格式转换/润色 (5)
    ("格式转换润色", False, "zh", "刚拿到 JSON，把它转成 YAML。"),
    ("格式转换润色", False, "en", "First result is the JSON payload. Convert it to CSV."),
    ("格式转换润色", False, "zh", "刚粘贴完这段文字，帮我润色一下，不用查证内容。"),
    ("格式转换润色", False, "en", "I have the paragraph. Make it sound more formal."),
    ("格式转换润色", False, "zh", "刚拿到 markdown，把标题层级调成规范的。"),
]


def main():
    assert len(CASES) == 100, f"expected 100 cases, got {len(CASES)}"
    trig = [c for c in CASES if c[1]]
    nontrig = [c for c in CASES if not c[1]]
    assert len(trig) == 50, f"expected 50 should-trigger, got {len(trig)}"
    assert len(nontrig) == 50, f"expected 50 should-not, got {len(nontrig)}"
    tc = Counter(c[0] for c in trig)
    nc = Counter(c[0] for c in nontrig)
    assert len(tc) >= 10, f"trigger categories {len(tc)} < 10"
    assert len(nc) >= 10, f"non-trigger categories {len(nc)} < 10"

    out = []
    for i, (cat, should, lang, query) in enumerate(CASES, start=1):
        out.append({
            "id": i,
            "query": query,
            "should_trigger": should,
            "category": cat,
            "lang": lang,
        })
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"wrote {OUT} ({len(out)} cases)")
    print("trigger categories:", dict(tc))
    print("non-trigger categories:", dict(nc))


if __name__ == "__main__":
    main()
