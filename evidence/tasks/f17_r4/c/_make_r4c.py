# -*- coding: utf-8 -*-
"""F17 R4 Batch C：把 R3 器械（f17_r3_run_arm.py / f17_r3_seq.py / _launch.py）补丁为
R4C 版本（落 f17_r4/c/）。补丁本身留档，可复算。

R4C 相对 R3 的差异（器械面，零产品码）：
  run_arm：
    ① 自管桥默认口 8775 → 8776（避 8771 他支线 / 8775 R3 历史口）；HERE → f17_r4/c。
    ② SNAP_JS 扩展：lastErrText（收敛文案识别）+ pnow（页时钟锚，供仪器窗对齐）。
    ③ 新增仪器：SSE 到达计数（fetch tee，U-1 同法）/ dispatch 计数 / 动画 1Hz 采样
       （decorative running/paused）——装于每 run 一轮前，读于每轮后（含窗口过滤）。
    ④ 消融开关：--flags 参数（turnSentinel=off|clear / frameBudget... / deltaForceCommit...），
       reload 前置位 + 读回。
    ⑤ 模块在场自检：动态 import featureFlags.ts / turnConvergenceSentinel.ts（Batch B 代码
       加载证明）+ bridgeBaseURL 就绪检查（D_div/D_self 前提）。
    ⑥ 轮循环改造：收敛检测（error 态 + 收敛文案 → converge_reason D_ack/D_div/D_self/D_end）、
       CDP 逐拍时延记录（V-2 观测）、收敛/超时轮后等主进程收口（watchdog → stream finished）
       防下一轮并发混入；DOM 级断言（收敛文案在场 + .group-menu-bar .anticon-reload 重试钮）。
    ⑦ 主进程日志抽取（C6：watchdog fired/reconciled/stream finished/POST completed）
       + 桥日志 status 探针抽取（收敛时延分解用）。
  seq：
    ① HERE → f17_r4/c；USER_DATA = f17_r4c_userdata（从 f17_r3_userdata 受控复制，跳缓存大件）；
      桥 8776 + 独立 sidecar；桥日志 bridge_f17r4c.log。
    ② tag 前缀映射：XG* → 注入 + flags clear；XA* → 注入 + turnSentinel=off；
       Y* → 委派多轮 + flags clear。
  _launch：HERE → f17_r4/c。
"""
import io
import sys
from pathlib import Path

HERE = Path(r"d:\eureka_agent\test_reports\f17_r4\c")
RA = HERE / "f17_r4c_run_arm.py"
SEQ = HERE / "f17_r4c_seq.py"
LAUNCH = HERE / "_launch.py"

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")


def rep(s, old, new, count=1):
    n = s.count(old)
    assert n == count, f"anchor not found x{count} (found {n}): {old[:90]!r}"
    return s.replace(old, new)


# ============================ run_arm ============================
s = RA.read_text(encoding="utf-8")

# A1/A2/A3 路径与桥口
s = rep(s, 'OUT_DIR = Path(r"d:\\eureka_agent\\test_reports\\f17_r3")',
        'OUT_DIR = Path(r"d:\\eureka_agent\\test_reports\\f17_r4\\c")')
s = rep(s, 'BRIDGE_PORT = int(os.environ.get("F17R3_BRIDGE_PORT", "8775"))',
        'BRIDGE_PORT = int(os.environ.get("F17R4C_BRIDGE_PORT", "8776"))')
s = rep(s, 'BRIDGE_LOG = OUT_DIR / "bridge_f17r3.log"',
        'BRIDGE_LOG = OUT_DIR / "bridge_f17r4c.log"')

# A4 SNAP_JS 扩展
s = rep(s, """      lastWriting: lastBlocks.some(b => b.type === 'subagent' && b.status === 'writing'),""",
        """      lastWriting: lastBlocks.some(b => b.type === 'subagent' && b.status === 'writing'),
      lastErrText: (() => {
        if (!last || last.role !== 'assistant') return null;
        for (const b of lastBlocks) {
          if (b && b.type === 'error' && b.error && b.error.message) return String(b.error.message);
        }
        return null;
      })(),
      pnow: Math.round(performance.now() * 10) / 10,""")

