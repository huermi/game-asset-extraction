# -*- coding: utf-8 -*-
"""解析 bin/Data TextAsset（name 4字节对齐）并导出"""
import UnityPy, glob, os, struct, re

UnityPy.config.FALLBACK_UNITY_VERSION = '2021.3.16f1'
SRC = r'C:\Users\hp\WorkBuddy\cocos\shaonvhuizhan\apk\assets\bin\Data'
OUT = r'C:\Users\hp\WorkBuddy\cocos\shaonvhuizhan\extracted_bindata\text_parsed'
os.makedirs(OUT, exist_ok=True)

def safe_name(name):
    return re.sub(r'[^0-9A-Za-z._-]', '_', name)[:100]

def align4(n):
    return (n + 3) & ~3

def parse(raw):
    results = []
    off = 0
    n = len(raw)
    while off + 8 <= n:
        nl = struct.unpack_from('<I', raw, off)[0]
        off += 4
        if nl <= 0 or off + nl > n:
            break
        name = raw[off:off+nl].decode('utf-8', 'ignore')
        off += align4(nl)  # name 4字节对齐
        if off + 4 > n:
            break
        dl = struct.unpack_from('<I', raw, off)[0]
        off += 4
        if dl <= 0 or dl > n - off:
            break
        data = raw[off:off+dl]
        off += dl
        results.append((name, data))
    return results

count = 0
for p in glob.glob(os.path.join(SRC, '*')):
    if not os.path.isfile(p):
        continue
    try:
        env = UnityPy.load(p)
    except Exception:
        continue
    base = os.path.basename(p)
    for obj in env.objects:
        if obj.type.name != 'TextAsset':
            continue
        raw = obj.get_raw_data()
        for name, data in parse(raw):
            if name.endswith('.lua'):
                ext = '.lua'
            elif 'json' in name.lower() or 'conf' in name.lower() or 'Localization' in name:
                ext = '.json'
            else:
                ext = '.txt'
            fn = os.path.join(OUT, safe_name(base) + '__' + safe_name(name) + ext)
            with open(fn, 'wb') as fh:
                fh.write(data)
            count += 1
            print(f'{base} -> {name} ({len(data)}B)')
print(f'导出 {count} 个条目')
