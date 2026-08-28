# -*- coding: utf-8 -*-
"""修复 Spine atlas：声明尺寸与实际 PNG 尺寸不一致的问题
Spine 规范要求 page size == 实际图片尺寸。
- A 类（region 绝对坐标都在实际图内）：只把声明尺寸改为实际尺寸
- B 类（region 越界，坐标基于声明大图）：region 坐标等比缩放到实际尺寸 + 声明改为实际
修复后任何软件（Spine 编辑器 Unpack 等）按规范解析都能正确分割。
"""
import os, glob, shutil
from PIL import Image

BASE = r'C:\Users\hp\WorkBuddy\cocos\shaonvhuizhan\assets_extracted\spine_ready'
BACKUP = r'C:\Users\hp\WorkBuddy\cocos\shaonvhuizhan\assets_extracted\atlas_orig_backup'


def parse_atlas(path):
    """解析 atlas 保留行结构, 返回 pages 信息与可重写的内容"""
    with open(path, encoding='utf-8', errors='ignore') as f:
        lines = f.read().splitlines(keepends=True)
    pages = {}   # png -> {'declared': (w,h), 'region_lines': [(start, end, region)], 'size_line': idx}
    i = 0
    cur_page = None
    while i < len(lines):
        line = lines[i].strip()
        if not line:
            i += 1
            continue
        if ':' not in line and line.lower().endswith('.png'):
            cur_page = line
            pages[cur_page] = {'declared': None, 'size_line': None, 'regions': []}
            if i + 1 < len(lines) and 'size:' in lines[i + 1]:
                s = lines[i + 1].split(':', 1)[1].strip().split(',')
                pages[cur_page]['declared'] = (int(s[0]), int(s[1]))
                pages[cur_page]['size_line'] = i + 1
                i += 2
            else:
                i += 1
            continue
        if line.startswith('size:'):
            i += 1
            continue
        if ':' in line:
            i += 1
            continue
        # region 块
        name = line
        region = {'name': name, 'rotate': False, 'xy': (0, 0), 'size': (0, 0), 'lines': {}}
        j = i + 1
        while j < len(lines):
            sub = lines[j].strip()
            if not sub or ':' not in sub:
                break
            k, v = sub.split(':', 1)
            k = k.strip()
            v = v.strip()
            region['lines'][k] = j
            if k == 'rotate':
                region['rotate'] = v == 'true'
            elif k == 'xy':
                x, y = v.split(',')
                region['xy'] = (int(x), int(y))
            elif k == 'size':
                w, h = v.split(',')
                region['size'] = (int(w), int(h))
            j += 1
        pages[cur_page]['regions'].append(region)
        i = j
    return lines, pages


def fix_one(path):
    lines, pages = parse_atlas(path)
    changed = False
    detail = []
    for png, info in pages.items():
        png_path = os.path.join(os.path.dirname(path), png)
        if not os.path.exists(png_path):
            continue
        img = Image.open(png_path)
        pw, ph = img.size
        dw, dh = info['declared']
        if (dw, dh) == (pw, ph):
            continue
        # 判断 A/B 类: region 绝对坐标是否都在实际图内
        oob = [r for r in info['regions'] if r['xy'][0] + (r['size'][1] if r['rotate'] else r['size'][0]) > pw
               or r['xy'][1] + (r['size'][0] if r['rotate'] else r['size'][1]) > ph]
        if not oob:
            # A 类: 只改声明
            sx = sy = 1.0
            info['declared'] = (pw, ph)
            kind = 'A(只改声明)'
        else:
            # B 类: region 等比缩放 + 改声明
            sx = pw / dw
            sy = ph / dh
            kind = f'B(坐标缩放 {sx:.3f}x{sy:.3f})'
        # 写回声明
        if info['size_line'] is not None:
            lines[info['size_line']] = f'size: {pw},{ph}\n'
        # 写回 region 坐标
        for r in info['regions']:
            if sx != 1.0 or sy != 1.0:
                x = round(r['xy'][0] * sx)
                y = round(r['xy'][1] * sy)
                if r['rotate']:
                    # rotate:true 存储占用 (h,w)，size 分量按对应轴缩放
                    w = round(r['size'][0] * sy)
                    h = round(r['size'][1] * sx)
                else:
                    w = round(r['size'][0] * sx)
                    h = round(r['size'][1] * sy)
                if 'xy' in r['lines']:
                    lines[r['lines']['xy']] = f'xy: {x}, {y}\n'
                if 'size' in r['lines']:
                    lines[r['lines']['size']] = f'size: {w}, {h}\n'
        changed = True
        detail.append(f'  {png}: 声明({dw}x{dh})→({pw}x{ph}) {kind} 越界region {len(oob)}')
    if changed:
        with open(path, 'w', encoding='utf-8') as f:
            f.writelines(lines)
    return changed, detail


def main():
    targets = sys.argv[1:] if len(sys.argv) > 1 else []
    os.makedirs(BACKUP, exist_ok=True)
    fixed = []
    for d in sorted(glob.glob(os.path.join(BASE, '*'))):
        if not os.path.isdir(d):
            continue
        name = os.path.basename(d)
        if targets and name not in targets:
            continue
        atlas = os.path.join(d, name + '.atlas')
        if not os.path.exists(atlas):
            continue
        try:
            changed, detail = fix_one(atlas)
        except Exception as e:
            print(f'{name}: 异常 {e}')
            continue
        if changed:
            shutil.copy2(atlas, os.path.join(BACKUP, name + '.atlas'))
            fixed.append(name)
            print(f'修复 {name}:')
            for dd in detail:
                print(dd)
    print(f'\n共修复 {len(fixed)} 个角色: {fixed}')
    print(f'原文件备份在: {BACKUP}')


if __name__ == '__main__':
    import sys
    main()