# A5 新增 JS 块（插在 T4' 观测器注释前）
NEW_JS = r'''
# ---- R4C 仪器（零产品码；运行时注装）-------------------------------------------

# 仪器注装：SSE 到达计数（fetch tee，U-1 同法）+ dispatch 计数 + 动画 1Hz 采样。
INSTRUMENT_JS = r"""
(() => {
  if (window.__f17r4c && window.__f17r4c.v >= 1) return JSON.stringify({ already: true });
  const st = window.__f17r4c = {
    v: 1, t0: Math.round(performance.now() * 10) / 10,
    arr: [], disp: {}, anim: [], errs: [], hooks: {}
  };
  const dec = new TextDecoder();
  const now = () => Math.round(performance.now() * 10) / 10;
  function tapSSE(stream, tag) {
    const reader = stream.getReader();
    let buf = '';
    (async () => {
      try {
        while (true) {
          const { done, value } = await reader.read();
          if (done) break;
          buf += dec.decode(value, { stream: true });
          let idx;
          while ((idx = buf.indexOf('\n\n')) >= 0) {
            const frame = buf.slice(0, idx);
            buf = buf.slice(idx + 2);
            const lines = frame.split('\n');
            for (const ln of lines) {
              if (ln.indexOf('data:') !== 0) continue;
              const payload = ln.slice(5).trim();
              if (payload === '[DONE]') continue;
              try {
                const obj = JSON.parse(payload);
                const ct = (obj && obj.type) || 'unknown';
                let len = null;
                if (typeof obj.text === 'string') len = obj.text.length;
                st.arr.push([now(), 'sse:' + ct, len, tag]);
                if (st.arr.length > 400000) st.arr.splice(0, 200000);
              } catch (e) { st.errs.push('parse:' + String(e).slice(0, 80)); }
            }
          }
        }
      } catch (e) { st.errs.push('sseTee:' + String(e).slice(0, 120)); }
    })();
  }
  const origFetch = window.fetch.bind(window);
  window.fetch = function (input, init) {
    const url = typeof input === 'string' ? input : ((input && input.url) || '');
    if (!(url.indexOf('/v1/agents/') >= 0 && url.indexOf('/messages') >= 0)) return origFetch(input, init);
    return origFetch(input, init).then((resp) => {
      try {
        if (resp && resp.body && resp.headers &&
            (resp.headers.get('content-type') || '').indexOf('text/event-stream') >= 0) {
          const parts = resp.body.tee();
          let tag = '';
          const si = url.indexOf('/sessions/');
          if (si >= 0) tag = url.slice(si + 10, si + 22);
          tapSSE(parts[1], tag);
          return new Response(parts[0], { status: resp.status, statusText: resp.statusText, headers: resp.headers });
        }
      } catch (e) { st.errs.push('fetchWrap:' + String(e).slice(0, 120)); }
      return resp;
    });
  };
  st.hooks.sse = true;
  try {
    const origDispatch = window.store.dispatch;
    window.store.dispatch = function (action) {
      try { const t = (action && action.type) || '?'; st.disp[t] = (st.disp[t] || 0) + 1; } catch (e) {}
      return origDispatch.apply(this, arguments);
    };
    st.hooks.dispatch = true;
  } catch (e) { st.errs.push('dispatchWrap:' + String(e).slice(0, 120)); }
  const KNOWN = ['react-spinners-BeatLoader-beat', 'animation-rotate', 'antSpinMove', 'antRotate'];
  st.anim_timer = setInterval(() => {
    try {
      const anims = (typeof document.getAnimations === 'function') ? document.getAnimations() : [];
      let runK = 0, pauK = 0, runO = 0, pauO = 0;
      const names = {};
      for (const a of anims) {
        let it = null;
        try { it = a.effect && a.effect.getComputedTiming ? a.effect.getComputedTiming().iterations : null; } catch (e) {}
        const nm = a.animationName || '';
        const isDeco = (KNOWN.indexOf(nm) >= 0) || (it === Infinity);
        if (isDeco) {
          if (a.playState === 'running') runK++;
          else if (a.playState === 'paused') pauK++;
          if (nm) names[nm] = (names[nm] || 0) + 1;
        } else {
          if (a.playState === 'running') runO++;
          else if (a.playState === 'paused') pauO++;
        }
      }
      st.anim.push([Math.round(performance.now()), runK, pauK, runO, pauO, names]);
      if (st.anim.length > 20000) st.anim.splice(0, 10000);
    } catch (e) { st.errs.push('anim:' + String(e).slice(0, 100)); }
  }, 1000);
  st.hooks.anim = true;
  st.installed_at = now();
  return JSON.stringify({ ok: true, hooks: st.hooks, t: st.installed_at });
})()
"""

# 仪器读取（窗口过滤；p0/p1 = 页时钟 ms；lim = 返回 deltas 上限）。JS 内禁用其它 %。
INSTRUMENT_READ_JS = r"""
((p0, p1, lim) => {
  const st = window.__f17r4c;
  if (!st) return { __missing__: true };
  const inW = st.arr.filter((x) => x[0] >= p0 && x[0] <= p1);
  const byType = {};
  const deltas = [];
  for (const x of inW) {
    const t = x[1];
    byType[t] = (byType[t] || 0) + 1;
    if ((t === 'sse:text-delta' || t === 'sse:reasoning-delta') && deltas.length < lim) {
      deltas.push([x[0], t, x[2]]);
    }
  }
  const anim = st.anim.filter((x) => x[0] >= p0 && x[0] <= p1);
  return { disp: Object.assign({}, st.disp), arr_n: inW.length, arr_all: st.arr.length,
           byType, deltas, anim, errs: st.errs.slice(-20), t0: st.t0,
           now: Math.round(performance.now()) };
})(%d, %d, %d)
"""

# 消融开关置位（reload 前调用；跨 reload 持久）。
FLAG_SET_JS = r"""
((flags) => {
  const out = { applied: [], readback: {} };
  for (const f of flags) {
    const key = 'featureFlag.' + f.k;
    if (f.v === 'off') { localStorage.setItem(key, 'off'); out.applied.push([key, 'off']); }
    else { localStorage.removeItem(key); out.applied.push([key, 'clear']); }
  }
  for (const k of ['turnSentinel', 'frameBudgetSentinel', 'deltaForceCommit']) {
    out.readback[k] = localStorage.getItem('featureFlag.' + k);
  }
  return JSON.stringify(out);
})
"""

# 模块在场自检（Batch B 代码加载证明）+ flag 读回。
MODULE_SELFCHECK_JS = r"""
(async () => {
  const out = { ls: {} };
  try {
    out.ts = !!localStorage.getItem('featureFlag.turnSentinel');
  } catch (e) { out.lsErr = String(e).slice(0, 120); }
  for (const k of ['turnSentinel', 'frameBudgetSentinel', 'deltaForceCommit']) {
    try { out.ls[k] = localStorage.getItem('featureFlag.' + k); } catch (e) {}
  }
  try {
    const m = await import('/src/utils/featureFlags.ts');
    out.flagsModule = true;
    out.turnSentinelEnabled = m.isTurnSentinelEnabled();
    out.frameBudgetEnabled = m.isFrameBudgetSentinelEnabled();
    out.deltaForceCommitEnabled = m.isDeltaForceCommitEnabled();
  } catch (e) { out.flagsModuleErr = String(e).slice(0, 200); }
  try {
    const sm = await import('/src/services/messageStreaming/turnConvergenceSentinel.ts');
    out.sentinelModule = true;
    out.T_DIV_MS = sm.TURN_SENTINEL_CONSTANTS && sm.TURN_SENTINEL_CONSTANTS.T_DIV_MS;
    out.T_ACK_MS = sm.TURN_SENTINEL_CONSTANTS && sm.TURN_SENTINEL_CONSTANTS.T_ACK_MS;
  } catch (e) { out.sentinelModuleErr = String(e).slice(0, 200); }
  return out;
})()
"""

# bridgeBaseURL 就绪检查（D_div/D_self 前提）。
BRIDGE_URL_JS = r"""
(() => {
  try {
    const st = window.store.getState();
    return JSON.stringify({
      bridgeBaseURL: (st.runtime || {}).bridgeBaseURL || null,
      apiActualPort: st.runtime.apiServerActualPort || null
    });
  } catch (e) { return JSON.stringify({ err: String(e).slice(0, 200) }); }
})()
"""

# DOM 级收敛断言（收敛文案在场 + 重试钮在场）。
DOM_CHECKS_JS = r"""
(() => {
  try {
    const main = document.querySelector('#messages');
    const txt = main ? (main.innerText || '') : '';
    const hasConvText = /按中断结算|回合中断|回合受理超时/.test(txt);
    const retryBtns = document.querySelectorAll('.group-menu-bar .anticon-reload').length;
    return { hasConvText, retryBtns, textSample: txt.slice(-500) };
  } catch (e) { return { err: String(e).slice(0, 200) }; }
})()
"""


def count_in_log(tag, pat):
    try:
        s_ = (OUT_DIR / f"dev_{tag}.log").read_text(encoding="utf-8", errors="replace")
        return s_.count(pat)
    except OSError:
        return 0


def grep_main_log(tag):
    """C6：主进程 watchdog / 回合收口 / POST 完成时序抽取（时间戳 + 摘要）。"""
    out = {"watchdog_fired": [], "watchdog_reconciled": [], "stream_finished": [],
           "post_completed": []}
    try:
        s_ = (OUT_DIR / f"dev_{tag}.log").read_text(encoding="utf-8", errors="replace")
    except OSError:
        return out
    import re as _re
    s_ = _re.sub(r"\x1b\[[0-9;]*m", "", s_)
    for m in _re.finditer(r"^(\d{2}:\d{2}:\d{2}\.\d{3}).*?(Eureka turn watchdog fired[^\n]*)", s_, _re.M):
        out["watchdog_fired"].append([m.group(1), m.group(2)[:170]])
    for m in _re.finditer(r"^(\d{2}:\d{2}:\d{2}\.\d{3}).*?(Eureka turn watchdog reconciled[^\n]*)", s_, _re.M):
        out["watchdog_reconciled"].append([m.group(1), m.group(2)[:200]])
    for m in _re.finditer(r"^(\d{2}:\d{2}:\d{2}\.\d{3}).*?(Eureka stream finished)", s_, _re.M):
        out["stream_finished"].append(m.group(1))
    for m in _re.finditer(r"^(\d{2}:\d{2}:\d{2}\.\d{3}).*?(API request completed[^\n]*)", s_, _re.M):
        if "durationMs" in m.group(2):
            out["post_completed"].append([m.group(1), m.group(2)[:190]])
    return out


def grep_bridge_log():
    """桥日志 status 探针抽取（渲染层哨兵 5s 节拍证据；收敛时延分解）。"""
    out = []
    try:
        s_ = (OUT_DIR / "bridge_f17r4c.log").read_text(encoding="utf-8", errors="replace")
    except OSError:
        return out
    import re as _re
    for m in _re.finditer(r"(\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}),(\d{3}).*?\"GET /api/session/status HTTP/1\.1\" (\d+)", s_, _re.M):
        out.append([m.group(1) + "." + m.group(2), int(m.group(3))])
    return out


'''
s = rep(s, "# T4' 观测器（一次性注册，跨轮复用；mark 名逐轮唯一——陷阱⑬）+ T5 longtask 观测器",
        NEW_JS.lstrip("\n") + "# T4' 观测器（一次性注册，跨轮复用；mark 名逐轮唯一——陷阱⑬）+ T5 longtask 观测器")

