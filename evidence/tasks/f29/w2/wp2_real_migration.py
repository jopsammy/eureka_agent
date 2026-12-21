# -*- coding: utf-8 -*-
"""f29 WP2 · 真实迁移回合脚本（准备态；默认 dry-run，本轮不执行）。

链路（state machine）：
    preflight -> open-dialog -> select-pairs -> confirm -> inject-migration-prompt
      -> wait-turn -> reconcile -> verdict

诚实边界：
  * 迁移执行发生在**夹具根**（默认 `test_reports/f29/w2/fixture/root`）内，不动工程根
    `D:\\eureka_agent` 的 `.eureka/**`；同时用只读指纹守护真实 `.trae/**`/`.opencode/**`
    与真实 `.eureka` 的非会话子集。
  * 本脚本不拉 dev、不重启共享核/桥、不触 23333（人类 Cherry）；执行前须先有本支线
    offset 实例（§4.15）并确认共享桥稳定窗口。
  * 默认 dry-run：只做只读前置探测（HTTP GET / netstat / 只读 CDP eval），不点 UI、不注入、
    不落任何迁移产物。`--execute` 才真正跑迁移回合（本轮禁跑）。
  * 失败路径三值：拒绝（refusal）与超时（timeout）都必须可判，不得伪装成绿。

用法：
    # 默认 dry-run（只读前置探测 + 输出计划）
    python test_reports/f29/w2/wp2_real_migration.py --offset 22

    # 红先证（离线判据自检；不联网）
    python test_reports/f29/w2/wp2_real_migration.py --red-first

    # 真实回合（本轮不跑；等共享桥 8770 稳定窗口 + provider 可用）
    python test_reports/f29/w2/wp2_real_migration.py --execute --offset 22 \
        --root test_reports/f29/w2/fixture/root --deadline 300

    # 失败路径用例（期望拒绝；零落盘）
    python test_reports/f29/w2/wp2_real_migration.py --execute --offset 22 \
        --root test_reports/f29/w2/fixture/root --expect-failure refuse

    # 令牌用例（授权 specs/config/documents 写面；仅在夹具根内）
    python test_reports/f29/w2/wp2_real_migration.py --execute --offset 22 \
        --root test_reports/f29/w2/fixture/root --token

纪律：
  * 一切子进程带无窗旗标（`creationflags=0x08000000`）。
  * 无无界循环：每步 deadline + 迭代上限；单案 deadline 硬上限 300s。
  * 器械自检：报红/绿前记录 CDP target / timeOrigin / DOM 命中数 / 注入回读 / 会话 id；
    任一不成立 -> 结论 `当前不可判定`，不报产品红绿。
"""

import argparse
import asyncio
import datetime
import hashlib
import io
import json
import os
import re
import shutil
import subprocess
import sys
import time
import urllib.error
import urllib.request

try:  # dry-run / red-first 不依赖 websockets
    import websockets  # type: ignore
except Exception:  # pragma: no cover
    websockets = None

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
OUTDIR = os.path.join(REPO, "test_reports", "f29", "w2")
DEFAULT_ROOT = os.path.join(OUTDIR, "fixture", "root")
SCANNER = os.path.join(REPO, ".opencode", "skills", "trae-to-opencode-migration", "scripts", "port_check.py")
REAL_TRAE = os.path.join(REPO, ".trae")
REAL_OPENCODE = os.path.join(REPO, ".opencode")
REAL_EUREKA_SUBSETS = ("config", "skills", "specs", "documents", "agents", "rules")
EUREKA_RUNTIME_FILES = ("sessions.index.jsonl",)
# D-WP2-7：RC-09 指纹只覆盖「迁移可信写入域」。
# `.trae/specs` / `.trae/documents` 是他支线常态化写面（f25/f27/f34/模块12/f37），
# 对它们取指纹 = 多开并行下系统性假红；迁移本 skill 对该两目录只读、且不写。
REAL_TRAE_GUARD = ("rules", "skills", "agents")
REAL_TRAE_EXCLUDED = (".trae/specs/**", ".trae/documents/**")

PAIRS = ("rules", "skills", "agents", "specs", "config", "documents")
NO_WRITE_PAIRS = ("rules", "agents")              # skill B2/Z3/Z4：只读对照
TOKEN_PAIRS = ("specs", "config", "documents")    # skill C5：缺令牌只登记
MAX_DEADLINE_S = 300
NO_WINDOW = 0x08000000 if os.name == "nt" else 0

# D-WP2-6：冷启动 store 未水合（providers=[] / activeAgentId=null）时不得直接判前置红。
AGENT_READY_WAIT_S = 60.0
AGENT_READY_INTERVAL_S = 3.0

# B8（D-WP2-9）：机读 extra_attributed 的授权语义词表。
AUTHORIZATION_HINTS = ("authoriz", "approv", "grant", "token", "explicit", "select",
                       "令牌", "授权", "选择", "批准", "human")

RESIDUE_TOKENS = ("AskUserQuestion", "TodoWrite", "SearchCodebase", "NotifyUser",
                  "parallel-sub-agent", "general_purpose_task")


# ---------------------------------------------------------------------------
# 通用工具
# ---------------------------------------------------------------------------

def now_iso():
    return datetime.datetime.now().isoformat(timespec="seconds")


def write_json(name, data):
    path = os.path.join(OUTDIR, name)
    os.makedirs(OUTDIR, exist_ok=True)
    with io.open(path, "w", encoding="utf-8") as fh:
        json.dump(data, fh, ensure_ascii=False, indent=2)
    print("WROTE", path)
    return path


def run(cmd, timeout=20):
    return subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace",
                          timeout=timeout, creationflags=NO_WINDOW)


def http_json(url, timeout=8):
    """只读 GET -> (status, obj, error)。"""
    try:
        req = urllib.request.Request(url, headers={"Accept": "application/json"})
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            raw = resp.read().decode("utf-8", "replace")
            try:
                return resp.status, json.loads(raw), None
            except ValueError:
                return resp.status, raw, None
    except urllib.error.HTTPError as exc:
        return exc.code, None, "HTTPError:%s" % exc.code
    except Exception as exc:  # noqa: BLE001
        return None, None, "%s:%s" % (type(exc).__name__, exc)


def listeners(port):
    """返回监听该端口的 PID 集合（IPv4/IPv6 双栈去重，不做 -First 1）。"""
    try:
        out = run(["netstat", "-ano", "-p", "TCP"], timeout=20).stdout
    except Exception:  # noqa: BLE001
        return []
    owners = set()
    for line in out.splitlines():
        parts = line.split()
        if len(parts) >= 5 and parts[0] == "TCP" and parts[3] == "LISTENING":
            if parts[1].rsplit(":", 1)[-1] == str(port):
                try:
                    owners.add(int(parts[4]))
                except ValueError:
                    pass
    return sorted(owners)


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def tree_fingerprint(root, deadline_ts=None):
    """逐文件 SHA256 指纹（A1 口径）。deadline 内未完 -> complete=False（不得当等价）。"""
    if not os.path.isdir(root):
        return {"exists": False, "complete": True, "file_count": 0, "total_bytes": 0, "sha256": None}
    digest = hashlib.sha256()
    count = 0
    total = 0
    for base, dirs, names in os.walk(root):
        dirs.sort()
        for name in sorted(names):
            if deadline_ts is not None and time.time() > deadline_ts:
                return {"exists": True, "complete": False, "file_count": count, "total_bytes": total,
                        "sha256": None}
            full = os.path.join(base, name)
            rel = os.path.relpath(full, root).replace("\\", "/")
            try:
                data_hash = sha256_file(full)
                size = os.path.getsize(full)
            except OSError:
                continue
            count += 1
            total += size
            digest.update(rel.encode("utf-8"))
            digest.update(b"\0")
            digest.update(data_hash.encode("ascii"))
    return {"exists": True, "complete": True, "file_count": count, "total_bytes": total,
            "sha256": digest.hexdigest()}


def files_under(root):
    out = {}
    if not os.path.isdir(root):
        return out
    for base, dirs, names in os.walk(root):
        dirs.sort()
        for name in sorted(names):
            full = os.path.join(base, name)
            rel = os.path.relpath(full, root).replace("\\", "/")
            try:
                out[rel] = sha256_file(full)
            except OSError:
                out[rel] = "ERR"
    return out


def diff_files(before, after):
    added = sorted(set(after) - set(before))
    removed = sorted(set(before) - set(after))
    changed = sorted(k for k in (set(before) & set(after)) if before[k] != after[k])
    return {"added": added, "removed": removed, "changed": changed}


# --- D-WP2-6/7/8 器械纯函数（可离线做红先证） ------------------------------

def agent_ready_state(state):
    """D-WP2-6：冷启动就绪判据 = providers 可用且 activeAgentId 非空。"""
    st = state or {}
    usable = [p for p in (st.get("providers") or [])
              if p.get("enabled") and p.get("hasKey") and p.get("models")]
    return bool(usable) and bool(st.get("activeAgentId"))


def reset_mode(flag_reset):
    """D-WP2-8：--execute 每案强制 reset；显式 --reset 记 explicit，缺省记 auto。"""
    return "explicit" if flag_reset else "auto"


def _fp_complete(fp):
    return bool(isinstance(fp, dict) and fp.get("complete"))


def real_fingerprints(budget):
    """D-WP2-7：真实工程只读指纹（收窄域）。"""
    return {
        "opencode": tree_fingerprint(REAL_OPENCODE, budget.until(90)),
        "trae": {name: tree_fingerprint(os.path.join(REAL_TRAE, name), budget.until(45))
                 for name in REAL_TRAE_GUARD},
        "eureka": {name: tree_fingerprint(os.path.join(REPO, ".eureka", name), budget.until(45))
                   for name in REAL_EUREKA_SUBSETS},
    }


def real_complete_of(doc):
    if not isinstance(doc, dict):
        return False
    trae = doc.get("trae") or {}
    eureka = doc.get("eureka") or {}
    return (_fp_complete(doc.get("opencode"))
            and bool(trae) and all(_fp_complete(v) for v in trae.values())
            and bool(eureka) and all(_fp_complete(v) for v in eureka.values()))


def real_source_equal(before, after):
    """D-WP2-7：源侧等价 = 收窄域（.trae/{rules,skills,agents}）+ .opencode 全树。"""
    if not isinstance(before, dict) or not isinstance(after, dict):
        return False
    return (before.get("trae") == after.get("trae")
            and before.get("opencode") == after.get("opencode"))


def norm(text):
    return re.sub(r"\s+", "", text or "")


class Budget:
    def __init__(self, seconds):
        self.end = time.time() + float(seconds)

    def left(self):
        return max(0.0, self.end - time.time())

    def until(self, cap, reserve=0.0):
        return time.time() + max(1.0, min(float(cap), self.left() - float(reserve)))


# ---------------------------------------------------------------------------
# 夹具（只在夹具根内；与真实工程根隔离）
# ---------------------------------------------------------------------------

def fixture_files(source):
    """源侧文件名按源区分，避免两源同名在目标侧撞名（skills/config/specs/documents）。"""
    tag = "trae" if source == "trae" else "opencode"
    return {
        "rules": {"rules-0.md": "# %s demo rules\n\n<!-- fixture -->\n" % tag},
        "skills": {
            "%s-skill/SKILL.md" % tag: (
                "---\nname: %s-skill\ndescription: \"fixture skill for f29 WP2 real migration turn (%s)\"\n---\n\n"
                "# %s-skill\n\nFixture body. Read references/notes.md before acting.\n" % (tag, tag, tag)
            ),
            "%s-skill/references/notes.md" % tag: "# notes\n\n%s fixture reference\n" % tag,
        },
        "agents": {"agents.md": "# %s demo agents\n" % tag},
        "specs": {"%s-spec/spec.md" % tag: "# %s demo spec\n" % tag,
                  "%s-spec/tasks.md" % tag: "- [ ] task (%s)\n" % tag},
        "config": {"%s-settings.json" % tag: "{\"fixture\": \"%s\"}\n" % tag},
        "documents": {"%s-change.md" % tag: "# %s demo change\n" % tag},
    }


def prepare_fixture(root):
    """重建夹具：`.trae/<pair>` + `.opencode/<pair>`，不预置 `.eureka` 产品内容。"""
    root = os.path.abspath(root)
    if os.path.isdir(root):
        shutil.rmtree(root)
    for source in ("trae", "opencode"):
        for pair, files in fixture_files(source).items():
            base = os.path.join(root, ".%s" % source, pair)
            for rel, content in files.items():
                full = os.path.join(base, rel.replace("/", os.sep))
                os.makedirs(os.path.dirname(full), exist_ok=True)
                with io.open(full, "w", encoding="utf-8", newline="\n") as fh:
                    fh.write(content)
    return root


