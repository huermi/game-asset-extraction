# -*- coding: utf-8 -*-
"""从 Wwise bnk 中提取内嵌 wem 音频流（RIFF 块切分）"""
import os, glob, struct

BNK_DIR = r'C:\Users\hp\WorkBuddy\cocos\shaonvhuizhan\apk\assets\assets\sound\Android'
OUT = r'C:\Users\hp\WorkBuddy\cocos\shaonvhuizhan\extracted\audio_bnk'
os.makedirs(OUT, exist_ok=True)

def extract_riff(data):
    """提取所有 RIFF 块 -> [(offset, size)]"""
    chunks = []
    i = 0
    n = len(data)
    while i < n - 8:
        if data[i:i+4] == b'RIFF':
            size = struct.unpack_from('<I', data, i+4)[0]
            # RIFF size 含 4 字节 type
            if i + 8 + size <= n and size > 8:
                wtype = data[i+8:i+12]
                if wtype == b'WAVE':
                    chunks.append((i, size + 8))
                    i += 8 + size
                    continue
        i += 1
    return chunks

total = 0
for p in glob.glob(os.path.join(BNK_DIR, '*.bnk')):
    base = os.path.basename(p)[:-4]
    data = open(p, 'rb').read()
    chunks = extract_riff(data)
    for ci, (off, size) in enumerate(chunks):
        wem = data[off:off+size]
        fn = os.path.join(OUT, f'{base}_{ci}.wem')
        with open(fn, 'wb') as fh:
            fh.write(wem)
        total += 1
print(f'从 bnk 提取 {total} 个 wem 音频流')
