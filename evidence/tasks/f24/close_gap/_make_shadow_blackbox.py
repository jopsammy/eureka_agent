import io, os
src = r'D:\eureka_agent\tests\contract\blackbox\test_blackbox_contract.py'
dst = r'D:\eureka_agent\test_reports\f24\close_gap\shadow\test_blackbox_contract_current.py'
t = io.open(src, encoding='utf-8').read()
t = t.replace('_SCHEMA_DIR = os.path.normpath(os.path.join(_HERE, "..", "..", "..", "public", "schema", "blackbox"))',
              '_SCHEMA_DIR = r"D:\\eureka_agent\\public\\schema\\blackbox"')
t = t.replace('assert _PROBES["properties"]["version"]["const"] == "1.0.1"',
              'assert _PROBES["properties"]["version"]["const"] == "1.2.0"')
t = t.replace('assert "@version 1.0.1" in _PROBES["$comment"]',
              'assert "@version 1.2.0" in _PROBES["$comment"]')
t = t.replace('assert ids == ["N1", "N2", "N3", "N4", "N5", "N6", "N7", "KRL-HEALTH", "WCH-HEARTBEAT"]',
              'assert ids == ["N1", "N2", "N3", "N4", "N5", "N6", "N7", "KRL-HEALTH", "WCH-HEARTBEAT", "BRG-HIST-ERRSEM", "BRG-ABORT-ERRSEM"]')
t = t.replace('assert len(_REGISTRY["probes"]) == 9', 'assert len(_REGISTRY["probes"]) == 11')
t = t.replace('"schemaVersion": "1.2.0"', '"schemaVersion": "1.8.0"')
t = t.replace('"blackbox:panelVisibility"]', '"blackbox:panelVisibility", "blackbox:renderReport"]')
io.open(dst, 'w', encoding='utf-8', newline='').write(t)
print('shadow written', len(t))
