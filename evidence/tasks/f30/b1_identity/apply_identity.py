import pathlib
import sys

ROOT = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else r'D:\eureka_agent\cherry-studio-v1.9')

PLAN = {
    'package.json': [
        ('"name": "CherryStudio",', '"name": "EurekaAgent",', 1),
        ('"desktopName": "CherryStudio.desktop",', '"desktopName": "EurekaAgent.desktop",', 1),
        ('"author": "support@cherry-ai.com",', '"author": "Eureka Agent",', 1),
        ('  "homepage": "https://github.com/CherryHQ/cherry-studio",\n', '', 1),
    ],
    'electron-builder.yml': [
        ('appId: com.kangfenmao.CherryStudio', 'appId: com.eurekaagent.app', 1),
        ('productName: Cherry Studio', 'productName: Eureka Agent', 1),
        ('  - name: Cherry Studio', '  - name: Eureka Agent', 1),
        ('      - cherrystudio', '      - eurekaagent', 1),
        ('  executableName: Cherry Studio', '  executableName: Eureka Agent', 1),
        ('  executableName: CherryStudio', '  executableName: EurekaAgent', 1),
        ('      Name: Cherry Studio', '      Name: Eureka Agent', 1),
        ('      StartupWMClass: CherryStudio', '      StartupWMClass: EurekaAgent', 1),
        ('    - x-scheme-handler/cherrystudio', '    - x-scheme-handler/eurekaagent', 1),
        ('    Cherry Studio 1.9.13 - Agent, Model, and Reliability Updates',
         '    Eureka Agent 1.9.13 - Agent, Model, and Reliability Updates', 1),
        ('    Cherry Studio 1.9.13 - 智能体、模型与稳定性更新',
         '    Eureka Agent 1.9.13 - 智能体、模型与稳定性更新', 1),
    ],
    'packages/shared/config/constant.ts': [
        ("export const APP_NAME = 'Cherry Studio'", "export const APP_NAME = 'Eureka Agent'", 1),
        ("'cherrystudio://oauth/callback'", "'eurekaagent://oauth/callback'", 1),
    ],
    'src/renderer/src/config/env.ts': [
        ("export const APP_NAME = 'Cherry Studio'", "export const APP_NAME = 'Eureka Agent'", 1),
    ],
    'src/renderer/index.html': [
        ('<title>Cherry Studio</title>', '<title>Eureka Agent</title>', 1),
    ],
    'src/renderer/miniWindow.html': [
        ('<title>Cherry Studio Quick Assistant</title>', '<title>Eureka Agent Quick Assistant</title>', 1),
    ],
    'src/renderer/selectionAction.html': [
        ('<title>Cherry Studio Selection Assistant</title>', '<title>Eureka Agent Selection Assistant</title>', 1),
    ],
    'src/renderer/selectionToolbar.html': [
        ('<title>Cherry Studio Selection Toolbar</title>', '<title>Eureka Agent Selection Toolbar</title>', 1),
    ],
    'src/main/index.ts': [
        ("companyName: 'CherryHQ',", "companyName: 'EurekaAgent',", 1),
        ("productName: 'CherryStudio',", "productName: 'EurekaAgent',", 1),
        ("appendSwitch('class', 'CherryStudio')", "appendSwitch('class', 'EurekaAgent')", 1),
        ("appendSwitch('name', 'CherryStudio')", "appendSwitch('name', 'EurekaAgent')", 1),
        ("'com.kangfenmao.CherryStudio'", "'com.eurekaagent.app'", 1),
    ],
    'src/main/services/ProtocolClient.ts': [
        ("export const CHERRY_STUDIO_PROTOCOL = 'cherrystudio'",
         "export const CHERRY_STUDIO_PROTOCOL = 'eurekaagent'", 1),
        ('cherrystudio://data?', 'eurekaagent://data?', 1),
        ('cherrystudio:// URLs', 'eurekaagent:// URLs', 1),
        ("'cherrystudio-url-handler.desktop'", "'eurekaagent-url-handler.desktop'", 1),
        ('Name=Cherry Studio', 'Name=Eureka Agent', 1),
    ],
}


def main() -> int:
    # pass 1: validate all counts without writing
    fails = []
    staged = {}
    for rel, reps in PLAN.items():
        p = ROOT / rel
        original = p.read_bytes().decode('utf-8')
        text = original
        for old, new, expected in reps:
            count = text.count(old)
            if count != expected:
                fails.append((rel, old, count, expected))
                continue
            text = text.replace(old, new)
        staged[rel] = (original, text)
    if fails:
        print('DRY-RUN FAILED — no file written')
        for item in fails:
            print(item)
        return 1
    # pass 2: write
    for rel, (original, text) in staged.items():
        if text != original:
            (ROOT / rel).write_bytes(text.encode('utf-8'))
            print(f'WRITTEN {rel} replacements={len(PLAN[rel])}')
        else:
            print(f'UNCHANGED {rel}')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