# A6 --flags 参数
s = rep(s, '    ap.add_argument("--sub-rounds", default="",',
        '''    ap.add_argument("--flags", default="",
                    help="逗号分隔 flag 控制（turnSentinel=off|clear / deltaForceCommit=off 等）")
    ap.add_argument("--sub-rounds", default="",''')

# A7 flag 解析
s = rep(s, "    args = ap.parse_args()",
        '''    args = ap.parse_args()
    flag_specs = []
    for _part in (args.flags or "").split(","):
        _part = _part.strip()
        if _part and "=" in _part:
            _k, _v = _part.split("=", 1)
            flag_specs.append({"k": _k.strip(), "v": _v.strip()})''')

# A8 reload 前置 flag
s = rep(s, '''        # ---- reload 开窗（longTaskCount 归零；记 t_reload）----''',
        '''        # ---- R4C：消融/清位开关（reload 前；localStorage 跨 reload 持久）----
        if flag_specs:
            fr = await cdp.ev(FLAG_SET_JS + f"({json.dumps(flag_specs)})")
            try:
                rec["flags_set"] = json.loads(fr) if isinstance(fr, str) else {"raw": fr}
            except ValueError:
                rec["flags_set"] = {"raw": fr}
        else:
            rec["flags_set"] = {"skipped": True}

        # ---- reload 开窗（longTaskCount 归零；记 t_reload）----''')

