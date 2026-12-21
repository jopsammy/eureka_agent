import hashlib
import json
import os
import pathlib

cherry = pathlib.Path(r'D:\eureka_agent\cherry-studio-v1.9')
outdir = pathlib.Path(r'D:\eureka_agent\test_reports\packaging_prep_20261218\version_bump')


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest().upper()


SKIP_DIRS = {
    'node_modules', '.git', 'out', 'dist', 'evidence', 'playwright-report',
    'sandbox', 'test_reports', 'vitest-r15-tmp', '.context', '.trae', 'docs',
}
BIN_EXT = {
    '.png', '.jpg', '.jpeg', '.ico', '.icns', '.gif', '.webp', '.exe', '.dll',
    '.node', '.zip', '.gguf', '.wasm', '.ttf', '.otf', '.mp3', '.wav', '.mp4',
    '.pdf', '.map', '.asar', '.7z',
}
hits = []
scanned = 0
for root, dirs, files in os.walk(cherry):
    rp = pathlib.Path(root)
    relparts = rp.relative_to(cherry).parts
    dirs[:] = [d for d in dirs if d not in SKIP_DIRS and not d.startswith('out-offset-')]
    if relparts[:1] == ('resources',) and len(relparts) >= 2 and relparts[1] in {'runtime', 'vendor', 'models', 'llama', 'python', 'node', 'git'}:
        dirs[:] = []
        continue
    for f in files:
        p = rp / f
        if p.suffix.lower() in BIN_EXT:
            continue
        try:
            if p.stat().st_size > 2 * 1024 * 1024:
                continue
            txt = p.read_text(encoding='utf-8')
        except Exception:
            continue
        scanned += 1
        for i, line in enumerate(txt.splitlines(), 1):
            if '1.9.13' in line:
                hits.append(f'{p.relative_to(cherry)}:{i}: {line.strip()}')

lines = []
lines.append('# 1.9.13 reference scan in cherry-studio-v1.9 (config/scripts/resources/src/packaging; node_modules/out*/dist/test artifacts excluded)')
lines.append(f'files_scanned={scanned}')
lines.append(f'total_hits={len(hits)}')
lines.extend(hits)
lines.append('')
lines.append('# electron-builder.yml artifactName/productName lines')
eb = (cherry / 'electron-builder.yml').read_text(encoding='utf-8').splitlines()
for i, line in enumerate(eb, 1):
    if 'artifactName' in line or 'productName' in line:
        lines.append(f'electron-builder.yml:{i}: {line}')
lines.append('')
lines.append('# package.json key fields (post-change)')
pkg = json.loads((cherry / 'package.json').read_text(encoding='utf-8'))
for k in ['name', 'version', 'packageManager']:
    lines.append(f'package.json.{k} = {pkg.get(k)!r}')
lines.append('')
lines.append('# preflight version assertions check')
pf = (cherry / 'scripts' / 'packaging-preflight.js').read_text(encoding='utf-8')
vlines = [(i, l.strip()) for i, l in enumerate(pf.splitlines(), 1) if 'version' in l.lower() and ('1.9' in l or '1.0' in l or 'pkg.version' in l)]
lines.append('preflight version-specific assertions lines: ' + (json.dumps(vlines, ensure_ascii=False) if vlines else 'none'))
lines.append('')
lines.append('# pnpm-lock.yaml importer root version presence')
lock = (cherry / 'pnpm-lock.yaml').read_text(encoding='utf-8')
has_root = '1.9.13' in lock or '1.0.0-a' in lock
lines.append(f'pnpm-lock.yaml contains 1.9.13 or 1.0.0-a: {has_root}')
locklines = lock.splitlines()
idx = next(i for i, l in enumerate(locklines) if l.strip() == 'importers:')
lines.extend(locklines[idx:idx + 5])
(outdir / 'reference_scan.txt').write_text('\n'.join(lines) + '\n', encoding='utf-8')
print('\n'.join(lines))
print()

files = [
    cherry / 'package.json',
    cherry / 'electron-builder.yml',
    cherry / 'scripts' / 'packaging-preflight.js',
    cherry / 'pnpm-lock.yaml',
]
manifest = ['# sha256 manifest (key files, post-change)']
for p in files:
    manifest.append(f'{sha(p)}  {p}')
(outdir / 'file_sha256_manifest.txt').write_text('\n'.join(manifest) + '\n', encoding='utf-8')
print('\n'.join(manifest))
