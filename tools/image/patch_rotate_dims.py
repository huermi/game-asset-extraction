"""批量修正 json 中 rotate region/mesh 附件的 width/height（交换为原图方向）
原因: 3.2 二进制的 region width/height 是页面(旋转后)尺寸, Spine json 应是原图(旋转前)尺寸.
     我们的转换原样输出了旋转后尺寸, 导致编辑器显示"图片小于骨骼"."""
import os, json, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from unpack_atlas import parse_atlas

ROOT = r'spine38_import'
patched = 0

def in_bounds(p):
    """clamp 后尺寸 = 页面区域"""
    W, H = img_size
    x0, y0 = r['xy']
    x1, y1 = min(x0 + r['size'][0], W), min(y0 + r['size'][1], H)
    return (x1 - x0, y1 - y0)

for cat in os.listdir(ROOT):
    cat_dir = os.path.join(ROOT, cat)
    if not os.path.isdir(cat_dir):
        continue
    for f in os.listdir(cat_dir):
        if not f.endswith('.json'):
            continue
        base = f[:-5]
        jp = os.path.join(cat_dir, f)
        ap = os.path.join(cat_dir, base + '.atlas')
        if not os.path.exists(ap):
            continue
        try:
            d = json.load(open(jp, encoding='utf-8'))
            pages = parse_atlas(ap)
        except Exception:
            continue
        # 收集所有 region's rotate
        rotate_map = {}
        for png_name, regions in pages:
            for r in regions:
                if r.get('rotate'):
                    rotate_map[r['name']] = True
        # 修正附件 width/height
        changed = False
        for sk in d.get('skins', []):
            for slot, atts in sk.get('attachments', {}).items():
                for an, a in atts.items():
                    if a.get('type') not in ('region', 'mesh'):
                        continue
                    name = a.get('path') or an
                    if not rotate_map.get(name):
                        continue
                    ew, eh = a.get('width'), a.get('height')
                    if ew is None or eh is None:
                        continue
                    # 交换: 旋转后 -> 原图方向
                    a['width'], a['height'] = eh, ew
                    changed = True
        if changed:
            with open(jp, 'w', encoding='utf-8') as fh:
                json.dump(d, fh, ensure_ascii=False, separators=(',', ':'))
            patched += 1
print(f'交换 rotate region width/height: {patched} 个 json')