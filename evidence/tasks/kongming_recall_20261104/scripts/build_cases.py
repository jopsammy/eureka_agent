# -*- coding: utf-8 -*-
"""Build the 51 should-trigger + 51 should-not eval set for kongming-spec-forge.

Revision 8 (post GN-004 rev7/rev8):
- rev7 integrated appended clauses naturally; rev8 lengthened 4 negatives to flatten the
  length single-threshold shortcut (0.637 -> 0.598) and added a length baseline to selfcheck.
- Self-check computes: banned hits, 8-token modal metrics, 2-4 char n-gram top single
  and two-rule baselines, length buckets, max similarity.

Outputs:
  evals/cases.json
  evals/cases.md
"""
import json
import os
import re
from difflib import SequenceMatcher

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EVAL_DIR = os.path.join(BASE, "evals")

# Global shortcut tokens (must not appear in ANY task text).
BANNED = [
    "检查点", "规划", "证据", "负责人", "批次", "回退", "阶段", "锚点",
    "跨断面", "拓扑", "委派", "并行", "串行", "四锚", "判据", "契约",
    "里程碑", "交接", "schema", "L0", "L1", "L2",
    "谢谢", "不用", "不需要", "不要", "就行", "就好", "即可",
    "只是", "只做", "只改", "只保留", "别展开",
]
# NOT-side only self-classification phrases (range negation / "this is trivial").
NOT_ONLY_BANNED = [
    "纯转换", "纯格式", "这是简单", "简单说", "就一个 revert", "规则很",
    "同一个替换规则", "照着现有", "已经定好", "机械替换", "统一重命名",
    "统一改", "统一处理", "文字本身不动", "随口", "这是道", "直接给结果",
    "这是一个简单", "纯属",
]
# Planning-intent vocabulary (for balance measurement only).
PLAN_WORDS = ["顺序", "理清", "排", "方案", "整体", "先后", "恢复", "核对",
              "校验", "对齐", "协调", "安排", "路径", "步骤", "组织", "跟踪",
              "复盘", "规划", "设计", "制定", "定下来", "牵头"]
# Enumeration / breadth vocabulary (for balance measurement only).
ENUM_WORDS = ["涉及", "跨", "分属", "覆盖", "都要动", "都得", "都要改", "多个",
              "多处", "各团队", "三方", "四处", "三处", "三块", "四块", "三类",
              "几处", "几个", "几条", "几轮", "几百", "十几", "几十"]

