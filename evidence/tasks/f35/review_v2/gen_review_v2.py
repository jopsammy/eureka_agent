# -*- coding: utf-8 -*-
"""One-off generator for modules/模块15_音景资产/REVIEW_V2.html (F35 V2 review).

Reads (read-only):
  - modules/模块15_音景资产/assets/audio/manifest.json          (V1)
  - modules/模块15_音景资产/assets/audio/v2/manifest_v2.json    (V2 candidate)
  - modules/模块15_音景资产/assets/audio/f35_*.wav              (V1 audio)
  - modules/模块15_音景资产/assets/audio/v2/f35_*.wav           (V2 audio)
  - test_reports/f35/v2_design/metrics_v1_v2.csv                (objective metrics)

Writes only:
  - modules/模块15_音景资产/REVIEW_V2.html

No external http/script/link/CDN. All audio is embedded as data URI.
"""

import base64
import csv
import json
import os

BASE = r"D:\eureka_agent"
MOD = os.path.join(BASE, "modules", "模块15_音景资产")
AUD = os.path.join(MOD, "assets", "audio")
AUD_V2 = os.path.join(AUD, "v2")
OUT = os.path.join(MOD, "REVIEW_V2.html")
CSV_PATH = os.path.join(BASE, "test_reports", "f35", "v2_design", "metrics_v1_v2.csv")

NEW_IDS = {"question_asked", "root_pacing"}

with open(os.path.join(AUD, "manifest.json"), encoding="utf-8") as f:
    v1_manifest = json.load(f)
with open(os.path.join(AUD_V2, "manifest_v2.json"), encoding="utf-8") as f:
    v2_manifest = json.load(f)

V1 = {s["id"]: s for s in v1_manifest["sounds"]}
V2 = {s["id"]: s for s in v2_manifest["sounds"]}
ORDER = [s["id"] for s in v2_manifest["sounds"]]

METRICS = {}
with open(CSV_PATH, encoding="utf-8-sig", newline="") as f:
    for row in csv.DictReader(f):
        METRICS[(row["sound_id"], row["version"])] = row


def b64(path):
    with open(path, "rb") as fh:
        return base64.b64encode(fh.read()).decode("ascii")


B64_V1 = {sid: b64(os.path.join(AUD, "f35_%s.wav" % sid)) for sid in V1}
B64_V2 = {sid: b64(os.path.join(AUD_V2, "f35_%s.wav" % sid)) for sid in V2}

INFO = {
    "madoka_engage": dict(sem="开启 eureka（Madoka engage）", label="开启 eureka", prio="P1", chat=""),
    "madoka_disengage": dict(sem="关闭 eureka（Madoka leave）", label="关闭 eureka", prio="P1", chat=""),
    "message_send": dict(sem="用户发送消息", label="发送消息", prio="P2", chat=""),
    "ide_ref_dropped": dict(sem="IDE 文件拖入引用条（drop 落位）", label="引用落位", prio="P2", chat=""),
    "ide_drag_start": dict(sem="IDE 文件拖拽开始", label="拖拽起手", prio="P3", chat=""),
    "ide_panel_toggle": dict(sem="IDE 面板展开/收起/宽度档", label="IDE 面板形态", prio="P3", chat=""),
    "decision_submitted": dict(sem="裁决提交（人类点选并提交）", label="裁决提交", prio="P1", chat=""),
    "tool_permission_granted": dict(sem="工具权限人工批准", label="权限批准", prio="P2", chat=""),
    "tool_permission_denied": dict(sem="工具权限人工拒绝", label="权限拒绝", prio="P2", chat=""),
    "action_success": dict(sem="复制/保存/导出成功", label="操作成功", prio="P3", chat=""),
    "turn_complete": dict(sem="主线程回合完成", label="回合完成", prio="P1", chat="chatbox 语义：输出完成"),
    "decision_required": dict(sem="提呈裁决到达（question_card）", label="裁决到达", prio="P0", chat=""),
    "question_asked": dict(sem="提问到达（permission ask / 澄清问题 / 非裁决型请示）", label="提问", prio="候选（建议 P0，随 P-02 家族；待接线登记）", chat=""),
    "tool_rejected": dict(sem="工具拒绝/治理拒绝（含 A3 deny）", label="治理拒绝", prio="P0", chat=""),
    "tool_failed": dict(sem="普通工具失败", label="工具失败", prio="P0", chat=""),
    "turn_failed": dict(sem="流错误/异常/超时", label="流异常", prio="P0", chat="chatbox 语义：异常"),
    "connection_lost": dict(sem="连接断开", label="连接断开", prio="P2", chat=""),
    "connection_restored": dict(sem="连接恢复", label="连接恢复", prio="P2", chat=""),
    "subagent_terminal": dict(sem="长任务（子代理）终态", label="子代理终态", prio="P3", chat=""),
    "bringup_done": dict(sem="启动演出完成（bringup done）", label="启动演出完成", prio="P3", chat=""),
    "awaiting_elsewhere": dict(sem="跨会话挂起/治理等待横幅（V2 重诠释：别处需要你）", label="跨会话挂起", prio="P3", chat=""),
    "root_pacing": dict(sem="主线程起搏（停滞恢复/续跑）", label="主线程起搏", prio="候选（建议 P3，低压力恢复提示；待接线登记）", chat=""),
}

SCENE = {
    "madoka_engage": "runtime.madoka.phase → engaging（真实 UI 点击开启 eureka）。",
    "madoka_disengage": "runtime.madoka.phase → leaving（关闭 eureka）。",
    "message_send": "用户发送消息（newMessages/addMessage 且 role==='user'；历史载入走 messagesReceived 不误响）。",
    "ide_ref_dropped": "window drop 且 dataTransfer.types 含 application/x-ide-ref（引用条落位）。",
    "ide_drag_start": "window dragstart 且含同一 MIME（开始拖拽 IDE 文件）。",
    "ide_panel_toggle": "capture 点击 ide-panel-toggle / ide-panel-width-stage（展开/收起/宽度档）。",
    "decision_submitted": "u6Adjudication.byQuestionId[q].decision 由空→有（人类点选并提交裁决）。",
    "tool_permission_granted": "toolPermissions.requests[r].status → submitting-allow（人工批准工具权限）。",
    "tool_permission_denied": "toolPermissions.requests[r].status → submitting-deny（人工拒绝工具权限）。",
    "action_success": "window.toast.success 包装（复制/保存/导出成功的单一出口）。",
    "turn_complete": "messages.loadingByTopic[t] true→false 且该 topic 有观测到的用户发送；error/abort 后 1.5s 内抑制。",
    "decision_required": "u6Signal.questionCards 新增 signal_id（store 已按 signal_id 幂等，补拉不重响）。",
    "question_asked": "治理层/人类向 agent 提问（permission ask、澄清问题、非裁决型请示）；建议按 question_card.source=permission_ask 分流。接线前须核实真实字段，本批未接线。",
    "tool_rejected": "messageBlocks 中 type==='tool' → error，且 2s 内有权限拒绝记录（含 A3 deny）。",
    "tool_failed": "同上但 2s 内无权限拒绝记录（普通工具失败）。",
    "turn_failed": "messageBlocks 中 type==='error' → error（abort 为 paused，不出声）。",
    "connection_lost": "DOM [data-recovery-bar] 出现（MutationObserver）。",
    "connection_restored": "DOM [data-recovery-bar] 消失（连接恢复）。",
    "subagent_terminal": "messageBlocks 中 type==='subagent' → done/failed/cancelled（500ms 聚合）。",
    "bringup_done": "[data-blackbox=\"bringup\"] 出现→移除（启动演出完成）。",
    "awaiting_elsewhere": "u6Signal.awaitingHuman 新增 signal_id（治理等待横幅）；V2 重诠释为「别处需要你」。",
    "root_pacing": "主线程停滞 → 受控终止 → 起搏恢复/续跑（F34 root_repacing）；事件源待 F34 暴露，本批未接线。",
}

