# -*- coding: utf-8 -*-
"""W5 criterion red-first proof (non-invasive): new call-site regex is falsifiable."""
import re

SRC = r'D:\eureka_agent\start_dev.py'
NEW_PAT = re.compile(r'resolve_live_shared_kernel_port')
OLD_PAT = re.compile(r"ports\['kernel'\]\s*=\s*_rp\.base_no_offset\('kernel'\)")
# synthetic pre-R8-2c implementation (counterfactual sample)
LEGACY = "ports['kernel'] = _rp.base_no_offset('kernel')\n"

with open(SRC, encoding='utf-8') as f:
    current = f.read()

new_on_legacy = len(NEW_PAT.findall(LEGACY))
new_on_current = len(NEW_PAT.findall(current))
old_on_legacy = len(OLD_PAT.findall(LEGACY))
old_on_current = len(OLD_PAT.findall(current))

print('RED   new_pat on legacy sample  = %d (expect 0 -> criterion can fail)' % new_on_legacy)
print('GREEN new_pat on start_dev.py  = %d (expect >=1)' % new_on_current)
print('RED   old_pat on legacy sample = %d (expect >=1 -> not.toMatch can fail)' % old_on_legacy)
print('GREEN old_pat on start_dev.py  = %d (expect 0)' % old_on_current)
assert new_on_legacy == 0 and new_on_current >= 1 and old_on_legacy >= 1 and old_on_current == 0
print('VERDICT: criterion has discriminating power (not tautological)')
