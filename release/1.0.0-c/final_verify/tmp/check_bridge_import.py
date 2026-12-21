import sys, json
sys.path.insert(0, r"D:\eureka_agent\cherry-studio-v1.9\dist\win-unpacked\resources\runtime")
import bridge_guardian
print(json.dumps({"imported": bridge_guardian.__file__, "name": bridge_guardian.__name__}, ensure_ascii=False))