CONCEPT = {
    "madoka_engage": "E3 sub body + E4/A4 TRIANGLE + E5 MARIMBA，保留 E4→A4→E5 上行母题；body 给「进入」实体感，木质感收尾去锐边，短空间不拖手感。",
    "madoka_disengage": "E3 body + E5/A4 TRIANGLE + E4 MARIMBA，保留 E5→A4→E4 下行逆行；低频 body 与木质感让「退出」不冰冷。",
    "message_send": "E4 body + E5 SINE，最轻一触；body 让短音有落点，attack 抬到约 5ms 去 click。",
    "ide_ref_dropped": "A3 body + A4/E5 MARIMBA，木质双音保留；body 强化「放置」触感。",
    "ide_drag_start": "E4 body + E5 SINE 极短轻触，只确认「起手」，不抢注意力。",
    "ide_panel_toggle": "A3 body + A4 TRIANGLE，圆润三角波 + 低频底，像「坐实」而非「滴」。",
    "decision_submitted": "E4 body + E5/A5 MARIMBA，保留上行「提交」；加底与短尾，仍属操作级。",
    "tool_permission_granted": "E4 body + E5 MARIMBA，单个暖木「yes」；低频底给肯定感。",
    "tool_permission_denied": "E4 body + E5/C5 TRIANGLE，下行「不是这个」保留；圆润化后是礼貌拒绝而非硬 beep。",
    "action_success": "E4 body + E5/A5 MARIMBA，降八度（V1 E6 高铃 → V2 暖木上行）；成功但不电音。",
    "turn_complete": "E4 pad + E5/A5 MARIMBA + B5 五度；主音 + 五度 + pad 尾韵，完成感更圆。",
    "decision_required": "E4 pad + E5 MARIMBA → A4 MARIMBA + E4 settle；去 FM 高铃，同族根音改下行陈述，沉稳温和。",
    "question_asked": "E4 pad + E5 MARIMBA → A5 TRIANGLE；与 P-02 同族，上行发问、更短更轻（rms -0.8dB）。",
    "tool_rejected": "E2 body + E3 TRIANGLE → A2 MARIMBA；去 FM，低音区 + tanh + 4.5k 低通，下行解决。",
    "tool_failed": "E2 body + E3 TRIANGLE + D3 MARIMBA；去高频刺点，小二度下解尾音表达「不对」但很轻。",
    "turn_failed": "E2 body + E3 TRIANGLE → A2 MARIMBA → E2 TRIANGLE；最低音区，主音 + 下解 + 尾音，严肃不惊吓。",
    "connection_lost": "E3 pad + E4/A3 TRIANGLE → E3 MARIMBA；下行保留，pad 托底，像「连接滑落」而非报警。",
    "connection_restored": "A3 pad + A3/E4 TRIANGLE → A4 MARIMBA；上行保留，与 root_pacing 区分（无心跳双击、三音上行）。",
    "subagent_terminal": "E4 pad + E5/A5 MARIMBA + B5 五度；与 turn_complete 同族但更短，五度补丰满。",
    "bringup_done": "E3 pad + E4 SINE + A4 TRIANGLE + E5 MARIMBA；启动演出层叠渐强，600ms 长尾「舞台就绪」。",
    "awaiting_elsewhere": "E3 pad + E4 TRIANGLE → A4 MARIMBA；重诠释「别处需要你」，轻上扬 + 全组最宽空间（270ms / 湿 25%），比常规提示更轻（-1.0dB）。",
    "root_pacing": "E3 SINE 双击（0 / 140ms）+ A3 TRIANGLE → E4 MARIMBA；心跳恢复/继续，非告警，收在 E4（不上 A4）。",
}

UPGRADE = {
    "madoka_engage": "保留 E4→A4→E5 上行母题；V1 为纯串行 SINE/TRIANGLE，V2 加 E3 sub body 给实体感、末音改 MARIMBA 去锐边，并加 80ms 短空间；仍属操作级轻触。",
    "madoka_disengage": "保留 E5→A4→E4 下行逆行；V1 全程 TRIANGLE，V2 加 E3 body 与 MARIMBA 木质感，让「退出」不冰冷。",
    "message_send": "V1 是 80ms 单音 SINE；V2 加 E4 body 让短音有落点，attack 抬到约 5ms 去 click，仍是最轻一触。",
    "ide_ref_dropped": "保留 A4→E5 木质双音；V2 加 A3 body 强化「放置」的触感，去合成器锐边。",
    "ide_drag_start": "V1 是 60ms 单音；V2 加 E4 body + E5 SINE，只确认「起手」不抢注意力。",
    "ide_panel_toggle": "V1 是单音 TRIANGLE；V2 圆润三角波 + A3 低频底，像面板「坐实」而非「滴」一声。",
    "decision_submitted": "保留 E5→A5 上行「提交」；V2 加 body 与短尾，仍是操作级，不升格为提示。",
    "tool_permission_granted": "V1 单音 MARIMBA；V2 加 E4 body，单个暖木「yes」给肯定感。",
    "tool_permission_denied": "保留 E5→C5 下行「不是这个」；V2 圆润化后是礼貌拒绝而非硬 beep。",
    "action_success": "V1 是全组最亮的 E6 SINE/BELL；V2 降八度改 E5/A5 暖木上行，成功但不再电音。",
    "turn_complete": "V1 是两音 MARIMBA；V2 加 E4 pad + B5 五度，主音 + 五度 + 尾韵，完成感更圆更丰满。",
    "decision_required": "重做：V1 是 A5→E6 FM/BELL 高铃（谱质心 6571Hz，全组最高）；V2 彻底去 FM，同族 E5 根音改下行陈述（E5→A4 + E4 settle），沉稳温和。",
    "question_asked": "新增语义，无 V1 对照：与 P-02 同根音、同音色家族；上行 E5→A5 发问、更短更轻（rms -0.8dB），实现「同源可分」。",
    "tool_rejected": "V1 是 FM 高频；V2 去 FM，E2 body + E3 TRIANGLE → A2 MARIMBA，低音区 + tanh + 4.5k 低通，下行解决，重量在低频。",
    "tool_failed": "V1 是 E3 FM/PLUCK 高频刺点；V2 改 E2 body + E3 TRIANGLE + D3 MARIMBA，小二度下解尾音表达「不对」，但很轻。",
    "turn_failed": "V1 是三音 FM/MALLET 高频；V2 最低音区 E2 body + E3 → A2 → E2，主音 + 下解 + 尾音，严肃但不惊吓。",
    "connection_lost": "保留下行；V2 加 E3 pad 托底，像「连接滑落」而非报警。",
    "connection_restored": "保留上行；V2 加 A3 pad，并与 root_pacing 明确区分（无心跳双击、三音上行）。",
    "subagent_terminal": "V1 两音 MARIMBA；V2 与 turn_complete 同族但更短，加 B5 五度补丰满。",
    "bringup_done": "V1 是 SINE/PAD 三音；V2 用 E3 pad + E4 SINE + A4 TRIANGLE + E5 MARIMBA 层叠渐强，600ms 长尾「舞台就绪」。",
    "awaiting_elsewhere": "重诠释「别处需要你」：V1 是 A4→E5 FM/BELL 高位铃、场景不明；V2 改 E4→A4 轻上扬 + E3 pad + 全组最宽空间（270ms / 湿 25%）+ 额外 -1.0dB。",
    "root_pacing": "新增语义，无 V1 对照：E3 SINE 双击（心跳恢复）+ A3→E4 上行；非告警，收在 E4（不上 A4），与 connection_restored 可区分。",
}

FALLBACK_CONCEPT = {
    "madoka_engage": "E4→A4→E5 上行（P4/P5），把 E/A 双色信号可听化；前两音温柔起手，末音 180ms 长尾让「进入」有落点。",
    "madoka_disengage": "O-01 的逆行：E5→A4→E4 下行、全程 TRIANGLE，音色更「收」，用下坠感表达离开。",
    "message_send": "E5 单音 SINE/STACCATO、仅 80ms——极短的轻确认，只回答「已发出」。",
    "ide_ref_dropped": "A4→E5 双音 MARIMBA/MALLET 上行，木质「啪嗒」两下，模拟引用块落位的实感。",
    "ide_drag_start": "E5 50ms SINE/STACCATO，几乎空气感的最轻「起手」提示。",
    "ide_panel_toggle": "A4 单音 TRIANGLE/STACCATO，中音区、不刺耳，像面板「咔哒」一声开合。",
    "decision_submitted": "E5→A5 上行 P4、MARIMBA/MALLET，木质的确定感表达「提交成功」，仍属操作级。",
    "tool_permission_granted": "E5 单音 MARIMBA/MALLET（120ms），温暖木质「放行」。",
    "tool_permission_denied": "E5→C5 下行 TRIANGLE/PLUCK，短促收住表达「拒绝」，音域仍在操作级。",
    "action_success": "E6 单音 SINE/BELL，高而极轻的「叮」——成功后无需强调。",
    "turn_complete": "E5→A5 上行 P4、MARIMBA/MALLET，木质圆润的「完成」；母题极简、不过度品牌化。",
    "decision_required": "A5→E6 上行 P5、FM/BELL，金属钟感、清晰；500ms 给足注意，P0 对应需人类裁决。",
    "tool_rejected": "A3→E3 低频下行、FM/MALLET，音域与提示音明显分离；用低频 + 软起音表达治理拒绝。",
    "tool_failed": "E3 单低音 FM/PLUCK（180ms），硬尾收束表达普通工具失败。",
    "turn_failed": "E3→A3→E3 低音回环、FM/MALLET，三次落下强调「流异常」。",
    "connection_lost": "E4→A3→E3 下行 TRIANGLE/PLUCK，缓慢下坠表达断开；属提示级而非错误级。",
    "connection_restored": "A3→E4→A4 上行 TRIANGLE/PLUCK，与 lost 正好镜像，清楚表达「回来了」。",
    "subagent_terminal": "E5→A5 上行 MARIMBA/MALLET，比 turn_complete 更轻的子代理终态。",
    "bringup_done": "E4→A4→E5 上行、SINE/PAD 长尾 600ms——O-01 母题的「轻声长版」，表达启动演出完成。",
    "awaiting_elsewhere": "A4→E5 上行、FM/BELL（350ms），比 decision_required 更短更轻，表达「跨会话挂起/等待」。",
}


def fnum(x, nd=2):
    try:
        v = float(x)
    except (TypeError, ValueError):
        return str(x)
    s = ("%." + str(nd) + "f") % v
    if "." in s:
        s = s.rstrip("0").rstrip(".")
    return s


