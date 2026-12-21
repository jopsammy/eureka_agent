# -*- coding: utf-8 -*-
import json, os, collections
d = r"D:\eureka_agent\test_reports\f42\semantics\domains"
order = ["SH", "SV", "SS", "PR", "DG", "CH"]
dom_of = {"SH": "shell", "SV": "session-view", "SS": "stream-sync", "PR": "prompt", "DG": "dialog", "CH": "chrome"}
allitems = []
for k in order:
    allitems += json.load(open(os.path.join(d, k + ".json"), encoding="utf-8"))

# status in {一致, 部分, 缺失, 有缺陷, 不适用}
OV = {
"SH-001": ("部分", "EC-001/EC-006", "eureka 可进 alternate screen + 三行布局(transcript/composer/status)，但无 provider 树/无 Home"),
"SH-002": ("缺失", "EC-025", "无启动加载态/spinner"),
"SH-007": ("缺失", "-", "无 Home 路由(Logo+输入+footer)；TUI 直接进转写"),
"SH-009": ("部分", "EC-049/EC-044", "无路由表；会话惰性创建，SSE 事件索引 cluster，但不 keyed 重建视图"),
"SH-010": ("缺失", "-", "无 Home 可返回"),
"SH-017": ("缺失", "-", "无终端标题随路由"),
"SH-018": ("缺失", "-", "无终端标题开关"),
"SH-019": ("缺失", "-", "无 keymap 模式栈，键位硬编码"),
"SH-020": ("缺失", "-", "无 leader 键"),
"SH-024": ("有缺陷", "EC-026/EC-033", "composer 仅尾部追加/退格，无光标/选择/删除/撤销/换行"),
"SH-026": ("有缺陷", "EC-004", "退出无输入守卫：Ctrl-C/Esc 随时退出"),
"SH-027": ("缺失", "-", "无命令面板"),
"SH-028": ("部分", "EC-035..EC-040", "有 /help /quit /clear /mode /retarget slash；无补全弹窗/别名体系，命令集极小"),
"SH-031": ("缺失", "-", "无 which-key"),
"SH-036": ("部分", "EC-035/EC-041", "/help 打开状态栏式 info modal(非覆盖层)"),
"SH-037": ("有缺陷", "EC-023", "modal 仅渲染为状态栏一行，无遮罩/居中面板"),
"SH-038": ("部分", "EC-023", "modal 由 Enter/Esc/Space 关闭；无栈/选区保护"),
"SH-040": ("缺失", "EC-025", "无 spinner 动画"),
"SH-047": ("缺失", "EC-018", "未 EnableMouseCapture"),
"SH-048": ("缺失", "-", "无选中复制"),
"SH-049": ("部分", "EC-004/EC-036", "Ctrl-C/Esc//quit 可退；无 epilogue/leader+q/输入守卫"),
"SH-056": ("缺失", "EC-051", "无 session.error toast；仅局部 [prompt error] 文本"),
"SH-066": ("不适用", "-", "opencode-cloud console org；eureka 无 console 组织概念"),
"SH-070": ("缺失", "-", "无会话操作键位族"),
"SH-071": ("部分", "EC-017", "Up/Down/PgUp/PgDn/Home/End 有；无 ctrl+alt 组合/首末消息跳转"),
"SH-072": ("有缺陷", "EC-026/EC-033/EC-034", "输入键位严重不全：无光标/选择/删除/撤销/换行"),
"SH-074": ("缺失", "EC-032", "历史有存储但无 up/down 召回(被滚动占用)"),
"SH-077": ("缺失", "-", "无配置 schema/键位覆盖"),
"SV-001": ("部分", "EC-009", "转写按追加顺序渲染为纯文本逻辑行，无消息模型"),
"SV-003": ("部分", "EC-016", "默认 follow 贴底；打开/切会话回底未专门处理"),
"SV-006": ("缺失", "-", "无用户消息竖线/agent 配色"),
"SV-013": ("缺失", "-", "无 assistant part 分型渲染"),
"SV-014": ("缺失", "-", "无模式/模型/耗时摘要行"),
"SV-015": ("缺失", "-", "无 interrupted 标记"),
"SV-016": ("缺失", "-", "无助手错误红框块(仅 [prompt error] 纯文本)"),
"SV-018": ("有缺陷", "EC-010", "无 markdown、非增量：每个 delta 新起一行"),
"SV-019": ("有缺陷", "EC-013", "reasoning 仅以单行 `[thinking] text` 追加；非流式 markdown"),
"SV-020": ("有缺陷", "EC-010", "delta 未按 part 聚合追加，每帧 push_text 为新行"),
"SV-023": ("有缺陷", "EC-011", "工具仅 `[tool] name state` 单行；无按 tool 分派渲染"),
"SV-024": ("部分", "EC-011", "有内联单行工具行，但无图标/spinner"),
"SV-025": ("缺失", "-", "未完成工具无 pending spinner"),
"SV-035": ("缺失", "-", "无 diff 渲染"),
"SV-047": ("部分", "EC-016", "有 follow 贴底(tail_window)；上滚暂停跟随依赖内建未验证"),
"SV-048": ("部分", "EC-016", "提交后不强制回底(follow 若曾手动关闭则保持)"),
"SV-049": ("部分", "EC-017", "PgUp/PgDn 有(步长10)；无 Ctrl+Alt+B/F"),
"SV-050": ("部分", "EC-017", "Up/Down 逐行有；无 Ctrl+Alt+Y/E"),
"SV-055": ("缺失", "EC-018", "无鼠标滚轮"),
"SV-060": ("缺失", "EC-018", "无鼠标选择保护"),
"SV-061": ("缺失", "-", "无复制助手消息"),
"SV-062": ("缺失", "-", "无复制整段转写"),
"SV-070": ("缺失", "-", "无路由/会话不存在提示"),
"SV-072": ("一致", "-", "空转写区域留白，无占位文案"),
"SS-001": ("部分", "EC-010/EC-052", "SSE 后台线程读帖 + 每 tick poll_events drain"),
"SS-002": ("部分", "EC-002", "每 50ms 一帧 drain 全部已排队事件(近似批处理)；无 16ms 合并"),
"SS-003": ("部分", "EC-052", "断线后 200ms 重试重连；无指数退避"),
"SS-006": ("缺失", "-", "无两阶段引导"),
"SS-011": ("缺失", "EC-050", "无会话列表，删除事件无处理"),
"SS-013": ("缺失", "-", "打开会话未拉全量历史(仅实时 SSE)"),
"SS-015": ("缺失", "-", "无会话运行状态落库"),
"SS-016": ("缺失", "-", "无 working/idle/compacting 派生"),
"SS-021": ("缺失", "-", "无水合/去重"),
"SS-022": ("缺失", "-", "无水合空覆盖保护"),
"SS-023": ("缺失", "-", "无实时增量优先"),
"SS-028": ("有缺陷", "EC-010", "消息更新被当作逐帧新行"),
"SS-032": ("部分", "EC-010/EC-011", "part delta/text/tool 有适配；无 part 状态机"),
"SS-033": ("有缺陷", "EC-010", "流式文本每 delta 新起一行，非逐字上屏"),
"SS-034": ("缺失", "-", "无 part 结算(全量替换)"),
"SS-042": ("部分", "EC-011", "工具失败以 state 文本可见，不可展开"),
"SS-043": ("缺失", "EC-004", "Esc 直接退出，无双击中断"),
"SS-044": ("缺失", "-", "无中断文案切换"),
"SS-045": ("缺失", "-", "无 interrupted 标记"),
"SS-048": ("缺失", "EC-051", "无助手错误框"),
"SS-049": ("缺失", "-", "无 retry 状态/弹窗"),
"SS-053": ("部分", "EC-044", "从 SSE 帧填 pending；但 prokaryon 不产 permission 帧(L4)"),
"SS-055": ("部分", "EC-044/EC-048", "同上；question 回复用字面 once/reject 当答案，未解析选项"),
"SS-057": ("缺失", "-", "有 pending 时不阻塞输入"),
"SS-064": ("缺失", "-", "无路由三态"),
"SS-068": ("缺失", "-", "无 epilogue"),
"PR-001": ("部分", "EC-007", "多行显示且高度 clamp 1..5；超出无框内滚动"),
"PR-002": ("有缺陷", "EC-026", "仅尾插，无光标处插入"),
"PR-003": ("缺失", "EC-033", "无光标"),
"PR-005": ("部分", "EC-027", "退格仅删末字符(无光标语义)"),
"PR-006": ("缺失", "EC-033", "无向后删除"),
"PR-007": ("缺失", "EC-034", "无换行键(Enter 直接提交)"),
"PR-008": ("一致", "EC-029", "Enter 提交，trim 后空不提交"),
"PR-011": ("一致", "EC-029", "空输入提交为 no-op"),
"PR-015": ("有缺陷", "EC-004", "Ctrl-C 直接退出而非清空输入"),
"PR-037": ("缺失", "EC-032", "历史存储但无上翻"),
"PR-038": ("缺失", "EC-032", "历史存储但无下翻"),
"PR-043": ("一致", "EC-028", "括号粘贴 + CRLF/CR->LF 归一"),
"PR-052": ("有缺陷", "EC-031", "IME 状态机存在但未接线到事件循环"),
"PR-056": ("有缺陷", "EC-035..EC-040", "submit 时解析 slash；无补全弹窗"),
"PR-057": ("缺失", "-", "无 @ 补全"),
"PR-088": ("缺失", "-", "composer 无 agent/model 显示"),
"PR-090": ("缺失", "EC-021", "composer 无键位提示"),
"PR-091": ("缺失", "-", "无 cwd 显示"),
"PR-092": ("缺失", "EC-025", "无 busy spinner"),
"PR-093": ("有缺陷", "EC-004", "Esc 退出而非中断"),
"PR-099": ("一致", "EC-015", "CJK/宽字符按 display width 换行"),
"PR-101": ("缺失", "EC-018", "无选区复制"),
"DG-001": ("有缺陷", "EC-023", "modal 仅状态栏一行，无遮罩/居中"),
"DG-002": ("部分", "EC-023", "Enter/Esc/Space 关闭 modal"),
"DG-010": ("部分", "EC-041", "info modal 以状态栏呈现"),
"DG-011": ("有缺陷", "EC-042", "confirm 状态机存在但无生产调用点"),
"DG-040": ("部分", "EC-045", "pending 以内嵌方框+标题显示裁决"),
"DG-041": ("部分", "EC-046", "a/1 once、d/2 reject、r dismiss；无『总是允许』"),
"DG-043": ("缺失", "-", "无按权限类型渲染"),
"DG-045": ("缺失", "-", "拒绝无反馈理由"),
"DG-050": ("有缺陷", "EC-048", "question 用 once/reject 字面当答案，未渲染选项/多选"),
"DG-070": ("缺失", "EC-023", "无右上 toast"),
"DG-090": ("缺失", "EC-050", "无会话列表"),
"DG-092": ("缺失", "EC-050", "无会话选择跳转"),
"DG-098": ("缺失", "EC-049", "无 /new；会话惰性创建"),
"DG-120": ("缺失", "-", "无模型选择"),
"DG-144": ("不适用", "-", "console 托管 provider；eureka 无 console"),
"DG-150": ("不适用", "-", "opencode-cloud console org；eureka 无"),
"CH-001": ("有缺陷", "EC-008", "cluster 面板固定 28 列(非 42)且仅非空出现"),
"CH-002": ("有缺陷", "EC-008", "无 >120 自动显示规则；仅 cluster 非空时出现；无 subagent 区分"),
"CH-003": ("缺失", "-", "无手动开关记忆"),
"CH-005": ("缺失", "EC-020", "侧栏不可独立滚动(Paragraph 裁切)"),
"CH-006": ("部分", "EC-008", "cluster 面板有标题 'cluster'，非会话标题头"),
"CH-010": ("缺失", "-", "无 token/占用/花费"),
"CH-014": ("缺失", "-", "无 modified files"),
"CH-017": ("有缺陷", "EC-021", "状态栏有 title/mode/permission，无目录/分支"),
"CH-018": ("部分", "EC-021/EC-022", "pending 时状态栏显示裁决摘要，非权限计数"),
"CH-019": ("缺失", "-", "无 LSP"),
"CH-020": ("缺失", "-", "无 MCP"),
"CH-024": ("缺失", "-", "无 subagent footer"),
"CH-025": ("缺失", "EC-021", "composer 无状态行键位/用量提示"),
"CH-026": ("缺失", "EC-025", "无 busy/retry spinner"),
"CH-034": ("缺失", "-", "无主题库"),
"CH-043": ("缺失", "-", "无语法高亮"),
"CH-048": ("一致", "EC-015", "宽字符按 display width"),
"CH-052": ("缺失", "-", "无终端标题设置"),
"CH-055": ("有缺陷", "EC-004", "win32 Ctrl-C 直接退出而非输入"),
"CH-057": ("部分", "EC-003", "每帧按 frame.area() 重排；无显式 Resize/侧栏阈值"),
"CH-058": ("缺失", "EC-018", "无鼠标选择复制"),
"CH-061": ("缺失", "-", "无系统通知"),
"CH-063": ("缺失", "-", "无插件体系"),
"CH-073": ("缺失", "-", "无滚动速度配置"),
}