# A9 仪器注装 + 自检（Tracing 前）
s = rep(s, "        # ---- ① Tracing 通道（e1 连接；独立于基座 Cdp）+ ② 刷新率标定 + ⑰ 窗口健康 ----",
        '''        # ---- R4C：仪器注装（SSE 到达/dispatch/动画）+ 模块在场自检 + bridgeBaseURL 就绪 ----
        inst_r = await cdp.ev(INSTRUMENT_JS)
        try:
            rec["instrument_install"] = json.loads(inst_r) if isinstance(inst_r, str) else {"raw": inst_r}
        except ValueError:
            rec["instrument_install"] = {"raw": inst_r}
        sc = await cdp.ev(MODULE_SELFCHECK_JS, timeout=60)
        rec["module_selfcheck"] = sc if isinstance(sc, dict) else {"raw": sc}
        rec["asserts"]["batch_b_code_loaded"] = bool(
            isinstance(sc, dict) and sc.get("sentinelModule") and sc.get("T_DIV_MS") == 15000)
        if not rec["asserts"]["batch_b_code_loaded"]:
            rec["anomalies"].append(f"Batch B 代码在场自检未过：{str(sc)[:200]}")
        br = await cdp.ev(BRIDGE_URL_JS)
        try:
            rec["bridge_url_state"] = json.loads(br) if isinstance(br, str) else {"raw": br}
        except ValueError:
            rec["bridge_url_state"] = {"raw": br}
        _bbu = (rec["bridge_url_state"] or {}).get("bridgeBaseURL")
        rec["asserts"]["bridge_base_url_ok"] = bool(_bbu and str(_bbu).find(f":{BRIDGE_PORT}") >= 0)
        if not rec["asserts"]["bridge_base_url_ok"]:
            rec["anomalies"].append(f"bridgeBaseURL 未就绪/非本桥：{rec['bridge_url_state']}（D_div/D_self 不启用）")

        # ---- ① Tracing 通道（e1 连接；独立于基座 Cdp）+ ② 刷新率标定 + ⑰ 窗口健康 ----''')

