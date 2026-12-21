import datetime
import os

for ts in (1796812319, 1796812340):
    print(ts, "-> local:", datetime.datetime.fromtimestamp(ts).strftime('%Y-%m-%d %H:%M:%S'),
          "| utc:", datetime.datetime.utcfromtimestamp(ts).strftime('%Y-%m-%d %H:%M:%S'))

for rel in (r'宣传模块\out\video\v2-generate_20261209_183233.mp4',
            r'宣传模块\out\image\h3-generate_20261209_183142.jpg'):
    st = os.stat(rel)
    print(rel)
    print("   mtime:", datetime.datetime.fromtimestamp(st.st_mtime).strftime('%Y-%m-%d %H:%M:%S'),
          "| size:", st.st_size)
