// 依赖 DAG 静态断言（F7 G-0 Task 0.3；模块9 AGENTS.md §3.2 的机械化落点）
// 钉死四条硬边界：
//   ① shared/ 零 Electron、零 Node 特有 API（三上下文通用）
//   ② 模块9 不导入其他 modules/ 内部实现、不被跨模块相对导入（与模块8 零依赖边）
//   ③ host ↔ client 零源码级 import（仅 MessagePort 契约消息）
//   ④ 检测能力自证（负 fixture 必须命中，防断言形同虚设——先红机制内置）
import { describe, it, expect } from 'vitest';
import * as fs from 'node:fs';
import * as path from 'node:path';

const SRC_ROOT = path.resolve(__dirname, '..', '..');

// ---------- 扫描器（纯函数，可被负 fixture 直接调用自证） ----------
const FORBIDDEN_IN_SHARED: Array<{ name: string; re: RegExp }> = [
  { name: 'electron', re: /\belectron\b/ },
  { name: 'node-builtin-import', re: /(?:import|from|require\()\s*['"]node:/ },
  { name: 'bare-builtin-import', re: /(?:import|from|require\()\s*['"](?:fs|path|os|child_process|worker_threads|process)['"]/ },
  { name: 'process-usage', re: /\bprocess\s*\./ },
  { name: 'Buffer-usage', re: /\bBuffer\b/ },
  { name: '__dirname', re: /__dirname/ },
  { name: 'require-call', re: /\brequire\s*\(/ },
];

const FORBIDDEN_CROSS_MODULE: Array<{ name: string; re: RegExp }> = [
  { name: 'import-模块8', re: /模块8/ },
  { name: 'import-cherry', re: /cherry-studio/ },
  { name: 'import-other-module', re: /from\s+['"][^'"]*modules[\\/]模块(?!9)/ },
  { name: 'escape-module-root', re: /from\s+['"](?:\.\.[\\/]){3,}/ },
];

export interface Violation { file: string; line: number; rule: string; text: string }

export function scanContent(file: string, content: string, rules: Array<{ name: string; re: RegExp }>): Violation[] {
  const out: Violation[] = [];
  const lines = content.split(/\r?\n/);
  lines.forEach((text, i) => {
    const trimmed = text.trim();
    if (trimmed.startsWith('//') || trimmed.startsWith('*')) return; // 注释行放行
    for (const rule of rules) {
      if (rule.re.test(text)) out.push({ file, line: i + 1, rule: rule.name, text: trimmed });
    }
  });
  return out;
}

function listTsFiles(dir: string): string[] {
  if (!fs.existsSync(dir)) return [];
  const out: string[] = [];
  for (const entry of fs.readdirSync(dir, { withFileTypes: true })) {
    const full = path.join(dir, entry.name);
    if (entry.isDirectory()) {
      if (entry.name === '__tests__' || entry.name === 'node_modules') continue;
      out.push(...listTsFiles(full));
    } else if (/\.tsx?$/.test(entry.name)) {
      out.push(full);
    }
  }
  return out;
}

function scanDir(dir: string, rules: Array<{ name: string; re: RegExp }>): Violation[] {
  return listTsFiles(dir).flatMap((f) => scanContent(f, fs.readFileSync(f, 'utf8'), rules));
}

// ---------- 断言 ----------
describe('依赖 DAG 静态断言（AGENTS.md §3.2）', () => {
  it('① shared/ 零 Electron、零 Node 特有 API', () => {
    const violations = scanDir(path.join(SRC_ROOT, 'shared'), FORBIDDEN_IN_SHARED);
    expect(violations).toEqual([]);
  });

  it('② 全模块零跨模块导入边（模块8/cherry/其他模块/逃逸模块根）', () => {
    const violations = scanDir(SRC_ROOT, FORBIDDEN_CROSS_MODULE);
    expect(violations).toEqual([]);
  });

  it('③ host ↔ client 零源码级 import（仅 MessagePort）', () => {
    const hostFiles = listTsFiles(path.join(SRC_ROOT, 'host'));
    const clientFiles = listTsFiles(path.join(SRC_ROOT, 'client'));
    const hostToClient = hostFiles.flatMap((f) =>
      scanContent(f, fs.readFileSync(f, 'utf8'), [{ name: 'host-imports-client', re: /from\s+['"][^'"]*client[\\/]/ }]),
    );
    const clientToHost = clientFiles.flatMap((f) =>
      scanContent(f, fs.readFileSync(f, 'utf8'), [{ name: 'client-imports-host', re: /from\s+['"][^'"]*host[\\/]/ }]),
    );
    expect([...hostToClient, ...clientToHost]).toEqual([]);
  });

  it('④ 检测能力自证：负 fixture 必须命中（断言非虚设）', () => {
    const evil = [
      `import { app } from 'electron';`,
      `import * as fs from 'node:fs';`,
      `const p = process.pid;`,
      `import x from '../../../escape';`,
    ].join('\n');
    expect(scanContent('evil.ts', evil, FORBIDDEN_IN_SHARED).length).toBeGreaterThanOrEqual(3);
    expect(scanContent('evil.ts', evil, FORBIDDEN_CROSS_MODULE).length).toBeGreaterThanOrEqual(1);
  });
});
