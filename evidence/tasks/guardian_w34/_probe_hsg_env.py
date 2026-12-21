import os, sys
sys.path.insert(0, r"d:\eureka_agent")
sys.path.insert(0, r"d:\eureka_agent\modules")
import start_dev
print("EUREKA_HSG_RETRY_ATTEMPTS(default)=", start_dev._hsg_env_int("EUREKA_HSG_RETRY_ATTEMPTS", 6))
print("EUREKA_HSG_RETRY_INTERVAL_S(default)=", start_dev._hsg_env_int("EUREKA_HSG_RETRY_INTERVAL_S", 10))
print("_HSG_RETRY_STATUSES=", start_dev._HSG_RETRY_STATUSES)
print("should_retry_hsg(failed)=", start_dev.should_retry_hsg("failed"))