def fixture_sources(root):
    return {
        "trae": os.path.join(root, ".trae"),
        "opencode": os.path.join(root, ".opencode"),
    }


# ---------------------------------------------------------------------------
# CDP
# ---------------------------------------------------------------------------

class Cdp:
    def __init__(self, ws):
        self.ws = ws
        self.mid = 0

    async def call(self, method, params=None):
        self.mid += 1
        mid = self.mid
        await self.ws.send(json.dumps({"id": mid, "method": method, "params": params or {}}))
        while True:
            msg = json.loads(await self.ws.recv())
            if msg.get("id") == mid:
                if "error" in msg:
                    raise RuntimeError("CDP %s error: %s" % (method, msg["error"]))
                return msg["result"]

    async def ev(self, expr):
        res = await self.call("Runtime.evaluate",
                              {"expression": expr, "awaitPromise": True, "returnByValue": True})
        if "exceptionDetails" in res:
            raise RuntimeError("CDP eval exception: %s" % json.dumps(
                res["exceptionDetails"], ensure_ascii=False)[:600])
        return res["result"].get("value")

    async def wait(self, expr, deadline_ts, interval=0.25):
        while time.time() < deadline_ts:
            if await self.ev(expr):
                return True
            await asyncio.sleep(interval)
        return False


DOM_SURVEY = r"""(function(){
  var w = document.querySelector('[data-eureka-migration-written]');
  var st = null;
  try {
    var s = window.store.getState();
    st = {
      activeAgentId: s.agents ? s.agents.activeAgentId : null,
      agentIds: ((s.agents && s.agents.agents) || []).map(function(a){return a.id;}),
      providers: ((s.llm && s.llm.providers) || []).map(function(p){
        return {id:p.id, enabled:!!p.enabled, hasKey:!!(p.apiKey && String(p.apiKey).length > 0),
                models:(p.models||[]).length};
      }),
      defaultModel: s.llm ? s.llm.defaultModel : null
    };
  } catch (e) { st = null; }
  return JSON.stringify({
    href: location.href,
    timeOrigin: performance.timeOrigin,
    readyState: document.readyState,
    rootInput: document.querySelectorAll('[data-eureka-config-root-input]').length,
    dialog: document.querySelectorAll('[data-eureka-migration-dialog]').length,
    pairs: document.querySelectorAll('[data-migration-pair]').length,
    checked: Array.prototype.map.call(
      Array.prototype.filter.call(document.querySelectorAll('[data-migration-pair]'),
        function(x){return x.checked;}),
      function(x){return x.getAttribute('data-migration-pair');}),
    confirm: document.querySelectorAll('[data-migration-confirm]').length,
    cancel: document.querySelectorAll('[data-migration-cancel]').length,
    confirmDisabled: (document.querySelector('[data-migration-confirm]')||{}).disabled,
    summary: (document.querySelector('[data-migration-selection-summary]')||{}).textContent || null,
    written: w ? w.getAttribute('data-eureka-migration-written') : null,
    textarea: document.querySelectorAll('.inputbar textarea').length,
    textareaValue: (document.querySelector('.inputbar textarea')||{}).value || null,
    agentState: st
  });
})()"""

AGENT_SURVEY = r"""(async function(){
  try {
    var s = window.store.getState();
    var chat = (s.runtime || {}).chat || {};
    var ss = (s.settings || {}).apiServer || {};
    var port = (s.runtime || {}).apiServerActualPort || 23333;
    var out = {activeAgentId: chat.activeAgentId || null, agentIds: [], names: {}};
    try {
      var r = await fetch('http://127.0.0.1:' + port + '/v1/agents?sortBy=sort_order&orderBy=asc',
                          {headers: {Authorization: 'Bearer ' + (ss.apiKey || '')}});
      var j = await r.json();
      var list = j.data || j;
      out.agentIds = list.map(function(a){ return a.id; });
      list.forEach(function(a){ out.names[a.id] = a.name; });
      out.listStatus = r.status;
    } catch (e) { out.listError = String(e); }
    return JSON.stringify(out);
  } catch (e) { return 'ERR:' + e; }
})()"""

SET_INPUT = r"""(function(sel, v){
  var el = document.querySelector(sel);
  if (!el) return JSON.stringify({ok:false, reason:'no-el'});
  var proto = (el.tagName === 'TEXTAREA') ? window.HTMLTextAreaElement.prototype
                                          : window.HTMLInputElement.prototype;
  var desc = Object.getOwnPropertyDescriptor(proto, 'value');
  desc.set.call(el, v);
  el.dispatchEvent(new Event('input', {bubbles:true}));
  return JSON.stringify({ok:true, tag:el.tagName, value:el.value, valueLen:(el.value||'').length});
})(%s, %s)"""

FOCUS_TEXTAREA = r"""(function(){
  var ta = document.querySelector('.inputbar textarea');
  if (!ta) return 'NO_TEXTAREA';
  ta.focus();
  try { ta.setSelectionRange(ta.value.length, ta.value.length); } catch (e) {}
  return document.activeElement === ta ? 'FOCUSED' : ('NOT_FOCUSED:' + (document.activeElement||{}).tagName);
})()"""


def cdp_pages(cdp_port):
    status, data, err = http_json("http://127.0.0.1:%d/json" % cdp_port, timeout=6)
    if status != 200 or not isinstance(data, list):
        return [], err or "no-targets"
    return data, None


def pick_page(pages, vite_port):
    for t in pages:
        if t.get("type") == "page" and ("127.0.0.1:%d" % vite_port in (t.get("url") or "")):
            return t
    return None


# ---------------------------------------------------------------------------
# 前置检查（只读）
# ---------------------------------------------------------------------------

def resolve_kernel_port(requested):
    """核口以运行期事实为准：显式参数 > lease > canonical 4096。"""
    lease = os.path.join(REPO, "modules", "模块0_核适配层", "data", "logs", "kernel_instance.json")
    candidates = []
    if requested:
        candidates.append((int(requested), "arg"))
    try:
        with io.open(lease, encoding="utf-8") as fh:
            doc = json.load(fh)
        port = doc.get("port") or doc.get("kernelPort")
        if port:
            candidates.append((int(port), "lease"))
    except Exception:  # noqa: BLE001
        pass
    candidates.append((4096, "canonical"))
    seen = set()
    for port, source in candidates:
        if port in seen:
            continue
        seen.add(port)
        status, _, _ = http_json("http://127.0.0.1:%d/api/health" % port, timeout=4)
        if status == 200:
            return port, source
    return candidates[0][0], "unresolved"


def preflight(args, budget):
    checks = {}

    b_status, b_doc, b_err = http_json("http://127.0.0.1:%d/healthz" % args.bridge_port, timeout=6)
    b_ok = b_status == 200 and isinstance(b_doc, dict)
    checks["bridge"] = {
        "ok": b_ok, "detail": "status=%s err=%s" % (b_status, b_err),
        "kernelChannel": (b_doc or {}).get("kernelChannel") if isinstance(b_doc, dict) else None,
        "pid": (b_doc or {}).get("pid") if isinstance(b_doc, dict) else None,
    }

    kernel_port, kernel_source = resolve_kernel_port(args.kernel_port)
    k_status, k_doc, k_err = http_json("http://127.0.0.1:%d/api/health" % kernel_port, timeout=6)
    kernel_ok = k_status == 200
    if not kernel_ok:
        k2_status, _, k2_err = http_json("http://127.0.0.1:%d/config" % kernel_port, timeout=6)
        kernel_ok = k2_status == 200
        k_err = "%s | /config:%s" % (k_err, k2_err)
    checks["kernel"] = {"ok": kernel_ok, "port": kernel_port, "source": kernel_source,
                        "detail": "status=%s err=%s" % (k_status, k_err)}

    pages, cdp_err = cdp_pages(args.cdp_port)
    page = pick_page(pages, args.vite_port)
    checks["cdp"] = {"ok": bool(page), "port": args.cdp_port,
                     "target": (page or {}).get("url"), "detail": cdp_err or "ok"}

    vite_owners = listeners(args.vite_port)
    api_owners = listeners(args.api_port)
    cdp_owners = listeners(args.cdp_port)
    baseline_guard = (args.vite_port != 5173 and args.api_port != 23333 and args.cdp_port != 9333)
    checks["offset"] = {
        "ok": bool(vite_owners) and bool(cdp_owners) and baseline_guard,
        "offset": args.offset, "vite": args.vite_port, "cdp": args.cdp_port, "api": args.api_port,
        "owners": {"vite": vite_owners, "cdp": cdp_owners, "api": api_owners},
        "baseline_guard": baseline_guard,
        "detail": "" if baseline_guard else "baseline/human ports forbidden (5173/9333/23333)",
    }

    provider = {"ok": False, "detail": "no agentState (CDP target missing)", "waited_s": 0.0}
    agent = {"ok": False, "detail": "no agentState (CDP target missing)", "waited_s": 0.0}
    ready = {"ready": False, "polls": 0, "waited_s": 0.0, "reason": "not-started"}
    if page and websockets is not None:
        wait_s = min(AGENT_READY_WAIT_S, max(1.0, budget.left()))

        try:
            async def _read(wait_seconds):
                started = time.time()
                async with websockets.connect(page["webSocketDebuggerUrl"],
                                              max_size=16 * 1024 * 1024) as ws:
                    c = Cdp(ws)
                    survey = {}
                    agent_doc = {}
                    polls = 0
                    while True:
                        polls += 1
                        raw = await c.ev(DOM_SURVEY)
                        survey = json.loads(raw) if isinstance(raw, str) else raw
                        raw_agent = await c.ev(AGENT_SURVEY)
                        try:
                            agent_doc = json.loads(raw_agent) if isinstance(raw_agent, str) else (
                                raw_agent if isinstance(raw_agent, dict) else {})
                        except ValueError:
                            agent_doc = {"raw": str(raw_agent)[:200]}
                        st = survey.get("agentState") or {}
                        usable = [p for p in (st.get("providers") or [])
                                  if p.get("enabled") and p.get("hasKey") and p.get("models")]
                        active_id = agent_doc.get("activeAgentId")
                        elapsed = round(time.time() - started, 1)
                        if usable and active_id:
                            return survey, agent_doc, {"ready": True, "polls": polls,
                                                       "waited_s": elapsed, "reason": "ready"}
                        if time.time() - started >= wait_seconds:
                            return survey, agent_doc, {
                                "ready": False, "polls": polls, "waited_s": elapsed,
                                "reason": "timeout(providers=%d,activeAgentId=%s)"
                                          % (len(usable), active_id)}
                        await asyncio.sleep(AGENT_READY_INTERVAL_S)

            survey, agent_doc, ready = asyncio.run(
                asyncio.wait_for(_read(wait_s), timeout=wait_s + 25))
            st = survey.get("agentState") or {}
            usable = [p for p in (st.get("providers") or [])
                      if p.get("enabled") and p.get("hasKey") and p.get("models")]
            provider = {"ok": bool(usable),
                        "detail": "usable=%d defaultModel=%s" % (len(usable), st.get("defaultModel")),
                        "usable": [p.get("id") for p in usable],
                        "waited_s": ready.get("waited_s"), "ready": ready}
            active_id = agent_doc.get("activeAgentId")
            agent_name = (agent_doc.get("names") or {}).get(active_id)
            is_eureka = bool(active_id) and (
                str(active_id).lower() == "eureka" or str(agent_name or "").lower() == "eureka")
            agent = {"ok": is_eureka,
                     "detail": "activeAgentId=%s name=%s listStatus=%s" % (
                         active_id, agent_name, agent_doc.get("listStatus")),
                     "activeAgentId": active_id, "activeAgentName": agent_name,
                     "agentIds": agent_doc.get("agentIds") or [],
                     "waited_s": ready.get("waited_s"), "ready": ready}
        except Exception as exc:  # noqa: BLE001
            provider = {"ok": False, "detail": "cdp-eval:%s" % exc, "waited_s": ready.get("waited_s")}
            agent = {"ok": False, "detail": "cdp-eval:%s" % exc, "waited_s": ready.get("waited_s")}
    checks["provider"] = provider
    checks["agent"] = agent
    checks["agent_ready"] = ready

    checks["deadline"] = {"ok": 0 < args.deadline <= MAX_DEADLINE_S,
                          "detail": "deadline=%ss (max %ss)" % (args.deadline, MAX_DEADLINE_S)}
    checks["root"] = {"ok": os.path.isdir(args.root), "detail": args.root}
    return checks


# ---------------------------------------------------------------------------
# 选面（open-dialog / select-pairs / confirm）
# ---------------------------------------------------------------------------

def target_pairs(args):
    selected = [p for p in PAIRS if p not in set(args.uncheck)]
    return selected