# A11 轮内 inst0（trace_start 前）
s = rep(s, "                q, kept, counters, collector = await trace_start(tcdp)",
        '''                try:
                    inst0 = await cdp.ev(INSTRUMENT_READ_JS % (-1, -1, 1))
                except Exception:  # noqa: BLE001
                    inst0 = None
                q, kept, counters, collector = await trace_start(tcdp)''')

# A10 轮循环改造（从 t_fb 到 GAP_S）
start_anchor = "                t_fb = t_done = None\n"
end_anchor = "                await asyncio.sleep(GAP_S)\n"
i0 = s.find(start_anchor)
assert i0 >= 0, "loop start anchor missing"
i1 = s.find(end_anchor, i0)
assert i1 >= 0, "loop end anchor missing"
i1 += len(end_anchor)
NEW_LOOP = '''                t_fb = t_done = t_converge = None
                converge_reason = None
                polls = 0
                sub_seen = False
                reply_len = None
                snap_hist = []
                cdp_poll_log = []
                while time.time() - t_submit < ROUND_TIMEOUT_S:
                    await asyncio.sleep(POLL_S)
                    _pc0 = time.time()
                    try:
                        s = await cdp.ev(SNAP_JS)
                        _pcd = time.time() - _pc0
                        if _pcd > 1.0:
                            cdp_poll_log.append([round(_pc0 - t_submit, 2), round(_pcd, 2)])
                    except Exception as _pe:  # noqa: BLE001
                        # V-2 观测：CDP 层异常记录不炸轮（负时延 = 异常）
                        cdp_poll_log.append([round(_pc0 - t_submit, 2), -1.0, type(_pe).__name__])
                        s = {"__err__": f"cdp:{type(_pe).__name__}"}
                    polls += 1
                    if isinstance(s, dict) and "__err__" not in s:
                        snap_hist.append({
                            "t": round(time.time() - t_submit, 2),
                            "n": s.get("n"), "st": s.get("lastStatus"),
                            "ld": s.get("loading"), "wr": s.get("lastWriting"),
                            "sb": s.get("subBlocks"), "pn": s.get("pnow"),
                            "err": (s.get("lastErrText") or "")[:160]})
                    if not isinstance(s, dict) or "__err__" in s:
                        continue
                    if s.get("subBlocks", 0) > sub0:
                        sub_seen = True
                    if t_fb is None and s.get("n", 0) >= n0 + 2 and s.get("lastRole") == "assistant":
                        t_fb = time.time()
                    if s.get("lastReplyLen") is not None:
                        reply_len = s.get("lastReplyLen")
                    if (t_fb is not None and s.get("n", 0) >= n0 + 2
                            and s.get("lastRole") == "assistant"
                            and s.get("lastStatus") == "success"
                            and not s.get("loading") and not s.get("lastWriting")):
                        t_done = time.time()
                        break
                    if s.get("lastStatus") == "error":
                        _txt = s.get("lastErrText") or ""
                        t_converge = time.time()
                        if "受理超时" in _txt:
                            converge_reason = "D_ack"
                        elif "内核已收口" in _txt:
                            converge_reason = "D_div"
                        elif "通道重连后" in _txt:
                            converge_reason = "D_self"
                        elif "响应流已结束" in _txt:
                            converge_reason = "D_end"
                        else:
                            converge_reason = "UNKNOWN:" + _txt[:120]
                        break
                await asyncio.sleep(2.0)  # 尾帧冲刷
                lt = await cdp.ev(LT_READ_JS + f"({json.dumps(fire_mark)})")
                tr_meta = await trace_end(tcdp, q, kept, counters, collector, f"r{i}")
                if tr_meta.get("tracingComplete_timeout"):
                    rec["anomalies"].append(
                        f"r{i}: tracingComplete {TRACE_COMPLETE_TIMEOUT_S}s 超时——降级保全已收事件 "
                        f"(kept={tr_meta['kept_events']})，该轮送显判读置信降级")
                present = analyze_round_trace(kept, fire_mark, mut_mark, budget,
                                              tr_meta["kept_events"] + tr_meta["other_events_total"])
                # R4C：仪器读取（本轮窗：fire_pnow → 末拍 pnow）+ DOM 断言
                fire_pnow = (lt or {}).get("fire_pnow")
                pnow_end = None
                for h in reversed(snap_hist):
                    if h.get("pn"):
                        pnow_end = h["pn"]
                        break
                try:
                    if fire_pnow is not None:
                        inst1 = await cdp.ev(INSTRUMENT_READ_JS % (
                            int(fire_pnow - 500),
                            int((pnow_end or (fire_pnow + ROUND_TIMEOUT_S * 1000)) + 1500), 12000))
                    else:
                        inst1 = {"__no_fire_pnow__": True}
                except Exception as _ie:  # noqa: BLE001
                    inst1 = {"__err__": str(_ie)[:200]}
                try:
                    dom = await cdp.ev(DOM_CHECKS_JS)
                except Exception as _de:  # noqa: BLE001
                    dom = {"__err__": str(_de)[:200]}
                disp_diff = {}
                if isinstance(inst0, dict) and isinstance(inst1, dict):
                    _d0 = inst0.get("disp") or {}
                    _d1 = inst1.get("disp") or {}
                    for _k in set(_d0) | set(_d1):
                        disp_diff[_k] = (_d1.get(_k) or 0) - (_d0.get(_k) or 0)
                r_rec.update({
                    "t_first_byte_s": round(t_fb - t_submit, 2) if t_fb else None,
                    "t_done_s": round(t_done - t_submit, 2) if t_done else None,
                    "t_converge_s": round(t_converge - t_submit, 2) if t_converge else None,
                    "converge_reason": converge_reason,
                    "converged": bool(t_converge),
                    "wall_s": round(time.time() - t_submit, 1),
                    "polls": polls, "sub_seen": sub_seen,
                    "timeout": t_done is None and t_converge is None,
                    "reply_len": reply_len,                       # T5 修
                    "lt": {                                      # T5 修 + T1 850ms 旁证线
                        "round_count": len(lt.get("round") or []),
                        "round_sum_ms": round(sum(x[1] for x in (lt.get("round") or [])), 1),
                        "round_max_ms": round(max([x[1] for x in (lt.get("round") or [])], default=0), 1),
                        "fire_pnow": (lt or {}).get("fire_pnow"),
                        "mut_marked_in_page": ((lt or {}).get("mutState") or {}).get("mutated"),
                    },
                    "present": present,
                    "trace_meta": tr_meta,
                    "snap_hist": snap_hist,   # R3：K-d 检出器在线口径数据源
                    "cdp_poll_log": cdp_poll_log,
                    "instrument": {
                        "byType": (inst1 or {}).get("byType"),
                        "deltas": (inst1 or {}).get("deltas"),
                        "anim": (inst1 or {}).get("anim"),
                        "disp_diff": disp_diff,
                        "errs": (inst1 or {}).get("errs"),
                    } if isinstance(inst1, dict) else {"raw": inst1},
                    "dom_checks": dom,
                    "end_snap": {k: s.get(k) for k in
                                 ("n", "lastRole", "lastStatus", "subBlocks", "subWriting", "loading")},
                })
                rec["rounds"].append(r_rec)
                beat(rec, "round-done", i=i, t_done_s=r_rec.get("t_done_s"),
                     converge=r_rec.get("converge_reason"),
                     frames=(present or {}).get("frames_n"))
                # R4C：异常收口轮（收敛/超时）——等主进程回合收口（watchdog → stream finished）
                # 防与下一轮并发混入；C6 证据同点采集。
                if r_rec.get("converged") or r_rec.get("timeout"):
                    _fc0 = count_in_log(tag, "Eureka stream finished")
                    _w0 = time.time()
                    while time.time() - _w0 < 240:
                        if count_in_log(tag, "Eureka stream finished") > _fc0:
                            break
                        await asyncio.sleep(3)
                    r_rec["t_stream_close_wait_s"] = round(time.time() - _w0, 1)
                s_nr = await cdp.ev(SNAP_JS)
                n0 = (s_nr or {}).get("n") or n0
                pdir, rp_ = await export_pack(cdp, OUT_DIR / f"pack_{tag}_r{i}")
                rec["packs"][f"r{i}"] = {"longTaskCount": rp_.get("longTaskCount"),
                                         "max": rp_.get("longTaskMaxMs"), "p50": rp_.get("elDelayP50Ms"),
                                         "p99": rp_.get("elDelayP99Ms")}
                if t_done is None and t_converge is None:
                    rec["anomalies"].append(f"r{i}: 轮超时（writing 悬挂或流未闭合）end_snap={r_rec['end_snap']}")
                await asyncio.sleep(GAP_S)
'''
s = s[:i0] + NEW_LOOP + s[i1:]

