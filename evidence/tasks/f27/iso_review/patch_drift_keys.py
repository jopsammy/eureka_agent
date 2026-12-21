from pathlib import Path
# renderer
p = Path(r'D:\eureka_agent\cherry-studio-v1.9\src\renderer\src\services\subagent\__tests__\subagentState.test.ts')
s = p.read_text(encoding='utf-8')
old = "    const key = (t: { from: string[]; to: string[] }) => `${[...t.from].sort().join(',')}->${[...t.to].sort().join(',')}`"
new = "    const key = (t: { from: string[]; to: string[]; failureKind?: string[]; evidence?: string[] }) =>\n      `${[...t.from].sort().join(',')}->${[...t.to].sort().join(',')}|fk=${[...(t.failureKind ?? [])].sort().join(',')}|ev=${[...(t.evidence ?? [])].sort().join(',')}`"
assert old in s
s = s.replace(old, new, 1)
s = s.replace("    const contractSet = new Set((contract.properties.transitions.default as Array<{ from: string[]; to: string[] }>).map(key))", "    const contractSet = new Set((contract.properties.transitions.default as Array<{ from: string[]; to: string[]; failureKind?: string[]; evidence?: string[] }>).map(key))", 1)
p.write_text(s, encoding='utf-8')
# main
p = Path(r'D:\eureka_agent\cherry-studio-v1.9\src\main\services\agents\services\channels\__tests__\subagentState.main.test.ts')
s = p.read_text(encoding='utf-8')
old = "    const key = (t: { from: string[]; to: string[] }) => `${[...t.from].sort().join(',')}->${[...t.to].sort().join(',')}`"
new = "    const key = (t: { from: string[]; to: string[]; failureKind?: string[]; evidence?: string[] }) =>\n      `${[...t.from].sort().join(',')}->${[...t.to].sort().join(',')}|fk=${[...(t.failureKind ?? [])].sort().join(',')}|ev=${[...(t.evidence ?? [])].sort().join(',')}`"
assert old in s
s = s.replace(old, new, 1)
s = s.replace("      (contract.properties.transitions.default as Array<{ from: string[]; to: string[] }>).map(key)", "      (contract.properties.transitions.default as Array<{ from: string[]; to: string[]; failureKind?: string[]; evidence?: string[] }>).map(key)", 1)
p.write_text(s, encoding='utf-8')
# python
p = Path(r'D:\eureka_agent\modules\模块0_核适配层\test_u0_subagent_state.py')
s = p.read_text(encoding='utf-8')
old = '''        def key(t):
            return ",".join(sorted(t["from"])) + "->" + ",".join(sorted(t["to"]))'''
new = '''        def key(t):
            return (
                ",".join(sorted(t["from"])) + "->" + ",".join(sorted(t["to"]))
                + "|fk=" + ",".join(sorted(t.get("failureKind") or []))
                + "|ev=" + ",".join(sorted(t.get("evidence") or []))
            )'''
assert old in s
s = s.replace(old, new, 1)
p.write_text(s, encoding='utf-8')
print('drift keys updated')