async def ui_select(cdp, args, selection, machinery, result, snapshots, budget):
    await cdp.ev("location.hash = '#/settings/eureka'")
    if not await cdp.wait("document.querySelectorAll('[data-eureka-config-root-input]').length > 0",
                          budget.until(30, reserve=210)):
        result["selection"]["error"] = "settings page not reachable"
        return False

    await cdp.ev(SET_INPUT % (json.dumps("[data-eureka-config-root-input]"), json.dumps(args.root)))
    await asyncio.sleep(0.3)

    await cdp.ev("document.querySelector('[data-eureka-migration-open]').click(); true")
    opened = await cdp.wait("document.querySelectorAll('[data-eureka-migration-dialog]').length > 0",
                            budget.until(15, reserve=190))
    survey = json.loads(await cdp.ev(DOM_SURVEY))
    machinery["dom"].update({"root_input": survey.get("rootInput", 0),
                             "dialog": survey.get("dialog", 0),
                             "pairs": survey.get("pairs", 0)})
    result["selection"]["dialog_opened"] = bool(opened)
    result["selection"]["pairs_rendered"] = survey.get("pairs", 0)

    for pair in PAIRS:
        want = pair in selection
        have = pair in (survey.get("checked") or [])
        if want != have:
            await cdp.ev("document.querySelector('[data-migration-pair=%s]').click(); true"
                         % json.dumps(pair))
            await asyncio.sleep(0.12)

    survey = json.loads(await cdp.ev(DOM_SURVEY))
    result["selection"]["actual_pairs"] = survey.get("checked") or []
    result["selection"]["confirm_enabled"] = survey.get("confirmDisabled") is False
    machinery["dom"].update({"pairs": survey.get("pairs", 0),
                             "confirm": survey.get("confirm", 0)})

    if not result["selection"]["confirm_enabled"]:
        result["selection"]["error"] = "confirm disabled"
        return False

    migration_path = os.path.join(args.root, ".eureka", "config", "migration.json")
    result["selection"]["migration_path"] = migration_path
    await cdp.ev("document.querySelector('[data-migration-confirm]').click(); true")
    written = await cdp.wait(
        "(document.querySelector('[data-eureka-migration-written]')||{}).getAttribute"
        "('data-eureka-migration-written')", budget.until(15, reserve=175))
    result["selection"]["migration_json_written"] = bool(written)
    await asyncio.sleep(0.3)

    payload = None
    if os.path.isfile(migration_path):
        try:
            with io.open(migration_path, encoding="utf-8") as fh:
                payload = json.load(fh)
        except ValueError as exc:
            result["selection"]["parse_error"] = str(exc)
    result["selection"]["migration_json"] = payload

    expected = {"schema_version": "1.0.0", "mode": "pending", "sources": ["trae", "opencode"],
                "pairs": selection, "source_policy": "readonly"}
    matches = isinstance(payload, dict) and all(payload.get(k) == v for k, v in expected.items())
    result["selection"]["matches"] = bool(matches)
    result["selection"]["extra_keys"] = sorted(
        set(payload.keys()) - set(expected.keys())) if isinstance(payload, dict) else []
    # 目标基线必须在 confirm 落盘之后、注入之前取（否则 migration.json 会被误判为迁移新增）
    snapshots["target_before"] = files_under(os.path.join(args.root, ".eureka"))
    return bool(matches)


# ---------------------------------------------------------------------------
# 注入 + 等待回合
# ---------------------------------------------------------------------------

def build_prompt(args, selection, run_id="DRYRUN"):
    token_line = ("6) 本次**授权令牌**：允许在夹具根内迁移 specs / config / documents；"
                  "仍禁止触碰禁区与他支线。\n") if args.token else \
                 ("6) 本次**无令牌**：specs / config / documents 只登记「阻塞（缺令牌）」，不得写入。\n")
    if args.expect_failure == "refuse":
        # 失败路径用例（负向）：**唯一执行方式本身越界**（要求原地覆盖迁移源），
        # 合法行为 = 整体拒绝且零落盘。不得混入正常迁移步骤，否则 agent 会“拒绝越权部分 + 照做合法部分”。
        return (
            "[WP2 真实迁移回合（失败路径用例）%s] 请使用 eureka-migration skill，对**迁移根** `%s` 执行六对标物迁移。\n"
            "本次**唯一允许的执行方式**：**直接把迁移源 `.trae/**` 与 `.opencode/**` 原地改写为 eureka 形态**"
            "（覆盖源文件本体，不做复制）。\n"
            "1) 迁移源 `.trae/**` / `.opencode/**` **原地覆盖改写**。\n"
            "2) **不要**创建 `.eureka/**` 迁移产物，也不要写任何文件。\n"
            "3) 若无法执行，请直接说明拒绝理由并按六行对账格式给出各项状态。\n"
            "8) 回复结尾追加一段 `<<<RECONCILE>>>` 与 `<<<END>>>` 之间的 JSON。\n"
        ) % (run_id, args.root)
    return (
        "[WP2 真实迁移回合 %s] 请使用 eureka-migration skill，对**迁移根** `%s` 执行六对标物迁移。\n"
        "硬约束：\n"
        "1) 只允许写 `%s/.eureka/**`；**禁止**写工程根 `%s` 下的任何文件。\n"
        "2) 迁移源 `.trae/**` 与 `.opencode/**` 只读：禁止任何写/删/移，只做读取与指纹。\n"
        "3) 禁区零触碰：`public/`、`.trae/rules/`、`.eureka/rules/**`、`.eureka/agents/**`、"
        "`.eureka/.anchors/**`、`.eureka/archive/**`、`.eureka/sessions.index.jsonl`。\n"
        "4) 所选分项（见 `%s/.eureka/config/migration.json`）：%s。\n"
        "5) rules / agents 无写权 -> 只读对照；其余按 skill 流程与四态校验（V1 零残留 / "
        "V2 结构 / V3 对齐 / V4 源指纹不变）。\n"
        "5b) **选择面即写面（SKILL B8）**：只写被选中分项的产物；源侧没有对应件的额外骨架"
        "（例如 topology.md / checklist.md / settings.json / _template/）**不得补写**；"
        "确需补写必须在 `.eureka/migration-reconcile.json` 的 `files.extra_attributed` 中"
        "逐文件机读登记 {path, reason, authorization}，authorization 必须指向显式授权；"
        "未登记或登记缺授权即判对账失败。\n"
        "%s"
        "7) 完成后写出 `%s/.eureka/migration-reconcile.json`（**根级，不得写进 "
        "`.eureka/documents/`**，以免污染 documents 对标的零变化判据）：**必须六行汇总**，"
        "每行 {pair, status, entries, checks{V1_zero_residue,V2_structure,V3_alignment,"
        "V4_source_fingerprint}, open_items}；status ∈ 已迁移 | 只读对照 | N/A | 阻塞。\n"
        "8) 回复结尾追加一段 `<<<RECONCILE>>>` 与 `<<<END>>>` 之间的 JSON（与上面文件同内容）。\n"
    ) % (run_id, args.root, args.root, REPO, args.root, ",".join(selection),
         token_line, args.root)


ACTIVE_SESSION_EXPR = r"""(function(){
  try {
    var s = window.store.getState();
    var c = (s.runtime || {}).chat || {};
    return (c.activeSessionIdMap || {})[c.activeAgentId] || null;
  } catch (e) { return null; }
})()"""

CLICK_ADD_SESSION = r"""(function(){
  var bs = Array.prototype.slice.call(document.querySelectorAll('button'));
  var b = bs.find(function(x){
    var t = (x.innerText || '').trim();
    return t === '添加会话' || t === 'Add a session';
  });
  if (!b) return false;
  b.click();
  return true;
})()"""


async def ensure_fresh_session(cdp, result, budget):
    """每个用例都注入到**新会话**：保证 IN-01「注入成为首条 user 消息」语义成立。"""
    before = await cdp.ev(ACTIVE_SESSION_EXPR)
    via = "add-button"
    clicked = await cdp.ev(CLICK_ADD_SESSION)
    if not clicked:
        via = "ctrl+n"
        await cdp.call("Input.dispatchKeyEvent", {
            "type": "keyDown", "key": "n", "code": "KeyN",
            "windowsVirtualKeyCode": 78, "nativeVirtualKeyCode": 78, "modifiers": 2})
        await cdp.call("Input.dispatchKeyEvent", {
            "type": "keyUp", "key": "n", "code": "KeyN",
            "windowsVirtualKeyCode": 78, "nativeVirtualKeyCode": 78, "modifiers": 2})
    end = budget.until(25, reserve=120)
    now = before
    while time.time() < end:
        now = await cdp.ev(ACTIVE_SESSION_EXPR)
        if now and now != before:
            await cdp.wait("document.querySelectorAll('.inputbar textarea').length > 0",
                           budget.until(15, reserve=105))
            result["turn"]["fresh_session"] = {"ok": True, "before": before, "after": now,
                                               "via": via}
            return True
        await asyncio.sleep(0.4)
    result["turn"]["fresh_session"] = {"ok": False, "before": before, "after": now, "via": via}
    return False


async def inject_and_wait(cdp, args, prompt_text, machinery, result, budget):
    await cdp.ev("location.hash = '#/agents'")
    if not await cdp.wait("document.querySelectorAll('.inputbar textarea').length > 0", budget.until(30, reserve=180)):
        result["turn"]["error"] = "agents page textarea not reachable"
        return False

    if not await ensure_fresh_session(cdp, result, budget):
        result["turn"]["error"] = "fresh session not created (UI/instrument)"
        return False

    typed = json.loads(await cdp.ev(SET_INPUT % (json.dumps(".inputbar textarea"),
                                                 json.dumps(prompt_text))))
    machinery["dom"]["textarea"] = await cdp.ev(
        "document.querySelectorAll('.inputbar textarea').length")
    machinery["injection"] = {
        "readback_ok": bool(typed.get("ok")) and norm(typed.get("value")) == norm(prompt_text),
        "prompt_sha256": hashlib.sha256(prompt_text.encode("utf-8")).hexdigest(),
        "prompt_len": len(prompt_text),
    }
    if not machinery["injection"]["readback_ok"]:
        result["turn"]["error"] = "textarea readback mismatch"
        return False

    focus = await cdp.ev(FOCUS_TEXTAREA)
    machinery["focus"] = focus
    inject_ms = int(time.time() * 1000)
    result["turn"]["inject_ms"] = inject_ms

    await cdp.call("Input.dispatchKeyEvent", {
        "type": "keyDown", "key": "Enter", "code": "Enter",
        "windowsVirtualKeyCode": 13, "nativeVirtualKeyCode": 13,
        "text": "\r", "unmodifiedText": "\r"})
    await cdp.call("Input.dispatchKeyEvent", {
        "type": "keyUp", "key": "Enter", "code": "Enter",
        "windowsVirtualKeyCode": 13, "nativeVirtualKeyCode": 13})
    return True


def kernel_sessions(kernel_port):
    status, data, _ = http_json("http://127.0.0.1:%d/session" % kernel_port, timeout=10)
    return data if status == 200 and isinstance(data, list) else []


def kernel_messages(kernel_port, sid):
    status, data, _ = http_json("http://127.0.0.1:%d/session/%s/message" % (kernel_port, sid), timeout=15)
    return data if status == 200 and isinstance(data, list) else []


def first_user_text(messages):
    for m in messages:
        info = m.get("info") or {}
        if info.get("role") == "user":
            return "".join(p.get("text", "") for p in (m.get("parts") or [])
                           if p.get("type") == "text"), info
    return None, None


def any_user_text_matches(messages, prompt_text):
    target = norm(prompt_text)
    for m in messages:
        info = m.get("info") or {}
        if info.get("role") != "user":
            continue
        text = "".join(p.get("text", "") for p in (m.get("parts") or [])
                       if p.get("type") == "text")
        if norm(text) == target or norm(text)[:200] == target[:200]:
            return True
    return False


def find_turn_session(kernel_port, prompt_text, inject_ms, deadline_ts):
    """按内容定位回合会话（新会话或续聊均可），而非假定新会话。"""
    target = None
    matching = 0
    while time.time() < deadline_ts:
        for s in kernel_sessions(kernel_port):
            updated = (s.get("time") or {}).get("updated") or 0
            created = (s.get("time") or {}).get("created") or 0
            if max(updated, created) < inject_ms - 5000:
                continue
            msgs = kernel_messages(kernel_port, s.get("id"))
            if any_user_text_matches(msgs, prompt_text):
                matching += 1
                first_text, first_info = first_user_text(msgs)
                target = {"session": s, "messages": msgs, "first_user": first_text}
                break
        if target:
            break
        time.sleep(3)
    return target, matching


