# -*- coding: utf-8 -*-
"""E34 复算命令（GN-004 / 人类复核入口）——零进程启动，纯证据件重算。

复算内容：
  1. RED r2 三件套在位性：preset vs after disk-cache（D2 写穿实锤）+ 日志锚行（D1' 假漂移 restart）
  2. GREEN 矩阵 8 格 + 单实例 G9 判据复算（不重跑，只重断言落盘 JSON）
  3. s0601 纪律：presnap/postsnap SHA 对账（snapshot.schema.json 零改动）
  4. 契约三处一致：registry version == schema const == 模块10 REGISTRY_VERSION == 1.0.3

用法：python recalc_check.py   （EXIT=0 = 全部复算通过）
重跑实测（需 dev 窗口，勿在无窗口时执行）：
  RED r2   python red2_run.py      （预期 exit=2 = 反事实断言 FAIL 即修复前红仍在）
  GREEN    python green_run.py matrix && python green_run.py solo
  回归     见 reg_*.txt 头部命令行原文
"""
import glob
import io
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
A_USER_DATA = os.path.join(os.environ.get('APPDATA', ''), 'cherrystudioDev')
B_USER_DATA = os.path.join(ROOT, 'test_reports', 'e34_B_userData')

fail = []


def check(name, cond, detail=''):
    print(f"[{'PASS' if cond else 'FAIL'}] {name} {detail}")
    if not cond:
        fail.append(name)


# 1) RED r2 三件套
red2 = json.load(io.open(os.path.join(HERE, 'red2_result.json'), encoding='utf-8'))
check('RED r2: D2 写穿实锤（preset 23333 -> after 23334）',
      red2['b_disk_cache_preset']['port'] == 23333 and red2['b_disk_cache_after']['port'] == 23334,
      f"preset={red2['b_disk_cache_preset']['port']} after={red2['b_disk_cache_after']['port']}")
anchors = '\n'.join(red2['log_anchors'])
check('RED r2: D1\' 假漂移 restart 锚行在案',
      'restarting with healed config' in anchors and 'Port in use, trying next port' in anchors)
# RED 判据 = 「顺延后配置不被写穿」在修复前 FAIL（写穿发生即红成立）。
# 注：red2 脚本的 assertion_pass 字段语义（存活即 pass）与本判据错位——B 存活但配置
# 被污染同样是缺陷态，故以 disk-cache 前后对照为红判据（见变更档 §4.4 登记）。
check('RED r2: 反事实判据成立（修复前「顺延不写穿」FAIL）',
      red2['b_disk_cache_after']['port'] != red2['b_disk_cache_preset']['port'])

# 2) GREEN 矩阵 + G9
gm = json.load(io.open(os.path.join(HERE, 'green_matrix.json'), encoding='utf-8'))
for cell, val in gm['cells'].items():
    check(f'GREEN 矩阵 {cell}', bool(val))
check('GREEN 矩阵 all_pass', gm['all_pass'])
check('GREEN 矩阵 B 侧导出对账（b_ring.apiPort=23334 且 owner(23334)=pid_b=electron）',
      gm['b_ring']['apiPort'] == 23334 and any(
          o.get('port') == 23334 and o.get('proc') == 'electron' and o.get('pid') == gm['pid_b']
          for o in gm['owners_end']))
solo = json.load(io.open(os.path.join(HERE, 'green2_solo.json'), encoding='utf-8'))
check('GREEN G9 单实例零回归', solo['pass'],
      f"ready={solo['ready_s']}s apiPort={solo['ring']['apiPort']} health={solo['health_23333']}")
check('G8/G9 清场零残留', solo['owners_after_cleanup'] == [] and gm['owners_after_cleanup'] == [])

# 3) s0601 SHA 对账
snap = json.load(io.open(os.path.join(HERE, 's0601_snap.json'), encoding='utf-8'))
cur_snap = io.open(os.path.join(ROOT, 'public/schema/blackbox/snapshot.schema.json'), 'rb').read()
import hashlib
cur = hashlib.sha256(cur_snap).hexdigest()
check('s0601: snapshot.schema.json 零改动（presnap 前缀 == 当前 SHA）',
      cur.startswith(snap['presnap']['snapshot.schema.json'].rstrip('.')))
changed = [k for k in ('probes.registry.json', 'probes.schema.json')
           if not snap['postsnap'][k].startswith(snap['presnap'][k].rstrip('.'))]
check('s0601: registry/schema 已按 PATCH 变更（SHA 变化）', len(changed) == 2, str(changed))

# 4) 契约三处一致（registry version / schema const / 模块10 投影）
reg = json.load(io.open(os.path.join(ROOT, 'public/schema/blackbox/probes.registry.json'), encoding='utf-8'))
sch = io.open(os.path.join(ROOT, 'public/schema/blackbox/probes.schema.json'), encoding='utf-8').read()
m10 = io.open(os.path.join(ROOT, 'modules/模块10_黑盒真相感知/src/shared/probesRegistry.ts'),
              encoding='utf-8').read()
m10_dist = io.open(os.path.join(ROOT, 'modules/模块10_黑盒真相感知/dist/index.js'),
                   encoding='utf-8', errors='replace').read()
v = '1.0.3'
check('契约三处一致 version=1.0.3',
      reg.get('version') == v and f'"const": "{v}"' in sch
      and f"'{v}' as const" in m10 and f'"{v}"' in m10_dist)
check('registry N5 表述已校正（新表述在位，旧「23334 当监听事实」形态退场）',
      '实际监听口' in next(p['target'] for p in reg['probes'] if p['id'] == 'N5')
      and '+ API 23334 LISTENING（1.0.2 PATCH' not in next(
          p['target'] for p in reg['probes'] if p['id'] == 'N5'))
check('STARTUP.md 已无「端口 23334」既定事实表述（历史沿革引述除外）',
      '23334，刻意配置' not in io.open(os.path.join(ROOT, 'STARTUP.md'), encoding='utf-8').read())

print()
print('RECALC', 'PASS' if not fail else f'FAIL x{len(fail)}: {fail}')
sys.exit(0 if not fail else 1)