# A12 主进程日志 / 桥探针抽取
s = rep(s, '''    rec["finished_at"] = datetime.now().isoformat(timespec="seconds")
    out_json.write_text''',
        '''    rec["main_log"] = grep_main_log(tag)
    rec["bridge_status_probes"] = grep_bridge_log()
    rec["finished_at"] = datetime.now().isoformat(timespec="seconds")
    out_json.write_text''')

# 摘要行补充 converge
s = rep(s, '"sub": r.get("sub_seen")} for r in rec["rounds"]],',
        '"sub": r.get("sub_seen"), "conv": r.get("converge_reason"), "conv_s": r.get("t_converge_s")} for r in rec["rounds"]],')

# docstring 抬头补一句
s = rep(s, '"""F17 R3 对抗注入活测驱动器（零产品代码改动；探针只落 test_reports/f17_r3/）。',
        '"""F17 R4 Batch C 对抗注入活测驱动器（R3 基座 + 收敛/仪器/消融扩展；探针只落 test_reports/f17_r4/c/）。')

RA.write_text(s, encoding="utf-8")
print("run_arm patched OK;", len(s.splitlines()), "lines")

# ============================ seq ============================
q = SEQ.read_text(encoding="utf-8")
q = rep(q, 'HERE = Path(r"d:\\eureka_agent\\test_reports\\f17_r3")',
        'HERE = Path(r"d:\\eureka_agent\\test_reports\\f17_r4\\c")')