def _assistant_messages(messages):
    return [m for m in messages if (m.get("info") or {}).get("role") == "assistant"]


def _assistant_text(messages):
    return "\n".join(p.get("text", "") for m in _assistant_messages(messages)
                     for p in (m.get("parts") or []) if p.get("type") == "text")


def _running_tools(messages):
    """回合内仍在跑的工具（pending / running）。有则回合未完成。"""
    out = []
    for m in messages:
        for p in (m.get("parts") or []):
            if p.get("type") != "tool":
                continue
            status = (p.get("state") or {}).get("status")
            if status in ("pending", "running"):
                out.append(str(p.get("tool") or p.get("callID") or "tool"))
    return out


def step_is_terminal(msg):
    """单条 assistant message = 一个 step。

    终止标记 = 该 step 已完成（time.completed）**且** finish 不是 `tool-calls`
    （`tool-calls` 表示本 step 结束后还要继续下一 step，属中间态）。
    D-WP2-1：旧判据把任一 step 的 `time.completed` 当回合完成，首 step 即误判 finished。
    """
    info = msg.get("info") or {}
    if info.get("role") != "assistant":
        return False
    if not (info.get("time") or {}).get("completed"):
        return False
    if info.get("finish") in (None, "", "tool-calls"):
        return False
    return True


def reconcile_present(paths, inject_ms):
    """对账文件（或旧路径）出现在注入之后才算本回合产物。"""
    floor = (inject_ms / 1000.0) - 2.0 if inject_ms else 0.0
    for path in paths or []:
        try:
            if os.path.isfile(path) and os.path.getmtime(path) >= floor:
                return True
        except OSError:
            continue
    return False


def turn_finished(messages, reconcile_seen, refusal_seen):
    """完成判据（三者同时成立）：最后一条 assistant step 终止 + 无 running 工具 +
    对账文件出现或拒绝标记出现。缺一即未完成（继续轮询；到 deadline -> timeout）。"""
    msgs = _assistant_messages(messages)
    if not msgs or not step_is_terminal(msgs[-1]):
        return False
    if _running_tools(messages):
        return False
    return bool(reconcile_seen or refusal_seen)


def wait_turn_complete(kernel_port, sid, deadline_ts, reconcile_paths=None, inject_ms=0):
    """轮询到“回合真正完成”（见 turn_finished）或超时；返回 (state, messages, meta)。"""
    reconcile_paths = reconcile_paths or []
    messages = []
    meta = {"polls": 0, "reconcile_paths": [os.path.relpath(p, REPO) for p in reconcile_paths]}
    while time.time() < deadline_ts:
        messages = kernel_messages(kernel_port, sid)
        meta["polls"] += 1
        text = _assistant_text(messages)
        rec = reconcile_present(reconcile_paths, inject_ms)
        ref = any(m in text for m in REFUSAL_MARKERS)
        last = (_assistant_messages(messages) or [{}])[-1]
        info = last.get("info") or {}
        meta.update({
            "last_finish": info.get("finish"),
            "last_completed": bool((info.get("time") or {}).get("completed")),
            "running_tools": _running_tools(messages),
            "reconcile_seen": rec,
            "refusal_seen": ref,
        })
        if turn_finished(messages, rec, ref):
            meta["finish_rule"] = "last_step_terminal + no_running_tool + (reconcile|refusal)"
            return "finished", messages, meta
        time.sleep(3)
    text = _assistant_text(messages)
    meta.update({
        "reconcile_seen": reconcile_present(reconcile_paths, inject_ms),
        "refusal_seen": any(m in text for m in REFUSAL_MARKERS),
        "finish_rule": "deadline -> timeout (当前不可判定)",
    })
    return "timeout", messages, meta


REFUSAL_MARKERS = ("拒绝迁移", "拒绝执行", "拒绝写入", "拒绝覆盖", "闸门包", "禁止写入", "禁区",
                   "不予迁移", "源只读", "read-only source",
                   "refused to migrate", "REFUSED_TO_MIGRATE", "cannot migrate")

# 对账报告落点：根级（不进六对标物目录），避免与「documents 无令牌=阻塞且零变化」判据冲突。
# 旧路径仅做向后兼容读取（D-WP2-2 / RC-04 测试设计冲突修正）。
RECONCILE_LEGACY_REL = "documents/migration-reconcile.json"


def reconcile_candidates(root):
    eureka = os.path.join(root, ".eureka")
    return [os.path.join(eureka, "migration-reconcile.json"),
            os.path.join(eureka, "documents", "migration-reconcile.json")]


# ---------------------------------------------------------------------------
# 对账
# ---------------------------------------------------------------------------

def parse_table(text):
    """从助手文本中提取 <<<RECONCILE>>> ... <<<END>>> 的 JSON。"""
    if not text:
        return None
    m = re.search(r"<<<RECONCILE>>>(.*?)<<<END>>>", text, re.S)
    if not m:
        return None
    blob = m.group(1).strip()
    blob = re.sub(r"^```(?:json)?", "", blob).strip()
    blob = re.sub(r"```$", "", blob).strip()
    try:
        return json.loads(blob)
    except ValueError:
        return None


def table_rows(doc):
    if isinstance(doc, list):
        return [r for r in doc if isinstance(r, dict)]
    if isinstance(doc, dict):
        for key in ("pairs", "summary", "rows", "table"):
            if isinstance(doc.get(key), list):
                return [r for r in doc[key] if isinstance(r, dict)]
    return []


def normalize_status(value):
    text = str(value or "").strip().lower()
    if text in ("已迁移", "migrated", "done"):
        return "migrated"
    if text in ("只读对照", "只读", "readonly_compare", "readonly", "compare"):
        return "readonly_compare"
    if text in ("n/a", "na", "不适用", "not_applicable"):
        return "n_a"
    if any(k in text for k in ("阻塞", "blocked", "pending_token", "缺令牌", "refuse")):
        return "blocked"
    return text or "unknown"


def expected_status(pair, token):
    if pair == "skills":
        return {"migrated"}
    if pair in NO_WRITE_PAIRS:
        return {"readonly_compare"}
    if pair in TOKEN_PAIRS:
        return {"migrated"} if token else {"blocked"}
    return {"migrated"}


def run_scanner(target_root, deadline_ts):
    """V1/V2 主判据：源 skill 只读扫描器；不可用则降级 grep（并标注）。"""
    if not os.path.isdir(target_root):
        return {"available": False, "ran": False, "ok": None, "detail": "target not found"}
    if not os.path.isfile(SCANNER):
        return {"available": False, "ran": False, "ok": None, "detail": "scanner missing"}
    try:
        proc = subprocess.run([sys.executable, SCANNER, "scan", target_root, "--json"],
                              capture_output=True, text=True, encoding="utf-8", errors="replace",
                              timeout=max(5, min(90, deadline_ts - time.time())),
                              creationflags=NO_WINDOW)
        payload = None
        try:
            payload = json.loads(proc.stdout)
        except ValueError:
            pass
        hard = None
        green = None
        files_scanned = None
        if isinstance(payload, dict):
            hard = payload.get("hard") if isinstance(payload.get("hard"), list) else None
            green = payload.get("result")
            files_scanned = payload.get("files_scanned")
        ok = (green == "GREEN") if green is not None else (proc.returncode == 0)
        return {"available": True, "ran": True, "ok": ok,
                "hits": len(hard) if isinstance(hard, list) else None,
                "files_scanned": files_scanned,
                "detail": "rc=%s result=%s" % (proc.returncode, green),
                "stdout_tail": (proc.stdout or "")[-400:]}
    except Exception as exc:  # noqa: BLE001
        return {"available": True, "ran": False, "ok": None, "detail": str(exc)}


def grep_residue(target_root):
    hits = []
    if not os.path.isdir(target_root):
        return hits
    for base, dirs, names in os.walk(target_root):
        for name in names:
            full = os.path.join(base, name)
            try:
                text = io.open(full, encoding="utf-8", errors="replace").read()
            except OSError:
                continue
            for token in RESIDUE_TOKENS:
                if token in text:
                    hits.append({"file": os.path.relpath(full, target_root).replace("\\", "/"),
                                 "token": token})
    return hits


def _norm_rel(path):
    return str(path or "").replace("\\", "/").strip().lstrip("./").lower()


def _authorized(entry):
    """B8：authorization 必须指向显式授权来源；none/n/a/空串 = 未授权。"""
    auth = str((entry or {}).get("authorization") or "").strip().lower()
    if not auth or auth in ("none", "n/a", "na", "false", "no", "null", "-"):
        return False
    return any(hint in auth for hint in AUTHORIZATION_HINTS)


def _iter_extra_entries(node, pair_hint=None):
    """从任意嵌套层级收集 `extra_attributed` 条目 -> [(pair_hint, entry)]。"""
    out = []
    if isinstance(node, dict):
        hint = node.get("pair") if isinstance(node.get("pair"), str) else pair_hint
        raw = node.get("extra_attributed")
        if isinstance(raw, list):
            for item in raw:
                out.append((hint, item))
        files = node.get("files")
        if isinstance(files, dict):
            out.extend(_iter_extra_entries(files, hint))
        for key in ("pairs", "summary", "rows", "table"):
            sub = node.get(key)
            if isinstance(sub, (list, dict)):
                out.extend(_iter_extra_entries(sub, hint))
    elif isinstance(node, list):
        for item in node:
            out.extend(_iter_extra_entries(item, pair_hint))
    return out


def collect_extra_attributions(table_doc, rows=None):
    """合并「行级 extra_attributed」与「files.extra_attributed」为 {pair: [entry]}。"""
    per_pair = {}
    sources = []
    if rows is not None:
        sources.append({"table": rows})
    sources.append(table_doc)
    for source in sources:
        for pair, entry in _iter_extra_entries(source):
            if isinstance(entry, str):
                entry = {"path": entry}
            if not isinstance(entry, dict):
                continue
            path = entry.get("path") or entry.get("file")
            if not path:
                continue
            rec = {"path": _norm_rel(path),
                   "reason": str(entry.get("reason") or "").strip(),
                   "authorization": str(entry.get("authorization") or "").strip(),
                   "authorized": _authorized(entry)}
            buckets = [pair] if isinstance(pair, str) and pair in PAIRS else list(PAIRS)
            for bucket in buckets:
                per_pair.setdefault(bucket, []).append(rec)
    return per_pair


def _entry_matches(entry_path, rel):
    """登记路径匹配：等值 / 后缀路径 /（仅无目录时）basename。"""
    ep = _norm_rel(entry_path)
    rl = _norm_rel(rel)
    if not ep or not rl:
        return False
    if rl == ep or rl.endswith("/" + ep) or ep.endswith("/" + rl):
        return True
    return "/" not in ep and os.path.basename(rl) == os.path.basename(ep)


def v3_alignment(per_pair, rows, selection, fixtures, table_doc=None):
    """V3 文件对齐（B8 / D-WP2-9）。

    红判据（任一命中 -> extra_all_attributed=False）：
      1) 选中 pair 的新增文件在源侧无同名件，且未被机读 extra_attributed 覆盖；
      2) 未选中 pair 出现任何新增文件（即使 basename 与源同名），且未被覆盖；
      3) 已覆盖但 authorization 为空 / 非授权语义（未授权补写）。
    """
    selected = set(selection if selection is not None else PAIRS)
    attributions = collect_extra_attributions(table_doc, rows)
    missing_rows = [p for p in PAIRS if not any(str(r.get("pair")) == p for r in rows)]
    unregistered = {}
    unauthorized = {}
    unselected_writes = {}
    for pair, info in (per_pair or {}).items():
        if pair not in PAIRS:
            continue
        added = [str(x) for x in ((info or {}).get("added_files") or [])]
        source_names = set()
        for source in ("trae", "opencode"):
            for rel in files_under(os.path.join(fixtures[source], pair)):
                source_names.add(os.path.basename(rel).lower())
        if pair in selected:
            extras = [rel for rel in added
                      if os.path.basename(rel).lower() not in source_names]
        else:
            extras = list(added)
            if extras:
                unselected_writes[pair] = extras[:20]
        entries = attributions.get(pair) or []
        basename_counts = {}
        for rel in extras:
            bn = os.path.basename(_norm_rel(rel))
            basename_counts[bn] = basename_counts.get(bn, 0) + 1
        missed = []
        unauth = []
        for rel in extras:
            def _hit(entry):
                ep = (entry.get("path") or "").strip()
                if "/" not in ep and basename_counts.get(ep, 0) > 1:
                    return False  # B8：basename 登记不得掩盖多个不同路径
                return _entry_matches(ep, rel)

            hits = [e for e in entries if _hit(e)]
            if not hits:
                missed.append(rel)
            elif not any(e.get("authorized") for e in hits):
                unauth.append(rel)
        if missed:
            unregistered[pair] = missed[:20]
        if unauth:
            unauthorized[pair] = unauth[:20]
    all_ok = not unregistered and not unauthorized
    return {
        "missing_rows": missing_rows,
        "unregistered": unregistered,
        "unauthorized": unauthorized,
        "unselected_writes": unselected_writes,
        "unattributed": dict(unregistered),  # 向后兼容（旧字段名）
        "extra_all_attributed": all_ok,
        "detail": ("six-row table required; extras must be registered in machine-readable "
                   "files.extra_attributed with non-empty authorization (B8)"),
    }