# (id, category, domain, task, expected, reason)
TRIGGERS = [
    # 软件/多模块 (4)
    ("A1", "软件/多模块", "software", "订单服务改完库存服务要同步改，线上还有流量，库存扣减和回滚要保证幂等，超时释放也不能把已支付订单的库存放掉。", "trigger", "[共享写面+多断面] 两服务联动+线上不可中断"),
    ("A2", "软件/多模块", "software", "前端现在二十多个组件各自请求数据，我想统一收口到一处管理，迁移期间页面不能停摆。", "trigger", "[共享写面+多分支] 20+ 组件收口+迁移不可停摆"),
    ("A3", "软件/多模块", "software", "前端路由、后端接口和网关会一起受影响，登录态在每层都要保持一致。", "trigger", "[共享写面+跨角色] 三层联动+登录态一致"),
    ("A4", "软件/多模块", "software", "用户中心要从单体拆出来独立部署，数据库和调用方都要跟着调整。", "trigger", "[多断面+不可逆] 拆库+调用方改造"),

    # 软件/单模块改造 (3) — 3-8 files but real shared surface / reversibility
    ("A5", "软件/单模块改造", "software", "给设置页加数据导出，前端组件、状态管理和主进程落盘会一起受影响，导出的文件格式要和数据分析团队保持一致；导出的数据要走异步任务，前端要给进度反馈，主进程还要处理失败重试。", "trigger", "[共享写面+跨角色] 多进程层+跨团队格式"),
    ("A6", "软件/单模块改造", "software", "用户资料页支持批量编辑后，表单、校验、接口和缓存会互相牵连；线上还在用，不能读到旧数据；批量编辑要支持部分失败，失败的条目要能单独重试。", "trigger", "[共享写面+多断面] 四处联动+线上一致性"),
    ("A7", "软件/单模块改造", "software", "搜索模块要换索引，检索服务、配置和迁移脚本会一起受影响；切换期间要能随时切回旧索引。", "trigger", "[不可逆+多断面] 索引切换+可回切"),

    # 迁移 (4)
    ("B1", "迁移", "migration", "Webpack 迁 Vite，两百多个入口，构建产物和开发时的行为都要保持一致。", "trigger", "[多断面+共享面] 两百入口+构建/dev 一致"),
    ("B2", "迁移", "migration", "公司要把核心库从 MySQL 换到 PostgreSQL，主表和历史数据都要搬，线上不能停服；双写期间两边数据要对得上，切过去以后旧库还要留一段时间回查，出问题要能退回来。", "trigger", "[不可逆+多断面] 换库+不停服+双写核对"),
    ("B3", "迁移", "migration", "React 17 升到 19，有几个老依赖不兼容，需要先评估影响再分几次升。", "trigger", "[多断面+共享面] 依赖不兼容+分批升级"),
    ("B4", "迁移", "migration", "Jenkins 流水线要迁到 GitHub Actions，四五十个 job 都要搬过去。", "trigger", "[多分支+共享面] 四五十 job 平移"),

    # 测试/验证 (4)
    ("C1", "测试/验证", "testing", "支付模块要补测试，单测、集成和故障注入都要覆盖到。", "trigger", "[多分支+共享面] 三类测试覆盖同一模块"),
    ("C2", "测试/验证", "testing", "十几个服务的回归结果要能被人抽查复核，中途某个服务挂了要知道从哪接着跑；上次有个服务漏测，这次要补上。", "trigger", "[多断面+共享面] 十几服务+可复核+恢复点"),
    ("C3", "测试/验证", "testing", "数据库搬迁前后，数据要对得上；万一搬坏了，要能回到搬之前。", "trigger", "[不可逆+多断面] 一致性+回滚能力"),
    ("C4", "测试/验证", "testing", "这次发布要验收权限、并发、恢复三类风险，帮我想一套可检查的办法。", "trigger", "[多分支] 三类风险分别检查"),

    # 数据/统计 (4)
    ("D1", "数据/统计", "data", "埋点体系要重做，客户端、后端和数据仓库的口径要一致。", "trigger", "[共享写面+多断面] 三处埋点+口径统一"),
    ("D2", "数据/统计", "data", "用户留存分析从取数、清洗、建模到出报告，由不同的人负责；中间口径要和业务对得上，报告要能按渠道和日期切片，数据延迟要控制在一天内。", "trigger", "[多断面+跨角色] 多阶段+业务对齐"),
    ("D3", "数据/统计", "data", "数据仓库分层模型要重构，dwd 和 dws 调整后，下游报表会跟着变。", "trigger", "[共享写面+多断面] 分层重构+下游强依赖"),
    ("D4", "数据/统计", "data", "A/B 实验的分流规则要跨数据、算法、产品对得上，样本量和显著性也要定。", "trigger", "[共享写面+跨角色] 三方对齐分流口径"),

    # 研究/事实核查 (4)
    ("E1", "研究/事实核查", "research", "RAG 架构调研要比较检索、生成和成本上的取舍，报告要有出处、可复核，遇到互相矛盾的资料要标出来源和时间。", "trigger", "[多分支+可复核] 多架构对比+出处"),
    ("E2", "研究/事实核查", "research", "核查这份市场分析的数据来源，外部报告之间冲突的地方要标出来并说明采信哪份。", "trigger", "[多来源+可复核] 多份外部报告逐源核对"),
    ("E3", "研究/事实核查", "research", "调研五个向量数据库，性能、成本、运维分别看，评测方法要能被别人复现。", "trigger", "[多分支+可复核] 五候选×三面+可复现"),
    ("E4", "研究/事实核查", "research", "这两篇论文结论矛盾，逐条比对它们的实验设置和数据，弄清分歧到底出在哪。", "trigger", "[多来源+可复核] 两论文逐条比对"),

    # 写作/报告 (4)
    ("F1", "写作/报告", "writing", "写年度技术复盘，分架构、稳定性、成本三块，要有数据和案例支撑。", "trigger", "[多断面+多来源] 三主题+数据案例"),
    ("F2", "写作/报告", "writing", "给客户的实施方案要覆盖部署、培训、验收和后期支持，实施、研发、客服会一起参与。", "trigger", "[跨角色+多断面] 四部分+三团队协同"),
    ("F3", "写作/报告", "writing", "API 手册要把认证、错误码、限流和接口示例写全，几个团队的术语得一致。", "trigger", "[共享写面+多来源] 多团队接口+术语统一"),
    ("F4", "写作/报告", "writing", "写一篇长文介绍系统从单体到微服务的演进，访谈多个当事人、梳理时间线和关键决策，成稿要能对外发布；时间线要和各人记忆对上，关键决策还要找到当年的邮件或记录。", "trigger", "[多来源+多断面] 多访谈+时间线+对外发布"),

    # 运维/事故 (4)
    ("G1", "运维/事故", "ops", "线上支付成功率突然掉了一半，网关、下游银行和风控都可能有关；网关日志、银行回执和风控命中记录要能对到同一时间轴，定位后要能说清哪一环出了问题。", "trigger", "[跨角色+多断面] 三方证据对轴+定位"),
    ("G2", "运维/事故", "ops", "机房迁移里很多服务彼此有依赖，切换不能停机；切换当天各团队要有人在岗，出问题时要能退回原来的机房。", "trigger", "[多断面+跨角色] 多服务切序+不停机"),
    ("G3", "运维/事故", "ops", "这次故障牵涉几个团队，根因和改进项要能追到底，时间线和责任边界也要理清。", "trigger", "[跨角色+多断面] 多团队+根因+跟踪"),
    ("G4", "运维/事故", "ops", "灰度发布要能按服务放量，也能按配置中心放量，出问题时能马上退回去。", "trigger", "[共享面+不可逆] 多服务+配置中心+恢复"),

    # 安全/权限 (4)
    ("H1", "安全/权限", "security", "权限模型要从角色制改成 ABAC，所有资源接口和审计都要跟着改。", "trigger", "[共享写面+多断面] 全资源接口+审计联动"),
    ("H2", "安全/权限", "security", "依赖漏洞、越权访问和密钥管理都要查，查出问题要能闭环。", "trigger", "[多分支+多来源] 三类审计+整改闭环"),
    ("H3", "安全/权限", "security", "接入 SSO 统一鉴权，老系统里有的用 session 有的用 token；切换过程中不能出现谁都能登录的窗口期，账号映射和权限继承要单独处理。", "trigger", "[多断面+共享写面] 异构老系统+平滑迁移"),
    ("H4", "安全/权限", "security", "数据分级和访问控制的方案，产品、法务、工程的意见要统一。", "trigger", "[跨角色+不可逆] 三方意见+数据分级"),

    # 产品/规划 (4)
    ("I1", "产品/规划", "product", "下季度路线图的优先级互相牵制，研发和运营的资源也要一起看。", "trigger", "[跨角色+共享面] 多线优先级+资源对齐"),
    ("I2", "产品/规划", "product", "从 0 到 1 做新功能，产品、设计、前后端会一起参与，先做什么后做什么会互相影响。", "trigger", "[跨角色+多断面] 全链路多角色+先后"),
    ("I3", "产品/规划", "product", "大规模用户迁移，从旧版 App 引导到新版；运营、客服和研发要一起配合，老版本里长期不活跃的用户召回方式和活跃用户不一样。", "trigger", "[跨角色+多断面] 大规模迁移+多团队"),
    ("I4", "产品/规划", "product", "商业化改版会同时动定价、计费、发票和对账。", "trigger", "[共享面+不可逆] 四子系统联动"),

    # 治理/契约 (4)
    ("J1", "治理/契约", "governance", "内部 API 的统一规范要覆盖数据格式和版本，下游服务能跟上变更。", "trigger", "[共享面+多断面] 服务+格式/版本统一"),
    ("J2", "治理/契约", "governance", "跨团队的代码合流和审查规则，要能落到工具上强制执行。", "trigger", "[跨角色+共享面] 跨团队规则+工具强制"),
    ("J3", "治理/契约", "governance", "数据治理规范要管住口径、血缘和质量，先出个初稿。", "trigger", "[多分支+共享面] 三维度治理规范"),
    ("J4", "治理/契约", "governance", "把口头审批改成可追溯的审批流，涉及多个部门。", "trigger", "[跨角色+不可逆] 多部门流程改造"),

    # 跨会话/长程 (4)
    ("K1", "跨会话/长程", "longhorizon", "项目要跑好几个月，中间会换人接手；几条线同时推进，新人要能分清哪些完成了、哪些还在等外部输入。", "trigger", "[多断面+跨会话] 多月+换人接手"),
    ("K2", "跨会话/长程", "longhorizon", "平台建设分几轮做，轮次之间有依赖，前一轮没完下一轮就开始会乱。", "trigger", "[多断面+跨会话] 多轮依赖"),
    ("K3", "跨会话/长程", "longhorizon", "这事之前断过，隔一阵再捡起来就接不上了。", "trigger", "[跨会话+多断面] 上下文断裂恢复"),
    ("K4", "跨会话/长程", "longhorizon", "开源项目长期维护，版本发布、老版本兼容和社区协作会互相影响。", "trigger", "[跨会话+多断面] 长期版本/兼容/社区"),

    # 不可逆/高成本 (4)
    ("L1", "不可逆/高成本", "irreversible", "准备删库重建数据，删之前要有一份能直接还原的备份。", "trigger", "[不可逆+高成本] 删库重建"),
    ("L2", "不可逆/高成本", "irreversible", "DNS 和证书要一次性切换，全站都会受影响，切错很难马上补。", "trigger", "[不可逆+高成本] 全站一次性切换"),
    ("L3", "不可逆/高成本", "irreversible", "生产数据库大版本升级，停机窗口只有半小时。", "trigger", "[不可逆+高成本] 生产库升级+短窗口"),
    ("L4", "不可逆/高成本", "irreversible", "核心计费引擎重写后很难回头，上线前要把能回滚的边界留够。", "trigger", "[不可逆+高成本] 核心引擎重写"),
]

