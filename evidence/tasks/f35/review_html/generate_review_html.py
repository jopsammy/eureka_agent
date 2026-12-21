# -*- coding: utf-8 -*-
"""
F35 审查 HTML 生成器（一次性，放证据目录，不污染模块 scripts）。

输入（只读）：
  modules/模块15_音景资产/manifest.json
  modules/模块15_音景资产/assets/audio/f35_*.wav
输出（唯一写面）：
  modules/模块15_音景资产/REVIEW.html

说明：本 HTML 为审查辅助，不代表 W9 已签收、不宣称 F35 闭合。
"""
import base64
import json
import os

ROOT = r"D:\eureka_agent"
MODULE = os.path.join(ROOT, "modules", "模块15_音景资产")
MANIFEST = os.path.join(MODULE, "manifest.json")
AUDIO_DIR = os.path.join(MODULE, "assets", "audio")
OUT = os.path.join(MODULE, "REVIEW.html")

CLASS_CN = {"operation": "操作", "notification": "提示", "error": "错误"}

# 语义 / 标签 / 优先级（来源 cherry services/soundscape/catalog.ts）
CATA = {
    "madoka_engage": ("开启 eureka（Madoka engage）", "开启 eureka", "P1"),
    "madoka_disengage": ("关闭 eureka（Madoka leave）", "关闭 eureka", "P1"),
    "message_send": ("用户发送消息", "发送消息", "P2"),
    "ide_ref_dropped": ("IDE 文件拖入引用条（drop 落位）", "引用落位", "P2"),
    "ide_drag_start": ("IDE 文件拖拽开始", "拖拽起手", "P3"),
    "ide_panel_toggle": ("IDE 面板展开/收起/宽度档", "IDE 面板形态", "P3"),
    "decision_submitted": ("裁决提交（人类点选并提交）", "裁决提交", "P1"),
    "tool_permission_granted": ("工具权限人工批准", "权限批准", "P2"),
    "tool_permission_denied": ("工具权限人工拒绝", "权限拒绝", "P2"),
    "action_success": ("复制/保存/导出成功", "操作成功", "P3"),
    "turn_complete": ("主线程回合完成", "回合完成", "P1"),
    "decision_required": ("提呈裁决到达（question_card）", "裁决到达", "P0"),
    "tool_rejected": ("工具拒绝/治理拒绝（含 A3 deny）", "治理拒绝", "P0"),
    "tool_failed": ("普通工具失败", "工具失败", "P0"),
    "turn_failed": ("流错误/异常/超时", "流异常", "P0"),
    "connection_lost": ("连接断开", "连接断开", "P2"),
    "connection_restored": ("连接恢复", "连接恢复", "P2"),
    "subagent_terminal": ("长任务（子代理）终态", "子代理终态", "P3"),
    "bringup_done": ("启动演出完成（bringup done）", "启动演出完成", "P3"),
    "awaiting_elsewhere": ("跨会话挂起/治理等待横幅", "跨会话挂起", "P3"),
}