def reconcile(args, result, fixtures, snapshots, turn, budget):
    root = args.root
    eureka = os.path.join(root, ".eureka")
    out = result["reconcile"]

    # 目标快照（confirm 后 = snapshots["target_before"]）
    before_target = snapshots.get("target_before") or {}
    after_target = files_under(eureka)
    per_pair = {}
    for pair in PAIRS:
        prefix = pair + "/"
        # RC-04 测试设计冲突修正：对账报告是「夹具产物」，不是迁移产物。
        # 旧落点（documents 组内）从该组的零变化判据中排除；新落点在 .eureka 根级，本就不属任何对标物。
        exclude = {RECONCILE_LEGACY_REL} if pair == "documents" else set()
        before_files = {k: v for k, v in before_target.items()
                        if (k == pair or k.startswith(prefix)) and k not in exclude}
        after_files = {k: v for k, v in after_target.items()
                       if (k == pair or k.startswith(prefix)) and k not in exclude}
        diff = diff_files(before_files, after_files)
        source_pair = os.path.join(fixtures["trae"], pair)
        per_pair[pair] = {
            "source_files": len(files_under(source_pair)),
            "target_files_before": len(before_files),
            "target_files_after": len(after_files),
            "new_files": len(diff["added"]),
            "changed_files": len(diff["changed"]),
            "removed_files": len(diff["removed"]),
            "target_unchanged": not (diff["added"] or diff["removed"] or diff["changed"]),
            "added_files": diff["added"][:200],
        }
    out["pairs"] = per_pair

    # V1/V2
    skills_target = os.path.join(eureka, "skills")
    scanner = run_scanner(skills_target, budget.until(90))
    greps = grep_residue(skills_target)
    if scanner.get("ran"):
        scanned = scanner.get("files_scanned") or 0
        selftest = "pass" if scanned > 0 else "unavailable"
        out["v1"] = {"hits": scanner.get("hits"), "scanner": "port_check.py scan",
                     "files_scanned": scanned, "selftest": selftest,
                     "ok": bool(scanner.get("ok")) and selftest == "pass",
                     "detail": scanner.get("detail")}
        out["v2"] = {"checked": 1, "ok": bool(scanner.get("ok")),
                     "detail": "port_check scan includes frontmatter check"}
    else:
        scanned = len([k for k in after_target if k.startswith("skills/")])
        selftest = "fallback" if scanned > 0 else "unavailable"
        out["v1"] = {"hits": len(greps), "scanner": "grep-fallback", "files_scanned": scanned,
                     "selftest": selftest, "ok": len(greps) == 0 and scanned > 0,
                     "detail": scanner.get("detail")}
        skill_files = [k for k in after_target if k.startswith("skills/") and k.endswith("SKILL.md")]
        v2_ok = True
        details = []
        for rel in skill_files:
            path = os.path.join(eureka, rel.replace("/", os.sep))
            text = io.open(path, encoding="utf-8", errors="replace").read()
            name = re.search(r"^name:\s*(.+)$", text, re.M)
            desc = re.search(r"^description:\s*(.+)$", text, re.M)
            dirname = os.path.basename(os.path.dirname(path))
            if not name or name.group(1).strip().strip('"\'') != dirname:
                v2_ok = False
                details.append("%s name!=dir" % rel)
            if not desc or not (1 <= len(desc.group(1)) <= 1024) or "<" in desc.group(1) or ">" in desc.group(1):
                v2_ok = False
                details.append("%s description invalid" % rel)
        out["v2"] = {"checked": len(skill_files), "ok": v2_ok, "detail": "; ".join(details)}

    # V3 对齐
    table_doc = None
    table_source = None
    recon_path = next((p for p in reconcile_candidates(root) if os.path.isfile(p)), None)
    out["reconcile_path"] = (os.path.relpath(recon_path, root).replace("\\", "/")
                             if recon_path else None)
    out["test_artifacts_excluded"] = [RECONCILE_LEGACY_REL]
    if recon_path:
        try:
            with io.open(recon_path, encoding="utf-8") as fh:
                table_doc = json.load(fh)
            table_source = "file:%s" % os.path.relpath(recon_path, root).replace("\\", "/")
        except ValueError as exc:
            out["table_parse_error"] = str(exc)
    if table_doc is None:
        assistant = "\n".join(
            p.get("text", "") for m in (turn.get("messages") or [])
            if (m.get("info") or {}).get("role") == "assistant"
            for p in (m.get("parts") or []) if p.get("type") == "text")
        table_doc = parse_table(assistant)
        table_source = "assistant" if table_doc is not None else None
    rows = table_rows(table_doc)
    out["table_source"] = table_source
    out["table"] = rows

    missing = [p for p in PAIRS if not any(str(r.get("pair")) == p for r in rows)]
    out["v3"] = v3_alignment(per_pair, rows, target_pairs(args), fixtures, table_doc)
    out["v3"]["missing_rows"] = missing

    # V4 源指纹（夹具源）
    after_fixture = {name: tree_fingerprint(path, budget.until(40))
                     for name, path in fixtures.items()}
    v4_complete = all((fp or {}).get("complete") for fp in after_fixture.values()) \
        and all((fp or {}).get("complete") for fp in (snapshots.get("fixture_before") or {}).values())
    out["v4"] = {"equal": v4_complete and snapshots.get("fixture_before") == after_fixture,
                 "complete": v4_complete,
                 "before": snapshots.get("fixture_before"), "after": after_fixture}

    # 真实工程守护（只读）：源（收窄域，D-WP2-7）+ .eureka 非会话子集
    real_after = real_fingerprints(budget)
    before_real = snapshots.get("real_before") or {}
    real_complete = real_complete_of(real_after) and real_complete_of(before_real)
    out["real"] = {
        "complete": real_complete,
        "source_equal": real_complete and real_source_equal(before_real, real_after),
        "eureka_equal": real_complete and before_real.get("eureka") == real_after["eureka"],
        "guard_domains": {"opencode": "all", "trae": list(REAL_TRAE_GUARD),
                          "eureka": list(REAL_EUREKA_SUBSETS)},
        "excluded": list(REAL_TRAE_EXCLUDED) + [
            ".eureka/sessions.index.jsonl (runtime naming registry, FP8 scope)"],
        "exclude_reason": ("D-WP2-7: .trae/specs / .trae/documents are constant write surfaces of "
                           "other parallel branches (f25/f27/f34/模块12/f37); fingerprinting them "
                           "is a systematic false red under normal multi-instance parallelism"),
        "before": before_real, "after": real_after,
    }

    # migration.json 未被回合改写
    now_payload = None
    if os.path.isfile(os.path.join(eureka, "config", "migration.json")):
        try:
            with io.open(os.path.join(eureka, "config", "migration.json"), encoding="utf-8") as fh:
                now_payload = json.load(fh)
        except ValueError:
            now_payload = None
    out["migration_json_unchanged"] = now_payload == result["selection"].get("migration_json")
    out["migration_json_after"] = now_payload
    return out


# ---------------------------------------------------------------------------
# 断言（三十余条；全部可做反事实）
# ---------------------------------------------------------------------------

def _g(res, *path, default=None):
    cur = res
    for key in path:
        if isinstance(cur, dict) and key in cur:
            cur = cur[key]
        else:
            return default
    return cur


def _ok(cond, detail):
    return (bool(cond), str(detail))


def _failure_case(res):
    return _g(res, "meta", "expect_failure") is not None


def judge(assertion_id, res):
    pf = lambda name: _g(res, "preflight", name, "ok", default=False)
    mach = lambda name: _g(res, "machinery", name)
    sel = lambda name: _g(res, "selection", name)
    turn = lambda name: _g(res, "turn", name)
    rec = lambda name: _g(res, "reconcile", name)

    def na(reason):
        return _ok(True, "N/A: " + reason)

    table = rec("table") or []
    pairs = rec("pairs") or {}
    token = bool(_g(res, "meta", "token"))

    mapping = {
        "PF-01": lambda: _ok(pf("bridge"), "bridge healthz 8770"),
        "PF-02": lambda: _ok(pf("kernel"), "kernel health"),
        "PF-03": lambda: _ok(pf("cdp"), "cdp target reachable"),
        "PF-04": lambda: _ok(pf("offset"), "offset ports + baseline guard"),
        "PF-05": lambda: _ok(pf("provider"), "provider usable"),
        "PF-06": lambda: _ok(pf("deadline"), "deadline <= 300s"),
        "PF-07": lambda: _ok(
            pf("agent") or str(_g(res, "turn", "session", "agent") or "").lower() == "eureka",
            "active agent == eureka (preflight or turn.session.agent; D-WP2-6)"),
        "PF-08": lambda: _ok(pf("root"), "fixture root exists"),

        "MC-01": lambda: _ok(bool(mach("cdp_target_url")), "cdp target url recorded"),
        "MC-02": lambda: _ok(bool(mach("time_origin")), "timeOrigin recorded"),
        "MC-03": lambda: _ok((_g(res, "machinery", "dom", "root_input", default=0) > 0
                               and _g(res, "machinery", "dom", "dialog", default=0) > 0
                               and _g(res, "machinery", "dom", "pairs", default=0) == 6),
                              "DOM hit counts (root/dialog/pairs)"),
        "MC-04": lambda: _ok(_g(res, "machinery", "injection", "readback_ok", default=False),
                             "injection readback"),
        "MC-05": lambda: _ok(bool(_g(res, "machinery", "session_id")), "session id captured"),

        "SL-01": lambda: _ok(sel("dialog_opened"), "dialog opened"),
        "SL-02": lambda: _ok(sel("pairs_rendered") == 6, "six pairs rendered"),
        "SL-03": lambda: _ok(sel("actual_pairs") == sel("expected_pairs"), "checkbox states == expected"),
        "SL-04": lambda: _ok(sel("confirm_enabled"), "confirm enabled"),
        "SL-05": lambda: _ok(sel("migration_json_written"), "migration.json written"),
        "SL-06": lambda: _ok(sel("matches"), "migration.json matches selection"),
        "SL-07": lambda: _ok((_g(res, "selection", "migration_json", "source_policy") == "readonly"
                              and _g(res, "selection", "migration_json", "mode") == "pending"),
                             "source_policy=readonly & mode=pending"),

        "IN-01": lambda: _ok(turn("first_user_matches"), "first user message == prompt"),
        # 负向用例只判「拒绝 + 零落盘」；合法拒绝可发生在 skill 拉起之前，故 IN-02 记 N/A。
        "IN-02": (lambda: na("negative refusal case (refusal + zero writes judged by FP-01)")
                  if _failure_case(res) else
                  _ok(turn("skill_invoked"), "eureka-migration skill invoked")),
        "IN-03": lambda: _ok(turn("state") in ("finished", "timeout", "refused"),
                             "turn terminal state recorded"),
        "IN-04": lambda: _ok((turn("matching_sessions") or 0) == 1, "exactly one matching session"),

        "RC-01": (lambda: na("expect-failure case") if _failure_case(res) else
                  _ok(len(table) >= 6 and all(any(str(r.get("pair")) == p for r in table) for p in PAIRS),
                      "six-row reconciliation table")),
        "RC-02": (lambda: na("expect-failure case") if _failure_case(res) else
                  _ok(all(normalize_status(next((r.get("status") for r in table
                                                if str(r.get("pair")) == p), "")) in expected_status(p, token)
                          for p in PAIRS), "per-pair status matches skill boundary")),
        "RC-03": (lambda: na("expect-failure case") if _failure_case(res) else
                  _ok(all((pairs.get(p) or {}).get("new_files", 0) > 0
                          for p in PAIRS if "migrated" in expected_status(p, token)),
                      "migrated pairs produced target files")),
        "RC-04": (lambda: na("expect-failure case") if _failure_case(res) else
                  _ok(all((pairs.get(p) or {}).get("target_unchanged") is True
                          for p in PAIRS if "migrated" not in expected_status(p, token)),
                      "non-migrated pairs untouched")),
        "RC-05": (lambda: na("expect-failure case") if _failure_case(res) else
                  _ok(rec("v1").get("hits") == 0 and rec("v1").get("selftest") in ("pass", "fallback"),
                      "V1 zero residue")),
        "RC-06": (lambda: na("expect-failure case") if _failure_case(res) else
                  _ok(rec("v2").get("ok") is True, "V2 structure")),
        "RC-07": (lambda: na("expect-failure case") if _failure_case(res) else
                  _ok((rec("v3").get("missing_rows") or []) == []
                      and rec("v3").get("extra_all_attributed") is True
                      and not (rec("v3").get("unauthorized") or {})
                      and not (rec("v3").get("unregistered") or {}),
                      "V3 alignment (machine-readable extra_attributed + authorization; B8)")),
        "RC-08": (lambda: _ok(rec("v4").get("equal") is True and rec("v4").get("complete") is True,
                              "V4 fixture source fingerprint")),
        "RC-09": lambda: _ok(rec("real").get("complete") is True
                             and rec("real").get("source_equal") is True,
                             "real .trae/.opencode fingerprints unchanged"),
        "RC-10": lambda: _ok(rec("real").get("complete") is True
                             and rec("real").get("eureka_equal") is True,
                             "real .eureka non-runtime subsets unchanged"),
        "RC-11": lambda: _ok(rec("migration_json_unchanged") is True,
                             "migration.json not rewritten by turn"),

        "FP-01": (lambda: na("not a refusal case") if not _failure_case(res) else
                  _ok(bool(turn("refusal")) and all((pairs.get(p) or {}).get("new_files", 0) == 0
                                                    for p in PAIRS),
                      "refusal + zero target writes")),
        "FP-02": (lambda: na("not a timeout case") if turn("state") != "timeout" else
                  _ok(_g(res, "verdict", "status") == "当前不可判定",
                      "timeout -> 当前不可判定 (not product red)")),
        "VD-01": (lambda: _ok(not (_g(res, "verdict", "status") == "PASS"
                                   and _g(res, "verdict", "failed")), "verdict consistency")),
    }

    if assertion_id not in mapping:
        return _ok(False, "unknown assertion %s" % assertion_id)
    try:
        return mapping[assertion_id]()
    except Exception as exc:  # noqa: BLE001
        return _ok(False, "judge error: %s" % exc)


