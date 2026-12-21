# -*- coding: utf-8 -*-
"""Collect dev-95 evidence (counts only, no credential values)."""
import json
import pathlib
import sqlite3
import urllib.error
import urllib.request

ROOT = pathlib.Path(r'D:\eureka_agent')
OUT = ROOT / 'test_reports' / 'f41' / 'seed_fix'
TAG = 'dev-95'
UD = ROOT / 'test_reports' / 'instances' / TAG / 'userData'
DB = UD / 'Data' / 'agents.db'
LOGS = UD / 'logs'


def app_log_counts():
    keys = ['\u914d\u7f6e seed \u5df2\u8bfb\u53d6', 'no bound model', 'No syncable providers',
            'already synced', 'kernel provider synced', 'Created built-in eureka agent',
            'GetHistory: kernel fetch failed']
    txt = ''
    if LOGS.is_dir():
        for f in sorted(LOGS.glob('app*.log')):
            txt += f.read_text(encoding='utf-8', errors='replace')
    return {k: txt.count(k) for k in keys}


def db_snapshot():
    con = sqlite3.connect('file:%s?mode=ro' % DB.as_posix(), uri=True, timeout=8)
    try:
        return {
            'sessions': con.execute('select count(*) from sessions').fetchone()[0],
            'session_messages': con.execute('select count(*) from session_messages').fetchone()[0],
            'agents': [list(r) for r in con.execute('select id, type, model from agents')],
            'session_rows': [list(r) for r in con.execute('select id, name, agent_session_id from sessions')],
        }
    finally:
        con.close()


def kernel_probe():
    out = {}
    try:
        cfg = json.loads(urllib.request.urlopen('http://127.0.0.1:23336/config', timeout=5).read())
        prov = cfg.get('provider') or {}
        out['config_provider_keys'] = sorted(prov.keys())
        out['config_models'] = sorted((prov.get('Cherry-deepseek') or {}).get('models', {}).keys())
        out['config_model'] = cfg.get('model')
    except Exception as exc:  # noqa: BLE001
        out['config_err'] = type(exc).__name__
    try:
        lst = json.loads(urllib.request.urlopen('http://127.0.0.1:23336/session?limit=5', timeout=5).read())
        out['kernel_sessions_listed'] = len(lst.get('sessions') or [])
    except Exception as exc:  # noqa: BLE001
        out['session_list_err'] = type(exc).__name__
    for sid in ('ses_nsol4es4jrfogq672qeqajul', 'ses_emtnsbs763r42a7tj4keasfg'):
        try:
            urllib.request.urlopen('http://127.0.0.1:23336/session/' + sid, timeout=5)
            out['get_' + sid] = 200
        except urllib.error.HTTPError as exc:
            out['get_' + sid] = exc.code
        except Exception as exc:  # noqa: BLE001
            out['get_' + sid] = type(exc).__name__
    return out


evidence = {
    'tag': TAG,
    'seed_file_exists_after_boot': (UD / 'eureka_config_seed.json').exists(),
    'app_log_counts': app_log_counts(),
    'db': db_snapshot(),
    'kernel': kernel_probe(),
    'dom_observed': {
        'has_unbound_model': True,
        'has_history_failed': False,
        'alert_text': 'Eureka Agent \u672a\u7ed1\u5b9a\u6a21\u578b / \u8bf7\u5728\u8bbe\u7f6e \u2192 \u670d\u52a1\u5546\uff08Provider\uff09\u4e2d\u914d\u7f6e\u6a21\u578b\u540e\uff0c\u518d\u56de\u5230\u8fd9\u91cc\u5f00\u59cb\u5bf9\u8bdd\u3002',
        'store_providers': 1, 'store_enabled_with_key': 1,
        'store_default_model': 'deepseek:deepseek-v4-flash'
    }
}
(OUT / 'dev95_evidence.json').write_text(json.dumps(evidence, ensure_ascii=False, indent=2), encoding='utf-8')
print(json.dumps(evidence, ensure_ascii=False, indent=2))