# 构思（为什么是这个音高/音色/走向）+ 使用场景（何时触发）
CONCEPT = {
    "madoka_engage": (
        "E4→A4→E5 上行（P4/P5），把 f30 品牌「E/A 双色信号」可听化：前两音 SINE 温柔起手，"
        "末音切 TRIANGLE 并给 180ms 长尾，让「进入」有明确落点，与 engage 过渡同拍、不拖慢手感。",
        "runtime.madoka.phase → engaging（真实 UI 点击开启 eureka）。"),
    "madoka_disengage": (
        "O-01 的逆行：E5→A4→E4 下行、全程 TRIANGLE，音色更「收」，用下坠感表达离开；300ms 收尾干净，不断节奏。",
        "runtime.madoka.phase → leaving（关闭 eureka）。"),
    "message_send": (
        "E5 单音 SINE/STACCATO、仅 80ms——极短的轻确认，只回答「已发出」，不占用输入注意力。",
        "用户发送消息（newMessages/addMessage 且 role==='user'；历史载入走 messagesReceived 不误响）。"),
    "ide_ref_dropped": (
        "A4→E5 双音 MARIMBA/MALLET 上行，木质「啪嗒」两下，模拟引用块落位的实感；短（120ms）不干扰编辑。",
        "window drop 且 dataTransfer.types 含 application/x-ide-ref（引用条落位）。"),
    "ide_drag_start": (
        "E5 50ms SINE/STACCATO，几乎空气感的最轻「起手」提示——拖拽是连续动作的开始，不应抢占注意力。",
        "window dragstart 且含同一 MIME（开始拖拽 IDE 文件）。"),
    "ide_panel_toggle": (
        "A4 单音 TRIANGLE/STACCATO，中音区、不刺耳，像面板「咔哒」一声开合；90ms 保持形态反馈的利落。",
        "capture 点击 ide-panel-toggle / ide-panel-width-stage（展开/收起/宽度档）。"),
    "decision_submitted": (
        "E5→A5 上行 P4、MARIMBA/MALLET，木质的确定感表达「提交成功」，比点击音更有结论感但仍属操作级。",
        "u6Adjudication.byQuestionId[q].decision 由空→有（人类点选并提交裁决）。"),
    "tool_permission_granted": (
        "E5 单音 MARIMBA/MALLET（120ms），温暖木质「放行」；与 denied 共用 O-08 语义但用单音区分正/负。",
        "toolPermissions.requests[r].status → submitting-allow（人工批准工具权限）。"),
    "tool_permission_denied": (
        "E5→C5 下行 TRIANGLE/PLUCK，短促收住表达「拒绝」；音域仍在操作级（不误用错误级响度），仅音型下行示负向。",
        "toolPermissions.requests[r].status → submitting-deny（人工拒绝工具权限）。"),
    "action_success": (
        "E6 单音 SINE/BELL，高而极轻的「叮」——成功后无需强调，只在边缘提示完成，避免打断工作流。",
        "window.toast.success 包装（复制/保存/导出成功的单一出口）。"),
    "turn_complete": (
        "E5→A5 上行 P4、MARIMBA/MALLET，木质圆润的「完成」；作为 chatbox 也复用的基础反馈，母题极简不品牌化过度。",
        "messages.loadingByTopic[t] true→false 且该 topic 有观测到的用户发送；error/abort 后 1.5s 内抑制。"),
    "decision_required": (
        "A5→E6 上行 P5、FM/BELL，金属钟感、清晰但不刺耳；500ms 给足注意，P0 优先级对应需要人类裁决的事态。",
        "u6Signal.questionCards 新增 signal_id（store 已按 signal_id 幂等，补拉不重响）。"),
    "tool_rejected": (
        "A3→E3 低频下行、FM/MALLET，音域与提示音明显分离；用低频 + 软起音表达「治理拒绝」，不制造高频 jump-scare。",
        "messageBlocks 中 type==='tool' → error，且 2s 内有权限拒绝记录（含 A3 deny）。"),
    "tool_failed": (
        "E3 单低音 FM/PLUCK（180ms），硬尾收束表达普通工具失败；与 tool_rejected 同属 P-03，用单/双音区分治理拒绝与普通失败。",
        "同上但 2s 内无权限拒绝记录（普通工具失败）。"),
    "turn_failed": (
        "E3→A3→E3 低音回环、FM/MALLET，三次落下强调「流异常」；chatbox 也复用为「异常」基础反馈（工具错误折叠到此）。",
        "messageBlocks 中 type==='error' → error（abort 为 paused，不出声）。"),
    "connection_lost": (
        "E4→A3→E3 下行 TRIANGLE/PLUCK，缓慢下坠表达断开；属提示级而非错误级，因为连接层通常会自动恢复。",
        "DOM [data-recovery-bar] 出现（MutationObserver）。"),
    "connection_restored": (
        "A3→E4→A4 上行 TRIANGLE/PLUCK，与 lost 正好镜像，清楚表达「回来了」；同等时长/响度保持两变体对称。",
        "DOM [data-recovery-bar] 消失（连接恢复）。"),
    "subagent_terminal": (
        "E5→A5 上行 MARIMBA/MALLET，比 turn_complete 更轻（250ms）的子代理终态；500ms 聚合窗口内只响 1 次，避免 N 个子代理轰炸。",
        "messageBlocks 中 type==='subagent' → done/failed/cancelled（500ms 聚合）。"),
    "bringup_done": (
        "E4→A4→E5 上行、SINE/PAD 长尾 600ms——O-01 母题的「轻声长版」，表达启动演出完成；与 O-01 在 2s 内重叠则抑制，防双响。",
        "[data-blackbox=\"bringup\"] 出现→移除（启动演出完成）。"),
    "awaiting_elsewhere": (
        "A4→E5 上行、FM/BELL（350ms），比 decision_required 更短更轻，表达「跨会话挂起/等待」；与 P-02 同 signal_id 去重。",
        "u6Signal.awaitingHuman 新增 signal_id（治理等待横幅）。"),
}