q = rep(q, 'USER_DATA = Path(r"d:\\eureka_agent\\test_reports\\f17_r3_userdata")',
        'USER_DATA = Path(r"d:\\eureka_agent\\test_reports\\f17_r4c_userdata")')
q = rep(q, 'SEED_SRC = Path(r"d:\\eureka_agent\\test_reports\\f17_userdata")',
        'SEED_SRC = Path(r"d:\\eureka_agent\\test_reports\\f17_r3_userdata")')
q = rep(q, 'BRIDGE_PORT = 8775', 'BRIDGE_PORT = 8776')
q = rep(q, 'BRIDGE_LOG_PLACEHOLDER', 'BRIDGE_LOG_PLACEHOLDER') if 'BRIDGE_LOG_PLACEHOLDER' in q else q
q = rep(q, 'logf = open(HERE / "bridge_f17r3.log", "ab")', 'logf = open(HERE / "bridge_f17r4c.log", "ab")')
q = rep(q, '(HERE / "bridge_f17r3.pid").write_text(str(_bridge_proc.pid), encoding="utf-8")',
        '(HERE / "bridge_f17r4c.pid").write_text(str(_bridge_proc.pid), encoding="utf-8")')
# 种子复制：跳缓存大件
q = rep(q, 'shutil.copytree(SEED_SRC, USER_DATA, ignore=shutil.ignore_patterns("logs", "__pycache__"))',
        'shutil.copytree(SEED_SRC, USER_DATA, ignore=shutil.ignore_patterns(\n        "logs", "__pycache__", "Cache", "Code Cache", "GPUCache", "Crashpad",\n        "DawnGraphiteCache", "DawnWebGPUCache", "GrShaderCache", "ShaderCache", "Partitions"))')