NOTS = [
    # 闲聊/问候 (4)
    ("N1-1", "闲聊/问候", "chat", "在吗？", "not", "[无任务] 纯寒暄"),
    ("N1-2", "闲聊/问候", "chat", "刚才多亏你帮忙，辛苦了。", "not", "[无任务] 致谢"),
    ("N1-3", "闲聊/问候", "chat", "在吗？今天天气不错，等会儿打算出去走走，顺便买点东西。", "not", "[无任务] 生活闲聊"),
    ("N1-4", "闲聊/问候", "chat", "哈哈，你讲的那个段子太逗了，我笑了一下午；对了，周末你一般喜欢在家待着还是出去玩？我最近有点懒，还没想好要做点什么。", "not", "[无任务] 闲谈无工程面"),

    # 一步查询/定义 (2)
    ("N2-1", "一步查询/定义", "lookup", "我在写一个校验函数，想确认 Python 里怎么判断一个字符串是不是纯数字，最好给一行写法。", "not", "[一步] 单一 API 问答"),
    ("N2-4", "一步查询/定义", "lookup", "我在整理一份接口文档，写到数据格式那一节时卡住了，想确认 JSON 和 YAML 在语法、可读性和适用场景上到底有什么区别，各自更适合哪些场景，这样我好决定文档里怎么描述。", "not", "[一步] 概念对比问答"),

    # 单文件小改 (2)
    ("N3-1", "单文件小改", "tinyedit", "订单页那个函数循环多了个等号，导致最后一条记录被跳过，把条件改一下。", "not", "[单闭合] 单点 bugfix"),
    ("N3-3", "单文件小改", "tinyedit", "我在调试一个前端页面，按钮点了没反应，帮我看下这个组件的 onClick 是不是写错了，就在 Button.tsx 里。", "not", "[单闭合] 单点排查"),

    # 单条命令 (1)
    ("N4-1", "单条命令", "command", "代码改完了，帮我跑一下 npm test，看看有没有失败的用例。", "not", "[一步] 单命令执行"),

    # 翻译 (2)
    ("N5-1", "翻译", "translation", "帮我把这句话翻译成英文，口语一点：今天天气很好。", "not", "[单闭合] 单句翻译"),
    ("N5-2", "翻译", "translation", "把 README 里的这段说明翻译成中文。这是技术说明，涉及安装、配置和常见问题，请尽量准确、保持术语一致，给译文，方便我贴回文档里；原文里的专有名词和命令保留英文。", "not", "[单闭合] 单段翻译"),

    # 简单计算 (1)
    ("N6-1", "简单计算", "calc", "帮我算个乘法：123 乘以 456 等于多少？", "not", "[一步] 单次算术"),

    # 纯格式转换 (2)
    ("N7-1", "纯格式转换", "format", "我有一段配置，把这段 JSON 转成 YAML。", "not", "[单闭合] 单次格式转换"),
    ("N7-3", "纯格式转换", "format", "我有一段 HTML 片段，想转成纯文本。它是一封邮件模板，里面有不少标签、内联样式和脚本，我只需要可见的文字内容，去掉标签和脚本，转成干净的文本方便粘贴。", "not", "[单闭合] 单次格式转换"),

    # 紧急止血无规划面 (4)
    ("N8-1", "紧急止血无规划面", "hotfix", "线上挂了，先把上一条 commit 回滚掉止血。", "not", "[单闭合] 单条 revert"),
    ("N8-2", "紧急止血无规划面", "hotfix", "服务 CPU 打满，先重启这个进程止血。", "not", "[单闭合] 单次重启"),
    ("N8-3", "紧急止血无规划面", "hotfix", "配置端口写错导致 502，把那行改回去。", "not", "[单闭合] 单行热修"),
    ("N8-4", "紧急止血无规划面", "hotfix", "线上连接池满了，接口大量超时，业务方一直在问什么时候恢复；这台机器四核八 G，连接池 max 现在只有 50，先临时调到 200 然后重启服务扛过这波，调完重启完我再看监控。", "not", "[单闭合] 单参数+重启"),

    # 连续纯计算链 (2)
    ("N9-1", "连续纯计算链", "calcchain", "帮我按顺序算一下：先把 1 加到 100，得到第一个结果；再把第一个结果乘以 2；最后除以 3。每一步保留中间结果，最后给我一个最终数值，我核对一下。", "not", "[一步链] 纯计算链"),
    ("N9-3", "连续纯计算链", "calcchain", "把 2024 年每个月的天数加起来，然后减去 365，结果是多少？", "not", "[一步链] 纯计算链"),

    # 重命名/格式微调 (2)
    ("N10-1", "重命名/格式微调", "rename", "这个文件里有个变量叫 foo，把它改成 bar。", "not", "[机械单类] 单变量重命名"),
    ("N10-3", "重命名/格式微调", "rename", "在这个文件里把所有双引号改成单引号，字符串内容保持原样，模板字符串和 JSX 属性也保持原样，改完我跑一下测试。", "not", "[机械单类] 引号格式替换"),

    # API用法/语法问答 (2)
    ("N11-1", "API用法/语法问答", "apiqa", "我在用 React 写一个组件，想确认 useEffect 第二个参数传空数组是不是只执行一次；如果是，卸载时要返回清理函数吗？给我结论和最小示例，我在查资料对一下；组件里还有一次异步请求，我想确认它的执行时机。", "not", "[一步] 单一 API 语义问答"),
    ("N11-3", "API用法/语法问答", "apiqa", "我在写一个 Python 脚本，想确认 requests 怎么设置超时：是每个请求单独设，还是有全局默认值？给个最小示例。", "not", "[一步] 单一用法问答"),

    # 拼写/语法纠正 (2)
    ("N12-1", "拼写/语法纠正", "spell", "这句话有语法错误吗：He go to school yesterday。", "not", "[单闭合] 单句语法纠错"),
    ("N12-3", "拼写/语法纠正", "spell", "拼写检查：recieve、seperate、occured。", "not", "[单闭合] 单词拼写纠错"),

    # 大而单闭合-批量机械 (4)
    ("N13-1", "大而单闭合-批量机械", "bulk", "把仓库里三百多个文件里的 console.log 全部删掉，这是清理上线前的调试输出，逐个文件删，删完跑一遍构建确认没报错。", "not", "[机械批量] 三百文件统一删除"),
    ("N13-2", "大而单闭合-批量机械", "bulk", "把整个项目的旧变量命名 oldUserInfo 改成 userProfile，涉及大概两百处。", "not", "[机械批量] 两百处统一替换"),
    ("N13-3", "大而单闭合-批量机械", "bulk", "把所有样式文件里的 px 单位按固定比例批量换成 rem，全项目一百多个文件。", "not", "[机械批量] 百文件统一换算"),
    ("N13-4", "大而单闭合-批量机械", "bulk", "这个仓库里所有日期格式化都换成 dayjs 写法，涉及几十个文件。", "not", "[机械批量] 几十文件统一替换"),

    # 大而单闭合-整篇文档 (3)
    ("N14-1", "大而单闭合-整篇文档", "docbulk", "把这本两百页的产品手册整篇翻译成英文，保持原有章节结构，专有名词按术语表来。", "not", "[机械批量] 整本书翻译"),
    ("N14-2", "大而单闭合-整篇文档", "docbulk", "把这份一百多页的合同 PDF 里的所有日期和金额提取出来，做成一张 Excel 表，字段按我给的模板。", "not", "[机械批量] 整份合同字段提取"),
    ("N14-3", "大而单闭合-整篇文档", "docbulk", "把这篇三万字的小说从头到尾校对错别字和标点。", "not", "[机械批量] 整篇校对"),

    # 单模块中等单闭合改造 (3)
    ("N15-1", "单模块中等单闭合改造", "smallmod", "列表页需要一个复制按钮，点击后把当前行内容写到剪贴板。", "not", "[单闭合] 2 文件小功能"),
    ("N15-2", "单模块中等单闭合改造", "smallmod", "把用户列表接口的响应字段重命名，前端调用处跟着改，三四个文件。", "not", "[单闭合] 3-4 文件机械替换"),
    ("N15-3", "单模块中等单闭合改造", "smallmod", "注册表单要加一个手机号必填提示，提交时校验。", "not", "[单闭合] 2 文件小校验"),

    # 伪规划陷阱-机械 (8): planning words, but single-closure / reversible
    ("P1", "伪规划陷阱-机械", "trap", "帮我排个先后顺序，把这三处配置改对，都在同一台机器上，改错了可以直接改回来。", "not", "[单闭合] 有排顺序措辞，但同机可逆"),
    ("P2", "伪规划陷阱-机械", "trap", "给我列个步骤，把这台开发机的环境变量配好，一共三步，不依赖别的服务。", "not", "[单闭合] 有步骤措辞，但单机三步"),
    ("P3", "伪规划陷阱-机械", "trap", "这周的值班表帮我安排一下，五个人轮换，按名字排。", "not", "[单闭合] 有安排措辞，但单张表"),
    ("P4", "伪规划陷阱-机械", "trap", "这几行日志按时间排个序，我想看先后。", "not", "[机械单类] 有排序措辞，但纯排序"),
    ("P5", "伪规划陷阱-机械", "trap", "把这三个文件里的 import 按字母理一下。", "not", "[机械单类] 有理措辞，但机械排序"),
    ("P6", "伪规划陷阱-机械", "trap", "帮我把这批图片按日期归到三个文件夹里。", "not", "[机械单类] 有分类措辞，但机械归档"),
    ("P7", "伪规划陷阱-机械", "trap", "把这份名单按部门排序，再标出重复项。", "not", "[机械单类] 有排序措辞，但单表操作"),
    ("P8", "伪规划陷阱-机械", "trap", "帮我把这几个依赖升级到最新小版本，版本号按 release note 填。", "not", "[机械单类] 有升级措辞，但机械替换"),

    # 伪规划陷阱-查询/整理 (7): planning words, but one-step / single doc
    ("Q1", "伪规划陷阱-查询整理", "trap", "帮我理一下这段正则的意思，顺便说怎么替换。", "not", "[一步] 有理措辞，但单点查询"),
    ("Q2", "伪规划陷阱-查询整理", "trap", "这几个字段的命名对着接口文档核一下，看对不对得上。", "not", "[单闭合] 有核对措辞，但单次比对"),
    ("Q3", "伪规划陷阱-查询整理", "trap", "把这份周报的结构理一下，分三块写。", "not", "[单闭合] 有理措辞，但单文档"),
    ("Q4", "伪规划陷阱-查询整理", "trap", "帮我把这段 SQL 的执行顺序讲一下，就这一条语句。", "not", "[一步] 有顺序措辞，但单条语句"),
    ("Q5", "伪规划陷阱-查询整理", "trap", "把会议纪要里提到的待办按谁来做分一下组。", "not", "[单闭合] 有分组措辞，但单份纪要"),
    ("Q6", "伪规划陷阱-查询整理", "trap", "帮我定一下这三个接口的返回字段名，按现有风格来。", "not", "[单闭合] 有定措辞，但三个字段"),
    ("Q7", "伪规划陷阱-查询整理", "trap", "把这篇短文分成三段，每段加个小标题。", "not", "[单闭合] 有分措辞，但单篇短文"),
]


