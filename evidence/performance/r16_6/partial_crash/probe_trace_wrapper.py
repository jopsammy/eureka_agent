import faulthandler, runpy, sys, os
faulthandler.dump_traceback_later(25, repeat=True)
sys.argv = [r"D:\eureka_agent\test_reports\r16_6\_harness\probe_r166.py",
 "--terminal-channel","off","--facts-store","off","--skip-terminal-probe","off","--stable-nodes","off",
 "--mirror-wake","on","--tier","single","--samples","1","--out-subdir","c0off_manual1","--tag","r155f_micro",
 "--frame-log",r"D:\eureka_agent\test_reports\r16_6\arms\micro\logs\dev69_stdout.log","--case-deadline-s","60",
 "--instrument","on","--observer","off","--paint-ind","off","--instr","off","--synthetic-postmo","0",
 "--truth-db",r"D:\eureka_agent\test_reports\r16_6\arms\micro\kernel-data\truth_eureka.db"]
runpy.run_path(sys.argv[0], run_name="__main__")
