import json
import os
import pathlib
import re
import subprocess
import sys
import time
import urllib.request

ROOT = pathlib.Path(r'D:\eureka_agent')
INST = ROOT / 'test_reports' / 'instances' / 'dev-20'
LOG = INST / 'launcher_stdout.log'
RP = ROOT / 'test_reports' / 'runtime_ports_dev-20.json'
CDP = 'http://127.0.0.1:9353'
NO_WINDOW = 0x08000000


def port_owners(ports):
    out = subprocess.run(['netstat', '-ano', '-p', 'TCP'], capture_output=True, text=True).stdout
    mapping = {}
    for port in ports:
        pids = set()
        for line in out.splitlines():
            if re.search(r':%d\s' % port, line) and 'LISTENING' in line:
                parts = line.split()
                if parts:
                    pids.add(int(parts[-1]))
        mapping[str(port)] = sorted(pids)
    return mapping


def main():
    INST.mkdir(parents=True, exist_ok=True)
    stale = RP.exists()
    stale_info = {'exists_before': stale}
    if stale:
        st = RP.stat()
        stale_info.update({'mtime_before': st.st_mtime, 'pid_before': json.loads(RP.read_text(encoding='utf-8')).get('pid')})
        print('WARN stale runtime_ports_dev-20.json present:', json.dumps(stale_info))
    launch_ts = time.time()
    f = open(LOG, 'w', encoding='utf-8', errors='replace')
    env = dict(os.environ)
    env['EUREKA_SPECTRUM_OFFSET'] = '20'
    env['PYTHONIOENCODING'] = 'utf-8'
    p = subprocess.Popen(
        [sys.executable, str(ROOT / 'start_dev.py'), '--no-kill'],
        cwd=str(ROOT), env=env, stdout=f, stderr=subprocess.STDOUT,
        creationflags=NO_WINDOW if os.name == 'nt' else 0,
    )
    (INST / 'launcher_pid.txt').write_text(str(p.pid), encoding='utf-8')
    print('launcher_pid', p.pid)

    deadline = time.time() + 180
    last_err = None
    while time.time() < deadline:
        if p.poll() is not None:
            print('LAUNCHER EXITED early code=%s' % p.returncode)
            print((LOG.read_text(encoding='utf-8', errors='replace'))[-3000:])
            return 3
        try:
            with urllib.request.urlopen(CDP + '/json/version', timeout=2) as r:
                version = json.loads(r.read().decode('utf-8'))
            ready = {'cdp': version}
        except Exception as exc:  # noqa: BLE001
            last_err = repr(exc)
            ready = None
        fresh = RP.exists() and RP.stat().st_mtime >= launch_ts
        if ready and fresh:
            rp = json.loads(RP.read_text(encoding='utf-8'))
            result = {
                'ready': True,
                'launcher_pid': p.pid,
                'elapsed_sec': round(180 - (deadline - time.time()), 1),
                'runtime_ports': rp,
                'runtime_ports_fresh': True,
                'stale_file_before': stale_info,
                'cdp_version': ready['cdp'],
                'owners': port_owners([5193, 9353, 23353]),
            }
            print(json.dumps(result, ensure_ascii=False, indent=2))
            return 0
        time.sleep(2)
    print('TIMEOUT after 180s; last_err=%s; runtime_ports_exists=%s' % (last_err, RP.exists()))
    print((LOG.read_text(encoding='utf-8', errors='replace'))[-3000:])
    return 2


if __name__ == '__main__':
    sys.exit(main())