# Revision 4 register/quadrant overrides (applied on top of the base lists).
# Goal: (HARD-1) balance request-style vs declarative phrasing and modal verbs;
#       (HARD-2) add long "multi-instance but one mechanical operation" negatives,
#                ensure every trap carries planning/enum vocabulary, add short positives.
OVERRIDES = {
    # --- trigger: request-style / "一下" balance ---
    "A1": {"task": "订单服务改完库存服务要同步改，线上还有流量，库存扣减和回滚要保证幂等，超时释放也不能把已支付订单的库存放掉，帮我理一下。"},
    "A2": {"task": "前端现在二十多个组件各自请求数据，我想统一收口到一处管理，迁移期间页面不能停摆，帮我看一下怎么弄。"},
    "A3": {"task": "前端路由、后端接口和网关会一起受影响，登录态在每层都要保持一致，帮我看一下怎么办。"},
    "B1": {"task": "Webpack 迁 Vite，两百多个入口，构建产物和开发时的行为都要保持一致，帮我排一下。"},
    "B2": {"task": "公司要把核心库从 MySQL 换到 PostgreSQL，主表和历史数据都要搬，线上不能停服；双写期间两边数据要对得上，切过去以后旧库还要留一段时间回查，出问题要能退回来，帮我理一下。"},
    "C2": {"task": "十几个服务的回归结果要能被人抽查复核，中途某个服务挂了要知道从哪接着跑；上次有个服务漏测，这次要补上，帮我看一下怎么排。"},
    "D1": {"task": "埋点体系要重做，客户端、后端和数据仓库的口径要一致，帮我理一下。"},
    "D2": {"task": "用户留存分析从取数、清洗、建模到出报告，由不同的人负责；中间口径要和业务对得上，报告要能按渠道和日期切片，数据延迟要控制在一天内，帮我看一下流程。"},
    "G1": {"task": "线上支付成功率突然掉了一半，网关、下游银行和风控都可能有关；网关日志、银行回执和风控命中记录要能对到同一时间轴，定位后要能说清哪一环出了问题，帮我看一下怎么查。"},
    "I1": {"task": "下季度路线图的优先级互相牵制，研发和运营的资源也要一起看，帮我看一下。"},

    # --- trigger: short positives (<=30) to flatten length shortcut ---
    "A4": {"task": "用户中心拆库独立部署，调用方要跟着改，帮我看一下怎么拆。"},
    "C3": {"task": "换库前后数据要对得上，坏了能退回。"},
    "H1": {"task": "权限改到所有接口，审计要跟上，帮我理一下。"},
    "L1": {"task": "删库重建前，备份要能直接还原。"},
    "L4": {"task": "计费引擎重写很难回头，先留回滚边界。"},
    "I4": {"task": "商业化改版同时动定价、计费、发票和对账。"},
    "F1": {"task": "写年度技术复盘，分架构、稳定性、成本三块，要访谈多个团队并核对各自口径，数据和案例冲突的地方要标出来源。"},

    # --- not: add modal "需要" / declarative register ---
    "N2-1": {"task": "我需要确认 Python 里怎么判断一个字符串是不是纯数字，最好给一行写法。"},
    "N3-1": {"task": "订单页那个函数循环多了个等号，导致最后一条记录被跳过，需要把条件改回来。"},
    "N3-3": {"task": "我在调试一个前端页面，按钮点了没反应，需要看看这个组件的 onClick 是不是写错了，就在 Button.tsx 里。"},
    "N4-1": {"task": "代码改完了，需要跑一遍 npm test，看看有没有失败的用例。"},
    "N5-2": {"task": "把 README 里的这段说明翻译成中文。这是技术说明，涉及安装、配置和常见问题，需要尽量准确、保持术语一致，给译文，方便我贴回文档里；原文里的专有名词和命令保留英文。"},
    "N7-3": {"task": "我有一段 HTML 片段，需要转成纯文本。它是一封邮件模板，里面有不少标签、内联样式和脚本，我只需要可见的文字内容，去掉标签和脚本，转成干净的文本方便粘贴。"},
    "N8-1": {"task": "线上挂了，需要先把上一条 commit 回滚掉止血。"},
    "N8-4": {"task": "线上连接池满了，接口大量超时，业务方一直在问什么时候恢复；这台机器四核八 G，连接池 max 现在只有 50，需要先临时调到 200 然后重启服务扛过这波，调完重启完我再看监控。"},
    "N9-1": {"task": "需要按顺序算一下：先把 1 加到 100，得到第一个结果；再把第一个结果乘以 2；最后除以 3。每一步保留中间结果，最后给我一个最终数值，我核对一遍。"},
    "N10-3": {"task": "在这个文件里所有双引号需要改成单引号，字符串内容保持原样，模板字符串和 JSX 属性也保持原样，改完我跑一遍测试。"},
    "N11-1": {"task": "我在用 React 写一个组件，需要确认 useEffect 第二个参数传空数组是不是只执行一次；如果是，卸载时要返回清理函数吗？给我结论和最小示例，我在查资料对一遍；组件里还有一次异步请求，我想确认它的执行时机。"},
    "N13-1": {"task": "仓库里三百多个文件里的 console.log 都需要删掉，这是清理上线前的调试输出，逐个文件删，删完跑一遍构建确认没报错。"},
    "N13-2": {"task": "整个项目的旧变量命名 oldUserInfo 需要改成 userProfile，涉及大概两百处。"},
    "N14-1": {"task": "这本两百页的产品手册需要整篇翻译成英文，保持原有章节结构，专有名词按术语表来。"},
    "N15-2": {"task": "用户列表接口的响应字段需要重命名，前端调用处跟着改，三四个文件。"},

    # --- traps: long, multi-instance, one mechanical operation (HARD-2) ---
    "P1": {"task": "订单、库存和支付三个服务的配置文件里，同一个超时常量还是旧值，需要全部改成 30 秒；改完把三份配置各跑一遍校验，确认没有语法错误，再各自重启一次；这些环境都是测试环境，改错可以直接回滚。", "reason": "[机械批量] 三服务同常量+一次统一改（测试环境可逆）"},
    "P2": {"task": "四个仓库的 LICENSE 头目前各不相同，需要统一换成同一段标准文本，逐个仓库提交，提交信息用同一句，提交完拉一遍 CI 确认都通过。", "reason": "[机械批量] 四仓库同文本+一次机械替换"},
    "P3": {"task": "三个模块里同一个私有字段名写错了，需要改成正确拼写；编译器会报错的地方一起跟上，改完跑一次构建，再搜一遍全仓确认没有残留。", "reason": "[机械批量] 三模块同字段+一次改名"},
    "P4": {"task": "五个页面的页脚版权年份都还写着 2023，需要全部改成 2024；其余内容保持原样，改完逐页看一眼，确认没有把别的年份误改。", "reason": "[机械批量] 五页面同文本+一次替换"},
    "P5": {"task": "仓库里所有 Dockerfile 的基础镜像都落后一个小版本，需要统一提升到同一个 tag，逐个文件改完再构建一次，确认都能拉起。", "reason": "[机械批量] 多文件同镜像+一次提升"},
    "P6": {"task": "三个微服务的健康检查路径不一致，需要统一成 /health，改完分别在本地起一次确认能通，再各自提交。", "reason": "[机械批量] 三服务同路径+一次统一"},
    "P7": {"task": "十几个组件的按钮文案里都还有旧品牌名，需要统一替换成新品牌名，替换后跑一遍快照测试，确认没有漏改。", "reason": "[机械批量] 十几组件同文案+一次替换"},
    "P8": {"task": "四个环境的 nginx 配置里同一个 upstream 地址写错了，需要一起改正，改完逐个 reload 确认没有报错，再观察一分钟；这些都是测试环境，改错可以回滚。", "reason": "[机械批量] 四环境同地址+一次改正（测试环境可逆）"},

    # --- traps: short planning-word queries (HARD-2 wording axis) ---
    "Q1": {"task": "我需要理一下这段正则的意思，顺便说下替换步骤。"},
    "Q2": {"task": "这几个字段的命名需要对着接口文档核一下，看对不对得上，再排个改法。"},
    "Q3": {"task": "这份周报的结构需要理一下，分三块写。"},
    "Q4": {"task": "我需要弄明白这段 SQL 的执行顺序，它先做哪一步。"},
    "Q5": {"task": "会议纪要里提到的待办需要按谁来做分一下组，排个先后，整理成清单。"},
    "Q6": {"task": "这三个接口的返回字段名需要定一下，顺便排个先后。"},
    "Q7": {"task": "这篇短文需要分成三段，每段加个小标题，整体理一下结构。"},
}


