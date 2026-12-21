import json, os, sys
p = os.environ.get('TEST_WALL_CASE_RESULT_FILE')
if p:
    open(p, 'w', encoding='utf-8').write(json.dumps({'status': 'BLOCKED'}))
sys.exit(0)