CHATBOX = {"turn_complete": "输出完成", "turn_failed": "异常"}
CHATBOX_IDS = {"turn_complete", "turn_failed"}


def note_seq(notes):
    parts = []
    for n in notes:
        g = n["gain"]
        gtxt = ("%g" % g)
        parts.append("%s（%sms · ×%s · %s/%s）" % (n["pitch"], n["ms"], gtxt, n["synth"], n["envelope"]))
    return " → ".join(parts)


def esc(s):
    return (str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;"))


def fmt_num(v):
    # 保持 manifest 原值文本（如 -15.63 / -24.4）
    if isinstance(v, float):
        return ("%g" % v)
    return str(v)


def main():
    with open(MANIFEST, "r", encoding="utf-8") as f:
        mani = json.load(f)
    sounds = mani["sounds"]
    assert len(sounds) == 20, "manifest count != 20"

    cards = []
    matrix_rows = []
    w9_rows = []
    chatbox_cards = []
    total_b64 = 0

    for idx, s in enumerate(sounds, start=1):
        sid = s["id"]
        inv = s["inventoryId"]
        cls = s["class"]
        asset = s["asset"]
        dur = fmt_num(s["durationMs"])
        peak = fmt_num(s["peakDbfs"])
        rms = fmt_num(s["rmsDbfs"])
        sha = s["sha256"]
        semantic, label, priority = CATA[sid]
        concept, scene = CONCEPT[sid]
        notes_txt = note_seq(s["notes"])

        with open(os.path.join(AUDIO_DIR, asset), "rb") as af:
            b64 = base64.b64encode(af.read()).decode("ascii")
        total_b64 += len(b64)

        chat_tag = ""
        if sid in CHATBOX_IDS:
            chat_tag = '<span class="chat-tag">chatbox 语义：%s</span>' % CHATBOX[sid]

        card = """
    <article class="card {cls}" id="card-{sid}" data-sound-id="{sid}" data-dur="{dur}" data-peak="{peak}" data-rms="{rms}">
      <div class="card-head">
        <div class="card-title">
          <span class="idx">#{idx}</span>
          <span class="sid mono">{sid}</span>
          <span class="badge {cls}">{cls_cn}</span>
          <span class="inv mono">{inv}</span>
          <span class="prio">优先级 {priority}</span>
          {chat_tag}
        </div>
        <button class="play-btn" data-play="{sid}" aria-label="试听 {sid}">▶ 试听</button>
      </div>
      <div class="semantic">{semantic} <span class="sep">·</span> 标签「{label}」</div>
      <div class="meta">
        <span>时长 <b>{dur}</b> ms</span>
        <span>peak <b>{peak}</b> dBFS</span>
        <span>RMS <b>{rms}</b> dBFS</span>
      </div>
      <div class="field"><span class="k">音高序列</span><div class="v mono small">{notes_txt}</div></div>
      <div class="field"><span class="k">构思</span><div class="v">{concept}</div></div>
      <div class="field"><span class="k">使用场景</span><div class="v">{scene}</div></div>
      <div class="field"><span class="k">SHA-256</span><div class="v mono sha" title="{sha}">{sha_short}…</div></div>
      <audio id="audio-{sid}" data-audio-for="{sid}" preload="none" src="data:audio/wav;base64,{b64}"></audio>
    </article>""".format(
            cls=cls, sid=sid, idx=idx, dur=dur, peak=peak, rms=rms,
            cls_cn=CLASS_CN[cls], inv=inv, priority=priority, chat_tag=chat_tag,
            semantic=esc(semantic), label=esc(label), notes_txt=esc(notes_txt),
            concept=esc(concept), scene=esc(scene), sha=sha, sha_short=sha[:16], b64=b64,
        )
        cards.append(card)

        matrix_rows.append(
            "      <tr class=\"row-{cls}\">"
            "<td class=\"mono\">{idx}</td>"
            "<td class=\"mono\">{sid}</td>"
            "<td class=\"mono\">{inv}</td>"
            "<td><span class=\"badge {cls}\">{cls_cn}</span></td>"
            "<td class=\"mono\">{priority}</td>"
            "<td class=\"mono\">{dur}</td>"
            "<td class=\"mono\">{peak}</td>"
            "<td class=\"mono\">{rms}</td>"
            "<td>{scene}</td>"
            "</tr>".format(idx=idx, sid=sid, inv=inv, cls=cls, cls_cn=CLASS_CN[cls],
                           priority=priority, dur=dur, peak=peak, rms=rms, scene=esc(scene))
        )

        w9_rows.append(
            "      <tr data-w9-for=\"{sid}\">"
            "<td class=\"mono\">{idx}</td>"
            "<td class=\"mono\">{sid}</td>"
            "<td class=\"mono\">{inv}</td>"
            "<td><span class=\"badge {cls}\">{cls_cn}</span></td>"
            "<td class=\"w9-opts\">"
            "<button type=\"button\" class=\"w9-btn\" data-verdict=\"pass\" data-for=\"{sid}\">通过</button>"
            "<button type=\"button\" class=\"w9-btn\" data-verdict=\"mod\" data-for=\"{sid}\">修改</button>"
            "</td>"
            "<td><input type=\"text\" class=\"w9-note\" placeholder=\"备注（本地输入，不持久化）\" data-for=\"{sid}\"></td>"
            "</tr>".format(idx=idx, sid=sid, inv=inv, cls=cls, cls_cn=CLASS_CN[cls])
        )

        if sid in CHATBOX_IDS:
            chatbox_cards.append(
                """
      <article class="card {cls} chatbox-card" data-sound-id="{sid}" id="chatbox-{sid}">
        <div class="card-head">
          <div class="card-title"><span class="sid mono">{sid}</span>
            <span class="badge {cls}">{cls_cn}</span>
            <span class="chat-tag">chatbox 语义：{cbsem}</span></div>
          <button class="play-btn" data-play="{sid}">▶ 试听</button>
        </div>
        <div class="semantic">复用 {inv} 资产 · {semantic}</div>
        <div class="field"><span class="k">在 chatbox 中的定位</span><div class="v">基础反馈层（任何 chat 应用都有的完成/异常提示），不是 eureka 能力，也不证明 eureka 开启。</div></div>
        <div class="field"><span class="k">触发</span><div class="v">{scene}</div></div>
      </article>""".format(cls=cls, sid=sid, cls_cn=CLASS_CN[cls], inv=inv,
                          cbsem=CHATBOX[sid], semantic=esc(semantic), scene=esc(scene))
            )

    html = TEMPLATE
    html = html.replace("@@CARDS@@", "\n".join(cards))
    html = html.replace("@@MATRIX@@", "\n".join(matrix_rows))
    html = html.replace("@@W9@@", "\n".join(w9_rows))
    html = html.replace("@@CHATBOX@@", "\n".join(chatbox_cards))
    html = html.replace("@@TOTAL@@", "{:,}".format(int(round(total_b64 * 3 / 4))))

    with open(OUT, "w", encoding="utf-8", newline="\n") as f:
        f.write(html)

    size = os.path.getsize(OUT)
    print("written:", OUT)
    print("bytes:", size)
    print("cards:", len(cards), "matrix:", len(matrix_rows), "w9:", len(w9_rows), "chatbox:", len(chatbox_cards))
    print("b64 chars total:", total_b64)


TEMPLATE = r"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>F35 音景资产 · 整体审查（20 音试听）</title>
<style>
  :root{
    --bg:#f6f7f9; --panel:#ffffff; --ink:#1f2430; --muted:#5b6472; --line:#dfe3ea;
    --op:#2b6cb0; --op-bg:#e8f1fb;
    --nt:#b7791f; --nt-bg:#fdf4e3;
    --er:#c53030; --er-bg:#fdeaea;
    --accent:#3a4a6b;
  }
  *{box-sizing:border-box}
  body{margin:0;background:var(--bg);color:var(--ink);
    font-family:-apple-system,BlinkMacSystemFont,"Segoe UI","Microsoft YaHei","PingFang SC",sans-serif;
    line-height:1.6;font-size:15px}
  .wrap{max-width:1180px;margin:0 auto;padding:28px 20px 80px}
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
  h3{margin:18px 0 8px;font-size:16px;color:#2f3a4d}
  p{margin:8px 0}
  ul{margin:8px 0;padding-left:22px}
  li{margin:4px 0}
  b{color:#111}
  .mono{font-family:ui-monospace,SFMono-Regular,Consolas,"Courier New",monospace}
  .small{font-size:13px}
  .muted{color:var(--muted)}
  .lead{color:var(--muted);font-size:14px}
  .grid2{display:grid;grid-template-columns:1fr 1fr;gap:14px}
  .panel{border:1px solid var(--line);border-radius:10px;padding:14px 16px;background:#fbfcfe}
  .panel h3{margin-top:0}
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
  .card-head{display:flex;justify-content:space-between;align-items:flex-start;gap:12px;flex-wrap:wrap}
  .card-title{display:flex;align-items:center;gap:8px;flex-wrap:wrap}
  .sid{font-weight:700;font-size:16px}
  .idx{color:var(--muted);font-size:13px}
  .inv{color:var(--muted);font-size:13px}
  .prio{font-size:12px;color:#3d4a5c;background:#eef2f8;border:1px solid var(--line);border-radius:999px;padding:1px 8px}
  .chat-tag{font-size:12px;color:#6b4b9a;background:#f1ecfa;border:1px solid #d9cdf1;border-radius:999px;padding:1px 8px}
  .semantic{color:#3a4353;margin:8px 0 6px;font-size:14px}
  .sep{color:#b3bac6}
  .meta{display:flex;gap:16px;flex-wrap:wrap;font-size:13px;color:var(--muted);margin-bottom:8px}
  .meta b{color:var(--ink)}
  .field{display:grid;grid-template-columns:96px 1fr;gap:10px;padding:6px 0;border-top:1px dashed #eceff4}
  .field .k{color:var(--muted);font-size:13px;font-weight:600}
  .field .v{font-size:14px}
  .sha{word-break:break-all;color:#6b7280}
  .play-btn{cursor:pointer;border:1px solid #c9d6ea;background:#eef4fd;color:#1e4b86;
    border-radius:9px;padding:7px 16px;font-size:14px;font-weight:600;white-space:nowrap}
  .play-btn:hover{background:#e2edfc}
  .play-btn.playing{background:#d7e6fb;border-color:#9dbbe5}
  table{width:100%;border-collapse:collapse;font-size:13.5px}
  th,td{border:1px solid var(--line);padding:7px 9px;text-align:left;vertical-align:top}
  thead th{background:#f1f4f9;position:sticky;top:56px;z-index:5}
  tbody tr:nth-child(even){background:#fafbfd}
  td.mono{font-size:12.5px;word-break:break-all}
  .summary{display:flex;gap:12px;flex-wrap:wrap;margin:10px 0}
  .sumcard{flex:1 1 180px;border-radius:10px;padding:14px 16px;border:1px solid var(--line)}
  .sumcard.operation{background:var(--op-bg);border-color:#c6dbf2}
  .sumcard.notification{background:var(--nt-bg);border-color:#efdcb5}
  .sumcard.error{background:var(--er-bg);border-color:#f2c4c4}
  .sumcard .n{font-size:26px;font-weight:800}
  .sumcard .l{font-size:13px;color:var(--muted)}
  .cards.two{grid-template-columns:1fr 1fr}
  .w9-opts{white-space:nowrap}
  .w9-btn{cursor:pointer;border:1px solid #c9d6ea;background:#fff;color:#2c3e57;border-radius:7px;padding:3px 10px;font-size:12.5px;margin-right:6px}
  .w9-btn.pass{background:#e6f4ea;border-color:#9fd3ac;color:#1e6b34;font-weight:700}
  .w9-btn.mod{background:#fdeaea;border-color:#f0b5b5;color:#a32b2b;font-weight:700}
  .w9-note{width:100%;min-width:180px;border:1px solid var(--line);border-radius:7px;padding:4px 8px;font-size:12.5px}
  .checklist{display:grid;grid-template-columns:1fr 1fr;gap:10px}
  .checkitem{border:1px solid var(--line);border-radius:10px;padding:12px 14px;background:#fbfcfe}
  .checkitem .q{font-weight:700}
  .checkitem .h{color:var(--muted);font-size:13px}
  .warnbox{background:#fff8e6;border:1px solid #f0dca4;border-radius:10px;padding:12px 16px;color:#6b531a;font-size:13.5px}
  footer{background:#2b3a55;color:#cfd8e8;border-radius:14px;padding:22px 26px;font-size:13.5px}
  footer b{color:#fff}
  code{background:#eef1f6;border-radius:4px;padding:1px 6px;font-size:12.5px}
  @media (max-width:820px){
    .grid2{grid-template-columns:1fr}
    .cards.two{grid-template-columns:1fr}
    .checklist{grid-template-columns:1fr}
    .field{grid-template-columns:1fr}
    thead th{position:static}
  }
</style>
</head>
<body>
<div class="wrap">

<header class="top">
  <h1>F35 · Eureka 音景资产整体审查</h1>
  <p>20 个可播声音 / 17 项语义 · 全部内嵌，可离线直接试听</p>
  <div>
    <span class="pill">本页为审查辅助</span>
    <span class="pill">不代表 W9 已签收</span>
    <span class="pill">不宣称 F35 闭合</span>
  </div>
</header>

<nav class="toc">
  <a href="#philosophy">全局设计理念</a>
  <a href="#details">设计细节</a>
  <a href="#sounds">逐音卡片（20）</a>
  <a href="#matrix">总览审查矩阵</a>
  <a href="#chatbox">chatbox 两音专区</a>
  <a href="#w9">W9 辅助审查区</a>
  <a href="#footer">页脚声明</a>
</nav>

<!-- ============ 全局设计理念 ============ -->
<section id="philosophy" data-section="philosophy">
  <h2>一、全局设计理念</h2>
  <p class="lead">Eureka 音景不是「配乐」，而是<strong>低干扰的操作 / 状态反馈层</strong>。判断标准是「听者能否在不看屏幕时辨认发生了什么」，而不是「好听」。</p>

  <h3>功能反馈，不是音乐</h3>
  <ul>
    <li>每条音对应一个「人类可能错过」的事态；已有视觉信号者只做冗余增强，<strong>不替代视觉</strong>。</li>
    <li>短（60–600ms）、单声道、44.1kHz / PCM16，尽量不占注意力。</li>
    <li>单一声乐词汇：E/A 音高族 + 三族音色；母题只用于启闭与回合完成，不到处是主题曲。</li>
    <li>静音不丢信息：17 项均有视觉信号，chatbox 两音也有视觉。</li>
  </ul>

  <h3>三类分层（响度即重要性）</h3>
  <div class="layerbar">
    <div class="layer operation"><div class="t">operation · 操作（10 音）</div><div class="d">RMS 目标 −24 dBFS｜用户动作确认（发送/拖拽/权限/成功…）｜最轻，避免连续操作时吵</div></div>
    <div class="layer notification"><div class="t">notification · 提示（7 音）</div><div class="d">RMS 目标 −20 dBFS｜需要留意但不紧急（回合完成/裁决到达/连接变化…）｜明显但不刺耳</div></div>
    <div class="layer error"><div class="t">error · 错误（3 音）</div><div class="d">RMS 目标 −18 dBFS｜失败/拒绝/异常｜最响且音色更「硬」，提示需要处理</div></div>
  </div>
  <p>响度先按分类 RMS 校准，再以分类峰值上限封顶，保证「同类一致、异类可分」。默认 100% 不等于 0 dBFS——按类校准后 100% 是可听的正常音量。</p>

  <h3>可调可关；默认 100% 全开（人类裁决 D2）</h3>
  <ul>
    <li>设置面板可逐项开关 / 调音量：总开关、三类、20 个事件、chatbox 两音、焦点策略；提供「恢复默认（100%）」。</li>
    <li>层级：<code>master &gt; class &gt; event</code>；音量 = master × class × event，任一层为 0 即静音。</li>
    <li>读取配置失败 → fail-safe 静音（内存态 enabled=false），不写坏持久化；正常读取 = 100%。</li>
  </ul>
</section>

<!-- ============ 设计细节 ============ -->
<section id="details" data-section="details">
  <h2>二、设计细节</h2>

  <div class="grid2">
    <div class="panel">
      <h3>音色与包络</h3>
      <ul>
        <li>音高 / 音色由 <b>pytheory</b>（构建期，MIT）提供：SINE / TRIANGLE / MARIMBA / FM。</li>
        <li>包络用<b>项目自有 ADSR / 指数衰减</b>（<code>Envelope.NONE</code> + 自有 ENV_SHAPE）。</li>
        <li>原因：pytheory 的 BELL/PLUCK 对短音会退化为「仅 attack 瞬态」，故改用自有包络使起音与尾音可控、可复现（音色仍由 pytheory 提供，不改变 20 音语义）。</li>
        <li>运行时零 pytheory、零新增 npm 音频依赖。</li>
      </ul>
    </div>
    <div class="panel">
      <h3>后处理链（生成期固化）</h3>
      <ol>
        <li>去首尾静音（&lt; −60 dBFS），保留 2ms pre-roll / 10ms tail；</li>
        <li>2ms 淡入 / 10–30ms 淡出（防爆音）；</li>
        <li>二阶 80Hz 高通（去直流 / 低频轰鸣）；</li>
        <li>按分类 RMS 目标校准，再以分类峰值上限封顶；</li>
        <li>输出 16-bit PCM / 单声道 / 44.1kHz，写 manifest（SHA-256 / 时长 / peak / RMS）。</li>
      </ol>
    </div>
  </div>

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
    <li>只放行 <b>P-01 turn_complete（输出完成）</b> 与 <b>P-04 turn_failed（异常）</b> 两个语义；其余 18 个 eureka 声音 ID 一律 <code>suppressed:layer</code>。</li>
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

<!-- ============ 逐音卡片 ============ -->
<section id="sounds" data-section="sounds">
  <h2>三、逐音卡片（20 音，可直接试听）</h2>
  <p class="lead">覆盖 O-01..O-09、P-01..P-08（其中 O-08 / P-03 / P-05 各 2 变体）。每卡含：sound_id、inventoryId、语义、class、优先级、时长、peak/RMS、SHA、音高序列、构思、使用场景与试听按钮。</p>
  <div class="cards">
@@CARDS@@
  </div>
</section>

<!-- ============ 总览审查矩阵 ============ -->
<section id="matrix" data-section="matrix">
  <h2>四、总览审查矩阵（20 行，一眼审查）</h2>
  <div class="summary">
    <div class="sumcard operation"><div class="n">10</div><div class="l">操作 operation · RMS −24 dBFS</div></div>
    <div class="sumcard notification"><div class="n">7</div><div class="l">提示 notification · RMS −20 dBFS</div></div>
    <div class="sumcard error"><div class="n">3</div><div class="l">错误 error · RMS −18 dBFS</div></div>
  </div>
  <p class="lead">总计 20 个可播声音 = 17 项语义（9 操作 + 8 提示，其中 O-08 / P-03 / P-05 各 2 变体）。</p>
  <table>
    <thead>
      <tr><th>#</th><th>sound_id</th><th>清单</th><th>类</th><th>优先级</th><th>时长(ms)</th><th>peak(dBFS)</th><th>RMS(dBFS)</th><th>使用场景</th></tr>
    </thead>
    <tbody>
@@MATRIX@@
    </tbody>
  </table>
</section>

<!-- ============ chatbox 两音专区 ============ -->
<section id="chatbox" data-section="chatbox">
  <h2>五、chatbox 两音专区（D5）</h2>
  <p class="lead">gate = <code>!madokaEnabled &amp;&amp; phase === 'idle'</code>。chatbox 态下只放行以下两个语义，其余 18 个 eureka 声音 ID 一律 <code>suppressed:layer</code>；两音复用同一资产，属「基础反馈」而非 eureka 能力。</p>
  <div class="cards two">
@@CHATBOX@@
  </div>
  <div class="warnbox" style="margin-top:14px">
    <b>边界提醒：</b> chatbox 两音不引入任何 eureka UI / 机制，也不提供 eureka 能力；设置入口保留可达，eureka 声音设置在面板中标注「仅在 eureka 模式生效」。总开关关闭时，两音同样静音。
  </div>
</section>

<!-- ============ W9 辅助区 ============ -->
<section id="w9" data-section="w9">
  <h2>六、W9 辅助审查区（本地记录，不持久化）</h2>
  <p class="lead">以下为审查辅助记录，点击「通过 / 修改」并填写备注仅在本页内存中标记，<strong>不写回文件、不代表正式签收</strong>。最终 W9 结论以人类正式审批记录为准（执行者不代批）。</p>

  <h3>默认可调项（需人类单独裁决）</h3>
  <div class="checklist">
    <div class="checkitem"><div class="q">默认 100% 是否过响</div><div class="h">资产按类 RMS 校准（op −24 / notification −20 / error −18 dBFS），默认全开是否整体偏响或偏吵。</div></div>
    <div class="checkitem"><div class="q">chatbox 是否品牌泄漏</div><div class="h">P-01 / P-04 复用是否像「基础反馈」而非 eureka 残留；如认为泄漏，可评估中性变体（不改变语义/契约）。</div></div>
    <div class="checkitem"><div class="q">focusPolicy 默认</div><div class="h">当前默认 <code>always</code>；是否改为 <code>unfocused-only-for-notification</code>（失焦时只播提示音）。</div></div>
    <div class="checkitem"><div class="q">D4 严格口径</div><div class="h">eureka 通知是否一律 <code>silent:true</code>；f35 关闭时是否要求恢复 OS 音（当前不恢复）。</div></div>
  </div>

  <h3>逐音记录（20 行）</h3>
  <table>
    <thead><tr><th>#</th><th>sound_id</th><th>清单</th><th>类</th><th>结论（本地）</th><th>备注（本地）</th></tr></thead>
    <tbody>
@@W9@@
    </tbody>
  </table>
  <p class="small muted">说明：本地按钮状态仅用于审查时对照，不写入任何文件；刷新页面即重置。</p>
</section>

<!-- ============ 页脚声明 ============ -->
<footer id="footer" data-section="footer">
  <p><b>页脚免责声明</b></p>
  <p>1. 本 HTML 为 <b>审查辅助</b>，用于整体理解 F35 音景设计并直接试听 20 音；<b>不代表 W9 已签收</b>，<b>不宣称 F35 闭合</b>。</p>
  <p>2. 数据来自 <code>modules/模块15_音景资产/manifest.json</code>、<code>README.md</code>、<code>DESIGN_PHILOSOPHY.md</code>、cherry <code>services/soundscape/*</code> 与 F35 ledger/spec。</p>
  <p>3. 音频为项目自有的 pytheory（构建期，MIT）合成原创 WAV，无第三方采样；本页内嵌的数据与模块资产一一对应（SHA-256 见逐音卡片）。</p>
  <p>4. 人类逐音听感审批（W9）仍需由人类逐条给出「通过 / 修改 / 备注」，执行者不代批。</p>
</footer>

</div>

<script>
(function(){
  "use strict";
  var audioEls = Array.prototype.slice.call(document.querySelectorAll('audio[data-audio-for]'));
  var byId = {};
  audioEls.forEach(function(a){ byId[a.getAttribute('data-audio-for')] = a; });

  function btnFor(id){ return document.querySelector('.play-btn[data-play="' + id + '"]'); }

  function setState(id, playing){
    var btn = btnFor(id);
    if(!btn) return;
    btn.textContent = playing ? '■ 停止' : '▶ 试听';
    if(playing){ btn.classList.add('playing'); } else { btn.classList.remove('playing'); }
  }

  function stopAll(exceptId){
    audioEls.forEach(function(a){
      var id = a.getAttribute('data-audio-for');
      if(exceptId && id === exceptId) return;
      if(!a.paused){
        a.pause();
        try { a.currentTime = 0; } catch(e){}
        setState(id, false);
      }
    });
  }

  function play(id){
    var a = byId[id];
    if(!a) return;
    if(!a.paused){ a.pause(); try{ a.currentTime = 0; }catch(e){} setState(id, false); return; }
    stopAll(id);
    try { a.currentTime = 0; } catch(e){}
    var p = a.play();
    if(p && typeof p.catch === 'function'){
      p.catch(function(){ setState(id, false); });
    }
  }

  document.addEventListener('click', function(ev){
    var t = ev.target;
    if(!t) return;
    var playBtn = t.closest ? t.closest('.play-btn') : null;
    if(playBtn){
      play(playBtn.getAttribute('data-play'));
      return;
    }
    var w9 = t.closest ? t.closest('.w9-btn') : null;
    if(w9){
      var sid = w9.getAttribute('data-for');
      var verdict = w9.getAttribute('data-verdict');
      var row = w9.closest('tr');
      if(row){
        row.querySelectorAll('.w9-btn').forEach(function(b){ b.classList.remove('pass','mod'); });
        w9.classList.add(verdict === 'pass' ? 'pass' : 'mod');
      }
      return;
    }
  });

  audioEls.forEach(function(a){
    var id = a.getAttribute('data-audio-for');
    a.addEventListener('play', function(){ setState(id, true); });
    a.addEventListener('pause', function(){ if(a.currentTime === 0 || a.ended) setState(id, false); });
    a.addEventListener('ended', function(){ setState(id, false); });
    a.addEventListener('error', function(){ setState(id, false); });
  });
})();
</script>
</body>
</html>
"""


if __name__ == "__main__":
    main()