# Revision 5 token-level modal balance (HARD-1).
# Swap "要"(excl 需要) -> "需要" on selected triggers, and "需要" -> "要" on selected
# negatives, so that no single modal token separates the labels. Also add "帮我…一下"
# request register to some negatives.
MODAL_TRIGGER_SWAP = {"A1", "A3", "A4", "A5", "A6", "A7", "B1", "B2", "B4",
                      "C1", "C2", "C3", "C4", "D1", "D2", "E1", "E2", "E3"}
MODAL_NOT_SWAP = {"N2-1", "N3-1", "N3-3", "N4-1", "N5-2", "N7-3", "N8-1",
                  "N8-4", "N9-1", "N10-3", "N11-1", "N13-1", "N13-2",
                  "N14-1", "N15-2"}
HELP_NOT_APPEND = {
    "N3-1": "，帮我改回来。",
    "N4-1": "，帮我跑一遍。",
    "N5-1": "，帮我翻一下。",
    "N7-1": "，帮我转一下。",
    "N8-3": "，帮我改回来。",
    "N10-1": "，帮我改一遍。",
    "N12-1": "，帮我看看。",
    "N15-1": "，帮我加一遍。",
    "Q3": "，帮我理一下。",
    "N9-3": "，帮我算一遍。",
}
# Revision 5b: "确认" balancing superseded by REV6 (kept empty).
CONFIRM_TRIGGER_APPEND = {}
CONFIRM_NOT_REPLACE = {
    "P1": ("确认没有语法错误", "看有没有语法错误"),
    "P2": ("确认都通过", "看都通过"),
    "P3": ("确认没有残留", "看有没有残留"),
    "P4": ("确认没有把别的年份误改", "看有没有把别的年份误改"),
    "P6": ("确认能通", "看能通"),
}

