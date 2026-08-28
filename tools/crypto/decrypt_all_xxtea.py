# -*- coding: utf-8 -*-
"""用找到的 key (kyopkm) 批量解密全部 XXTEA 加密资源"""
import os, sys, time

sys.path.insert(0, r'C:/Users/hp/WorkBuddy/cocos/apk_extract')
from xxtea2 import xxtea_decrypt

KEY = b'kyopkm'
BASE = r'C:/Users/hp/WorkBuddy/cocos/apk_extract'
RES = os.path.join(BASE, 'assets', 'res')
SRC = os.path.join(BASE, 'assets', 'src')
OUT = os.path.join(BASE, 'decrypted')
os.makedirs(OUT, exist_ok=True)

# 收集所有待解密文件：src/lua + res 下所有 XXTEA 开头文件
files = []
for root, dirs, fs in os.walk(SRC):
    for f in fs:
        if f.endswith('.lua'):
            files.append(os.path.join(root, f))
for root, dirs, fs in os.walk(RES):
    for f in fs:
        p = os.path.join(root, f)
        if p.endswith(('.lua', '.txt', '.dat', '.png', '.json', '.plist', '.csb', '.xml', '.gif', '.db', '.mp4', '.version')):
            # 快速读头部判断
            try:
                with open(p, 'rb') as fh:
                    head = fh.read(5)
            except:
                continue
            if head == b'XXTEA':
                files.append(p)
print('files to decrypt:', len(files))

ok = 0
fail = []
t0 = time.time()
for p in files:
    rel = os.path.relpath(p, BASE)
    out_path = os.path.join(OUT, rel)
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    raw = open(p, 'rb').read()
    if raw[:5] == b'XXTEA':
        dec = xxtea_decrypt(raw[5:], KEY)
        if dec:
            open(out_path, 'wb').write(dec)
            ok += 1
        else:
            fail.append(rel)
    else:
        # 非加密直接复制
        open(out_path, 'wb').write(raw)
        ok += 1

print(f'decrypted {ok} files in {time.time()-t0:.0f}s')
if fail:
    print('failed:', len(fail))
    for f in fail[:10]:
        print('  ', f)

# 统计解密后的类型
from collections import Counter
c = Counter()
for r, ds, fs in os.walk(OUT):
    for f in fs:
        c[f.rsplit('.', 1)[-1]] += 1
print('decrypted type distribution:', c.most_common(15))
