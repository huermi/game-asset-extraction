"""精确修正解包图尺寸 = json 附件期望尺寸（消除 dimensions changed 警告）"""
import os, json
from PIL import Image

ROOT = r'spine38_import'
fixed = 0
for root, dirs, fs in os.walk(ROOT):
    for f in fs:
        if not f.endswith('.json'):
            continue
        p = os.path.join(root, f)
        base = f[:-5]
        images_dir = os.path.join(root, base, 'images')
        try:
            d = json.load(open(p, encoding='utf-8'))
        except Exception:
            continue
        for sk in d.get('skins', []):
            for slot, atts in sk.get('attachments', {}).items():
                for an, a in atts.items():
                    if a.get('type') not in ('region', 'mesh'):
                        continue
                    ew, eh = a.get('width'), a.get('height')
                    if ew is None or eh is None:
                        continue
                    name = a.get('path') or an
                    ip = os.path.join(images_dir, name + '.png')
                    if not os.path.exists(ip):
                        continue
                    tw, th = round(ew), round(eh)
                    try:
                        img = Image.open(ip)
                    except Exception:
                        continue
                    if img.size != (tw, th):
                        img = img.resize((tw, th), Image.LANCZOS)
                        img.save(ip, 'PNG')
                        fixed += 1
print(f'精确修正图片尺寸: {fixed} 张')
