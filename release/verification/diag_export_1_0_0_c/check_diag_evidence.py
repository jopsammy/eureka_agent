# -*- coding: utf-8 -*-
import hashlib
import json
import os
import sys
import zipfile

sys.stdout.reconfigure(encoding='utf-8', errors='replace')

root = r'D:\eureka_agent\cherry-studio-v1.9\src\renderer\src\i18n\locales'
locales = {}
for name in ['zh-cn', 'en-us', 'zh-tw']:
    p = os.path.join(root, f'{name}.json')
    locales[name] = json.load(open(p, encoding='utf-8'))


def structure_keys(value, prefix=''):
    out = set()
    if isinstance(value, dict):
        for k, v in value.items():
            path = f'{prefix}.{k}' if prefix else k
            out.add(path)
            out |= structure_keys(v, path)
    return out


base_keys = structure_keys(locales['zh-cn'])
for name in ['en-us', 'zh-tw']:
    keys = structure_keys(locales[name])
    missing = sorted(base_keys - keys)
    extra = sorted(keys - base_keys)
    print(f'locale {name}: missing={len(missing)} extra={len(extra)}')
    assert not missing and not extra, (name, missing[:5], extra[:5])

for name in ['zh-cn', 'en-us', 'zh-tw']:
    d = locales[name]
    prewarm = d['eureka']['prewarm']['diagnostics']
    settings = d['settings']['data']['diagnostics']
    assert list(prewarm.keys()) == sorted(prewarm.keys()), (name, list(prewarm.keys()))
    assert list(settings.keys()) == sorted(settings.keys()), (name, list(settings.keys()))
    assert all(isinstance(v, str) and v.strip() for v in list(prewarm.values()) + list(settings.values()))
    print(f'locale {name}: diagnostics keys sorted & non-empty; prewarm={list(prewarm.keys())}; settings={list(settings.keys())}')

sample_dir = r'D:\eureka_agent\test_reports\diag_export_1_0_0_c\sample'
zip_path = os.path.join(sample_dir, 'sample-Eureka-Diagnostics.zip')
raw = open(zip_path, 'rb').read()
print('sample zip bytes:', len(raw), 'sha256:', hashlib.sha256(raw).hexdigest())
z = zipfile.ZipFile(zip_path)
names = z.namelist()
print('sample zip entries:', len(names))
assert 'diagnostic-summary.json' in names
for name in names:
    assert 'provider_keys' not in name.lower()
    assert 'secret' not in name.lower()
    assert 'api_key' not in name.lower()
blob = b'\n'.join(z.read(n) for n in names).decode('utf-8', 'replace')
markers = [
    'sk-REDACTED',
    'sk-SECRET2',
    'sk-env-secret',
    'kernel-secret-token',
    'contract-secret',
    'runtime-secret',
    'evt-secret',
]
found = [m for m in markers if m in blob]
print('secret marker hits:', found)
assert not found
summary = json.loads(z.read('diagnostic-summary.json').decode('utf-8'))
print('summary env redactions:', {k: v for k, v in summary['env'].items() if v == '<redacted>'})
print('summary runtime status token:', summary['runtime']['status'].get('token'))
print('summary manifest version:', summary['runtimeFiles']['manifest'].get('version'))
print('summary pth contains modules:', '..\\modules' in summary['runtimeFiles']['python313Pth']['content'])
print('ALL CHECKS PASS')
