# -*- coding: utf-8 -*-
"""W8 static validation: ghost include line removed, explicit include count -1."""
import re

CURRENT = r'D:\eureka_agent\cherry-studio-v1.9\vitest.config.ts'
PRESNAP = r'D:\eureka_agent\test_reports\f24\close_gap\presnap\cherry-studio-v1.9__vitest.config.ts'

pat = re.compile(r"^\s*'src/.*\.(?:test|spec)\.(?:ts|tsx)',$")


def read(path):
    with open(path, encoding='utf-8') as f:
        return f.read().splitlines()


old = read(PRESNAP)
new = read(CURRENT)
old_paths = [line for line in old if pat.match(line)]
new_paths = [line for line in new if pat.match(line)]

print('line_count presnap=%d current=%d' % (len(old), len(new)))
print('explicit_test_path_lines presnap=%d current=%d delta=%d'
      % (len(old_paths), len(new_paths), len(new_paths) - len(old_paths)))
print('ghost_present presnap=%s current=%s'
      % (any('GovernanceQuestionCard' in x for x in old_paths),
         any('GovernanceQuestionCard' in x for x in new_paths)))
print('next_file_comment_kept=%s'
      % any('S4.5 T7' in line for line in new))
print('next_file_include_kept=%s'
      % any('U6QuestionCard.test.tsx' in line for line in new_paths))