# Revision 6: phrase/domain n-gram balance (GN-004 rev5).
# - Repurpose 8 weak not cases to data single-closure negatives (balance "数据").
# - Add "一个" to 6 triggers, revert "看一下" in 7 triggers.
# - Append "一遍" to 8 triggers and "要能" to 10 negatives.
REV6_TASK_REPLACE = {
    "A1": {"task": "订单服务改完库存服务需要同步改，线上还有流量，库存扣减和回滚需要保证幂等；还要新增一个消费者处理超时释放，超时释放不能把已支付订单的库存放掉，帮我看一下。"},
    "A2": {"task": "前端现在二十多个组件各自请求数据，我想统一收口到一个地方管理，迁移期间页面不能停摆，帮我看看怎么弄。"},
    "A3": {"task": "前端路由、后端接口和网关会一起受影响，登录态在每层都要保持一致，帮我看看怎么办。"},
    "A4": {"task": "用户中心拆库独立部署，调用方要跟着改，帮我看看怎么拆。"},
    "A5": {"task": "给设置页加一个数据导出，前端组件、状态管理和主进程落盘会一起受影响，导出的文件格式要和数据分析团队保持一致；导出的数据要走异步任务，前端要给进度反馈，主进程还要处理失败重试。"},
    "A7": {"task": "搜索模块要换一个索引方案，检索服务、配置和迁移脚本会一起受影响；切换期间要能随时切回旧索引。"},
    "C1": {"task": "支付模块要补一个测试套件，单测、集成和故障注入都要覆盖到。"},
    "C2": {"task": "十几个服务的回归结果要能被人抽查复核，中途某个服务挂了要知道从哪接着跑；上次有个服务漏测，这次要补上，帮我看看怎么排。"},
    "D2": {"task": "用户留存分析从取数、清洗、建模到出报告，由不同的人负责；中间口径要和业务对得上，报告要能按渠道和日期切片，数据延迟要控制在一天内，帮我看看流程。"},
    "G1": {"task": "线上支付成功率突然掉了一半，网关、下游银行和风控都可能有关；网关日志、银行回执和风控命中记录要能对到同一时间轴，定位后要能说清哪一环出了问题，帮我看看怎么查。"},
    "I1": {"task": "下季度路线图的优先级互相牵制，研发和运营的资源也要一起看，帮我看看。"},
    "L1": {"task": "删库重建前，准备一个能直接还原的备份。"},
    "N1-4": {"task": "哈哈，你讲的那个段子太逗了，我笑了半天；对了，周末你一般喜欢在家待着还是出去玩？我最近有点懒，还没想好要做点什么。"},
    # data single-closure negatives (balance the "数据" domain proxy)
    "N2-4": {"task": "把这份 CSV 里每行的数据按列求和，输出新表。", "category": "数据单闭合", "reason": "[单闭合] 单次数据求和"},
    "N5-2": {"task": "统计这张表里每个部门的数据行数，按数量从高到低排。", "category": "数据单闭合", "reason": "[单闭合] 单次分组计数"},
    "N7-3": {"task": "核对这两列数据是不是一一对应，把不一致的行标出来。", "category": "数据单闭合", "reason": "[单闭合] 单次两列核对"},
    "N9-1": {"task": "Excel 里重复的数据留第一笔，其余删掉。", "category": "数据单闭合", "reason": "[单闭合] 单次去重"},
    "N10-3": {"task": "把这段日志里的时间数据提取出来，转成 CSV。", "category": "数据单闭合", "reason": "[单闭合] 单次字段提取"},
    "N11-1": {"task": "计算这个月每天的销售数据平均值，输出结果。", "category": "数据单闭合", "reason": "[单闭合] 单次均值计算"},
    "N13-4": {"task": "把数据库导出的数据按城市分组，统计每组条数。", "category": "数据单闭合", "reason": "[单闭合] 单次分组统计"},
    "N15-2": {"task": "校验这份数据的字段类型是否符合约定，列出不合格的行。", "category": "数据单闭合", "reason": "[单闭合] 单次字段校验"},
}
REV6_APPEND = {
    # add "一遍" to triggers
    "A1": "，上线前跑一遍回归。",
    "A3": "，上线前过一遍登录流程。",
    "B2": "，切之前把数据核对一遍。",
    "C2": "，回归结果过一遍。",
    "D2": "，报告上线前过一遍口径。",
    "G1": "，日志过一遍时间轴。",
    "H1": "，权限接口过一遍。",
    "L1": "，备份还原过一遍。",
    # add "要能" to negatives
    "N2-1": "，要能直接用。",
    "N3-1": "，要能通过测试。",
    "N3-3": "，要能点得动。",
    "N4-1": "，要能一眼看出影响了哪些用例。",
    "N13-1": "，改完确认没有影响其它模块。",
    "N8-4": "，调完确认没有影响别的服务。",
    "N13-3": "，改完确认没有影响布局。",
    "N5-1": "，要能直接发出去。",
    "N7-1": "，要能直接加载。",
    "N8-1": "，要能马上恢复。",
    "N9-3": "，要能对得上。",
    "N10-1": "，要能编译通过。",
    "N15-1": "，要能粘贴。",
}
# applied AFTER REV6_TASK_REPLACE (fixes the "要" re-inflation from task rewrites)
# Revision 7: integrate appended clauses naturally (kill template n-grams), balance
# 数据/确认/帮我看看/不能/团队/过一遍, and fix duplicated/typo not tasks (GN-004 rev6 §3/§4).
REV7_TASK_REPLACE = {
    "A1": {"task": "订单服务改完库存服务需要同步改，线上还有流量，库存扣减和回滚需要保证幂等；还要新增一个消费者处理超时释放，超时释放不能把已支付订单的库存放掉。上线前打算先跑一遍回归，麻烦看一下。"},
    "A2": {"task": "前端现在二十多个组件各自独立请求接口，我想统一收口到一个地方管理，迁移期间页面不能停摆，麻烦看看怎么弄。"},
    "A3": {"task": "前端路由、后端接口和网关会一起受影响，登录态在每层都要保持一致。上线前打算过一遍登录流程，麻烦看看怎么办。"},
    "A5": {"task": "给设置页加一个数据导出，前端组件、状态管理和主进程落盘会一起受影响，导出的文件格式要和数据分析团队保持一致；导出的内容要走异步任务，前端要给进度反馈，主进程还要处理失败重试。"},
    "A6": {"task": "用户资料页支持批量编辑后，表单、校验、接口和缓存会互相牵连；线上还在用，不能读到旧值；批量编辑要支持部分失败，失败的条目要能单独重试。"},
    "B2": {"task": "公司需要把核心库从 MySQL 换到 PostgreSQL，主表和历史存量都需要搬，线上不能停服；双写期间两边记录需要对得上，切过去以后旧库还需要留一段时间回查，出问题需要能退回来。切之前打算把记录核对一遍，麻烦看一下。"},
    "C2": {"task": "十几个服务的回归结果要能被人抽查复核，中途某个服务挂了要知道从哪接着跑；上次有个服务漏测，这次要补上。回归结果打算过一遍，麻烦看看怎么排。"},
    "C3": {"task": "换库前后记录要对得上；万一搬坏了，要能回到搬之前，帮我看一下怎么验。"},
    "D2": {"task": "用户留存分析从取数、清洗、建模到出报告，由不同的人负责；中间口径要和业务对得上，报告要能按渠道和日期切片，数据延迟要控制在一天内。报告上线前打算过一遍口径，麻烦看看流程。"},
    "G1": {"task": "线上支付成功率突然掉了一半，网关、下游银行和风控都可能有关；网关日志、银行回执和风控命中记录要能对到同一时间轴，定位后要能说清哪一环出了问题。排查时打算先过一遍日志，麻烦看看怎么查。"},
    "H1": {"task": "权限改到所有接口，审计要跟上。上线前我想把权限接口过一遍，帮我理一下。"},
    "L1": {"task": "删库重建前，我想先准备一个能直接还原的备份，再把还原过一遍。"},
    "N2-1": {"task": "我想知道 Python 里怎么判断一个字符串是不是纯数字，最好给一行写法，要能直接用。"},
    "N3-1": {"task": "订单页那个函数循环多了个等号，导致最后一条记录被跳过，把条件改回来。"},
    "N4-1": {"task": "代码改完了，过一遍 npm test，看有没有失败的用例，要能一眼看出影响了哪些用例。"},
    "N5-1": {"task": "把这句话翻译成英文，口语一点：今天天气很好，要能直接发出去。"},
    "N8-3": {"task": "配置端口写错导致 502，把那行改回去。"},
    "N8-4": {"task": "线上连接池满了，接口大量超时，业务方一直在问什么时候恢复；这台机器四核八 G，连接池 max 现在只有 50，要先临时调到 200 然后重启服务扛过这波，调完过一遍监控，不能影响别的服务。"},
    "N9-3": {"task": "把 2024 年每个月的天数加起来，再减去 365，结果是多少？要能对得上。"},
    "N10-1": {"task": "这个文件里有个变量叫 foo，把它改成 bar，要能编译通过。"},
    "N11-3": {"task": "我在写一个 Python 脚本，想问 requests 怎么设置超时：是每个请求单独设，还是有全局默认值？给个最小示例。"},
    "N12-3": {"task": "帮我看看拼写：recieve、seperate、occured。"},
    "N13-1": {"task": "仓库里三百多个文件里的 console.log 都需要删掉，这是清理上线前的调试输出，逐个文件删，删完过一遍构建，不能影响其它模块。"},
    "N13-3": {"task": "所有样式文件里的 px 单位按固定比例批量换成 rem，全项目一百多个文件，帮我看看有没有漏掉的。"},
    "N15-1": {"task": "列表页需要一个复制按钮，点击后把当前行内容写到剪贴板，要能粘贴，跟别的团队无关。"},
    "N15-3": {"task": "注册表单要加一个手机号必填提示，提交时校验，不跨团队。"},
    "Q3": {"task": "这份周报的结构需要理一下，分三块写。"},
    "P1": {"task": "订单、库存和支付三个服务的配置文件里，同一个超时常量还停留在旧值，需要全部调整为 30 秒；随后把三份配置各跑一次校验，看有没有语法错误，再各自重启一次；这些都是测试环境，出错可以回滚。", "reason": "[机械批量] 三服务同常量+一次统一改（测试环境可逆）"},
    "P2": {"task": "四个仓库的 LICENSE 头目前各不相同，需要换成同一段标准文本，逐个仓库提交，提交信息用同一句；提交后拉一遍 CI，看是否都通过。", "reason": "[机械批量] 四仓库同文本+一次机械替换"},
    "P3": {"task": "三个模块里同一个私有字段名拼错了，需要修正；编译器会报错的位置一并调整，完成后跑一次构建，再搜一遍全仓看是否还有残留。", "reason": "[机械批量] 三模块同字段+一次改名"},
    "P4": {"task": "五个页面的页脚版权年份都还停留在 2023，需要全部调整为 2024；其余内容保持原样，处理完后逐页看一眼，看是否误改了别的年份。", "reason": "[机械批量] 五页面同文本+一次替换"},
    "P5": {"task": "仓库里所有 Dockerfile 的基础镜像都落后一个小版本，需要提升到同一个 tag，逐个文件替换后再构建一次，看是否都能拉起。", "reason": "[机械批量] 多文件同镜像+一次提升"},
    "P6": {"task": "三个微服务的健康检查路径不一致，需要调整为 /health，处理完分别在本地起一次，看是否都能连通，再各自提交。", "reason": "[机械批量] 三服务同路径+一次统一"},
    "P7": {"task": "十几个组件的按钮文案里都还有旧品牌名，需要替换成新品牌名，替换后跑一遍快照测试，看是否还有漏改。", "reason": "[机械批量] 十几组件同文案+一次替换"},
    "P8": {"task": "四个环境的 nginx 配置里同一个 upstream 地址写错了，需要一并修正，处理完逐个 reload，看是否报错，再观察一分钟；这些都是测试环境，出错可以回滚。", "reason": "[机械批量] 四环境同地址+一次改正（测试环境可逆）"},
}
REV6_MODAL_SWAP = {"A4", "C1", "D3", "D4", "F2", "F3", "H2"}

# Revision 8: flatten the length single-threshold shortcut (GN-004 rev7 H-LEN-1).
REV8_TASK_REPLACE = {
    "N1-3": {"task": "在吗？今天天气不错，等会儿打算出去走走，顺便买点东西，晚上回来再说。"},
    "N15-2": {"task": "用户列表接口的响应字段需要重命名，前端调用处跟着改，三四个文件，方便我核对。"},
    "N15-3": {"task": "注册表单要加一个手机号必填提示，提交时校验，校验号码格式。"},
    "Q7": {"task": "这篇短文需要分成三段，每段加个小标题，整体理一下结构，保持原意。"},
}


def len_bucket(task):
    n = len(task)
    if n <= 30:
        return "S"
    if n <= 80:
        return "M"
    return "L"


def build():
    cases = []
    idx = 0
    for row in TRIGGERS + NOTS:
        cid, cat, domain, task, expected, reason = row
        ov = OVERRIDES.get(cid, {})
        task = ov.get("task", task)
        reason = ov.get("reason", reason)
        if cid in MODAL_TRIGGER_SWAP:
            task = re.sub(r"(?<!需)要", "需要", task)
        elif cid in MODAL_NOT_SWAP:
            task = task.replace("需要", "要")
        if cid in HELP_NOT_APPEND:
            task = task.rstrip("。") + HELP_NOT_APPEND[cid]
        if cid in CONFIRM_TRIGGER_APPEND:
            task = task.rstrip("。") + CONFIRM_TRIGGER_APPEND[cid]
        if cid in CONFIRM_NOT_REPLACE:
            old, new = CONFIRM_NOT_REPLACE[cid]
            task = task.replace(old, new)
        r6 = REV6_TASK_REPLACE.get(cid)
        if r6:
            task = r6.get("task", task)
            cat = r6.get("category", cat)
            reason = r6.get("reason", reason)
        if cid in REV6_APPEND:
            task = task.rstrip("。") + REV6_APPEND[cid]
        if cid in REV6_MODAL_SWAP:
            task = re.sub(r"(?<!需)要", "需要", task)
        r7 = REV7_TASK_REPLACE.get(cid)
        if r7:
            task = r7.get("task", task)
            cat = r7.get("category", cat)
            reason = r7.get("reason", reason)
        r8 = REV8_TASK_REPLACE.get(cid)
        if r8:
            task = r8.get("task", task)
            cat = r8.get("category", cat)
            reason = r8.get("reason", reason)
        idx += 1
        cases.append({
            "id": cid, "seq": idx, "category": cat, "domain": domain,
            "task": task, "expected": expected, "reason": reason,
            "len": len(task), "len_bucket": len_bucket(task),
        })
    assert len(TRIGGERS) == 51, len(TRIGGERS)
    assert len(NOTS) == 51, len(NOTS)
    assert len(cases) == 102
    return cases


