import re
import sys

t = open(r'宣传模块\tests\test_offline.py', encoding='utf-8').read()
lines = t.split('\n')


def show(name):
    for i, l in enumerate(lines):
        if re.match(r'\s*def %s\b' % name, l):
            j = i
            while j + 1 < len(lines):
                nxt = lines[j + 1]
                if re.match(r'\s*def ', nxt) or re.match(r'class ', nxt) or \
                   re.match(r'# =====', nxt):
                    break
                j += 1
            print('\n'.join('%4d| %s' % (k + 1, lines[k]) for k in range(i, j + 1)))
            print('-' * 70)
            return
    print('NOT FOUND', name)


for n in sys.argv[1:]:
    show(n)