def dd(a, b, nd=2):
    try:
        v = float(b) - float(a)
    except (TypeError, ValueError):
        return None
    return ("+%." + str(nd) + "f") % v if v >= 0 else ("%." + str(nd) + "f") % v


def pct(a, b):
    try:
        a = float(a)
        b = float(b)
        if a == 0:
            return ""
        return "%+.1f%%" % ((b - a) / abs(a) * 100.0)
    except (TypeError, ValueError):
        return ""


def v1_notes_text(sid):
    s = V1.get(sid)
    if not s:
        return "—（V1 无对照）"
    parts = []
    for n in s.get("notes", []):
        parts.append("%s（%sms · ×%s · %s/%s）" % (n["pitch"], fnum(n["ms"], 0), fnum(n["gain"], 2), n["synth"], n["envelope"]))
    return " → ".join(parts)


def v2_events_text(sid):
    s = V2[sid]
    parts = []
    for e in s.get("events", []):
        parts.append("%s（at %sms · %sms · ×%s · %s/%s）" % (
            e["pitch"], fnum(e.get("atMs", 0), 0), fnum(e["ms"], 0), fnum(e["gain"], 2), e["synth"], e["envelope"]))
    return " + ".join(parts)


def parse_mx(sid, ver):
    row = METRICS.get((sid, ver))
    if not row:
        return None
    return dict(
        dur=row["durationMs"], peak=row["peakDbfs"], rms=row["rmsDbfs"],
        centroid=row["spectralCentroidHz"], attack=row["attackMs"], decay=row["decayMs"],
    )


def delta_chips(sid):
    m1 = parse_mx(sid, "V1")
    m2 = parse_mx(sid, "V2")
    if not m1 or not m2:
        return '<div class="note">新增语义，无 V1 对照指标。</div>'
    rows = [
        ("时长", m1["dur"], m2["dur"], "ms", 1),
        ("peak", m1["peak"], m2["peak"], "dB", 2),
        ("RMS", m1["rms"], m2["rms"], "dB", 2),
        ("谱质心", m1["centroid"], m2["centroid"], "Hz", 1),
        ("attack", m1["attack"], m2["attack"], "ms", 2),
        ("decay", m1["decay"], m2["decay"], "ms", 2),
    ]
    chips = []
    for name, a, b, unit, nd in rows:
        d = dd(a, b, nd)
        p = pct(a, b)
        extra = " (%s)" % p if p and name in ("时长", "谱质心") else ""
        chips.append('<span class="delta-chip"><b>%s</b> %s → %s %s <span class="dv">Δ %s%s</span></span>' % (
            name, fnum(a, nd), fnum(b, nd), unit, d, extra))
    return '<div class="delta-grid">%s</div>' % "".join(chips)


def card(sid, idx):
    s2 = V2[sid]
    s1 = V1.get(sid)
    cls = s2["class"]
    cls_cn = {"operation": "操作", "notification": "提示", "error": "错误"}[cls]
    info = INFO[sid]
    is_new = sid in NEW_IDS
    inv = s2.get("inventoryId", "")
    new_note = ' <span class="tag new">新增语义</span>' if is_new else ""
    chat = (' <span class="chat-tag">%s</span>' % info["chat"]) if info["chat"] else ""
    inv_note = ""
    if is_new:
        inv_note = ' <span class="inv-note">候选号，待接线登记</span>'

    parts = []
    parts.append('<article class="card %s%s" id="card-%s" data-sound-id="%s" data-inventory="%s" data-class="%s"' % (
        cls, " is-new" if is_new else "", sid, sid, inv, cls))
    if s1:
        parts.append(' data-v1-dur="%s" data-v1-peak="%s" data-v1-rms="%s"' % (
            s1["durationMs"], s1["peakDbfs"], s1["rmsDbfs"]))
    parts.append(' data-v2-dur="%s" data-v2-peak="%s" data-v2-rms="%s">' % (
        s2["durationMs"], s2["peakDbfs"], s2["rmsDbfs"]))

    parts.append('<div class="card-head"><div class="card-title">')
    parts.append('<span class="idx">#%d</span>' % idx)
    parts.append('<span class="sid mono">%s</span>' % sid)
    parts.append('<span class="badge %s">%s</span>' % (cls, cls_cn))
    parts.append('<span class="inv mono">%s</span>%s' % (inv, inv_note))
    parts.append('<span class="prio">优先级 %s</span>' % info["prio"])
    parts.append(new_note + chat)
    parts.append('</div></div>')

    parts.append('<div class="semantic">%s <span class="sep">·</span> 标签「%s」</div>' % (info["sem"], info["label"]))

    # A/B row
    parts.append('<div class="ab-row">')
    if s1:
        parts.append('<div class="ab-side v1"><div class="ab-label">V1 · 对照（现行运行时）</div>'
                     '<button class="play-btn v1" data-play="v1:%s" data-label="▶ 试听 V1">▶ 试听 V1</button>'
                     '<div class="ab-meta">%s ms · peak %s · RMS %s dBFS</div></div>' % (
                         sid, fnum(s1["durationMs"], 0), fnum(s1["peakDbfs"]), fnum(s1["rmsDbfs"])))
    else:
        parts.append('<div class="ab-side v1 disabled"><div class="ab-label">V1 · 对照</div>'
                     '<div class="ab-meta">无 V1 对照（新增语义）</div></div>')
    parts.append('<div class="ab-side v2"><div class="ab-label">V2 · 候选%s</div>'
                 '<button class="play-btn v2" data-play="v2:%s" data-label="▶ 试听 V2">▶ 试听 V2</button>'
                 '<div class="ab-meta">%s ms · peak %s · RMS %s dBFS</div></div>' % (
                     "（新增）" if is_new else "", sid, fnum(s2["durationMs"], 0), fnum(s2["peakDbfs"]), fnum(s2["rmsDbfs"])))
    parts.append('</div>')

    parts.append('<div class="field"><span class="k">V1 音高序列</span><div class="v mono small">%s</div></div>' % v1_notes_text(sid))
    parts.append('<div class="field"><span class="k">V2 音高 / 分层</span><div class="v mono small">%s</div></div>' % v2_events_text(sid))
    parts.append('<div class="field"><span class="k">构思（V2）</span><div class="v">%s</div></div>' % CONCEPT[sid])
    parts.append('<div class="field"><span class="k">使用场景</span><div class="v">%s</div></div>' % SCENE[sid])
    parts.append('<div class="field"><span class="k">升级内涵</span><div class="v">%s</div></div>' % UPGRADE[sid])
    parts.append('<div class="field"><span class="k">指标差异</span><div class="v">%s</div></div>' % delta_chips(sid))

    if s1:
        parts.append('<audio id="aud-v1-%s" data-audio-for="v1:%s" data-sound-id="%s" data-version="v1" '
                     'data-dur="%s" data-peak="%s" data-rms="%s" preload="none" src="data:audio/wav;base64,%s"></audio>' % (
                         sid, sid, sid, s1["durationMs"], s1["peakDbfs"], s1["rmsDbfs"], B64_V1[sid]))
    parts.append('<audio id="aud-v2-%s" data-audio-for="v2:%s" data-sound-id="%s" data-version="v2" '
                 'data-dur="%s" data-peak="%s" data-rms="%s" preload="none" src="data:audio/wav;base64,%s"></audio>' % (
                     sid, sid, sid, s2["durationMs"], s2["peakDbfs"], s2["rmsDbfs"], B64_V2[sid]))
    parts.append('</article>')
    return "".join(parts)


def matrix_row(sid, idx):
    s2 = V2[sid]
    cls = s2["class"]
    cls_cn = {"operation": "操作", "notification": "提示", "error": "错误"}[cls]
    m1 = parse_mx(sid, "V1")
    m2 = parse_mx(sid, "V2")
    attrs = ' data-mx-sid="%s"' % sid
    if m1:
        attrs += ' data-mx-v1="%s|%s|%s|%s|%s|%s"' % (m1["dur"], m1["peak"], m1["rms"], m1["centroid"], m1["attack"], m1["decay"])
    if m2:
        attrs += ' data-mx-v2="%s|%s|%s|%s|%s|%s"' % (m2["dur"], m2["peak"], m2["rms"], m2["centroid"], m2["attack"], m2["decay"])
    if m1 and m2:
        cen = '<span class="mono">%s → %s</span><br><span class="small muted">Δ %s Hz (%s)</span>' % (
            fnum(m1["centroid"], 1), fnum(m2["centroid"], 1), dd(m1["centroid"], m2["centroid"], 1), pct(m1["centroid"], m2["centroid"]))
        v1cells = "<td>%s</td><td>%s</td><td>%s</td><td>%s</td><td>%s</td>" % (
            fnum(m1["dur"], 1), fnum(m1["peak"]), fnum(m1["rms"]), fnum(m1["centroid"], 1), fnum(m1["attack"]))
    else:
        cen = '<span class="muted">—</span>'
        v1cells = '<td class="muted">—</td><td class="muted">—</td><td class="muted">—</td><td class="muted">—</td><td class="muted">—</td>'
    return ('<tr class="row-%s"%s><td class="mono">%d</td><td class="mono">%s</td><td class="mono">%s</td>'
            '<td><span class="badge %s">%s</span></td>%s<td>%s</td><td>%s</td><td>%s</td><td>%s</td><td>%s</td><td>%s</td></tr>') % (
        cls, attrs, idx, sid, s2.get("inventoryId", ""), cls, cls_cn,
        v1cells,
        fnum(m2["dur"], 1), fnum(m2["peak"]), fnum(m2["rms"]), fnum(m2["centroid"], 1), fnum(m2["attack"]), cen)


