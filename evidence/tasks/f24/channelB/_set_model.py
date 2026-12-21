import sqlite3
p=r'D:\eureka_agent\test_reports\instances\dev-11\userData\Data\agents.db'
c=sqlite3.connect(p)
c.execute("update agents set model=?, plan_model=? where type='eureka'", ("cherryin::deepseek/deepseek-v4-flash(free)","cherryin::deepseek/deepseek-v4-flash(free)"))
c.commit()
print(c.execute("select id,type,name,model from agents where type='eureka'").fetchall())
c.close()
