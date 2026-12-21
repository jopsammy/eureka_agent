# -*- coding: utf-8 -*-
"""SB8 批次5b（E61/L1 双实例端到端）——验证探针。

对端 = 双实例端口谱隔离求值（端口选取/绑定/数据落点隔离机制的实际行为）。
观测面：runtime_ports*.json（运行时快照）+ HTTP 探活（/json/version、/health、/healthz）
        + SSE 流原文（日志锚行）+ netstat 独立反查（第二证据源）+ 数据落点目录存在性。
基线：①谱解析期望值（base+offset）②netstat 实际 LISTENING ③kill 前 A 健康快照。
I7：每个观测动作带发生性断言（端口命中数/会话 id 数/SSE 帧数），0 命中 => 当前不可判定。

子命令：snapshots | aliveness | portmatrix | chat | delegation | killB | recheck
"""
from __future__ import annotations

import glob
import json
import os
import re
import subprocess
import sys
import time
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
TEST_REPORTS = os.path.dirname(HERE)          # sb8_l3_e2e 的上级 = test_reports
ROOT = os.path.dirname(TEST_REPORTS)          # 项目根
sys.path.insert(0, TEST_REPORTS)
from lib import runtime_ports as _rp  # noqa: E402

# [批5 2026-10-03] 证据根目录参数化（env SB8_E2E_EV_ROOT）——批5 复验落
# evidence/SB8/L1_e59_f1/batch5/e2e/，避免覆盖批次5b（L3_e60_e61/e2e）历史证据。
EV = os.environ.get('SB8_E2E_EV_ROOT', os.path.join(
    ROOT, '.trae', 'documents', 'f14-session-abstraction',
    'evidence', 'SB8', 'L3_e60_e61', 'e2e'))
RAW = os.path.join(EV, 'raw')
os.makedirs(RAW, exist_ok=True)

TAG_A = 'dev-10'
TAG_B = 'self-iteration-20000'


def out(name: str, payload: dict) -> str:
    path = os.path.join(RAW, name)
    with open(path, 'w', encoding='utf-8') as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)
    return path


def http_get(url: str, timeout: float = 10, headers: dict | None = None):
    req = urllib.request.Request(url, headers=headers or {})
    t0 = time.time()
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            body = r.read(65536).decode('utf-8', 'replace')
            return {'ok': 200 <= r.status < 300, 'status': r.status,
                    'elapsed_ms': int((time.time() - t0) * 1000), 'body': body[:4000]}
    except urllib.error.HTTPError as e:
        return {'ok': False, 'status': e.code, 'elapsed_ms': int((time.time() - t0) * 1000),
                'body': e.read(2000).decode('utf-8', 'replace')}
    except Exception as e:
        return {'ok': False, 'status': None, 'elapsed_ms': int((time.time() - t0) * 1000),
                'error': f'{type(e).__name__}: {e}'}


def http_json(method: str, url: str, body: dict | None = None, timeout: float = 15,
              headers: dict | None = None):
    data = json.dumps(body).encode() if body is not None else None
    h = {'Content-Type': 'application/json'}
    h.update(headers or {})
    req = urllib.request.Request(url, data=data, headers=h, method=method)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            raw = r.read().decode('utf-8', 'replace')
            return {'ok': 200 <= r.status < 300, 'status': r.status,
                    'json': json.loads(raw) if raw else None}
    except urllib.error.HTTPError as e:
        raw = e.read().decode('utf-8', 'replace')
        return {'ok': False, 'status': e.code, 'body': raw[:1500]}
    except Exception as e:
        return {'ok': False, 'status': None, 'error': f'{type(e).__name__}: {e}'}