items = []
for it in allitems:
    iid = it["id"]
    st, ref, note = OV.get(iid, ("缺失", "-", "eureka 无此能力（模块16 表面未覆盖）"))
    items.append({
        "id": iid, "domain": it["domain"], "priority": it["priority"],
        "semantic": it["semantic"], "trigger": it["trigger"],
        "status": st, "eureka_ref": ref, "note": note,
    })

by_status = collections.Counter(i["status"] for i in items)
by_dom = collections.defaultdict(collections.Counter)
for i in items:
    by_dom[i["domain"]][i["status"]] += 1
p0 = [i for i in items if i["priority"] == "P0"]
p0_gap = [i["id"] for i in p0 if i["status"] in ("缺失", "有缺陷")]
p0_partial = [i["id"] for i in p0 if i["status"] in ("一致", "部分")]
p0_na = [i["id"] for i in p0 if i["status"] == "不适用"]

out = {
 "generated_from": "inventory: 511 items (SH/SV/SS/PR/DG/CH)",
 "status_definitions": {
   "一致": "eureka 已实现且语义对齐",
   "部分": "eureka 有近似能力但语义/边界不完整",
   "有缺陷": "eureka 有实现但行为错误/误导/危险，需修",
   "缺失": "eureka 无此能力",
   "不适用": "opencode-cloud/console 专属，eureka 无对应概念（不应机械复刻）",
 },
 "summary": {
   "total": len(items),
   "by_status": dict(by_status),
   "by_domain": {k: dict(v) for k, v in by_dom.items()},
   "p0_total": len(p0),
   "p0_gap_missing_or_defective": p0_gap,
   "p0_partial_or_aligned": p0_partial,
   "p0_not_applicable": p0_na,
 },
 "items": items,
}
p = r"D:\eureka_agent\test_reports\f42\semantics\gaps.json"
json.dump(out, open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
# also emit a P0 gap compact list for the plan
lines = ["# P0 gap (missing/defective) — %d items" % len(p0_gap)]
byid = {i["id"]: i for i in items}
for iid in p0_gap:
    i = byid[iid]
    lines.append("%s\t%s\t%s\t-> %s" % (iid, i["status"], i["semantic"], i["note"][:50]))
open(r"D:\eureka_agent\test_reports\f42\semantics\_p0_gap.txt", "w", encoding="utf-8").write("\n".join(lines))
print("OK total", len(items), "status", dict(by_status))
print("P0", len(p0), "gap", len(p0_gap), "partial/aligned", len(p0_partial), "na", len(p0_na))
for k in order:
    print(k, dict(by_dom[dom_of[k]]))