def ab_pair(title, desc, keys):
    btns = []
    for k in keys:
        ver = k.split(":")[0]
        if ver == "v2":
            btns.append('<button class="play-btn v2" data-play="%s" data-label="▶ 试听 V2">▶ 试听 V2</button>' % k)
        else:
            btns.append('<button class="play-btn v1" data-play="%s" data-label="▶ 试听 V1">▶ 试听 V1</button>' % k)
    btns.append('<button class="ab-btn" data-ab="%s" data-label="▶ A/B 连播">▶ A/B 连播</button>' % ",".join(keys))
    return '<div class="abguide-item"><div class="abguide-head"><b>%s</b><span class="small muted">%s</span></div><div class="abguide-btns">%s</div></div>' % (
        title, desc, "".join(btns))


CSS = """
:root{
  --bg:#f6f7f9; --panel:#ffffff; --ink:#1f2430; --muted:#5b6472; --line:#dfe3ea;
  --op:#2b6cb0; --op-bg:#e8f1fb;
  --nt:#b7791f; --nt-bg:#fdf4e3;
  --er:#c53030; --er-bg:#fdeaea;
  --accent:#3a4a6b;
  --v2:#2b5c9e; --v2-bg:#e6effb;
}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--ink);
  font-family:-apple-system,BlinkMacSystemFont,"Segoe UI","Microsoft YaHei","PingFang SC",sans-serif;
  line-height:1.6;font-size:15px}
.wrap{max-width:1200px;margin:0 auto;padding:28px 20px 80px}
header.top{background:linear-gradient(135deg,#2b3a55,#3a4a6b);color:#fff;border-radius:14px;padding:26px 28px;margin-bottom:22px}
header.top h1{margin:0 0 8px;font-size:24px;letter-spacing:.5px}
header.top p{margin:4px 0;color:#dfe6f2;font-size:14px}
.pill{display:inline-block;background:rgba(255,255,255,.16);border:1px solid rgba(255,255,255,.3);
  border-radius:999px;padding:2px 10px;font-size:12px;margin:2px 6px 2px 0}
nav.toc{background:var(--panel);border:1px solid var(--line);border-radius:12px;padding:12px 16px;margin-bottom:22px;
  display:flex;gap:8px;flex-wrap:wrap;position:sticky;top:0;z-index:20}
nav.toc a{color:var(--accent);text-decoration:none;font-size:13px;padding:4px 10px;border-radius:8px;border:1px solid var(--line)}
nav.toc a:hover{background:#eef2f8}
section{background:var(--panel);border:1px solid var(--line);border-radius:14px;padding:22px 24px;margin-bottom:22px}
h2{margin:0 0 14px;font-size:20px;border-left:5px solid var(--accent);padding-left:12px}
h3{margin:20px 0 8px;font-size:16px;color:#2f3a4d}
p{margin:8px 0}
ul,ol{margin:8px 0;padding-left:22px}
li{margin:4px 0}
b{color:#111}
.mono{font-family:ui-monospace,SFMono-Regular,Consolas,"Courier New",monospace}
.small{font-size:13px}
.muted{color:var(--muted)}
.lead{color:var(--muted);font-size:14px}
.grid2{display:grid;grid-template-columns:1fr 1fr;gap:14px}
.panel{border:1px solid var(--line);border-radius:10px;padding:14px 16px;background:#fbfcfe}
.panel h3{margin-top:0}
.note{font-size:13px;color:var(--muted);background:#f7f9fc;border:1px dashed var(--line);border-radius:8px;padding:8px 12px}
.badge{display:inline-block;font-size:12px;padding:1px 8px;border-radius:999px;font-weight:600}
.badge.operation{color:var(--op);background:var(--op-bg);border:1px solid #c6dbf2}
.badge.notification{color:var(--nt);background:var(--nt-bg);border:1px solid #efdcb5}
.badge.error{color:var(--er);background:var(--er-bg);border:1px solid #f2c4c4}
.layerbar{display:flex;gap:12px;flex-wrap:wrap;margin:12px 0}
.layer{flex:1 1 220px;border-radius:10px;padding:12px 14px;border:1px solid var(--line)}
.layer.operation{background:var(--op-bg);border-color:#c6dbf2}
.layer.notification{background:var(--nt-bg);border-color:#efdcb5}
.layer.error{background:var(--er-bg);border-color:#f2c4c4}
.layer .t{font-weight:700;font-size:15px}
.layer .d{font-size:13px;color:var(--muted)}
.cards{display:grid;grid-template-columns:1fr;gap:16px}
.card{border:1px solid var(--line);border-left:6px solid var(--accent);border-radius:12px;padding:16px 18px;background:#fff}
.card.operation{border-left-color:var(--op)}
.card.notification{border-left-color:var(--nt)}
.card.error{border-left-color:var(--er)}
.card.is-new{box-shadow:0 0 0 2px #e6effb inset}
.card-head{display:flex;justify-content:space-between;align-items:flex-start;gap:12px;flex-wrap:wrap}
.card-title{display:flex;align-items:center;gap:8px;flex-wrap:wrap}
.sid{font-weight:700;font-size:16px}
.idx{color:var(--muted);font-size:13px}
.inv{color:var(--muted);font-size:13px}
.inv-note{font-size:11px;color:#8a5a1a;background:#fff6e0;border:1px solid #efd9a8;border-radius:999px;padding:0 7px}
.prio{font-size:12px;color:#3d4a5c;background:#eef2f8;border:1px solid var(--line);border-radius:999px;padding:1px 8px}
.chat-tag{font-size:12px;color:#6b4b9a;background:#f1ecfa;border:1px solid #d9cdf1;border-radius:999px;padding:1px 8px}
.tag.new{font-size:12px;color:#1e6b34;background:#e6f4ea;border:1px solid #9fd3ac;border-radius:999px;padding:1px 8px;font-weight:700}
.semantic{color:#3a4353;margin:8px 0 6px;font-size:14px}
.sep{color:#b3bac6}
.ab-row{display:grid;grid-template-columns:1fr 1fr;gap:12px;margin:10px 0 4px}
.ab-side{border:1px solid var(--line);border-radius:10px;padding:10px 12px;background:#fbfcfe}
.ab-side.v1{border-left:4px solid #9aa7b8}
.ab-side.v2{border-left:4px solid var(--v2);background:#f7fbff}
.ab-side.disabled{opacity:.65}
.ab-label{font-size:12px;color:var(--muted);font-weight:700;margin-bottom:6px}
.ab-meta{font-size:12px;color:var(--muted);margin-top:6px}
.play-btn{cursor:pointer;border:1px solid #c9d6ea;background:#eef4fd;color:#1e4b86;
  border-radius:9px;padding:7px 16px;font-size:14px;font-weight:600;white-space:nowrap}
.play-btn:hover{filter:brightness(.97)}
.play-btn.v1{background:#eef2f7;color:#3d4a5c;border-color:#c9d3e0}
.play-btn.v2{background:var(--v2);color:#fff;border-color:var(--v2)}
.play-btn.playing{box-shadow:0 0 0 3px rgba(43,92,158,.18)}
.ab-btn{cursor:pointer;border:1px solid #d9cdf1;background:#f1ecfa;color:#5a3d86;border-radius:9px;
  padding:7px 14px;font-size:13px;font-weight:600;white-space:nowrap}
.ab-btn.playing{box-shadow:0 0 0 3px rgba(90,61,134,.16)}
.field{display:grid;grid-template-columns:110px 1fr;gap:10px;padding:6px 0;border-top:1px dashed #eceff4}
.field .k{color:var(--muted);font-size:13px;font-weight:600}
.field .v{font-size:14px}
.delta-grid{display:flex;gap:8px;flex-wrap:wrap}
.delta-chip{display:inline-flex;gap:6px;align-items:baseline;font-size:12.5px;background:#f4f7fb;
  border:1px solid var(--line);border-radius:999px;padding:3px 10px;color:#33415a}
.delta-chip .dv{color:#1e6b34;font-weight:700;font-family:ui-monospace,SFMono-Regular,Consolas,monospace}
table{width:100%;border-collapse:collapse;font-size:13.5px}
th,td{border:1px solid var(--line);padding:7px 9px;text-align:left;vertical-align:top}
thead th{background:#f1f4f9;position:sticky;top:56px;z-index:5}
tbody tr:nth-child(even){background:#fafbfd}
.table-scroll{overflow-x:auto}
.summary{display:flex;gap:12px;flex-wrap:wrap;margin:10px 0}
.sumcard{flex:1 1 170px;border-radius:10px;padding:14px 16px;border:1px solid var(--line)}
.sumcard.operation{background:var(--op-bg);border-color:#c6dbf2}
.sumcard.notification{background:var(--nt-bg);border-color:#efdcb5}
.sumcard.error{background:var(--er-bg);border-color:#f2c4c4}
.sumcard.neutral{background:#eef7ee;border-color:#c9e3c9}
.sumcard .n{font-size:26px;font-weight:800}
.sumcard .l{font-size:13px;color:var(--muted)}
.abguide{display:grid;grid-template-columns:1fr;gap:10px;margin:10px 0}
.abguide-item{border:1px solid var(--line);border-radius:10px;padding:10px 14px;background:#fbfcfe;
  display:flex;justify-content:space-between;gap:12px;flex-wrap:wrap;align-items:center}
.abguide-head{display:flex;gap:8px;flex-wrap:wrap;align-items:baseline}
.abguide-btns{display:flex;gap:8px;flex-wrap:wrap}
.checklist{display:grid;grid-template-columns:1fr 1fr;gap:10px}
.checkitem{border:1px solid var(--line);border-radius:10px;padding:12px 14px;background:#fbfcfe}
.checkitem .q{font-weight:700}
.checkitem .h{color:var(--muted);font-size:13px}
.warnbox{background:#fff8e6;border:1px solid #f0dca4;border-radius:10px;padding:12px 16px;color:#6b531a;font-size:13.5px}
.w9-opts{white-space:nowrap}
.w9-btn{cursor:pointer;border:1px solid #c9d6ea;background:#fff;color:#2c3e57;border-radius:7px;padding:3px 10px;font-size:12.5px;margin-right:6px}
.w9-btn.pass{background:#e6f4ea;border-color:#9fd3ac;color:#1e6b34;font-weight:700}
.w9-btn.mod{background:#fdeaea;border-color:#f0b5b5;color:#a32b2b;font-weight:700}
.w9-note{width:100%;min-width:180px;border:1px solid var(--line);border-radius:7px;padding:4px 8px;font-size:12.5px}
footer{background:#2b3a55;color:#cfd8e8;border-radius:14px;padding:22px 26px;font-size:13.5px}
footer b{color:#fff}
code{background:#eef1f6;border-radius:4px;padding:1px 6px;font-size:12.5px}
@media (max-width:860px){
  .grid2{grid-template-columns:1fr}
  .ab-row{grid-template-columns:1fr}
  .checklist{grid-template-columns:1fr}
  .field{grid-template-columns:1fr}
  thead th{position:static}
}
"""