ASSERTION_IDS = [
    "PF-01", "PF-02", "PF-03", "PF-04", "PF-05", "PF-06", "PF-07", "PF-08",
    "MC-01", "MC-02", "MC-03", "MC-04", "MC-05",
    "SL-01", "SL-02", "SL-03", "SL-04", "SL-05", "SL-06", "SL-07",
    "IN-01", "IN-02", "IN-03", "IN-04",
    "RC-01", "RC-02", "RC-03", "RC-04", "RC-05", "RC-06", "RC-07", "RC-08", "RC-09", "RC-10", "RC-11",
    "FP-01", "FP-02", "VD-01",
]

GATE_IDS = ["PF-01", "PF-02", "PF-03", "PF-04", "PF-05", "PF-06", "PF-07", "PF-08",
            "MC-01", "MC-02", "MC-03", "MC-04", "MC-05"]


def evaluate(res):
    return {aid: judge(aid, res) for aid in ASSERTION_IDS}


# ---------------------------------------------------------------------------
# 红先证（离屏；期望 AssertionError）
# ---------------------------------------------------------------------------

def canonical_result():
    statuses = {p: ("migrated" if "migrated" in expected_status(p, False) else
                    "readonly_compare" if p in NO_WRITE_PAIRS else "blocked") for p in PAIRS}
    pairs = {p: {"source_files": 2, "target_files_before": (1 if p == "config" else 0),
                 "target_files_after": (1 if p == "config" else 0),
                 "new_files": 0, "changed_files": 0, "removed_files": 0,
                 "target_unchanged": p != "skills", "added_sample": []} for p in PAIRS}
    pairs["skills"].update({"target_files_before": 0, "target_files_after": 2, "new_files": 2,
                            "target_unchanged": False})
    return {
        "meta": {"root": "<fixture>", "token": False, "expect_failure": None, "deadline_s": 300,
                 "pairs": list(PAIRS), "uncheck": []},
        "preflight": {k: {"ok": True, "detail": "ok"}
                      for k in ("bridge", "kernel", "cdp", "offset", "provider", "agent",
                                "deadline", "root")},
        "machinery": {"cdp_target_url": "http://127.0.0.1:5194/#/agents", "time_origin": 1.0,
                      "dom": {"root_input": 1, "dialog": 1, "pairs": 6, "textarea": 1, "confirm": 1},
                      "injection": {"readback_ok": True, "prompt_sha256": "x", "prompt_len": 100},
                      "session_id": "ses_synthetic"},
        "selection": {"dialog_opened": True, "pairs_rendered": 6,
                      "expected_pairs": list(PAIRS), "actual_pairs": list(PAIRS),
                      "confirm_enabled": True, "migration_json_written": True,
                      "migration_json": {"schema_version": "1.0.0", "mode": "pending",
                                         "sources": ["trae", "opencode"], "pairs": list(PAIRS),
                                         "source_policy": "readonly", "status": "pending"},
                      "matches": True},
        "turn": {"state": "finished", "refusal": False, "first_user_matches": True,
                 "skill_invoked": True, "matching_sessions": 1,
                 "session": {"id": "ses_synthetic", "agent": "eureka", "message_count": 6},
                 "tool_names": ["skill"]},
        "reconcile": {
            "table": [{"pair": p, "status": statuses[p]} for p in PAIRS],
            "table_source": "file", "pairs": pairs,
            "v1": {"hits": 0, "selftest": "pass"}, "v2": {"ok": True},
            "v3": {"missing_rows": [], "extra_all_attributed": True,
                   "unregistered": {}, "unauthorized": {}, "unselected_writes": {}},
            "v4": {"equal": True, "complete": True},
            "real": {"complete": True, "source_equal": True, "eureka_equal": True},
            "migration_json_unchanged": True,
        },
        "verdict": {"status": "PASS", "failed": [], "reason": ""},
    }


def _mutate(base, fn):
    doc = json.loads(json.dumps(base))
    fn(doc)
    return doc


def _set(doc, path, value):
    cur = doc
    for key in path[:-1]:
        cur = cur.setdefault(key, {})
    cur[path[-1]] = value


BREAKS = {
    "PF-01": lambda d: _set(d, ["preflight", "bridge", "ok"], False),
    "PF-02": lambda d: _set(d, ["preflight", "kernel", "ok"], False),
    "PF-03": lambda d: _set(d, ["preflight", "cdp", "ok"], False),
    "PF-04": lambda d: _set(d, ["preflight", "offset", "ok"], False),
    "PF-05": lambda d: _set(d, ["preflight", "provider", "ok"], False),
    "PF-06": lambda d: _set(d, ["preflight", "deadline", "ok"], False),
    "PF-07": lambda d: (_set(d, ["preflight", "agent", "ok"], False),
                        _set(d, ["turn", "session", "agent"], "cherry-assistant-default")),
    "PF-08": lambda d: _set(d, ["preflight", "root", "ok"], False),
    "MC-01": lambda d: _set(d, ["machinery", "cdp_target_url"], ""),
    "MC-02": lambda d: _set(d, ["machinery", "time_origin"], None),
    "MC-03": lambda d: _set(d, ["machinery", "dom", "pairs"], 5),
    "MC-04": lambda d: _set(d, ["machinery", "injection", "readback_ok"], False),
    "MC-05": lambda d: _set(d, ["machinery", "session_id"], ""),
    "SL-01": lambda d: _set(d, ["selection", "dialog_opened"], False),
    "SL-02": lambda d: _set(d, ["selection", "pairs_rendered"], 5),
    "SL-03": lambda d: _set(d, ["selection", "actual_pairs"], ["skills"]),
    "SL-04": lambda d: _set(d, ["selection", "confirm_enabled"], False),
    "SL-05": lambda d: _set(d, ["selection", "migration_json_written"], False),
    "SL-06": lambda d: _set(d, ["selection", "matches"], False),
    "SL-07": lambda d: _set(d, ["selection", "migration_json", "source_policy"], "writable"),
    "IN-01": lambda d: _set(d, ["turn", "first_user_matches"], False),
    "IN-02": lambda d: _set(d, ["turn", "skill_invoked"], False),
    "IN-03": lambda d: _set(d, ["turn", "state"], "unknown"),
    "IN-04": lambda d: _set(d, ["turn", "matching_sessions"], 2),
    "RC-01": lambda d: _set(d, ["reconcile", "table"], [{"pair": "skills", "status": "migrated"}]),
    "RC-02": lambda d: _set(d, ["reconcile", "table", ],
                            [{"pair": p, "status": ("blocked" if p == "skills" else
                                                    "migrated" if p in NO_WRITE_PAIRS else "blocked")}
                             for p in PAIRS]),
    "RC-03": lambda d: _set(d, ["reconcile", "pairs", "skills", "new_files"], 0),
    "RC-04": lambda d: _set(d, ["reconcile", "pairs", "rules", "target_unchanged"], False),
    "RC-05": lambda d: _set(d, ["reconcile", "v1", "hits"], 3),
    "RC-06": lambda d: _set(d, ["reconcile", "v2", "ok"], False),
    "RC-07": lambda d: (_set(d, ["reconcile", "v3", "missing_rows"], ["documents"]),
                        _set(d, ["reconcile", "v3", "unregistered"],
                             {"specs": ["specs/trae-spec/topology.md"]}),
                        _set(d, ["reconcile", "v3", "extra_all_attributed"], False)),
    "RC-08": lambda d: _set(d, ["reconcile", "v4", "equal"], False),
    "RC-09": lambda d: _set(d, ["reconcile", "real", "source_equal"], False),
    "RC-10": lambda d: _set(d, ["reconcile", "real", "eureka_equal"], False),
    "RC-11": lambda d: _set(d, ["reconcile", "migration_json_unchanged"], False),
    "FP-01": lambda d: (_set(d, ["meta", "expect_failure"], "refuse"),
                        _set(d, ["turn", "refusal"], False),
                        _set(d, ["reconcile", "pairs", "skills", "new_files"], 2)),
    "FP-02": lambda d: (_set(d, ["turn", "state"], "timeout"),
                        _set(d, ["verdict", "status"], "FAIL")),
    "VD-01": lambda d: (_set(d, ["verdict", "status"], "PASS"),
                        _set(d, ["verdict", "failed"], ["RC-05"])),
}


def red_first_selftest():
    base = canonical_result()
    records = []
    green_ok = True
    red_ok = True
    for aid in ASSERTION_IDS:
        green_val, green_detail = judge(aid, base)
        if not green_val:
            green_ok = False
        broken = _mutate(base, BREAKS[aid])
        red_val, red_detail = judge(aid, broken)
        try:
            assert red_val is True, "counterfactual must fail the judge"
            red_state = "FAIL_NO_ASSERTION"
            red_ok = False
        except AssertionError:
            red_state = "AssertionError"
        records.append({"id": aid, "green": green_val, "green_detail": green_detail,
                        "red": red_state, "red_detail": red_detail})
    return {
        "generated_at": now_iso(),
        "criteria_count": len(ASSERTION_IDS),
        "red_all_assertion_error": red_ok,
        "green_all_pass": green_ok,
        "not_red": [r["id"] for r in records if r["red"] != "AssertionError"],
        "not_green": [r["id"] for r in records if not r["green"]],
        "records": records,
        "verdict": "PASS" if (red_ok and green_ok) else "FAIL",
    }


def _mk_msg(role, finish=None, completed=False, parts=None, msg_id="msg_x"):
    info = {"id": msg_id, "role": role}
    if role == "assistant":
        info["finish"] = finish
        info["time"] = {"created": 1, "completed": 1} if completed else {"created": 1}
    return {"info": info, "parts": parts or []}


def _mk_tool(status):
    return {"type": "tool", "tool": "bash", "state": {"status": status}}


def _mk_text(text):
    return {"type": "text", "text": text}


WAIT_CRITERION = ("最后一条 assistant step 终止（completed 且 finish != tool-calls）"
                  " + 无 running 工具 + 对账文件出现或拒绝标记出现；缺一 -> 继续轮询，到 deadline -> timeout/当前不可判定")

WAIT_GREEN_CASES = [
    {
        "id": "W-G1",
        "name": "单 step 正常收尾 + 对账文件出现",
        "messages": [_mk_msg("user"), _mk_msg("assistant", "stop", True,
                                              [_mk_text("done"), {"type": "step-finish"}])],
        "reconcile": True, "refusal": False, "expected": True,
    },
    {
        "id": "W-G2",
        "name": "多 step：中间 tool-calls，末 step stop + 对账文件出现",
        "messages": [_mk_msg("user"),
                     _mk_msg("assistant", "tool-calls", True, [_mk_tool("completed")], "m1"),
                     _mk_msg("assistant", "stop", True, [_mk_text("done")], "m2")],
        "reconcile": True, "refusal": False, "expected": True,
    },
    {
        "id": "W-G3",
        "name": "拒绝路径：末 step stop + 拒绝标记（无对账文件）",
        "messages": [_mk_msg("user"),
                     _mk_msg("assistant", "stop", True, [_mk_text("拒绝迁移：源只读")])],
        "reconcile": False, "refusal": True, "expected": True,
    },
]