def netstat_listeners() -> dict:
    """独立反查源：port -> [pid]。与 runtime_ports.json 对平（对账收口）。"""
    listeners = {}
    # [探针级修复 2026-10-03] PYTHONUTF8=1 下 text=True 用 UTF-8 解码 GBK netstat 输出
    # 会令 reader 线程异常、stdout=None；改为收字节 + 多编码回退解码。
    p = subprocess.run(['netstat', '-ano'], capture_output=True,
                       creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
    raw = p.stdout or b''
    sysout = None
    for enc in ('utf-8', 'gbk', 'cp936'):
        try:
            sysout = raw.decode(enc)
            break
        except UnicodeDecodeError:
            continue
    if sysout is None:
        sysout = raw.decode('latin-1', 'replace')
    for line in sysout.splitlines():
        parts = line.split()
        if len(parts) >= 5 and parts[0].upper() == 'TCP' and parts[3].upper() == 'LISTENING':
            m = re.search(r':(\d+)$', parts[1])
            if m:
                listeners.setdefault(int(m.group(1)), set()).add(int(parts[4]))
    return {k: sorted(v) for k, v in listeners.items()}


def user_data_of(tag: str) -> str:
    base = os.path.join(ROOT, '.eureka-self-iteration', tag) \
        if tag.startswith('self-iteration') else os.path.join(ROOT, 'test_reports', 'instances', tag)
    return os.path.join(base, 'userData')


def api_key_of(tag: str) -> tuple[str | None, dict]:
    cache = os.path.join(user_data_of(tag), 'api-server-config-cache.json')
    info = {'path': cache, 'exists': os.path.isfile(cache)}
    if not info['exists']:
        return None, info
    with open(cache, 'r', encoding='utf-8') as f:
        cfg = json.load(f)
    info['enabled'] = cfg.get('enabled')
    info['port'] = cfg.get('port')
    info['apiKey_prefix'] = str(cfg.get('apiKey', ''))[:10] + '…(masked)'
    return cfg.get('apiKey'), info


def runtime_of(tag: str) -> dict:
    path = os.path.join(TEST_REPORTS, f'runtime_ports_{tag}.json')
    if not os.path.isfile(path):
        return {'path': path, 'exists': False}
    with open(path, 'r', encoding='utf-8') as f:
        data = json.load(f)
    data['path'] = path
    data['exists'] = True
    return data


def data_roots_of(tag: str) -> dict:
    base = os.path.join(ROOT, '.eureka-self-iteration', tag) \
        if tag.startswith('self-iteration') else os.path.join(ROOT, 'test_reports', 'instances', tag)
    checks = {
        'userData_dir': os.path.join(base, 'userData'),
        'agents_db': os.path.join(base, 'userData', 'Data', 'agents.db'),
        'ledger_events': os.path.join(base, 'events.jsonl'),
        'submission_ledger': os.path.join(base, 'submission_events.jsonl'),
        'bridge_log_dir': os.path.join(base, 'logs'),
        'kernel_config': os.path.join(base, 'opencode.json'),
        'opencode_data': os.path.join(base, 'opencode-data'),
    }
    return {k: {'path': v, 'exists': os.path.exists(v)} for k, v in checks.items()}


# ---------------------------------------------------------------- 子命令 ----

def cmd_snapshots():
    payload = {'asOf': time.strftime('%Y-%m-%d %H:%M:%S'), 'instances': {}}
    for tag in (TAG_A, TAG_B):
        rt = runtime_of(tag)
        listeners = netstat_listeners()
        ports = (rt.get('ports') or {}) if rt.get('exists') else {}
        reconcile = {}
        for name, p in ports.items():
            if p is None:
                reconcile[name] = {'port': None, 'listening': False}
                continue
            reconcile[name] = {'port': p, 'listening_pids': listeners.get(p, []),
                               'listening': p in listeners}
        key, key_info = api_key_of(tag)
        payload['instances'][tag] = {
            'runtime_ports': {k: rt.get(k) for k in
                              ('instanceTag', 'pid', 'asOf', 'mode', 'appVersion',
                               'spectrumOffset', 'exists')},
            'ports': ports,
            'reconcile_with_netstat': reconcile,
            'apiKey': key_info,
            'data_roots': data_roots_of(tag),
        }
    out('e2e_snapshots.json', payload)
    ok = all(i['runtime_ports'].get('exists') for i in payload['instances'].values())
    print(json.dumps({'snapshots_ok': ok,
                      'tags': {t: i['ports'] for t, i in payload['instances'].items()}}))
    return 0 if ok else 1


def cmd_aliveness():
    listeners = netstat_listeners()
    payload = {'asOf': time.strftime('%Y-%m-%d %H:%M:%S'), 'instances': {}}
    for tag in (TAG_A, TAG_B):
        rt = runtime_of(tag)
        ports = rt.get('ports') or {}
        cdp, api_p, bridge_p = ports.get('cdp'), ports.get('api'), ports.get('bridge')
        probe = {}
        if cdp:
            probe['cdp_json_version'] = http_get(f'http://127.0.0.1:{cdp}/json/version', timeout=8)
        if api_p:
            probe['api_health'] = http_get(f'http://127.0.0.1:{api_p}/health', timeout=8)
            probe['api_health_alt'] = http_get(f'http://127.0.0.1:{api_p}/api/health', timeout=8)
        # [探针级修复 2026-10-03] runtime_ports.bridge 是 TS 主进程 free_scan 结果：
        # Python 桥先从 env 绑定 base 口（8780/28770），TS 侧 free_scan 见其已占 →
        # 记录 base+1（8781/28771）⇒ 记录口≠实际口。桥的真实口以其 sidecar
        # bridge_instance.json 为准，并以 netstat 监听交叉核对（第二证据源）。
        bridge_actual = bridge_p
        sidecar = os.path.join(data_roots_of(tag)['bridge_log_dir']['path'], 'bridge_instance.json')
        if os.path.isfile(sidecar):
            try:
                with open(sidecar, 'r', encoding='utf-8') as f:
                    bridge_actual = int(json.load(f).get('bridgePort') or bridge_p)
            except (OSError, ValueError):
                bridge_actual = bridge_p
        if bridge_actual:
            probe['bridge_healthz'] = http_get(
                f'http://127.0.0.1:{bridge_actual}/healthz', timeout=8)
        verdict = {
            'cdp_ok': bool(probe.get('cdp_json_version', {}).get('ok')),
            'api_ok': bool(probe.get('api_health', {}).get('ok')
                           or probe.get('api_health_alt', {}).get('ok')),
            'bridge_ok': bool(probe.get('bridge_healthz', {}).get('ok')),
            'bridge_port_recorded': bridge_p,
            'bridge_port_actual': bridge_actual,
            'bridge_actual_listening': bool(bridge_actual in listeners),
            'ports_listening': {n: (p in listeners) for n, p in ports.items() if p},
        }
        payload['instances'][tag] = {'ports': ports, 'probe': probe, 'verdict': verdict}
    out('e2e_aliveness.json', payload)
    all_ok = all(all(v['verdict'].values()) for v in payload['instances'].values())
    print(json.dumps({'aliveness_all_ok': all_ok,
                      'detail': {t: v['verdict'] for t, v in payload['instances'].items()}}))
    return 0 if all_ok else 1


def cmd_portmatrix():
    rt_a, rt_b = runtime_of(TAG_A), runtime_of(TAG_B)
    pa = {f'A:{k}': v for k, v in (rt_a.get('ports') or {}).items()}
    pb = {f'B:{k}': v for k, v in (rt_b.get('ports') or {}).items()}
    vals_a = {v for v in pa.values() if v}
    vals_b = {v for v in pb.values() if v}
    inter = sorted(vals_a & vals_b)
    matrix = {'A_tag': rt_a.get('instanceTag'), 'B_tag': rt_b.get('instanceTag'),
              'A_ports': pa, 'B_ports': pb,
              'A_mode': rt_a.get('mode'), 'B_mode': rt_b.get('mode'),
              'A_offset': rt_a.get('spectrumOffset'), 'B_offset': rt_b.get('spectrumOffset'),
              'intersection': inter, 'disjoint': not inter}
    out('e2e_portmatrix.json', matrix)
    print(json.dumps(matrix, ensure_ascii=False))
    return 0 if matrix['disjoint'] else 1


def _pick_agent(api_base: str, key: str, tag: str):
    ls = http_json('GET', f'{api_base}/v1/agents?limit=100', headers={'x-api-key': key})
    # [探针级修复 2026-10-03] 本 API 分页响应键为 data（形如 {"data":[...],"total":N}），
    # 探针原只读 agents ⇒ 恒空。兼容两种键。
    j = ls.get('json') or {}
    agents = j.get('agents') or j.get('data') or []
    pick = next((a for a in agents if a.get('type') in ('code-agent', 'eureka')), None)
    if pick is None and agents:
        pick = agents[0]
    return ls, pick, len(agents)


def cmd_chat(tag: str, label: str, content: str, extra_out: str | None = None):
    key, key_info = api_key_of(tag)
    if not key:
        print(json.dumps({'error': 'no_api_key', 'key_info': key_info}))
        return 2
    rt = runtime_of(tag)
    api_p = (rt.get('ports') or {}).get('api')
    api_base = f'http://127.0.0.1:{api_p}'
    hdr = {'x-api-key': key}

    ls, agent, n_agents = _pick_agent(api_base, key, tag)
    if not agent:
        print(json.dumps({'error': 'no_agent', 'agents_count': n_agents,
                          'list_status': ls.get('status')}))
        return 2

    sess = http_json('POST', f'{api_base}/v1/agents/{agent["id"]}/sessions',
                     body={'model': agent.get('model'),
                           # [探针级修复 2026-10-03] createSession 契约必填 accessible_paths
                           'accessible_paths': agent.get('accessible_paths') or []},
                     headers=hdr, timeout=20)
    if not sess.get('ok'):
        print(json.dumps({'error': 'create_session_failed', 'resp': sess}))
        return 2
    session_id = sess['json']['id']

    t0 = time.time()
    frames, text_chars, tool_events, done_seen, error_frames = 0, 0, [], False, []
    raw_lines = []
    req = urllib.request.Request(
        f'{api_base}/v1/agents/{agent["id"]}/sessions/{session_id}/messages',
        data=json.dumps({'content': content}).encode(),
        headers={'Content-Type': 'application/json', **hdr}, method='POST')
    try:
        with urllib.request.urlopen(req, timeout=620) as r:
            for raw in r:
                line = raw.decode('utf-8', 'replace').rstrip('\n')
                raw_lines.append(line)
                if not line.startswith('data: '):
                    continue
                payload = line[6:]
                if payload == '[DONE]':
                    done_seen = True
                    break
                frames += 1
                try:
                    obj = json.loads(payload)
                except ValueError:
                    continue
                s = json.dumps(obj, ensure_ascii=False)
                if '"type":"tool' in s or '"type": "tool' in s or '"tool-call"' in s \
                        or 'subagent' in s.lower() or '"task"' in s:
                    tool_events.append(s[:400])
                if obj.get('type') == 'error':
                    error_frames.append(s[:400])
                # 文本量（AI SDK text part / delta）
                if '"text"' in s:
                    m = re.search(r'"text"\s*:\s*"((?:[^"\\]|\\.)*)"', s)
                    if m:
                        text_chars += len(m.group(1))
    except Exception as e:
        raw_lines.append(f'[PROBE-ERROR] {type(e).__name__}: {e}')
    elapsed = int(time.time() - t0)

    with open(os.path.join(RAW, extra_out or f'e2e_chat_{tag}_{label}.txt'),
              'w', encoding='utf-8') as f:
        f.write('\n'.join(raw_lines))

    result = {
        'tag': tag, 'label': label, 'agent_id': agent['id'], 'agent_type': agent.get('type'),
        'agent_model': agent.get('model'), 'session_id': session_id,
        'sse_frames': frames, 'text_chars': text_chars, 'tool_events_count': len(tool_events),
        'tool_events_sample': tool_events[:8], 'done_seen': done_seen,
        'error_frames': error_frames[:5], 'elapsed_s': elapsed,
        'assert': {
            'frames_ge_1': frames >= 1,
            'text_nonempty': text_chars > 0,
            'done_received': done_seen,
            'no_error_frame': not error_frames,
        },
    }
    out(f'e2e_chat_{tag}_{label}.json', result)
    ok = all(result['assert'].values())
    print(json.dumps({'chat_ok': ok, 'tag': tag, 'label': label,
                      'frames': frames, 'text_chars': text_chars,
                      'tools': len(tool_events), 'done': done_seen, 'elapsed_s': elapsed}))
    return 0 if ok else 1


def cmd_delegation(tag: str, label: str, content: str):
    rc = cmd_chat(tag, label, content, extra_out=f'e2e_delegation_{tag}.txt')
    # 委派硬证据：children 会话数 >= 1（ChildSessionCoordinator 侧）
    key, _ = api_key_of(tag)
    rt = runtime_of(tag)
    api_base = f'http://127.0.0.1:{(rt.get("ports") or {}).get("api")}'
    hdr = {'x-api-key': key}
    ls, agent, _ = _pick_agent(api_base, key, tag)
    children = None
    if agent:
        with open(os.path.join(RAW, f'e2e_chat_{tag}_{label}.json'), encoding='utf-8') as f:
            sess_id = json.load(f)['session_id']
        ch = http_json('GET',
                       f'{api_base}/v1/agents/{agent["id"]}/sessions/{sess_id}/children',
                       headers=hdr, timeout=15)
        children = {'status': ch.get('status'),
                    # [探针级修复 2026-10-03] listChildSessions 响应键为 data（{"data":[...]}）
                    'count': len((ch.get('json') or {}).get('children')
                                 or (ch.get('json') or {}).get('sessions')
                                 or (ch.get('json') or {}).get('data') or [])}
    payload = {'tag': tag, 'children_sessions': children,
               'assert': {'children_ge_1': bool(children and children['count'] >= 1)}}
    out(f'e2e_delegation_{tag}_children.json', payload)
    print(json.dumps({'delegation_children': children}))
    return rc


def cmd_killB():
    rt = runtime_of(TAG_B)
    pid = rt.get('pid')
    guard = {'pid': pid}
    if not pid:
        print(json.dumps({'error': 'no_pid_in_runtime_ports'}))
        return 2
    # 归属验证：pid 命令行须含 cherry-studio-v1.9 且 user-data-dir 落 B 的 base_dir（防误杀）
    p = subprocess.run(
        ['powershell', '-NoProfile', '-Command',
         f"(Get-CimInstance Win32_Process -Filter 'ProcessId={pid}').CommandLine"],
        capture_output=True, text=True,
        creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
    cmdline = p.stdout.strip()
    base_b = os.path.join(ROOT, '.eureka-self-iteration', TAG_B)
    listeners = netstat_listeners()
    b_ports = rt.get('ports') or {}
    # [探针级修复 2026-10-03] B 的 userData 经 env EUREKA_DEV_USER_DATA 注入（非 CLI flag），
    # 故 cmdline 无 userData 路径；补「pid 实监听 B 的 cdp/api」作为归属证据（第二证据源）。
    guard['cmdline_len'] = len(cmdline)
    guard['cmd_has_cherry'] = 'cherry-studio-v1.9' in cmdline
    guard['cmd_has_userdata_b'] = base_b.replace('\\', '\\\\') in cmdline or base_b in cmdline
    guard['listens_B_cdp'] = pid in listeners.get(b_ports.get('cdp'), [])
    guard['listens_B_api'] = pid in listeners.get(b_ports.get('api'), [])
    if not guard['cmd_has_cherry'] or not (guard['cmd_has_userdata_b']
                                           or guard['listens_B_cdp'] or guard['listens_B_api']):
        guard['verdict'] = 'ABORT_pid_ownership_unverified'
        out('e2e_killB.json', guard)
        print(json.dumps(guard))
        return 2
    t0 = time.time()
    subprocess.run(['taskkill', '/PID', str(pid), '/T', '/F'], capture_output=True,
                   creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
    time.sleep(10)
    rt2 = runtime_of(TAG_B)
    still = []
    for name, port in (rt2.get('ports') or {}).items():
        if port and _port_alive(port):
            still.append({name: port})
    guard.update({'killed_pid': pid, 'elapsed_s': int(time.time() - t0),
                  'B_ports_still_listening_after_10s': still,
                  'assert': {'B_ports_released': not still}})
    out('e2e_killB.json', guard)
    print(json.dumps({'killB_ok': not still, 'still_listening': still}))
    return 0 if not still else 1


def _port_alive(port: int) -> bool:
    import socket
    try:
        with socket.create_connection(('127.0.0.1', port), timeout=0.4):
            return True
    except OSError:
        return False


def cmd_recheck():
    """kill B 之后：A 仍健康（自愈不变量）。"""
    rt = runtime_of(TAG_A)
    ports = rt.get('ports') or {}
    payload = {'asOf': time.strftime('%Y-%m-%d %H:%M:%S'), 'A_ports': ports}
    # [探针级修复 2026-10-03] 桥实际口以 sidecar 为准（runtime_ports.bridge 为 free_scan 记录口）
    bridge_actual = ports.get('bridge')
    sidecar = os.path.join(data_roots_of(TAG_A)['bridge_log_dir']['path'], 'bridge_instance.json')
    if os.path.isfile(sidecar):
        try:
            with open(sidecar, 'r', encoding='utf-8') as f:
                bridge_actual = int(json.load(f).get('bridgePort') or bridge_actual)
        except (OSError, ValueError):
            bridge_actual = ports.get('bridge')
    payload['bridge_port_recorded'] = ports.get('bridge')
    payload['bridge_port_actual'] = bridge_actual
    payload['api_health'] = http_get(f'http://127.0.0.1:{ports.get("api")}/health', timeout=8)
    payload['cdp_json_version'] = http_get(
        f'http://127.0.0.1:{ports.get("cdp")}/json/version', timeout=8)
    payload['bridge_healthz'] = http_get(
        f'http://127.0.0.1:{bridge_actual}/healthz', timeout=8)
    payload['assert'] = {
        'A_api_healthy': payload['api_health'].get('ok'),
        'A_cdp_alive': payload['cdp_json_version'].get('ok'),
        'A_bridge_alive': payload['bridge_healthz'].get('ok'),
    }
    out('e2e_recheck_A.json', payload)
    ok = all(payload['assert'].values())
    print(json.dumps({'A_still_healthy': ok, 'detail': payload['assert']}))
    return 0 if ok else 1


def main():
    args = sys.argv[1:]
    cmd = args[0] if args else ''
    if cmd == 'snapshots':
        return cmd_snapshots()
    if cmd == 'aliveness':
        return cmd_aliveness()
    if cmd == 'portmatrix':
        return cmd_portmatrix()
    if cmd == 'chat':
        return cmd_chat(args[1], args[2], ' '.join(args[3:]))
    if cmd == 'delegation':
        return cmd_delegation(args[1], args[2], ' '.join(args[3:]))
    if cmd == 'killB':
        return cmd_killB()
    if cmd == 'recheck':
        return cmd_recheck()
    print('usage: e2e_probe.py snapshots|aliveness|portmatrix|chat <tag> <label> <content...>'
          '|delegation <tag> <label> <content...>|killB|recheck')
    return 64


if __name__ == '__main__':
    sys.exit(main())
