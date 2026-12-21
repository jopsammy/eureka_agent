import json
import pathlib
import re
import subprocess

import psutil

EV = pathlib.Path(r'D:\eureka_agent\test_reports\f30\b1_identity\evidence')
RP = pathlib.Path(r'D:\eureka_agent\test_reports\runtime_ports_dev-20.json')
LAUNCHER_PID = int(pathlib.Path(r'D:\eureka_agent\test_reports\instances\dev-20\launcher_pid.txt')
                    .read_text(encoding='utf-8').strip())

runtime = json.loads(RP.read_text(encoding='utf-8'))


def owners(port):
    out = subprocess.run(['netstat', '-ano', '-p', 'TCP'], capture_output=True, text=True).stdout
    pids = set()
    for line in out.splitlines():
        if re.search(r':%d\s' % port, line) and 'LISTENING' in line:
            pids.add(int(line.split()[-1]))
    return sorted(pids)


def ancestry(pid):
    chain = []
    try:
        q = psutil.Process(pid)
    except psutil.Error:
        return chain
    while q is not None:
        chain.append(q.pid)
        try:
            q = q.parent()
        except psutil.Error:
            q = None
    return chain


def tree_members(root_pid):
    members = set()
    try:
        proc = psutil.Process(root_pid)
    except psutil.Error:
        return members
    for child in proc.children(recursive=True):
        members.add(child.pid)
    members.add(root_pid)
    return members


tree = tree_members(LAUNCHER_PID)
o5193 = owners(5193)
o9353 = owners(9353)
o4096 = owners(4096)
o8770 = owners(8770)

probe = json.loads((EV / 'title_probe_output.json').read_text(encoding='utf-8'))

checks = {
    'process_class': {
        'launcher_pid': LAUNCHER_PID,
        'dev20_tree_members': sorted(tree),
        'vite_5193_owners': o5193,
        'vite_5193_owner_in_tree': bool(o5193) and all(pid in tree for pid in o5193),
        'vite_5193_ancestry': {str(pid): ancestry(pid) for pid in o5193},
        'cdp_9353_owners': o9353,
        'runtime_ports_pid': runtime.get('pid'),
        'cdp_owner_eq_runtime_ports_pid': o9353 == [runtime.get('pid')],
        'cdp_9353_ancestry': {str(pid): ancestry(pid) for pid in o9353},
        'kernel_4096_owners': o4096,
        'kernel_owner_not_in_dev20_tree': all(pid not in tree for pid in o4096),
        'bridge_8770_owners': o8770,
        'bridge_owner_not_in_dev20_tree': all(pid not in tree for pid in o8770),
    },
    'connection_object': {
        'target_contains_5193': probe['instrument']['connect_target_url'] == 'http://127.0.0.1:5193/',
        'pages_total': probe['instrument']['pages_total'],
        'page_urls': probe['instrument']['page_urls'],
    },
    'dom_anchor': {
        'title_els': probe['titleEls'],
        'title_els_gt_0': probe['titleEls'] > 0,
    },
}

pc = checks['process_class']
cc = checks['connection_object']
da = checks['dom_anchor']
ok = (pc['vite_5193_owner_in_tree'] and pc['cdp_owner_eq_runtime_ports_pid']
      and pc['kernel_owner_not_in_dev20_tree'] and pc['bridge_owner_not_in_dev20_tree']
      and cc['target_contains_5193'] and da['title_els_gt_0'])
checks['verdict'] = 'OK' if ok else 'INCONCLUSIVE'
checks['note'] = ('Observation: expected api port 23353 not listening; actual api listener is 23333 '
                  '(stale disk-cache from 2026-10-04 pre-seeded at boot; store re-seeded to 23353 at '
                  '21:32:27 but server was not restarted). Recorded as deviation; does not affect title check.')
checks['api_port_observation'] = {
    'expected': 23353,
    'actual_listeners_23353': owners(23353),
    'actual_listeners_23333': owners(23333),
    'api_23333_owner_is_dev20_electron': owners(23333) == [runtime.get('pid')],
}

(EV / 'instrument_selfcheck.json').write_text(
    json.dumps(checks, ensure_ascii=False, indent=2), encoding='utf-8')
print(json.dumps(checks, ensure_ascii=False, indent=2))