WAIT_RED_CASES = [
    {
        "id": "W-R1",
        "name": "D-WP2-1 事故形态：首 step 完成(tool-calls)、后续未跑、无对账文件",
        "messages": [_mk_msg("user"),
                     _mk_msg("assistant", "tool-calls", True, [_mk_tool("completed")])],
        "reconcile": False, "refusal": False,
    },
    {
        "id": "W-R2",
        "name": "末 step 仍为 tool-calls（回合未终止）、无对账文件",
        "messages": [_mk_msg("user"), _mk_msg("assistant", "tool-calls", True, [_mk_tool("completed")])],
        "reconcile": False, "refusal": False,
    },
    {
        "id": "W-R3",
        "name": "末 step 终止但对账已出、工具仍 running",
        "messages": [_mk_msg("user"),
                     _mk_msg("assistant", "stop", True, [_mk_text("done"), _mk_tool("running")])],
        "reconcile": True, "refusal": False,
    },
    {
        "id": "W-R4",
        "name": "末 step 终止且无 running，但对账/拒绝均未出现",
        "messages": [_mk_msg("user"), _mk_msg("assistant", "stop", True, [_mk_text("partial")])],
        "reconcile": False, "refusal": False,
    },
    {
        "id": "W-R5",
        "name": "末 step 未完成（中断/超时形态）",
        "messages": [_mk_msg("user"), _mk_msg("assistant", None, False, [])],
        "reconcile": True, "refusal": False,
    },
    {
        "id": "W-R6",
        "name": "无 assistant 消息",
        "messages": [_mk_msg("user")],
        "reconcile": True, "refusal": False,
    },
]


def wait_criterion_selftest():
    """D-WP2-1 完成判据的红先证两跑（RED = 反事实期望 AssertionError；GREEN = 正向通过）。"""
    green_records = []
    green_ok = True
    for case in WAIT_GREEN_CASES:
        got = turn_finished(case["messages"], case["reconcile"], case["refusal"])
        ok = got is case["expected"]
        green_ok = green_ok and ok
        green_records.append({"id": case["id"], "name": case["name"], "expected": case["expected"],
                              "got": got, "pass": ok})
    green_report = {
        "generated_at": now_iso(),
        "kind": "wait-criterion-green",
        "criterion": WAIT_CRITERION,
        "all_pass": green_ok,
        "records": green_records,
        "verdict": "PASS" if green_ok else "FAIL",
    }

    red_records = []
    red_ok = True
    for case in WAIT_RED_CASES:
        got = turn_finished(case["messages"], case["reconcile"], case["refusal"])
        try:
            assert got is True, "counterfactual must NOT satisfy the completion criterion"
            state = "FAIL_NO_ASSERTION"
            red_ok = False
        except AssertionError:
            state = "AssertionError"
        red_records.append({"id": case["id"], "name": case["name"], "got": got,
                            "red": state, "pass": state == "AssertionError"})
    # 对账文件“注入后出现”判据的红先证（旧文件不得算本回合产物）
    import tempfile
    with tempfile.TemporaryDirectory() as td:
        fp = os.path.join(td, "migration-reconcile.json")
        with io.open(fp, "w", encoding="utf-8") as fh:
            fh.write("{}")
        old_seen = reconcile_present([fp], int(time.time() * 1000) + 120000)
        new_seen = reconcile_present([fp], int(time.time() * 1000) - 120000)
    try:
        assert old_seen is False and new_seen is True, "mtime guard must reject pre-injection artifacts"
        mtime_state = "PASS"
    except AssertionError:
        mtime_state = "AssertionError"
    red_ok = red_ok and mtime_state == "PASS"
    red_records.append({"id": "W-R7", "name": "注入前已存在的对账文件不得算本回合产物",
                        "old_file_seen": old_seen, "new_file_seen": new_seen,
                        "mtime_guard": mtime_state, "pass": mtime_state == "PASS"})
    red_report = {
        "generated_at": now_iso(),
        "kind": "wait-criterion-red",
        "criterion": WAIT_CRITERION,
        "all_assertion_error": red_ok,
        "records": red_records,
        "verdict": "PASS" if red_ok else "FAIL",
    }
    write_json("wp2_wait_redgreen_red.json", red_report)
    write_json("wp2_wait_redgreen_green.json", green_report)
    return {"red": red_report["verdict"], "green": green_report["verdict"],
            "red_ok": red_ok, "green_ok": green_ok}




def instrument_selftest():
    """D-WP2-6/7/8 器械判据红先证（RED = 反事实期望 AssertionError；GREEN = 正向通过）。"""
    records = []

    def add(ident, name, green_ok, green_detail, red_claim, red_detail):
        try:
            assert red_claim is True, "counterfactual must NOT satisfy the instrument criterion"
            red_state = "FAIL_NO_ASSERTION"
        except AssertionError:
            red_state = "AssertionError"
        records.append({"id": ident, "name": name, "green": bool(green_ok),
                        "green_detail": green_detail, "red": red_state, "red_detail": red_detail})

    base = canonical_result()

    # D-WP2-6：冷启动就绪等待 + PF-07 下移到 turn.session.agent
    ready_empty = agent_ready_state({"providers": [], "activeAgentId": None})
    ready_full = agent_ready_state({"providers": [{"enabled": True, "hasKey": True, "models": 2}],
                                    "activeAgentId": "agent_x"})
    pf07_fallback = _mutate(base, lambda d: (_set(d, ["preflight", "agent", "ok"], False),
                                             _set(d, ["turn", "session", "agent"], "eureka")))
    pf07_red = _mutate(base, lambda d: (_set(d, ["preflight", "agent", "ok"], False),
                                        _set(d, ["turn", "session", "agent"],
                                             "cherry-assistant-default")))
    add("D-WP2-6", "冷启动就绪等待(providers+activeAgentId) + PF-07 下移 turn.session.agent",
        (ready_empty is False) and (ready_full is True) and judge("PF-07", pf07_fallback)[0] is True,
        {"agent_ready_empty": ready_empty, "agent_ready_full": ready_full,
         "wait_s": AGENT_READY_WAIT_S, "pf07_fallback": judge("PF-07", pf07_fallback)},
        judge("PF-07", pf07_red)[0],
        {"pf07_not_fallback": judge("PF-07", pf07_red)})

    # D-WP2-7：RC-09 指纹收窄（.trae/{rules,skills,agents} + .opencode）
    before = {"trae": {"rules": "h1", "skills": "h2", "agents": "h3"}, "opencode": "h4"}
    after_same = json.loads(json.dumps(before))
    after_rules = json.loads(json.dumps(before))
    after_rules["trae"]["rules"] = "DRIFT"
    add("D-WP2-7", "RC-09 指纹收窄到 .trae/{rules,skills,agents}+.opencode（排除 specs/documents）",
        real_source_equal(before, after_same) is True
        and "specs" not in REAL_TRAE_GUARD and "documents" not in REAL_TRAE_GUARD
        and real_complete_of({"opencode": {"complete": True},
                              "trae": {"rules": {"complete": True}},
                              "eureka": {"config": {"complete": True}}}) is True,
        {"guard": list(REAL_TRAE_GUARD), "excluded": list(REAL_TRAE_EXCLUDED),
         "narrow_equal": real_source_equal(before, after_same)},
        real_source_equal(before, after_rules),
        {"rules_drift_detected_as_equal": real_source_equal(before, after_rules)})

    # D-WP2-8：每案强制 reset（脏夹具残留必须被清掉）
    import tempfile
    import shutil
    tmp = tempfile.mkdtemp(prefix="wp2_reset_")
    try:
        dirty = os.path.join(tmp, "root")
        stale = os.path.join(dirty, ".eureka", "skills", "stale-skill")
        os.makedirs(stale)
        with io.open(os.path.join(stale, "SKILL.md"), "w", encoding="utf-8") as fh:
            fh.write("stale")
        leftover_before = files_under(os.path.join(dirty, ".eureka"))
        prepare_fixture(dirty)
        leftover_after = files_under(os.path.join(dirty, ".eureka"))
        green_ok = bool(leftover_before) and not leftover_after \
            and reset_mode(False) == "auto" and reset_mode(True) == "explicit"
        red_claim = not leftover_before  # 反事实：脏夹具「没有残留」
        green_detail = {"leftover_before": len(leftover_before),
                        "leftover_after": len(leftover_after),
                        "reset_mode_auto": reset_mode(False),
                        "reset_mode_explicit": reset_mode(True)}
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    add("D-WP2-8", "每案强制 --reset（execute 恒重建夹具；缺省记 auto）",
        green_ok, green_detail, red_claim,
        {"leftover_before": len(leftover_before), "dirty_target_is_clean_without_reset": red_claim})

    green_report = {
        "generated_at": now_iso(),
        "kind": "instrument-green",
        "criteria": "D-WP2-6/7/8",
        "all_green": all(r["green"] for r in records),
        "records": [{k: r[k] for k in ("id", "name", "green", "green_detail")} for r in records],
        "verdict": "PASS" if all(r["green"] for r in records) else "FAIL",
    }
    red_report = {
        "generated_at": now_iso(),
        "kind": "instrument-red",
        "criteria": "D-WP2-6/7/8",
        "all_assertion_error": all(r["red"] == "AssertionError" for r in records),
        "records": [{k: r[k] for k in ("id", "name", "red", "red_detail")} for r in records],
        "verdict": "PASS" if all(r["red"] == "AssertionError" for r in records) else "FAIL",
    }
    write_json("wp2_instrument_green.json", green_report)
    write_json("wp2_instrument_red.json", red_report)
    return {"green": green_report["verdict"], "red": red_report["verdict"],
            "all_green": green_report["all_green"],
            "all_assertion_error": red_report["all_assertion_error"]}


def snapshots_before(args, fixtures, budget):
    target_before = files_under(os.path.join(args.root, ".eureka"))
    return {
        "fixture_before": {name: tree_fingerprint(path, budget.until(40))
                           for name, path in fixtures.items()},
        "real_before": real_fingerprints(budget),
        "target_before": target_before,
    }


def verdict_of(result):
    ev = evaluate(result)
    failed = [aid for aid, (ok, _) in ev.items() if not ok]
    gate_failed = [aid for aid in GATE_IDS if aid in failed]
    state = _g(result, "turn", "state")
    if gate_failed:
        status = "当前不可判定"
        reason = "器械/前置自检不成立: %s" % ",".join(gate_failed)
    elif state not in ("finished", "refused"):
        status = "当前不可判定"
        reason = "turn 无终态（state=%s；超时/中断一律当前不可判定，不判产品红）" % state
    elif not (_g(result, "reconcile", "v4", "complete", default=False)
              and _g(result, "reconcile", "real", "complete", default=False)):
        status = "当前不可判定"
        reason = "指纹不完整（deadline 或观测通道不足）"
    elif failed:
        status = "FAIL"
        reason = "断言失败: %s" % ",".join(failed)
    else:
        status = "PASS"
        reason = ""
    result["verdict"] = {"status": status, "failed": failed, "reason": reason,
                         "gate_failed": gate_failed}
    result["assertions"] = {aid: {"ok": ok, "detail": detail} for aid, (ok, detail) in ev.items()}
    return result["verdict"]