# tag 前缀映射（XG/XA/Y）
q = rep(q, '''            extra = []
            if tag.upper().startswith("X"):
                extra = ["--inject-round", "4", "--kill-delay-s", "6.0", "--down-s", "30.0"]
            elif tag.upper().startswith("Y"):
                extra = ["--sub-rounds", "3,4,5"]''',
        '''            extra = []
            _u = tag.upper()
            if _u.startswith("X"):
                extra = ["--inject-round", "4", "--kill-delay-s", "6.0", "--down-s", "30.0"]
                extra += ["--flags", "turnSentinel=off"] if _u.startswith("XA") else \
                         ["--flags", "turnSentinel=clear"]
            elif _u.startswith("Y"):
                extra = ["--sub-rounds", "3,4,5"]
                extra += ["--flags", "deltaForceCommit=off"] if _u.endswith("OFF") else \
                         ["--flags", "turnSentinel=clear,frameBudgetSentinel=clear,deltaForceCommit=clear"]''')
# run_arm 调用文件名
q = rep(q, '[PY, str(HERE / "f17_r3_run_arm.py"), "--arm", arm, "--run", run_no, "--tag", tag]',
        '[PY, str(HERE / "f17_r4c_run_arm.py"), "--arm", arm, "--run", run_no, "--tag", tag]')
SEQ.write_text(q, encoding="utf-8")
print("seq patched OK;", len(q.splitlines()), "lines")

# ============================ launch ============================
l = LAUNCH.read_text(encoding="utf-8")
l = rep(l, 'HERE = Path(r"d:\\eureka_agent\\test_reports\\f17_r3")',
        'HERE = Path(r"d:\\eureka_agent\\test_reports\\f17_r4\\c")')
l = rep(l, 'str(HERE / "f17_r3_seq.py")', 'str(HERE / "f17_r4c_seq.py")')
LAUNCH.write_text(l, encoding="utf-8")
print("launch patched OK")
