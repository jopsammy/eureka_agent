p = r'D:\eureka_agent\test_reports\f27\iso_review\cdp_terminate.py'
s = open(p, encoding='utf-8').read()
s = s.replace("TARGET = 'session_1792591796641_wv3zkbsff'", "TARGET = 'session_1792593015054_bzq2cvy1o'")
open(p, 'w', encoding='utf-8').write(s)
print('target updated')
