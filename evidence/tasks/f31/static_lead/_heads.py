import io, os, re, sys, json
base = r'D:\eureka_agent\.trae\specs\f31-architecture-audit\ledger'
files = sys.argv[1:] or ['cleanup_list.md','reconcile_C01.md','product_A1_kernel_inventory.md','product_B1_renderer_inventory.md','d3_settings_api_mdlt.md','plan_mdlt_provider_fix.md','secret_persistence_scan.md','append_P1_product_plan.md']
out = []
for f in files:
    p = os.path.join(base, f)
    if not os.path.exists(p):
        out.append('MISSING ' + f); continue
    s = io.open(p, encoding='utf-8').read()
    lines = s.split('\n')
    out.append('=' * 30 + ' ' + f + ' lines=' + str(len(lines)) + ' bytes=' + str(len(s.encode('utf-8'))))
    for i, ln in enumerate(lines, 1):
        if re.match(r'^#{1,4}\s', ln):
            out.append('%5d %s' % (i, ln[:140]))
print('\n'.join(out))
