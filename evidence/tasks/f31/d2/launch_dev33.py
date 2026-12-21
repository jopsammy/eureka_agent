# -*- coding: utf-8 -*-
"""D2 验证实例 launcher（offset 33；CREATE_NO_WINDOW detached；日志落 f31/d2/）。"""
import os
import subprocess
import sys

ENV = os.environ.copy()
ENV['EUREKA_SPECTRUM_OFFSET'] = '33'
LOG = r'D:/eureka_agent/test_reports/f31/d2/dev33_launcher_stdout.log'
ERR = r'D:/eureka_agent/test_reports/f31/d2/dev33_launcher_stderr.log'
CREATE_NO_WINDOW = 0x08000000

fout = open(LOG, 'wb')
ferr = open(ERR, 'wb')
p = subprocess.Popen(
    [sys.executable, r'D:/eureka_agent/start_dev.py', '--no-kill'],
    cwd=r'D:/eureka_agent',
    env=ENV,
    stdout=fout,
    stderr=ferr,
    creationflags=CREATE_NO_WINDOW,
    close_fds=False,
)
print('launched start_dev pid=%s' % p.pid)