def build():
    cards_html = "\n".join(card(sid, i + 1) for i, sid in enumerate(ORDER))
    matrix_html = "\n".join(matrix_row(sid, i + 1) for i, sid in enumerate(ORDER))

    classes = v2_manifest.get("classes", {})
    opn = classes.get("operation", 0)
    ntn = classes.get("notification", 0)
    ern = classes.get("error", 0)

    ab_pairs = [
        ("核心裁决 · decision_required（P-02）", "V1 谱质心 6571Hz 高频 FM 铃 → V2 730Hz 下沉暖木下行陈述", ["v1:decision_required", "v2:decision_required"]),
        ("场景重诠释 · awaiting_elsewhere（P-08）", "V1 3317Hz 高位 FM 铃、场景不明 → V2 713Hz 轻上扬 + 宽空间「别处需要你」", ["v1:awaiting_elsewhere", "v2:awaiting_elsewhere"]),
        ("错误三音 · tool_rejected（P-03a）", "V1 高频 FM / peak -9.57 → V2 低频暖厚 243Hz / peak -14.07", ["v1:tool_rejected", "v2:tool_rejected"]),
        ("错误三音 · tool_failed（P-03b）", "V1 高频 FM / peak -7.70 → V2 低频 315Hz / peak -14.09", ["v1:tool_failed", "v2:tool_failed"]),
        ("错误三音 · turn_failed（P-04）", "V1 高频 FM / peak -8.67 → V2 低频 249Hz / peak -13.79", ["v1:turn_failed", "v2:turn_failed"]),
        ("notification 组 · turn_complete（P-01）", "V1 两音 MARIMBA → V2 pad + 五度 + 尾韵，和声丰满", ["v1:turn_complete", "v2:turn_complete"]),
        ("notification 组 · subagent_terminal（P-06）", "V1 两音 MARIMBA → V2 同族更短 + B5 五度补丰满", ["v1:subagent_terminal", "v2:subagent_terminal"]),
        ("notification 组 · bringup_done（P-07）", "V1 SINE/PAD 三音 → V2 分层渐强 + 600ms 长尾「舞台就绪」", ["v1:bringup_done", "v2:bringup_done"]),
        ("新语义同源可分 · decision_required vs question_asked", "同为 V2：裁决=下行、长、稳；提问=上行、短、轻", ["v2:decision_required", "v2:question_asked"]),
        ("新语义区分 · root_pacing vs connection_restored", "同为 V2：起搏=E3 双击 + A3→E4；连接恢复=A3→E4→A4 三音上行", ["v2:root_pacing", "v2:connection_restored"]),
    ]
    ab_html = "\n".join(ab_pair(*p) for p in ab_pairs)

    w9_rows = []
    for i, sid in enumerate(ORDER):
        s2 = V2[sid]
        cls = s2["class"]
        cls_cn = {"operation": "操作", "notification": "提示", "error": "错误"}[cls]
        tag = ' <span class="tag new">新增</span>' if sid in NEW_IDS else ""
        w9_rows.append('<tr data-w9-for="%s"><td class="mono">%d</td><td class="mono">%s</td><td class="mono">%s</td>'
                       '<td><span class="badge %s">%s</span>%s</td>'
                       '<td class="w9-opts"><button type="button" class="w9-btn" data-verdict="pass" data-for="%s">通过</button>'
                       '<button type="button" class="w9-btn" data-verdict="mod" data-for="%s">修改</button></td>'
                       '<td><input type="text" class="w9-note" placeholder="备注（本地输入，不持久化）" data-for="%s"></td></tr>' % (
                           sid, i + 1, sid, s2.get("inventoryId", ""), cls, cls_cn, tag, sid, sid, sid))
    w9_html = "\n".join(w9_rows)

    html = """<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>F35 音景资产 · V2 审查（22 音 · V1 ↔ V2 A/B 试听）</title>
<style>__CSS__</style>
</head>
<body>
<div class="wrap">

<header class="top">
  <h1>F35 · Eureka 音景 V2 审查（V1 ↔ V2 A/B）</h1>
  <p>22 音 / 19 语义 = 20 个既有音 V1→V2 全量优化 + 2 个新增语义（<code>question_asked</code> / <code>root_pacing</code>）。全部内嵌，可离线双击试听。</p>
  <p>V2 = <b>candidate（候选）</b>，<b>未接线</b>；运行期仍指 V1。V1 的 <code>REVIEW.html</code> 与 20 音资产逐字节保留、本页未改动。</p>
  <div>
    <span class="pill">本页为审查辅助</span>
    <span class="pill">V2 未接线 · 运行时仍 V1</span>
    <span class="pill">不代表 W9 签收</span>
    <span class="pill">不宣称 F35 闭合</span>
  </div>
</header>

<nav class="toc">
  <a href="#philosophy">一、全局设计理念（V2 强化）</a>
  <a href="#details">二、设计细节</a>
  <a href="#sounds">三、逐音卡片（22 · V1/V2）</a>
  <a href="#matrix">四、两版对比 + A/B 指引</a>
  <a href="#chatbox">五、chatbox 两音专区</a>
  <a href="#w9">六、W9 辅助区</a>
  <a href="#footer">七、页脚免责</a>
</nav>

<!-- ============ 1. 全局设计理念（V2 强化） ============ -->
<section id="philosophy" data-section="philosophy">
  <h2>一、全局设计理念（V2 强化版）</h2>
  <p class="lead">Eureka 音景不是「配乐」，而是<strong>低干扰的操作 / 状态反馈层</strong>。判断标准是「听者能否在不看屏幕时辨认发生了什么」，而不是「好听」。V2 的目标不是换几个音高，而是<strong>音质方向</strong>：把 V1 的「尖锐、生硬、电音感、缺修饰不丰满」系统性修正。</p>

  <h3>功能反馈，不是音乐</h3>
  <ul>
    <li>每条音对应一个「人类可能错过」的事态；已有视觉信号者只做冗余增强，<strong>不替代视觉</strong>。</li>
    <li>短（100–600ms）、单声道、44.1kHz / PCM16，尽量不占注意力。</li>
    <li>单一声乐词汇：E/A 音高族 + 三族音色（SINE / TRIANGLE / MARIMBA）；V2 <b>完全不再使用 FM</b>。</li>
    <li>静音不丢信息：19 项均有视觉信号，chatbox 两音也有视觉。</li>
  </ul>

  <h3>四项目标：自然 / 圆润 / 丰满 / 层次（V2 逐项落地）</h3>
  <div class="grid2">
    <div class="panel">
      <h3>自然（去合成器锐边）</h3>
      <ul>
        <li>起音从 V1 的约 2–3.5ms 抬到 <b>4–12ms</b>（按类/音分寸），去掉 click 与「电火花」瞬态。</li>
        <li>二阶低通按类切在 <b>4.4–7.8kHz</b>，削掉方波/三角/FM 的高频毛刺与齿音区。</li>
        <li>每个音符尾部强制约 12ms 释放斜坡，避免截断爆音。</li>
      </ul>
    </div>
    <div class="panel">
      <h3>圆润（去金属 / 电音感）</h3>
      <ul>
        <li>V2 <b>完全不再使用 FM / 高频 BELL</b>（V1 的 P-02/P-08/错误音正是 FM 高频铃）。</li>
        <li>主音色改为 <b>SINE / TRIANGLE / MARIMBA</b> 的暖色组合。</li>
        <li><code>tanh</code> 软饱和只做「增厚」，不做波形折叠，不产生高频尖刺。</li>
      </ul>
    </div>
    <div class="panel">
      <h3>丰满（不是单音 ping）</h3>
      <ul>
        <li>引入<b>分层叠加</b>（不是 V1 的纯串行）：sub-octave body（操作）、SINE pad（提示）、三度/五度/八度补充（提示长音）。</li>
        <li>提示音从「单音/两音」变成「主音 + 和声/尾韵 + 空气感」三层。</li>
        <li>短 reverb 给空间，不让声音「贴在脸上」。</li>
      </ul>
    </div>
    <div class="panel">
      <h3>层次（三类不同增强方向）</h3>
      <ul>
        <li><b>operation = 质感</b>（body + 低通 + 极短空间），仍是「轻触」。</li>
        <li><b>notification = 和声丰满 + 余韵</b>（pad + 和声 + 180–270ms reverb）。</li>
        <li><b>error = 低频重量 + 柔化</b>（低音区 + tanh + 4.4kHz 低通 + 下解尾音）。</li>
      </ul>
    </div>
  </div>

  <h3>长时 harness「驾驶体验」：无压力、无负担</h3>
  <p>压力感主要来自三件事：<b>高频能量密度</b>、<b>瞬态峰值</b>、<b>重复音的同质度</b>。V2 对应做了三件事：</p>
  <ul>
    <li><b>高频能量密度</b>（用谱质心量化）：V1 错误音 947–1103Hz、P-02 高达 <b>6571Hz</b>；V2 错误音降到 <b>243–315Hz</b>、P-02 降到 <b>730Hz</b>。这不是「小声」，而是把能量从刺耳区搬到耐听区。</li>
    <li><b>瞬态峰值</b>：V1 错误音 peak 达 <b>-7.7 ~ -9.6 dBFS</b>；V2 收到 <b>-13.8 ~ -14.1 dBFS</b>，同时 RMS 只从 -18 收到 -20.7 —— <b>存在感靠低频厚度，不靠峰值惊吓</b>。</li>
    <li><b>同质度</b>：同一类内用统一的音高族与音色语法，但语义靠「方向 / 长短 / 和声」区分，避免每件事都响同一个 ping。</li>
  </ul>

  <h3>可调可关；默认 100% 全开（人类裁决 D2）</h3>
  <ul>
    <li>设置面板可逐项开关 / 调音量：总开关、三类、22 个事件、chatbox 两音、焦点策略；提供「恢复默认（100%）」。</li>
    <li>层级：<code>master &gt; class &gt; event</code>；音量 = master × class × event，任一层为 0 即静音。</li>
    <li>读取配置失败 → fail-safe 静音（内存态 enabled=false），不写坏持久化；正常读取 = 100%。</li>
  </ul>

  <div class="warnbox">
    <b>V1 ↔ V2 边界：</b>V2 为候选重设计，<code>status=candidate</code>、<code>runtimeWired=false</code>；运行时 catalog/settings/适配器<b>仍指 V1</b>。本页只做 A/B 审查辅助，不改变任何接线。
  </div>
</section>

<!-- ============ 2. 设计细节 ============ -->
<section id="details" data-section="details">
  <h2>二、设计细节</h2>

  <div class="grid2">
    <div class="panel">
      <h3>音色与包络</h3>
      <ul>
        <li>音高 / 音色由 <b>pytheory</b>（构建期，MIT）提供：V2 使用 SINE / TRIANGLE / MARIMBA。</li>
        <li>包络用<b>项目自有 ADSR / 指数衰减</b>（<code>Envelope.NONE</code> + 自有 ENV_SHAPE；V2 包络族：OP、OP_SHORT、OP_BODY、NOTIF、NOTIF_SOFT、ERROR、ERROR_LOW）。</li>
        <li>V2 起音 4–12ms、尾部约 12ms 释放；参数在 <code>sounds_v2/gen_&lt;id&gt;.py</code> 固化，可复现。</li>
        <li>运行时零 pytheory、零新增 npm 音频依赖。</li>
      </ul>
    </div>
    <div class="panel">
      <h3>V2 后处理链（生成期固化）</h3>
      <ol>
        <li>按绝对偏移叠加分层（sub body / pad / 和声），不是 V1 的纯串行；</li>
        <li>trim → 高通 <b>45 / 60 / 70Hz</b>（按类）；</li>
        <li><code>tanh</code> 软饱和（operation 1.15 / notification 1.20–1.30 / error 1.60–1.65）；</li>
        <li>二阶 Butterworth 低通 <b>4.4–7.8kHz</b>（去毛刺）；</li>
        <li>短 reverb（确定性合成 IR 卷积：固定种子 <code>1000 + reverb_ms</code>，4.2kHz 低通 + 90Hz 高通 + 能量归一）；</li>
        <li>拟合目标时长 → 分类 RMS 校准（+ 逐音 offset）→ peak 封顶 → 淡入/淡出；</li>
        <li>输出 16-bit PCM / 单声道 / 44.1kHz，写 manifest（SHA-256 / 时长 / peak / RMS / metrics）。</li>
      </ol>
    </div>
  </div>

  <h3>三类差异化增强（明确三者方向不同）</h3>
  <div class="table-scroll">
  <table>
    <thead><tr><th>维度</th><th><span class="badge operation">operation 操作</span></th><th><span class="badge notification">notification 提示</span></th><th><span class="badge error">error 错误</span></th></tr></thead>
    <tbody>
      <tr><td>目标</td><td>轻触确认、不打扰</td><td>温和引起注意、圆润愉悦</td><td>明确但不刺耳、不惊吓</td></tr>
      <tr><td><b>增强方向</b></td><td><b>质感</b></td><td><b>和声丰满 + 余韵</b></td><td><b>低频重量 + 柔化</b></td></tr>
      <tr><td>音区</td><td>E4–A5（短）</td><td>E3–B5（中）</td><td>E2–E3（低）</td></tr>
      <tr><td>音色 / 分层</td><td>SINE 主体 / TRIANGLE / MARIMBA 收尾；极短 sub-octave body（20–45ms，低增益）</td><td>SINE pad + MARIMBA 主音 + TRIANGLE 和声；主音 + 五度 + pad 尾韵</td><td>TRIANGLE + MARIMBA + SINE sub；低频 body + 主音 + 下解尾音</td></tr>
      <tr><td>低通</td><td>约 7.4–7.8kHz</td><td>约 5.8–6.2kHz</td><td>约 4.4–4.5kHz</td></tr>
      <tr><td>reverb</td><td>60–80ms / 湿 7–10%</td><td>190–270ms / 湿 18–25%</td><td>150–170ms / 湿 15–17%</td></tr>
      <tr><td>饱和</td><td>tanh 1.15</td><td>tanh 1.20–1.30</td><td>tanh 1.60–1.65</td></tr>
      <tr><td>RMS / peak 上限</td><td>-24 / -7 dBFS</td><td>-22 / -5 dBFS</td><td>-20.7 / -4 dBFS</td></tr>
    </tbody>
  </table>
  </div>
  <p class="small muted">为什么必须不同：如果三类都用同一套 reverb / lowpass，只有「音量大小」区分，听感仍会像同一个合成器在响；V2 让三类在音区、音色、空间、饱和、尾音方向上都不同，才形成「层次」。</p>

  <h3>响度梯度（V2 收窄级差）</h3>
  <ul>
    <li>V1 类 RMS 约 -24.1/-20.8/-18.6；V2 统一为 <b>operation -24.0 / notification -22.0 / error -20.7 dBFS</b>，保持 error &gt; notification &gt; operation，但把 V1 的约 6dB 级差收窄为 <b>1.3–2dB</b>。</li>
    <li>peak 上限同步收紧（-7 / -5 / -4 dBFS 封顶；实测峰值远低于上限，未削波）。V2 把「响」从瞬态峰值转移到低频 / 和声厚度。</li>
    <li><code>question_asked</code> 额外 -0.8dB（→ -22.8），<code>awaiting_elsewhere</code> 额外 -1.0dB（→ -23.0）：两者都属于「轻召唤」。</li>
  </ul>

  <h3>单 AudioContext / 单播放出口</h3>
  <p>运行时仅 Web Audio 一路：唯一 <code>AudioContext</code>、唯一 <code>play</code> 出口、唯一事件枚举、唯一映射表、唯一配置源（<code>settings.soundscape</code>）。资产用 Web Audio 解码，不额外起播放器。</p>

  <h3>门控层级与焦点策略</h3>
  <ul>
    <li><b>gate 层级</b>：总开关 &gt; 分类开关 &gt; 事件开关；音量 = master × class × event；chatbox 单独按 master × chatbox.master × chatbox.event。</li>
    <li><b>focusPolicy</b>：<code>always</code>（默认，始终播） / <code>unfocused-only-for-notification</code>（窗口失焦时只播 notification 类，非提示类改为 suppressed:focus）。</li>
    <li><b>试听（preview）</b>：绕过冷却 / 去重 / 层门控与 chatbox / 焦点层门控，但<b>遵守总 / 分类 / 事件（chatbox 遵守 chatbox）真实电平</b>，让用户听到实际音量。</li>
  </ul>

  <h3>chatbox 两音边界（D5）</h3>
  <ul>
    <li>判据：<code>!madokaEnabled &amp;&amp; phase === 'idle'</code> → 进入 chatbox 态。</li>
    <li>只放行 <b>P-01 turn_complete（输出完成）</b> 与 <b>P-04 turn_failed（异常）</b> 两个语义；其余 20 个 eureka 声音 ID（含 V2 新增 2 个）一律 <code>suppressed:layer</code>。</li>
    <li>chatbox 工具错误折叠为「异常」（复用 P-04 资产）；两音是「基础反馈」，不是 eureka 能力，也不证明 eureka 开启。</li>
    <li>总开关关闭时，chatbox 两音同样静音。</li>
  </ul>

  <h3>OS 通知静音（D4）</h3>
  <p>Electron <code>NotificationService</code> 透传 <code>silent</code>；eureka 相关通知 payload 设 <code>silent:true</code>，因此 eureka 音 = f35 自有 WAV，不与系统提示音双响；非 eureka 通知保留原行为。不新增第二套通知通道。</p>

  <h3>防骚扰（D7）</h3>
  <div class="grid2">
    <div class="panel">
      <ul>
        <li>同 <code>dedupeKey</code> 去重：<b>2s</b>（LRU 256）</li>
        <li>同声音 ID 冷却：<b>800ms</b></li>
        <li>分类冷却：operation <b>120ms</b> / notification <b>300ms</b> / error <b>1500ms</b></li>
        <li>全局最小间隔：<b>100ms</b></li>
      </ul>
    </div>
    <div class="panel">
      <ul>
        <li>最大并发声部：<b>3</b>（超出按优先级淘汰最低者，20ms 淡出）</li>
        <li>优先级抢占：<b>P0（裁决/拒绝/错误） &gt; P1（完成/启闭/提交） &gt; P2（操作/连接） &gt; P3（环境/后续）</b></li>
        <li>突发聚合：500ms 窗口（P-06 / P-05 / P-08）；错误抑制窗口 1500ms（同回合 P-03/P-04 只响最高优先级一次）</li>
        <li>缺 dedupeKey：允许播放 + debug 记录（fail-open for feedback）</li>
      </ul>
    </div>
  </div>
</section>

<!-- ============ 3. 逐音卡片 ============ -->
<section id="sounds" data-section="sounds">
  <h2>三、逐音卡片（22 音：20 既有 V1/V2 双试听 + 2 新增仅 V2）</h2>
  <p class="lead">覆盖 O-01..O-09、P-01..P-08（其中 O-08 / P-03 / P-05 各 2 变体），新增 <code>question_asked</code>（候选 P-02Q）与 <code>root_pacing</code>（候选 P-12）。每卡含：sound_id、inventoryId、语义 / label、class、priority、时长、peak / RMS、构思、使用场景、<b>升级内涵与思路</b>（V1→V2 改了什么、为什么、客观指标 delta），以及 V1 / V2 试听按钮。</p>
  <p class="note">数值口径：卡片时长 / peak / RMS 取对应 manifest（V1 <code>manifest.json</code> / V2 <code>manifest_v2.json</code>）；「指标差异」与对比矩阵的 centroid / attack / decay 取 <code>metrics_v1_v2.csv</code>（脚本实算）。两源在个别音存在约 8–11Hz（centroid）与 0.01dB 的测量口径差，以各源为准。</p>
  <div class="cards">
__CARDS__
  </div>
</section>

<!-- ============ 4. 两版对比矩阵 + A/B ============ -->
<section id="matrix" data-section="matrix">
  <h2>四、两版对比专区（总览矩阵 + 分类汇总 + A/B 指引）</h2>

  <h3>分类汇总</h3>
  <div class="summary">
    <div class="sumcard operation"><div class="n">__OPN__</div><div class="l">operation 操作 · RMS -24 dBFS</div></div>
    <div class="sumcard notification"><div class="n">__NTN__</div><div class="l">notification 提示 · RMS -22 dBFS</div></div>
    <div class="sumcard error"><div class="n">__ERN__</div><div class="l">error 错误 · RMS -20.7 dBFS</div></div>
    <div class="sumcard neutral"><div class="n">22</div><div class="l">可播声音 = 19 语义（V1 17 + 新增 2）</div></div>
  </div>
  <p class="lead">V1：20 个可播声音 / 17 项语义；V2：22 个可播声音 / 19 项语义（新增 <code>question_asked</code> / <code>root_pacing</code>）。V2 清单号 P-02Q / P-12 为候选，接线前需在 catalog/types 正式登记。</p>

  <h3>A/B 试听指引（建议先听这些对）</h3>
  <p class="lead">先听差异最大的组合，再按类逐音听。每个组合提供 V1 / V2 单听与「A/B 连播」（先 V1 后 V2；新语义对照为两条 V2 连播）。</p>
  <div class="abguide">
__AB__
  </div>

  <h3>总览矩阵（22 行 · V1 / V2 关键指标并列）</h3>
  <p class="small muted">V1 / V2 的 duration、peak、RMS、centroid、attack、decay 来自 <code>metrics_v1_v2.csv</code>；新增语义的 V1 列显示「—」。</p>
  <div class="table-scroll">
  <table>
    <thead>
      <tr>
        <th>#</th><th>sound_id</th><th>清单</th><th>类</th>
        <th colspan="5">V1（对照）</th>
        <th colspan="5">V2（候选）</th>
        <th>质心变化</th>
      </tr>
      <tr>
        <th></th><th></th><th></th><th></th>
        <th>时长(ms)</th><th>peak</th><th>RMS</th><th>centroid(Hz)</th><th>attack(ms)</th>
        <th>时长(ms)</th><th>peak</th><th>RMS</th><th>centroid(Hz)</th><th>attack(ms)</th>
        <th>V1→V2</th>
      </tr>
    </thead>
    <tbody>
__MATRIX__
    </tbody>
  </table>
  </div>
  <p class="note">读表要点：谱质心是「尖锐感」最直接的可计算代理——P-02 从 6571Hz → 730Hz（约 -89%），P-08 从 3317Hz → 713Hz（约 -78%），错误音从 947–1103Hz → 243–315Hz（约 -73%）。attack 从约 3.4ms → 5–10ms（去 click）；V1 <code>bringup_done</code> 的 37.71ms 是长 pad 造成的度量例外，V2 用分层在 9.61ms 内建立。peak 明显收敛、RMS 仍在类目标。</p>
</section>

<!-- ============ 5. chatbox 两音专区 ============ -->
<section id="chatbox" data-section="chatbox">
  <h2>五、chatbox 两音专区（D5 · V1/V2 双试听）</h2>
  <p class="lead">gate = <code>!madokaEnabled &amp;&amp; phase === 'idle'</code>。chatbox 态下只放行以下两个语义，其余 20 个 eureka 声音 ID（含 V2 新增 2 个）一律 <code>suppressed:layer</code>；两音复用同一资产，属「基础反馈」而非 eureka 能力。</p>
  <div class="cards two">
    <article class="card notification" id="chatbox-turn_complete" data-sound-id="turn_complete">
      <div class="card-head"><div class="card-title"><span class="sid mono">turn_complete</span>
        <span class="badge notification">提示</span><span class="chat-tag">chatbox 语义：输出完成</span></div></div>
      <div class="semantic">复用 P-01 资产 · 主线程回合完成</div>
      <div class="ab-row">
        <div class="ab-side v1"><div class="ab-label">V1 · 对照</div>
          <button class="play-btn v1" data-play="v1:turn_complete" data-label="▶ 试听 V1">▶ 试听 V1</button>
          <div class="ab-meta">400ms · peak -11.17 · RMS -20.78 dBFS</div></div>
        <div class="ab-side v2"><div class="ab-label">V2 · 候选</div>
          <button class="play-btn v2" data-play="v2:turn_complete" data-label="▶ 试听 V2">▶ 试听 V2</button>
          <div class="ab-meta">460ms · peak -13.19 · RMS -22.00 dBFS</div></div>
      </div>
      <div class="field"><span class="k">在 chatbox 中的定位</span><div class="v">基础反馈层（任何 chat 应用都有的完成提示），不是 eureka 能力，也不证明 eureka 开启。</div></div>
      <div class="field"><span class="k">触发</span><div class="v">messages.loadingByTopic[t] true→false 且该 topic 有观测到的用户发送；error/abort 后 1.5s 内抑制。</div></div>
    </article>
    <article class="card error" id="chatbox-turn_failed" data-sound-id="turn_failed">
      <div class="card-head"><div class="card-title"><span class="sid mono">turn_failed</span>
        <span class="badge error">错误</span><span class="chat-tag">chatbox 语义：异常</span></div></div>
      <div class="semantic">复用 P-04 资产 · 流错误 / 异常 / 超时</div>
      <div class="ab-row">
        <div class="ab-side v1"><div class="ab-label">V1 · 对照</div>
          <button class="play-btn v1" data-play="v1:turn_failed" data-label="▶ 试听 V1">▶ 试听 V1</button>
          <div class="ab-meta">500ms · peak -8.67 · RMS -18.08 dBFS</div></div>
        <div class="ab-side v2"><div class="ab-label">V2 · 候选</div>
          <button class="play-btn v2" data-play="v2:turn_failed" data-label="▶ 试听 V2">▶ 试听 V2</button>
          <div class="ab-meta">560ms · peak -13.79 · RMS -20.70 dBFS</div></div>
      </div>
      <div class="field"><span class="k">在 chatbox 中的定位</span><div class="v">基础反馈层（任何 chat 应用都有的异常提示），不是 eureka 能力，也不证明 eureka 开启。</div></div>
      <div class="field"><span class="k">触发</span><div class="v">messageBlocks 中 type==='error' → error（abort 为 paused，不出声）。</div></div>
    </article>
  </div>
  <div class="warnbox" style="margin-top:14px">
    <b>边界提醒：</b> chatbox 两音不引入任何 eureka UI / 机制，也不提供 eureka 能力；设置入口保留可达，eureka 声音设置在面板中标注「仅在 eureka 模式生效」。总开关关闭时，两音同样静音。
  </div>
</section>

<!-- ============ 6. W9 辅助区 ============ -->
<section id="w9" data-section="w9">
  <h2>六、W9 辅助审查区（本地记录，不持久化）</h2>
  <p class="lead">以下为审查辅助记录，点击「通过 / 修改」并填写备注仅在本页内存中标记，<strong>不写回文件、不代表正式签收</strong>。最终 W9 结论以人类正式审批记录为准（执行者不代批）。</p>

  <h3>默认可调项（需人类单独裁决）</h3>
  <div class="checklist">
    <div class="checkitem"><div class="q">默认 100% 是否过响</div><div class="h">V2 按类 RMS 校准（op -24 / notification -22 / error -20.7 dBFS），默认全开是否整体偏响或偏吵；V1↔V2 的 100% 电平感受是否一致。</div></div>
    <div class="checkitem"><div class="q">chatbox 是否品牌泄漏</div><div class="h">P-01 / P-04 复用是否像「基础反馈」而非 eureka 残留；V2 的和声/尾韵是否让 chatbox 两音更像「配乐」；如认为泄漏，可评估中性变体（不改变语义/契约）。</div></div>
    <div class="checkitem"><div class="q">focusPolicy 默认</div><div class="h">当前默认 <code>always</code>；是否改为 <code>unfocused-only-for-notification</code>（失焦时只播提示音）。</div></div>
  </div>

  <h3>逐音记录（22 行）</h3>
  <div class="table-scroll">
  <table>
    <thead><tr><th>#</th><th>sound_id</th><th>清单</th><th>类</th><th>结论（本地）</th><th>备注（本地）</th></tr></thead>
    <tbody>
__W9__
    </tbody>
  </table>
  </div>
  <p class="small muted">说明：本地按钮状态仅用于审查时对照，不写入任何文件；刷新页面即重置。</p>
</section>

<!-- ============ 7. 页脚免责 ============ -->
<footer id="footer" data-section="footer">
  <p><b>页脚免责声明</b></p>
  <p>1. 本 HTML 为 <b>审查辅助</b>，用于理解 F35 音景 V1→V2 的设计演进并直接试听 22 音（20 个既有音的 V1/V2 + 2 个新增语义）；<b>不代表 W9 已签收</b>，<b>不宣称 F35 闭合</b>。</p>
  <p>2. <b>V2 为候选、未接线</b>：运行时 catalog / settings / 适配器仍指 V1；本页不改变任何接线，也不证明 V2 已可运行。</p>
  <p>3. V1 审查物 <code>REVIEW.html</code>、V1 20 音资产、V1 manifest 与脚本逐字节保留；本页未删除 / 修改 / 覆盖 V1 资产。V2 资产在 <code>assets/audio/v2/</code>，<code>manifest_v2.json</code> 标注 <code>status=candidate</code> / <code>runtimeWired=false</code>。</p>
  <p>4. 数据来自 V1/V2 manifest、<code>test_reports/f35/v2_design/metrics_v1_v2.csv</code>、<code>v2_design_brief.md</code> 与 cherry <code>services/soundscape/catalog.ts</code>；音频为项目自有的 pytheory（构建期，MIT）合成原创 WAV，无第三方采样。</p>
  <p>5. 人类逐音听感审批（W9）仍需由人类逐条给出「通过 / 修改 / 备注」，执行者不代批。</p>
</footer>

</div>

<script>
(function(){
  "use strict";
  var audioEls = Array.prototype.slice.call(document.querySelectorAll('audio[data-audio-for]'));
  var byKey = {};
  audioEls.forEach(function(a){ byKey[a.getAttribute('data-audio-for')] = a; });

  var queueKeys = [];
  var queueBtn = null;
  var queueEl = null;

  function labelOf(btn){ return btn.getAttribute('data-label') || '▶ 试听'; }

  function setState(key, playing){
    var btns = document.querySelectorAll('.play-btn[data-play="' + key + '"]');
    Array.prototype.forEach.call(btns, function(b){
      b.textContent = playing ? '■ 停止' : labelOf(b);
      if(playing){ b.classList.add('playing'); } else { b.classList.remove('playing'); }
    });
  }

  function stopAll(exceptKey){
    audioEls.forEach(function(a){
      var k = a.getAttribute('data-audio-for');
      if(exceptKey && k === exceptKey) return;
      if(!a.paused){
        a.pause();
        try { a.currentTime = 0; } catch(e){}
        setState(k, false);
      }
    });
  }

  function clearQueue(){
    if(queueEl){
      queueEl.removeEventListener('ended', onQueueEnded);
      queueEl = null;
    }
    if(queueBtn){
      queueBtn.textContent = labelOf(queueBtn);
      queueBtn.classList.remove('playing');
      queueBtn = null;
    }
    queueKeys = [];
  }

  function onQueueEnded(){
    if(queueKeys.length){
      var next = queueKeys.shift();
      var el = byKey[next];
      if(!el){ clearQueue(); return; }
      queueEl = el;
      el.addEventListener('ended', onQueueEnded, {once:true});
      try { el.currentTime = 0; } catch(e){}
      var p = el.play();
      if(p && typeof p.catch === 'function'){ p.catch(function(){ clearQueue(); }); }
    } else {
      clearQueue();
    }
  }

  function playKey(key, keepQueue){
    var a = byKey[key];
    if(!a){ return; }
    if(!keepQueue){
      clearQueue();
      stopAll(key);
    }
    try { a.currentTime = 0; } catch(e){}
    var p = a.play();
    if(p && typeof p.catch === 'function'){
      p.catch(function(){ setState(key, false); if(!keepQueue){ clearQueue(); } });
    }
  }

  function playAB(btn){
    var keys = (btn.getAttribute('data-ab') || '').split(',').filter(Boolean);
    if(!keys.length){ return; }
    clearQueue();
    stopAll(null);
    queueBtn = btn;
    queueBtn.classList.add('playing');
    queueBtn.textContent = '■ 连播中';
    queueKeys = keys.slice(1);
    var first = keys[0];
    queueEl = byKey[first] || null;
    if(!queueEl){ clearQueue(); return; }
    queueEl.addEventListener('ended', onQueueEnded, {once:true});
    playKey(first, true);
  }

  document.addEventListener('click', function(ev){
    var t = ev.target;
    if(!t || !t.closest){ return; }
    var playBtn = t.closest('.play-btn');
    if(playBtn){
      var key = playBtn.getAttribute('data-play');
      var a = byKey[key];
      if(a && !a.paused && !queueBtn){
        a.pause();
        try { a.currentTime = 0; } catch(e){}
        setState(key, false);
      } else {
        playKey(key, false);
      }
      return;
    }
    var abBtn = t.closest('.ab-btn');
    if(abBtn){ playAB(abBtn); return; }
    var w9 = t.closest('.w9-btn');
    if(w9){
      var row = w9.closest('tr');
      if(row){
        Array.prototype.forEach.call(row.querySelectorAll('.w9-btn'), function(b){ b.classList.remove('pass','mod'); });
        w9.classList.add(w9.getAttribute('data-verdict') === 'pass' ? 'pass' : 'mod');
      }
      return;
    }
  });

  audioEls.forEach(function(a){
    var key = a.getAttribute('data-audio-for');
    a.addEventListener('play', function(){ setState(key, true); });
    a.addEventListener('pause', function(){ if(a.currentTime === 0 || a.ended) setState(key, false); });
    a.addEventListener('ended', function(){ setState(key, false); });
    a.addEventListener('error', function(){ setState(key, false); });
  });
})();
</script>
</body>
</html>
"""
    html = (html
            .replace("__CSS__", CSS)
            .replace("__CARDS__", cards_html)
            .replace("__MATRIX__", matrix_html)
            .replace("__W9__", w9_html)
            .replace("__AB__", ab_html)
            .replace("__OPN__", str(opn))
            .replace("__NTN__", str(ntn))
            .replace("__ERN__", str(ern)))

    with open(OUT, "w", encoding="utf-8", newline="\n") as f:
        f.write(html)

    print("wrote", OUT)
    print("bytes", os.path.getsize(OUT))
    print("cards", len(ORDER), "| dataURI", html.count("data:audio/wav;base64,"))
    print("classes", dict(opn=opn, ntn=ntn, ern=ern))


if __name__ == "__main__":
    build()
