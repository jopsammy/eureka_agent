"""f30 R1 D3 identity assertions (channel A, static).

Usage:
  python assert_identity.py --root <dir> --expect pass|fail

exit 0 = all assertions pass; exit 1 = assertion failures; exit 2 = expectation mismatch.
"""

import argparse
import hashlib
import json
import pathlib
import re
import sys

import yaml

FILES = [
    'package.json',
    'electron-builder.yml',
    'packages/shared/config/constant.ts',
    'src/renderer/src/config/env.ts',
    'src/renderer/index.html',
    'src/renderer/miniWindow.html',
    'src/renderer/selectionAction.html',
    'src/renderer/selectionToolbar.html',
    'src/main/index.ts',
    'src/main/services/ProtocolClient.ts',
]

results = []


def check(carrier, locus, expected, actual):
    ok = actual == expected
    results.append({
        'carrier': carrier,
        'locus': locus,
        'expected': expected,
        'actual': actual,
        'verdict': 'PASS' if ok else 'FAIL',
    })
    return ok


def check_pred(carrier, locus, expected_repr, predicate, actual_repr):
    ok = bool(predicate)
    results.append({
        'carrier': carrier,
        'locus': locus,
        'expected': expected_repr,
        'actual': actual_repr,
        'verdict': 'PASS' if ok else 'FAIL',
    })
    return ok


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--root', default=r'D:\eureka_agent\cherry-studio-v1.9')
    ap.add_argument('--expect', choices=['pass', 'fail'], default='pass')
    args = ap.parse_args()
    root = pathlib.Path(args.root)

    missing = [f for f in FILES if not (root / f).exists()]
    if missing:
        print('MISSING FILES:', missing)
        return 2

    bytes_total = 0
    sha = {}
    for f in FILES:
        b = (root / f).read_bytes()
        bytes_total += len(b)
        sha[f] = hashlib.sha256(b).hexdigest()

    # A. package.json
    pkg = json.loads((root / 'package.json').read_text(encoding='utf-8'))
    check('package.json', 'name', 'EurekaAgent', pkg.get('name'))
    check('package.json', 'desktopName', 'EurekaAgent.desktop', pkg.get('desktopName'))
    check('package.json', 'author', 'Eureka Agent', pkg.get('author'))
    check_pred('package.json', 'homepage(absent)', 'key not present', 'homepage' not in pkg,
               'present=%r' % (pkg.get('homepage'),))
    check('package.json', 'version(unchanged)', '1.9.13', pkg.get('version'))
    check('package.json', 'description(unchanged)', 'A powerful AI assistant for producer.',
          pkg.get('description'))

    # B. electron-builder.yml
    eb = yaml.safe_load((root / 'electron-builder.yml').read_text(encoding='utf-8'))
    check('electron-builder.yml', 'appId', 'com.eurekaagent.app', eb.get('appId'))
    check('electron-builder.yml', 'productName', 'Eureka Agent', eb.get('productName'))
    check('electron-builder.yml', 'protocols[0].name', 'Eureka Agent', eb['protocols'][0]['name'])
    check('electron-builder.yml', 'protocols[0].schemes[0]', 'eurekaagent',
          eb['protocols'][0]['schemes'][0])
    check('electron-builder.yml', 'win.executableName', 'Eureka Agent',
          eb['win']['executableName'])
    check('electron-builder.yml', 'linux.executableName', 'EurekaAgent',
          eb['linux']['executableName'])
    check('electron-builder.yml', 'linux.desktop.entry.Name', 'Eureka Agent',
          eb['linux']['desktop']['entry']['Name'])
    check('electron-builder.yml', 'linux.desktop.entry.StartupWMClass', 'EurekaAgent',
          eb['linux']['desktop']['entry']['StartupWMClass'])
    check_pred('electron-builder.yml', 'linux.mimeTypes contains x-scheme-handler/eurekaagent',
               'present', 'x-scheme-handler/eurekaagent' in eb['linux']['mimeTypes'],
               repr(eb['linux']['mimeTypes']))
    relnotes = eb['releaseInfo']['releaseNotes']
    check_pred('electron-builder.yml', 'releaseInfo.en head',
               'Eureka Agent 1.9.13 - Agent, Model, and Reliability Updates',
               'Eureka Agent 1.9.13 - Agent, Model, and Reliability Updates' in relnotes,
               'present' if 'Eureka Agent 1.9.13 - Agent, Model, and Reliability Updates' in relnotes else 'missing')
    check_pred('electron-builder.yml', 'releaseInfo.zh-CN head',
               'Eureka Agent 1.9.13 - 智能体、模型与稳定性更新',
               'Eureka Agent 1.9.13 - 智能体、模型与稳定性更新' in relnotes,
               'present' if 'Eureka Agent 1.9.13 - 智能体、模型与稳定性更新' in relnotes else 'missing')
    eb_text = (root / 'electron-builder.yml').read_text(encoding='utf-8')
    check_pred('electron-builder.yml', 'no residual "Cherry Studio" literal',
               '0 occurrences', 'Cherry Studio' not in eb_text,
               '%d occurrences' % eb_text.count('Cherry Studio'))
    check_pred('electron-builder.yml', 'publish.url intentionally kept (B4)',
               'https://releases.cherry-ai.com', eb['publish']['url'] == 'https://releases.cherry-ai.com',
               repr(eb['publish']['url']))
    check_pred('electron-builder.yml', 'ripgrep dependency path untouched',
               '@cherrystudio/ripgrep present',
               any('@cherrystudio/ripgrep' in s for s in eb['asarUnpack']),
               'present' if any('@cherrystudio/ripgrep' in s for s in eb['asarUnpack']) else 'missing')

    # C. constant.ts
    ct = (root / 'packages/shared/config/constant.ts').read_text(encoding='utf-8')
    m = re.search(r"export const APP_NAME = '([^']*)'", ct)
    check('constant.ts', 'APP_NAME', 'Eureka Agent', m.group(1) if m else None)
    m = re.search(r"REDIRECT_URI: '([^']*)'", ct)
    check('constant.ts', 'REDIRECT_URI', 'eurekaagent://oauth/callback', m.group(1) if m else None)
    m = re.search(r"export const HOME_CHERRY_DIR = '([^']*)'", ct)
    check('constant.ts', 'HOME_CHERRY_DIR(intentionally kept)', '.cherrystudio',
          m.group(1) if m else None)

    # D. renderer env.ts
    env = (root / 'src/renderer/src/config/env.ts').read_text(encoding='utf-8')
    m = re.search(r"export const APP_NAME = '([^']*)'", env)
    check('renderer/env.ts', 'APP_NAME', 'Eureka Agent', m.group(1) if m else None)

    # E-H. html titles
    for rel, expected in [
        ('src/renderer/index.html', 'Eureka Agent'),
        ('src/renderer/miniWindow.html', 'Eureka Agent Quick Assistant'),
        ('src/renderer/selectionAction.html', 'Eureka Agent Selection Assistant'),
        ('src/renderer/selectionToolbar.html', 'Eureka Agent Selection Toolbar'),
    ]:
        text = (root / rel).read_text(encoding='utf-8')
        m = re.search(r'<title>(.*?)</title>', text, re.S)
        check(rel, '<title>', expected, m.group(1).strip() if m else None)

    # I. main/index.ts
    mi = (root / 'src/main/index.ts').read_text(encoding='utf-8')
    m = re.search(r"companyName: '([^']*)'", mi)
    check('main/index.ts', 'companyName', 'EurekaAgent', m.group(1) if m else None)
    m = re.search(r"productName: '([^']*)'", mi)
    check('main/index.ts', 'productName', 'EurekaAgent', m.group(1) if m else None)
    m = re.search(r"appendSwitch\('class', '([^']*)'\)", mi)
    check('main/index.ts', "appendSwitch('class')", 'EurekaAgent', m.group(1) if m else None)
    m = re.search(r"appendSwitch\('name', '([^']*)'\)", mi)
    check('main/index.ts', "appendSwitch('name')", 'EurekaAgent', m.group(1) if m else None)
    m = re.search(r"VITE_MAIN_BUNDLE_ID \|\| '([^']*)'", mi)
    check('main/index.ts', 'setAppUserModelId default', 'com.eurekaagent.app',
          m.group(1) if m else None)
    check_pred('main/index.ts', 'comment ~/.cherrystudio/bin/ intentionally kept',
               'present', '~/.cherrystudio/bin/' in mi,
               'present' if '~/.cherrystudio/bin/' in mi else 'missing')

    # J. ProtocolClient.ts
    pc = (root / 'src/main/services/ProtocolClient.ts').read_text(encoding='utf-8')
    m = re.search(r"export const CHERRY_STUDIO_PROTOCOL = '([^']*)'", pc)
    check('ProtocolClient.ts', 'CHERRY_STUDIO_PROTOCOL value', 'eurekaagent',
          m.group(1) if m else None)
    check_pred('ProtocolClient.ts', 'identifier CHERRY_STUDIO_PROTOCOL kept',
               'present', 'CHERRY_STUDIO_PROTOCOL' in pc,
               'present' if 'CHERRY_STUDIO_PROTOCOL' in pc else 'missing')
    m = re.search(r"DESKTOP_FILE_NAME = '([^']*)'", pc)
    check('ProtocolClient.ts', 'DESKTOP_FILE_NAME', 'eurekaagent-url-handler.desktop',
          m.group(1) if m else None)
    check_pred('ProtocolClient.ts', 'comment eurekaagent://data?',
               'eurekaagent://data? in comment', 'eurekaagent://data?' in pc,
               'present' if 'eurekaagent://data?' in pc else 'missing')
    check_pred('ProtocolClient.ts', 'comment eurekaagent:// URLs',
               'eurekaagent:// URLs in comment', 'eurekaagent:// URLs' in pc,
               'present' if 'eurekaagent:// URLs' in pc else 'missing')
    check_pred('ProtocolClient.ts', 'desktop entry Name', 'Name=Eureka Agent',
               'Name=Eureka Agent' in pc,
               'present' if 'Name=Eureka Agent' in pc else 'missing')
    check_pred('ProtocolClient.ts', 'no literal cherrystudio scheme value left',
               'no quoted cherrystudio protocol value',
               "'cherrystudio'" not in pc, "'cherrystudio' present" if "'cherrystudio'" in pc else 'absent')

    failures = [r for r in results if r['verdict'] == 'FAIL']
    for r in results:
        print('%-24s %-58s expected=%-58r actual=%-58r %s' %
              (r['carrier'], r['locus'], r['expected'], r['actual'], r['verdict']))

    selfcheck = {
        'root': str(root),
        'files_expected': len(FILES),
        'files_found': len(FILES) - len(missing),
        'bytes_total': bytes_total,
        'sha256': sha,
        'assertions_total': len(results),
        'assertions_passed': len(results) - len(failures),
        'assertions_failed': len(failures),
        'expect': args.expect,
        'instrument_selfcheck': 'OK' if (len(results) >= 40 and bytes_total > 50000) else 'INSTRUMENT-DEGRADED',
    }
    print('SELFCHECK ' + json.dumps(selfcheck, ensure_ascii=False))

    if args.expect == 'fail':
        if failures:
            print('RESULT red (expect=fail satisfied): failures=%d' % len(failures))
            return 1
        print('RESULT instrument contradiction: expect=fail but 0 failures')
        return 2
    if failures:
        print('RESULT red: failures=%d' % len(failures))
        return 1
    print('RESULT green: all %d assertions passed' % len(results))
    return 0


if __name__ == '__main__':
    sys.exit(main())
