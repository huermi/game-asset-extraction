"""atlas 解包器：把 Spine atlas 拆包成每个附件一个独立 PNG
Spine 编辑器按 imagesPath + attachmentName + ".png" 查找图片，不直接用 atlas。

关键发现：rotate:true region 的 size 记录的是原图尺寸（旋转前），
页面中实际区域是 (xy, xy+(size.y, size.x)) 宽高交换，
内容是逆时针旋转 90° 存储的，顺时针 90°（ROTATE_270）还原。
之前按 size 直接裁剪会导致 rotate region "横且偏左"（只裁到旋转后区域的一部分）。
"""
import os, re
from PIL import Image

def parse_atlas(atlas_path):
    """解析 atlas -> [(png_name, [regions])]"""
    txt = open(atlas_path, encoding='utf-8', errors='ignore').read()
    lines = txt.split('\n')
    pages = []
    cur_png = None
    cur_region = None
    regions = []
    for raw in lines:
        ln = raw.rstrip()
        s = ln.strip()
        if not s:
            continue
        if cur_png is None:
            if s.endswith('.png'):
                cur_png = s
                regions = []
            continue
        if s.endswith('.png') and not ln.startswith((' ', '\t')):
            if cur_region is not None:
                regions.append(cur_region)
                cur_region = None
            pages.append((cur_png, regions))
            cur_png = s
            regions = []
            continue
        if not ln.startswith((' ', '\t')):
            if ':' in s:
                continue
            if cur_region is not None:
                regions.append(cur_region)
            cur_region = {'name': s, 'rotate': False}
            continue
        if cur_region is not None:
            if s.startswith('rotate:'):
                cur_region['rotate'] = 'true' in s
            elif s.startswith('xy:'):
                cur_region['xy'] = tuple(int(x) for x in re.findall(r'\d+', s)[:2])
            elif s.startswith('size:'):
                cur_region['size'] = tuple(int(x) for x in re.findall(r'\d+', s)[:2])
            elif s.startswith('orig:'):
                cur_region['orig'] = tuple(int(x) for x in re.findall(r'\d+', s)[:2])
            elif s.startswith('offset:'):
                cur_region['offset'] = tuple(int(x) for x in re.findall(r'-?\d+', s)[:2])
    if cur_region is not None:
        regions.append(cur_region)
    if cur_png is not None:
        pages.append((cur_png, regions))
    return pages

def unpack_atlas(atlas_path, out_dir, scale=1.0):
    """解包 atlas 到 out_dir（每个 region 一个 PNG）

    算法:
    - 非 rotate: 页面区域 = (xy, xy+size), 画布=orig
    - rotate=true: 页面区域 = (xy, xy+(size.y, size.x)) 宽高交换,
      内容逆时针90°存储, ROTATE_270（顺时针90°）还原 -> 原图 size 尺寸, 画布=orig
    - offset=(left, bottom) 剥离空白, 内容贴 (left, origH - bottom - crop.height)
    - canvas.paste 不带 mask（保留源 alpha）
    - scale: 放大到游戏实际渲染尺寸
    """
    os.makedirs(out_dir, exist_ok=True)
    base_dir = os.path.dirname(atlas_path)
    pages = parse_atlas(atlas_path)
    total = 0
    for png_name, regions in pages:
        png_path = os.path.join(base_dir, png_name)
        if not os.path.exists(png_path):
            print(f'  缺 png: {png_name}')
            continue
        img = Image.open(png_path).convert('RGBA')
        W, H = img.size
        for r in regions:
            xy = r.get('xy', (0, 0))
            sz = r.get('size', (0, 0))
            orig = r.get('orig', sz)
            off = r.get('offset', (0, 0))
            if r.get('rotate'):
                # rotate:true: size 是原图尺寸, 页面区域宽高交换
                pw, ph = sz[1], sz[0]  # 页面宽=原图高, 页面高=原图宽
                crop = img.crop((xy[0], xy[1], min(xy[0] + pw, W), min(xy[1] + ph, H)))
                crop = crop.transpose(Image.ROTATE_270)  # 顺时针90°还原 -> 原图
            else:
                crop = img.crop((xy[0], xy[1], min(xy[0] + sz[0], W), min(xy[1] + sz[1], H)))
            ow, oh = orig
            canvas = Image.new('RGBA', (ow, oh), (0, 0, 0, 0))
            left, bottom = off
            top = oh - bottom - crop.height
            canvas.paste(crop, (left, top))  # 不带 mask, 保留源 alpha
            if scale != 1.0:
                nw = max(1, round(canvas.width * scale))
                nh = max(1, round(canvas.height * scale))
                canvas = canvas.resize((nw, nh), Image.LANCZOS)
            out_path = os.path.join(out_dir, r['name'] + '.png')
            os.makedirs(os.path.dirname(out_path), exist_ok=True)
            canvas.save(out_path)
            total += 1
    return total

if __name__ == '__main__':
    import sys
    atlas = sys.argv[1]
    out = sys.argv[2]
    n = unpack_atlas(atlas, out)
    print(f'解包 {atlas} -> {out}: {n} 个图片')