def _counts(items):
    out = {}
    for c in items:
        out[c["category"]] = out.get(c["category"], 0) + 1
    return out


def _len_counts(items):
    out = {"S": 0, "M": 0, "L": 0}
    for c in items:
        out[c["len_bucket"]] += 1
    return out


def matrix(cases):
    trig = [c for c in cases if c["expected"] == "trigger"]
    nott = [c for c in cases if c["expected"] == "not"]
    return {
        "trigger_total": len(trig), "not_total": len(nott),
        "trigger_categories": _counts(trig), "not_categories": _counts(nott),
        "trigger_len": _len_counts(trig), "not_len": _len_counts(nott),
    }


def _hits(items, words):
    n = 0
    detail = {}
    for c in items:
        hit = [w for w in words if w in c["task"]]
        if hit:
            n += 1
            detail[c["id"]] = hit
    return n, detail


MODAL_TOKENS = ["需要", "要", "得", "必须", "请", "帮我", "一下", "确认"]


def _tok_present(text, tok):
    if tok == "要":
        return re.search(r"(?<!需)要", text) is not None
    return tok in text


def selfcheck(cases):
    trig = [c for c in cases if c["expected"] == "trigger"]
    nott = [c for c in cases if c["expected"] == "not"]

    def banned_hits(items, words):
        out = {}
        for c in items:
            hit = [w for w in words if w in c["task"]]
            if hit:
                out[c["id"]] = hit
        return out

    tb = banned_hits(trig, BANNED)
    nb = banned_hits(nott, BANNED)
    nb_only = banned_hits(nott, NOT_ONLY_BANNED)

    plan_t, plan_t_d = _hits(trig, PLAN_WORDS)
    plan_n, plan_n_d = _hits(nott, PLAN_WORDS)
    enum_t, enum_t_d = _hits(trig, ENUM_WORDS)
    enum_n, enum_n_d = _hits(nott, ENUM_WORDS)
    union_t = len(set(plan_t_d) | set(enum_t_d))
    union_n = len(set(plan_n_d) | set(enum_n_d))
    # naive classifier: predict trigger iff (plan OR enum) hit
    tp = union_t
    tn = len(nott) - union_n
    acc = (tp + tn) / len(cases)

    # token-level modal / register surface metrics (HARD-1 acceptance)
    modal = {}
    best_single = (0.0, None)
    for tok in MODAL_TOKENS:
        tp_ = sum(1 for c in trig if _tok_present(c["task"], tok))
        np_ = sum(1 for c in nott if _tok_present(c["task"], tok))
        acc_if_t = (tp_ + (len(nott) - np_)) / len(cases)
        acc_if_n = ((len(trig) - tp_) + np_) / len(cases)
        modal[tok] = {"trigger": tp_, "not": np_,
                      "acc_if_present_trigger": round(acc_if_t, 3),
                      "acc_if_present_not": round(acc_if_n, 3)}
        for d, a in (("trigger", acc_if_t), ("not", acc_if_n)):
            if a > best_single[0]:
                best_single = (a, f"{tok}->{d}")

    best_two = (0.0, None)
    for a in MODAL_TOKENS:
        for b in MODAL_TOKENS:
            if a == b:
                continue
            for da in ("trigger", "not"):
                for db in ("trigger", "not"):
                    correct = 0
                    for c in cases:
                        if _tok_present(c["task"], a):
                            pred = da
                        elif _tok_present(c["task"], b):
                            pred = db
                        else:
                            pred = "not"
                        if pred == c["expected"]:
                            correct += 1
                    acc2 = correct / len(cases)
                    if acc2 > best_two[0]:
                        best_two = (acc2, f"if {a}->{da}; elif {b}->{db}; else not")

    best = (0.0, None, None)
    for i in range(len(cases)):
        for j in range(i + 1, len(cases)):
            r = SequenceMatcher(None, cases[i]["task"], cases[j]["task"]).ratio()
            if r > best[0]:
                best = (r, cases[i]["id"], cases[j]["id"])

    def stats(xs):
        xs = sorted(xs)
        return {"min": xs[0], "max": xs[-1], "median": xs[len(xs) // 2]}

    # n-gram surface scan (2-4 chars, support >= 4) — GN-004 rev5
    from collections import Counter
    gram_cnt = Counter()
    for c in cases:
        t = c["task"]
        seen = set()
        for n in (2, 3, 4):
            for i in range(len(t) - n + 1):
                g = t[i:i + n]
                if g in seen:
                    continue
                seen.add(g)
                gram_cnt[g] += 1
    grows = []
    for g, sup in gram_cnt.items():
        if sup < 4:
            continue
        tp_ = sum(1 for c in trig if g in c["task"])
        np_ = sum(1 for c in nott if g in c["task"])
        acc_t = (tp_ + (len(nott) - np_)) / len(cases)
        acc_n = ((len(trig) - tp_) + np_) / len(cases)
        grows.append((max(acc_t, acc_n), g, tp_, np_, acc_t, acc_n))
    grows.sort(reverse=True)
    best_ng = grows[0] if grows else (0, None, 0, 0, 0, 0)
    top = grows[:30]
    best_ng_pair = (0.0, None)
    for a in top:
        for b in top:
            if a[1] == b[1]:
                continue
            ga, gb = a[1], b[1]
            for da in ("trigger", "not"):
                for db in ("trigger", "not"):
                    correct = 0
                    for c in cases:
                        if ga in c["task"]:
                            pred = da
                        elif gb in c["task"]:
                            pred = db
                        else:
                            pred = "not"
                        if pred == c["expected"]:
                            correct += 1
                    acc2 = correct / len(cases)
                    if acc2 > best_ng_pair[0]:
                        best_ng_pair = (acc2, f"if {ga}->{da}; elif {gb}->{db}; else not")

    # length single-threshold baseline (GN-004 rev7 H-LEN-1)
    maxlen = max(c["len"] for c in cases)
    best_len = (0.0, None)
    for th in range(0, maxlen + 2):
        for direction in ("le_not", "le_trigger"):
            correct = 0
            for c in cases:
                if direction == "le_not":
                    pred = "not" if c["len"] <= th else "trigger"
                else:
                    pred = "trigger" if c["len"] <= th else "not"
                if pred == c["expected"]:
                    correct += 1
            a = correct / len(cases)
            if a > best_len[0]:
                best_len = (a, f"len<={th}->{direction.split('_')[1]}")

    return {
        "banned_trigger": tb, "banned_not": nb,
        "banned_trigger_total": sum(len(v) for v in tb.values()),
        "banned_not_total": sum(len(v) for v in nb.values()),
        "not_only_banned": nb_only,
        "not_only_banned_total": sum(len(v) for v in nb_only.values()),
        "plan_trigger": plan_t, "plan_not": plan_n,
        "enum_trigger": enum_t, "enum_not": enum_n,
        "union_trigger": union_t, "union_not": union_n,
        "naive_classifier_accuracy": round(acc, 3),
        "modal": modal,
        "best_single_token_acc": round(best_single[0], 3),
        "best_single_token_rule": best_single[1],
        "best_two_rule_acc": round(best_two[0], 3),
        "best_two_rule": best_two[1],
        "ng_top": [{"gram": g, "trigger": tp, "not": np, "acc": round(a, 3)}
                   for a, g, tp, np, _, _ in grows[:12]],
        "ng_best_single_acc": round(best_ng[0], 3),
        "ng_best_single_gram": best_ng[1],
        "ng_best_two_acc": round(best_ng_pair[0], 3),
        "ng_best_two": best_ng_pair[1],
        "length_best_acc": round(best_len[0], 3),
        "length_best_rule": best_len[1],
        "max_similarity": {"ratio": round(best[0], 3), "a": best[1], "b": best[2]},
        "trigger_len_stats": stats([c["len"] for c in trig]),
        "not_len_stats": stats([c["len"] for c in nott]),
    }


def write_md(cases, mtx, sc, path):
    L = []
    L.append("# kongming-spec-forge 召回评测用例集（102）\n")
    L.append("> 51 should-trigger + 51 should-not。用例仅给任务描述与期望，**标签不进入评测 prompt**。\n")
    L.append("> revision 8：token/短语/长度三层配平 + 自然化改写 + 8 例数据单闭合负例；自检为脚本计算。\n")

    L.append("\n## 一、分布矩阵（脚本计算）\n")
    L.append("\n### 1.1 触发 × 类别\n")
    L.append("| 类别 | 数量 |\n|---|---:|")
    for k, v in mtx["trigger_categories"].items():
        L.append(f"| {k} | {v} |")
    L.append(f"| **合计** | **{mtx['trigger_total']}** |")

    L.append("\n### 1.2 非触发 × 类别\n")
    L.append("| 类别 | 数量 |\n|---|---:|")
    for k, v in mtx["not_categories"].items():
        L.append(f"| {k} | {v} |")
    L.append(f"| **合计** | **{mtx['not_total']}** |")

    L.append("\n### 1.3 长度桶（S<=30 / M 31-80 / L>80 字符）\n")
    L.append("| 期望 | S | M | L | min | median | max |\n|---|---:|---:|---:|---:|---:|---:|")
    L.append(f"| trigger | {mtx['trigger_len']['S']} | {mtx['trigger_len']['M']} | {mtx['trigger_len']['L']} | {sc['trigger_len_stats']['min']} | {sc['trigger_len_stats']['median']} | {sc['trigger_len_stats']['max']} |")
    L.append(f"| not | {mtx['not_len']['S']} | {mtx['not_len']['M']} | {mtx['not_len']['L']} | {sc['not_len_stats']['min']} | {sc['not_len_stats']['median']} | {sc['not_len_stats']['max']} |")

    L.append("\n### 1.4 词汇配平与反捷径（脚本计算）\n")
    L.append("| 指标 | trigger | not |\n|---|---:|---:|")
    L.append(f"| 规划意图词命中例数 | {sc['plan_trigger']} | {sc['plan_not']} |")
    L.append(f"| 枚举/广度词命中例数 | {sc['enum_trigger']} | {sc['enum_not']} |")
    L.append(f"| 规划∪枚举命中例数 | {sc['union_trigger']} | {sc['union_not']} |")
    L.append(f"| 全局禁用词命中例数 | {sc['banned_trigger_total']} | {sc['banned_not_total']} |")
    L.append(f"| NOT 侧自评措辞命中例数 | — | {sc['not_only_banned_total']} |")
    L.append(f"\n- 朴素词表分类器（plan∪enum 命中=trigger）准确率：**{sc['naive_classifier_accuracy']}**")
    L.append(f"- **最强单 token 表层基线**：{sc['best_single_token_acc']}（规则 `{sc['best_single_token_rule']}`）")
    L.append(f"- **最强二规则表层基线**：{sc['best_two_rule_acc']}（规则 `{sc['best_two_rule']}`）")
    L.append(f"- **长度单阈值表层基线**：{sc['length_best_acc']}（规则 `{sc['length_best_rule']}`）")
    L.append("- 情态/语域 token 明细：")
    L.append("  | token | trigger | not | acc(present→trigger) | acc(present→not) |")
    L.append("  |---|---:|---:|---:|---:|")
    for tok, d in sc["modal"].items():
        L.append(f"  | {tok} | {d['trigger']} | {d['not']} | {d['acc_if_present_trigger']} | {d['acc_if_present_not']} |")
    L.append(f"- 字符级最大成对相似度：{sc['max_similarity']['ratio']}（{sc['max_similarity']['a']} ~ {sc['max_similarity']['b']}）")
    if sc["banned_trigger"] or sc["banned_not"]:
        L.append(f"- 全局禁用词命中明细：trigger={sc['banned_trigger']} not={sc['banned_not']}")
    if sc["not_only_banned"]:
        L.append(f"- NOT 侧自评措辞命中明细：{sc['not_only_banned']}")

    L.append("\n## 二、should-trigger 用例（51）\n")
    L.append("| ID | 类别 | 长度 | 结构轴 | 任务 |\n|---|---|---|---|---|")
    for c in cases:
        if c["expected"] == "trigger":
            L.append(f"| {c['id']} | {c['category']} | {c['len_bucket']}({c['len']}) | {c['reason']} | {c['task']} |")

    L.append("\n## 三、should-not 用例（51）\n")
    L.append("| ID | 类别 | 长度 | 结构轴 | 任务 |\n|---|---|---|---|---|")
    for c in cases:
        if c["expected"] == "not":
            L.append(f"| {c['id']} | {c['category']} | {c['len_bucket']}({c['len']}) | {c['reason']} | {c['task']} |")

    L.append("\n## 四、覆盖与边界说明\n")
    L.append(f"- trigger {len(mtx['trigger_categories'])} 类（每类 3-4 例）；not {len(mtx['not_categories'])} 类（每类 1-8 例）。")
    L.append("- not 侧含「大而单闭合-批量机械 / 整篇文档」，检验 L0 兜底不被体量诱导过触发。")
    L.append("- not 侧含「多实例机械单闭合」（P1–P8：多处同一值改动，一次机械操作，测试环境可回滚）与「短规划词陷阱」（Q1–Q7：题干含排顺序/步骤/理一下等，但单文档/单语句/单表）。")
    L.append(f"- trigger 侧不含规划/枚举词的例数：{mtx['trigger_total'] - sc['union_trigger']}，仅靠多服务/共享面/不可逆/跨角色结构成立。")
    L.append("- 情态/语域 token 已配平（`需要`/`要`/`帮我`/`一下`/`确认` 两侧计数接近），最强单 token 与二规则见 §1.4。")
    L.append("- 「紧急止血」为单动作；「运维/事故」为三方证据对轴与闭环。边界靠动作数而非紧急程度。")

    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(L) + "\n")


def main():
    os.makedirs(EVAL_DIR, exist_ok=True)
    cases = build()
    mtx = matrix(cases)
    sc = selfcheck(cases)
    with open(os.path.join(EVAL_DIR, "cases.json"), "w", encoding="utf-8") as f:
        json.dump({"skill_name": "kongming-spec-forge", "revision": "8",
                   "generated_at": __import__("datetime").datetime.now().isoformat(timespec="seconds"),
                   "cases": cases, "matrix": mtx, "selfcheck": sc}, f, ensure_ascii=False, indent=2)
    write_md(cases, mtx, sc, os.path.join(EVAL_DIR, "cases.md"))
    print("cases:", len(cases), "trigger:", mtx["trigger_total"], "not:", mtx["not_total"])
    print("trigger_len:", mtx["trigger_len"], "not_len:", mtx["not_len"])
    print("banned t/n:", sc["banned_trigger_total"], sc["banned_not_total"], "not_only:", sc["not_only_banned_total"])
    print("plan t/n:", sc["plan_trigger"], sc["plan_not"], "enum t/n:", sc["enum_trigger"], sc["enum_not"], "union t/n:", sc["union_trigger"], sc["union_not"])
    print("naive_acc:", sc["naive_classifier_accuracy"], "max_sim:", sc["max_similarity"])
    print("token best single/two:", sc["best_single_token_acc"], sc["best_single_token_rule"], "|", sc["best_two_rule_acc"], sc["best_two_rule"])
    print("ng best single/two:", sc["ng_best_single_acc"], sc["ng_best_single_gram"], "|", sc["ng_best_two_acc"], sc["ng_best_two"])
    print("length best:", sc["length_best_acc"], sc["length_best_rule"])
    print("ng_top:", json.dumps(sc["ng_top"], ensure_ascii=False))
    if sc["banned_trigger"] or sc["banned_not"]:
        print("  banned detail:", sc["banned_trigger"], sc["banned_not"])
    if sc["not_only_banned"]:
        print("  not-only detail:", sc["not_only_banned"])


if __name__ == "__main__":
    main()
