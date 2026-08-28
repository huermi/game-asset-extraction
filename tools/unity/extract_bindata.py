# -*- coding: utf-8 -*-
"""提取 bin/Data 全部资源（未加密的 Unity SerializedFile）"""
import UnityPy, glob, os, sys
from PIL import Image

UnityPy.config.FALLBACK_UNITY_VERSION = '2021.3.16f1'
SRC = r'C:\Users\hp\WorkBuddy\cocos\shaonvhuizhan\apk\assets\bin\Data'
OUT = r'C:\Users\hp\WorkBuddy\cocos\shaonvhuizhan\extracted_bindata'

def safe(name):
    return ''.join(c if c.isalnum() or c in '._-' else '_' for c in name)[:80]

counters = {}
def inc(k):
    counters[k] = counters.get(k, 0) + 1

for p in glob.glob(os.path.join(SRC, '*')):
    if os.path.isfile(p):
        base = os.path.basename(p)
        try:
            env = UnityPy.load(p)
        except Exception as e:
            print(f'ERR {base}: {e}')
            continue
        for obj in env.objects:
            t = obj.type.name
            try:
                if t == 'Texture2D':
                    data = obj.read()
                    img = data.image
                    if img:
                        d = os.path.join(OUT, 'texture')
                        os.makedirs(d, exist_ok=True)
                        img.save(os.path.join(d, safe(data.m_Name or base) + '.png'))
                        inc('Texture2D')
                elif t == 'Sprite':
                    data = obj.read()
                    img = data.image
                    if img:
                        d = os.path.join(OUT, 'sprite')
                        os.makedirs(d, exist_ok=True)
                        img.save(os.path.join(d, safe(data.m_Name or base) + '.png'))
                        inc('Sprite')
                elif t == 'TextAsset':
                    data = obj.read()
                    d = os.path.join(OUT, 'text')
                    os.makedirs(d, exist_ok=True)
                    name = safe(data.m_Name or base)
                    raw = bytes(data.m_Script) if hasattr(data, 'm_Script') else b''
                    # 尝试文本
                    try:
                        txt = raw.decode('utf-8')
                        with open(os.path.join(d, name + '.txt'), 'w', encoding='utf-8') as fh:
                            fh.write(txt)
                    except Exception:
                        with open(os.path.join(d, name + '.bin'), 'wb') as fh:
                            fh.write(raw)
                    inc('TextAsset')
                elif t == 'MonoBehaviour':
                    data = obj.read()
                    d = os.path.join(OUT, 'mono')
                    os.makedirs(d, exist_ok=True)
                    raw = bytes(data.raw_data) if hasattr(data, 'raw_data') else b''
                    with open(os.path.join(d, safe(data.m_Name or base) + '.bin'), 'wb') as fh:
                        fh.write(raw)
                    inc('MonoBehaviour')
                elif t == 'Mesh':
                    data = obj.read()
                    d = os.path.join(OUT, 'mesh')
                    os.makedirs(d, exist_ok=True)
                    try:
                        objstr = data.export()
                        with open(os.path.join(d, safe(data.m_Name or base) + '.obj'), 'w') as fh:
                            fh.write(objstr)
                        inc('Mesh')
                    except Exception:
                        pass
                elif t == 'Font':
                    data = obj.read()
                    d = os.path.join(OUT, 'font')
                    os.makedirs(d, exist_ok=True)
                    if data.m_FontData:
                        ext = '.otf' if data.m_FontData[:4] == b'OTTO' else '.ttf'
                        with open(os.path.join(d, safe(data.m_Name or base) + ext), 'wb') as fh:
                            fh.write(bytes(data.m_FontData))
                        inc('Font')
                elif t == 'AudioClip':
                    data = obj.read()
                    d = os.path.join(OUT, 'audio')
                    os.makedirs(d, exist_ok=True)
                    for n2, wav in data.samples.items():
                        with open(os.path.join(d, safe(n2) + '.wav'), 'wb') as fh:
                            fh.write(wav)
                        inc('AudioClip')
            except Exception as e:
                pass
print(f'提取完成: {counters}')
