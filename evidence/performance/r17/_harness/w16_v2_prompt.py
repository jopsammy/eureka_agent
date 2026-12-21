# -*- coding: utf-8 -*-
"""W16-v2 补偿式扇出提示词（独立净模块，避开被污染源文件的编码损坏）。

由 timing_decomp 在 R17_V2=1 时 monkey-patch 到已加载的 stop_pilot_r17 模块的
`tree_prompt_longwindow` 名称上（该模块从 __pycache__ 的 1:50 快照 .pyc 加载）。
本函数语义与 Lead W16-v2 规格一致：root 3 并发 → 读回 grandchild_ids → 补偿到
子>=3 且 孙>=6 → 尽力 depth3（>=13 节点）→ root 自身 ping -n 70 → 长总结。
"""


def tree_prompt_longwindow_v2(nonce, leaf_ping_n=10, root_ping_n=70, summary_chars=1800):
    def leaf(tag):
        return "执行 bash: ping -n %d 127.0.0.1；完成后只回 OK-%s。" % (leaf_ping_n, tag)

    def grandchild(ck, gj):
        tag = "C%dG%d-%s" % (ck, gj, nonce)
        sub = "C%dG%dL-%s" % (ck, gj, nonce)
        return (
            "你是孙代理 %s。先%s\n"
            "然后**再发 1 个 task**（depth3，subagent_type=general，description=TREE-%s，"
            "prompt=『%s』）；若被 task_depth_exceeded 拒绝则无视、继续。"
            "最后只回一行 JSON：{\"gc\":\"%s\",\"leaf_id\":\"<若创建则填，否则 null>\"}。不解释。"
            % (tag, leaf(tag), sub, leaf(sub), tag)
        )

    def child(ck):
        tag = "C%d-%s" % (ck, nonce)
        return (
            "你是子代理 c%d（%s）。立刻在**同一条 assistant 消息里一次性并发发出 2 个** task 调用"
            "（两个 tool_calls 同时输出，不要等第一个返回），subagent_type=general：\n"
            "1) description=TREE-C%dG1-%s, prompt=『%s』\n"
            "2) description=TREE-C%dG2-%s, prompt=『%s』\n"
            "两个返回后只回一行 JSON：{\"child_id\":\"c%d\",\"grandchild_ids\":[\"<g1>\",\"<g2>\"]}。"
            "不要解释、不要少发。"
            % (ck, tag, ck, nonce, grandchild(ck, 1), ck, nonce, grandchild(ck, 2), ck)
        )

    parts = [
        "立刻真实调用 task 工具（subagent_type=general）。禁止只回复计划、禁止解释、禁止自己执行 bash。\n"
        "**第一步**：必须恰好 3 个 task 调用（c1/c2/c3），且必须放在**同一条 assistant 消息里一次性并发发出**"
        "（3 个 tool_calls 同时输出，不要等上一个返回）。\n"
    ]
    for ck in (1, 2, 3):
        parts.append(
            "%d) description=TREE-C%d-%s, subagent_type=general, 其 prompt 必须逐字使用下面【C%d】：\n"
            "【C%d】\n%s\n【C%d 结束】\n" % (ck, ck, nonce, ck, ck, child(ck), ck)
        )
    parts.append(
        "**第二步（补偿）**：逐个读回 3 个 child 的返回 JSON，统计 grandchild_ids。"
        "若「已创建子代理 < 3」或「孙代理总数 < 6」——**不要结束**：继续补发 task 调用"
        "（subagent_type=general，description 以 TREE-TOPUP 开头，prompt 用『%s』），"
        "直到「已创建子代理 >= 3 且 孙代理总数 >= 6」。少发即本轮失败。\n"
        "（孙代理若支持 depth3，各自还会再建 1 个 task，使总节点数 >= 13；若被 depth 拒绝则退回 1+3+6=10，不算失败。）\n"
        "**第三步**：所有返回后，**你必须立刻自己执行一条 bash 命令**：`ping -n %d 127.0.0.1`"
        "（长任务，约 %d 秒，必须真实执行并等待完成）。\n"
        "**第四步**：该 bash 完成后，撰写详尽总结（每个 c 的 g1/g2、补偿情况），正文不少于 %d 字，"
        "逐段展开边写边输出。\n"
        "示例（child 回包）：{\"child_id\":\"c1\",\"grandchild_ids\":[\"s1\",\"s2\"]}\nnonce=%s\n"
        % (leaf("TOPUP-" + nonce), root_ping_n, root_ping_n - 1, summary_chars, nonce)
    )
    return "".join(parts)
