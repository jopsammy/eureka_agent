from pathlib import Path
p = Path(r'D:\eureka_agent\cherry-studio-v1.9\src\renderer\src\pages\agents\hooks\useClusterTreeActions.ts')
s = p.read_text(encoding='utf-8')
old = "import { subagentStateRegistry } from '@renderer/services/subagent/subagentState'"
new = "import { subagentStateRegistry } from '../../../services/subagent/subagentState'"
assert old in s
p.write_text(s.replace(old, new), encoding='utf-8')
print('import changed')
