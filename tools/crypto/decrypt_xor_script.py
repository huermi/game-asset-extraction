# -*- coding: utf-8 -*-
"""解密 script.asset (XOR key: e43645094ac7bac2c286e9eba1827390) → ZIP → 提取 lua"""
import os, zipfile

KEY = b'e43645094ac7bac2c286e9eba1827390'

def xor_dec(data):
    # 用 bytes.translate 加速? 直接用循环 + bytearray
    out = bytearray(len(data))
    klen = len(KEY)
    for i in range(0, len(data) - klen + 1, klen):
        out[i:i+klen] = bytes(a ^ b for a, b in zip(data[i:i+klen], KEY))
    rem = len(data) % klen
    if rem:
        base = len(data) - rem
        out[base:] = bytes(a ^ b for a, b in zip(data[base:], KEY[:rem]))
    return bytes(out)

sources = [
    (r'C:\Users\hp\WorkBuddy\cocos\shaonvhuizhan\apk\assets\assets\script.asset', 'apk'),
    (r'C:\Users\hp\WorkBuddy\cocos\shaonvhuizhan\zip\com.wh.sn.h365\files\assets\script.asset', 'zip'),
]
outdir = r'C:\Users\hp\WorkBuddy\cocos\shaonvhuizhan\script_extracted'
os.makedirs(outdir, exist_ok=True)

for src, tag in sources:
    if not os.path.exists(src):
        print(f'{tag}: 文件不存在 {src}')
        continue
    data = open(src, 'rb').read()
    print(f'{tag}: 读取 {len(data)} 字节')
    dec = xor_dec(data)
    zip_path = os.path.join(outdir, f'script_{tag}.zip')
    with open(zip_path, 'wb') as f:
        f.write(dec)
    print(f'{tag}: 解密完成 -> {zip_path}')
    # 检查 zip
    try:
        z = zipfile.ZipFile(zip_path)
        names = z.namelist()
        print(f'{tag}: ZIP 打开成功, {len(names)} 个条目')
        print(f'   前20个: {names[:20]}')
        # 提取
        ex = os.path.join(outdir, f'extracted_{tag}')
        os.makedirs(ex, exist_ok=True)
        for n in names:
            # 防路径穿越
            safe = n.replace('\\', '/')
            target = os.path.join(ex, safe)
            os.makedirs(os.path.dirname(target), exist_ok=True)
            with z.open(n) as srcf, open(target, 'wb') as dstf:
                dstf.write(srcf.read())
        print(f'{tag}: 全部解压到 {ex}')
    except Exception as e:
        print(f'{tag}: ZIP 打开失败: {e}')