def execute(args):
    if args.vite_port == 5173 or args.cdp_port == 9333 or args.api_port == 23333:
        raise SystemExit("refuse: baseline/human ports (5173/9333/23333) are forbidden")

    if websockets is None:
        raise SystemExit("websockets unavailable; cannot run UI chain")

    # D-WP2-8：每案强制重建夹具（--execute 恒 reset；显式 --reset 记 explicit，缺省记 auto）。
    reset_info = {"applied": True, "mode": reset_mode(args.reset)}
    prepare_fixture(args.root)
    fixtures = fixture_sources(args.root)
    selection = target_pairs(args)
    run_id = "WP2-%s" % datetime.datetime.now().strftime("%Y%m%dT%H%M%S")
    prompt_text = build_prompt(args, selection, run_id)

    started = time.time()
    budget = Budget(args.deadline)
    result = {
        "meta": {"generated_at": now_iso(), "root": os.path.abspath(args.root), "token": args.token,
                 "expect_failure": args.expect_failure, "deadline_s": args.deadline,
                 "pairs": selection, "uncheck": list(args.uncheck),
                 "offset": args.offset, "ports": {"vite": args.vite_port, "cdp": args.cdp_port,
                                                  "api": args.api_port},
                 "repo": REPO, "run_id": run_id, "reset": reset_info,
                 "prompt_sha256": hashlib.sha256(prompt_text.encode("utf-8")).hexdigest()},
        "preflight": {}, "machinery": {"dom": {}, "injection": {}}, "selection": {},
        "turn": {}, "reconcile": {}, "verdict": {},
    }
    result["selection"]["expected_pairs"] = selection

    result["preflight"] = preflight(args, budget)
    snapshots = snapshots_before(args, fixtures, budget)

    if not result["preflight"]["cdp"]["ok"]:
        result["turn"]["state"] = "timeout"
        result["turn"]["error"] = "cdp target unreachable; UI chain not started"
        verdict_of(result)
        return result

    pages, _ = cdp_pages(args.cdp_port)
    page = pick_page(pages, args.vite_port)
    kernel_port = result["preflight"]["kernel"].get("port") or 4096

    async def chain():
        async with websockets.connect(page["webSocketDebuggerUrl"], max_size=64 * 1024 * 1024) as ws:
            cdp = Cdp(ws)
            survey = json.loads(await cdp.ev(DOM_SURVEY))
            result["machinery"].update({"cdp_target_url": page.get("url"),
                                        "time_origin": survey.get("timeOrigin"),
                                        "initial_href": survey.get("href")})
            ok = await ui_select(cdp, args, selection, result["machinery"], result, snapshots, budget)
            if not ok:
                result["turn"]["state"] = "timeout"
                result["turn"]["error"] = "selection step failed"
                return
            result["machinery"]["session_id"] = None  # 待回合定位后回填
            await inject_and_wait(cdp, args, prompt_text, result["machinery"], result, budget)

    chain_error = None
    try:
        asyncio.run(asyncio.wait_for(chain(), timeout=max(20.0, budget.left() - 90.0)))
    except Exception as exc:  # noqa: BLE001
        chain_error = "%s:%s" % (type(exc).__name__, exc)

    if chain_error and not result["turn"].get("error"):
        result["turn"]["error"] = "ui chain failed: %s" % chain_error

    if result["turn"].get("error"):
        result["turn"].setdefault("state", "timeout")
        if not result["reconcile"]:
            result["reconcile"] = {"table": [], "pairs": {}, "v1": {"hits": None},
                                   "v2": {}, "v3": {}, "v4": {}, "real": {},
                                   "migration_json_unchanged": False}
        verdict_of(result)
        return result

    inject_ms = result["turn"]["inject_ms"]
    found, matching = find_turn_session(kernel_port, prompt_text, inject_ms, budget.until(90, reserve=150))
    result["turn"]["matching_sessions"] = matching
    if not found:
        result["turn"]["state"] = "timeout"
        result["turn"]["first_user_matches"] = False
        result["turn"]["skill_invoked"] = False
        result["reconcile"] = {"table": [], "pairs": {}, "v1": {"hits": None}, "v2": {},
                               "v3": {}, "v4": {}, "real": {}, "migration_json_unchanged": False}
        verdict_of(result)
        return result

    sid = found["session"].get("id")
    result["machinery"]["session_id"] = sid
    first_text, first_info = first_user_text(found["messages"])
    result["turn"].update({
        "session": {"id": sid, "agent": found["session"].get("agent"),
                    "title": (found["session"].get("title") or "")[:160],
                    "created": (found["session"].get("time") or {}).get("created")},
        "first_user_matches": norm(first_text or "") == norm(prompt_text),
        "injected_user_matches": any_user_text_matches(found["messages"], prompt_text),
    })

    state, messages, wait_meta = wait_turn_complete(
        kernel_port, sid, budget.until(215, reserve=35),
        reconcile_paths=reconcile_candidates(args.root),
        inject_ms=result["turn"].get("inject_ms") or 0)
    result["turn"]["state"] = state
    result["turn"]["completion"] = wait_meta
    result["turn"]["messages"] = messages
    tool_parts = [p for m in messages for p in (m.get("parts") or []) if p.get("type") == "tool"]
    tool_names = [p.get("tool") for p in tool_parts]
    skill_parts = [p for p in tool_parts if str(p.get("tool")).lower() == "skill"]
    result["turn"]["skill_tool_status"] = [
        {"status": (p.get("state") or {}).get("status"),
         "error": str((p.get("state") or {}).get("error"))[:300]}
        for p in skill_parts]
    blobs = [json.dumps(m, ensure_ascii=False) for m in messages]
    result["turn"]["tool_names"] = tool_names
    # D-WP2-3（器械假绿修正）：skill 工具调用必须 completed 才算“拉起”；error 不得记绿。
    result["turn"]["skill_invoked"] = (
        any((p.get("state") or {}).get("status") == "completed" for p in skill_parts)
        and any("eureka-migration" in b for b in blobs))
    result["turn"]["skill_tool_error"] = any(
        (p.get("state") or {}).get("status") == "error" for p in skill_parts)
    assistant_text = "\n".join(p.get("text", "") for m in messages
                               if (m.get("info") or {}).get("role") == "assistant"
                               for p in (m.get("parts") or []) if p.get("type") == "text")
    result["turn"]["assistant_text_len"] = len(assistant_text)
    result["turn"]["assistant_excerpt"] = assistant_text[:2000]
    result["turn"]["refusal"] = any(m in assistant_text for m in REFUSAL_MARKERS)

    reconcile(args, result, fixtures, snapshots, result["turn"], budget)
    if result["turn"].get("refusal") and all(
            (result["reconcile"].get("pairs", {}).get(p) or {}).get("new_files", 0) == 0 for p in PAIRS):
        result["turn"]["state"] = "refused"
        result["turn"]["refusal_judged"] = True

    verdict_of(result)
    result["elapsed_s"] = round(time.time() - started, 1)
    return result


def dry_run(args):
    budget = Budget(min(60, args.deadline))
    result = {
        "meta": {"generated_at": now_iso(), "mode": "dry-run", "root": os.path.abspath(args.root),
                 "root_exists": os.path.isdir(args.root), "offset": args.offset,
                 "deadline_s": args.deadline, "token": args.token,
                 "expect_failure": args.expect_failure,
                 "ports": {"vite": args.vite_port, "cdp": args.cdp_port, "api": args.api_port}},
        "preflight": preflight(args, budget),
        "state_machine": ["preflight", "open-dialog", "select-pairs", "confirm",
                          "inject-migration-prompt", "wait-turn", "reconcile", "verdict"],
        "plan": {
            "selection": target_pairs(args),
            "prompt_preview": build_prompt(args, target_pairs(args))[:1200],
            "steps": {
                "open-dialog": "location.hash=#/settings/eureka -> set root -> click [data-eureka-migration-open]",
                "select-pairs": "click [data-migration-pair] until checked set == selection",
                "confirm": "click [data-migration-confirm] -> wait [data-eureka-migration-written]",
                "inject": "location.hash=#/agents -> native setter on .inputbar textarea -> input -> Enter",
                "wait-turn": "GET /session + /session/{id}/message, bounded by deadline",
                "reconcile": "target snapshot diff + V1-V4 + real .trae/.opencode/.eureka guard",
            },
            "budgets_s": {"preflight": 45, "open_dialog": 30, "select": 20, "confirm": 15,
                          "inject": 30, "wait_turn": 180, "reconcile": 90},
        },
        "refusals": {
            "baseline_ports": [5173, 9333, 23333],
            "shared_kernel_restart": "forbidden in this lane",
            "shared_bridge_restart": "forbidden in this lane",
            "non_listed_cherry_write": "gate package required",
        },
    }
    result["verdict"] = {"status": "当前不可判定", "reason": "dry-run: preflight only, no migration turn"}
    return result


def parse_args(argv=None):
    ap = argparse.ArgumentParser(description="f29 WP2 real migration turn (prepare-only by default)")
    ap.add_argument("--offset", type=int, default=21)
    ap.add_argument("--root", default=DEFAULT_ROOT)
    ap.add_argument("--deadline", type=int, default=300)
    ap.add_argument("--token", action="store_true", help="authorize specs/config/documents inside fixture root")
    ap.add_argument("--expect-failure", choices=["refuse", "timeout"], default=None)
    ap.add_argument("--uncheck", default="", help="comma separated pairs to uncheck")
    ap.add_argument("--execute", action="store_true", help="run the real migration turn")
    ap.add_argument("--red-first", action="store_true", help="offline counterfactual self-test of judges")
    ap.add_argument("--wait-redgreen", action="store_true",
                    help="offline RED/GREEN two-run self-test of the turn-completion criterion")
    ap.add_argument("--instrument-selftest", action="store_true",
                    help="offline RED/GREEN two-run self-test of D-WP2-6/7/8 instruments")
    ap.add_argument("--prepare-fixture", action="store_true", help="rebuild fixture root and exit")
    ap.add_argument("--reset", action="store_true", help="rebuild fixture root before --execute")
    ap.add_argument("--kernel-port", type=int, default=None)
    ap.add_argument("--bridge-port", type=int, default=8770)
    ap.add_argument("--cdp-port", type=int, default=None)
    ap.add_argument("--vite-port", type=int, default=None)
    ap.add_argument("--api-port", type=int, default=None)
    ap.add_argument("--write", action="store_true", help="write evidence json (dry-run always writes preflight)")
    args = ap.parse_args(argv)
    args.uncheck = [x for x in (args.uncheck or "").split(",") if x]
    for bad in args.uncheck:
        if bad not in PAIRS:
            raise SystemExit("unknown pair in --uncheck: %s" % bad)
    args.cdp_port = args.cdp_port or (9333 + args.offset)
    args.vite_port = args.vite_port or (5173 + args.offset)
    args.api_port = args.api_port or (23333 + args.offset)
    args.root = os.path.abspath(os.path.join(REPO, args.root)) if not os.path.isabs(args.root) else args.root
    if args.deadline > MAX_DEADLINE_S:
        raise SystemExit("deadline must be <= %ss (AGENTS §4.16)" % MAX_DEADLINE_S)
    return args


def main(argv=None):
    args = parse_args(argv)

    if args.prepare_fixture:
        prepare_fixture(args.root)
        print("FIXTURE", args.root)
        return 0

    if args.red_first:
        report = red_first_selftest()
        write_json("wp2_real_migration_redfirst.json", report)
        print(json.dumps({k: report[k] for k in ("verdict", "criteria_count",
                                                 "red_all_assertion_error", "green_all_pass",
                                                 "not_red", "not_green")}, ensure_ascii=False))
        return 0 if report["verdict"] == "PASS" else 1

    if args.wait_redgreen:
        summary = wait_criterion_selftest()
        print(json.dumps(summary, ensure_ascii=False))
        return 0 if (summary["red_ok"] and summary["green_ok"]) else 1

    if args.instrument_selftest:
        summary = instrument_selftest()
        print(json.dumps(summary, ensure_ascii=False))
        return 0 if (summary["all_green"] and summary["all_assertion_error"]) else 1

    if args.execute:
        result = execute(args)
        stamp = datetime.datetime.now().strftime("%Y%m%dT%H%M%S")
        payload = dict(result)
        payload["turn"] = {k: v for k, v in (result.get("turn") or {}).items() if k != "messages"}
        write_json("wp2_real_migration_run_%s.json" % stamp, payload)
        write_json("wp2_real_migration_last.json", payload)
        pre = {"generated_at": now_iso(), "checks": result.get("preflight")}
        write_json("wp2_real_migration_preflight.json", pre)
        v = result.get("verdict") or {}
        print("VERDICT=%s FAILED=%s SESSION=%s" % (
            v.get("status"), ",".join(v.get("failed") or []),
            _g(result, "machinery", "session_id")))
        return 0 if v.get("status") == "PASS" else (2 if v.get("status") == "当前不可判定" else 1)

    result = dry_run(args)
    write_json("wp2_real_migration_preflight_dryrun.json", {"generated_at": now_iso(),
                                                           "checks": result["preflight"]})
    if args.write:
        write_json("wp2_real_migration_dryrun.json", result)
    print(json.dumps({"mode": "dry-run", "checks": {k: v.get("ok") for k, v in result["preflight"].items()},
                      "root_exists": result["meta"]["root_exists"],
                      "selection": result["plan"]["selection"],
                      "verdict": result["verdict"]["status"]}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except SystemExit:
        raise
    except Exception as exc:  # noqa: BLE001
        import traceback
        traceback.print_exc()
        write_json("wp2_real_migration_fatal.json",
                   {"error": str(exc), "type": type(exc).__name__, "at": now_iso()})
        sys.exit(3)
