"""批量转换调色板/灰度 PNG 为 RGBA（libGDX 编辑器不支持调色板 PNG）"""
import os, struct
from PIL import Image

TARGETS = [r'spine38_import', r'decrypted/assets/res/spine']

def png_colortype(p):
    with open(p, 'rb') as f:
        b = f.read(33)
    if len(b) < 33 or b[:8] != b'\x89PNG\r\n\x1a\n':
        return None
    return b[25]  # 颜色类型字节

converted = 0
kept = 0
failed = []
total = 0
for t in TARGETS:
    for root, dirs, fs in os.walk(t):
        for f in fs:
            if not f.endswith('.png'):
                continue
            total += 1
            p = os.path.join(root, f)
            ct = png_colortype(p)
            if ct is None:
                failed.append((p, '非PNG'))
                continue
            if ct == 6:  # RGBA 直接保留
                kept += 1
                continue
            try:
                img = Image.open(p)
                img = img.convert('RGBA')  # 调色板/灰度/索引 全部展开为 RGBA
                img.save(p, 'PNG')
                converted += 1
            except Exception as e:
                failed.append((p, str(e)))

print(f'扫描 {total} 个 png')
print(f'转换为 RGBA: {converted}')
print(f'保留 RGBA: {kept}')
print(f'失败: {len(failed)}')
for p, e in failed[:10]:
    print('  ', p, e)

# 重新统计颜色类型分布
from collections import Counter
c = Counter()
for t in TARGETS:
    for root, dirs, fs in os.walk(t):
        for f in fs:
            if f.endswith('.png'):
                ct = png_colortype(os.path.join(root, f))
                c[ct] += 1
print('转换后颜色类型分布:', dict(c))
