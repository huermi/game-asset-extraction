# -*- coding: utf-8 -*-
"""最终对齐方案（按用户思路：以 atlas 声明为权威）
- B 类（region 越界，坐标基于声明大图）：恢复原始 atlas，PNG 缩放(resize)到声明尺寸
- A 类（region 在界内，坐标基于实际图，声明只是内容包围盒）：atlas 声明改为实际 PNG 尺寸（无损）
- 一致：不动
"""
import os, glob, shutil
from PIL import Image

SPINE = r'C:\Users\hp\WorkBuddy\cocos\shaonvhuizhan\assets_extracted\spine_ready'
TEXTASSET = r'C:\Users\hp\WorkBuddy\cocos\shaonvhuizhan\assets_extracted\textasset'


def parse_atlas(path):
    with open(path, encoding='utf-8', errors='ignore') as f:
        lines = f.read().splitlines(keepends=True)
    pages = {}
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
        if line.startswith('size:') or ':' in line:
            i += 1
            continue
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


def main():
    stats = {'B_png_resize': 0, 'A_atlas_declared': 0, 'unchanged': 0, 'restored_atlas': 0}
    for d in sorted(glob.glob(os.path.join(SPINE, '*'))):
        if not os.path.isdir(d):
            continue
        name = os.path.basename(d)
        atlas = os.path.join(d, name + '.atlas')
        if not os.path.exists(atlas):
            continue
        lines, pages = parse_atlas(atlas)
        any_b = any_a = False
        for png, info in pages.items():
            png_path = os.path.join(d, png)
            if not os.path.exists(png_path):
                continue
            try:
                img = Image.open(png_path)
            except Exception:
                continue
            pw, ph = img.size
            dw, dh = info['declared']
            if (dw, dh) == (pw, ph):
                continue
            # 判断越界（region 绝对坐标是否超出实际 PNG）
            oob = [r for r in info['regions']
                   if r['xy'][0] + (r['size'][1] if r['rotate'] else r['size'][0]) > pw
                   or r['xy'][1] + (r['size'][0] if r['rotate'] else r['size'][1]) > ph]
            if oob:
                any_b = True
            else:
                any_a = True
        if not any_a and not any_b:
            stats['unchanged'] += 1
            continue

        # 恢复原始 atlas（从 textasset，textasset 是未修改的权威源）
        orig = os.path.join(TEXTASSET, name + '.atlas')
        if os.path.exists(orig):
            shutil.copy2(orig, atlas)
            stats['restored_atlas'] += 1

        # 重新解析（恢复后）
        lines, pages = parse_atlas(atlas)
        for png, info in pages.items():
            png_path = os.path.join(d, png)
            if not os.path.exists(png_path):
                continue
            img = Image.open(png_path)
            pw, ph = img.size
            dw, dh = info['declared']
            if (dw, dh) == (pw, ph):
                continue
            oob = [r for r in info['regions']
                   if r['xy'][0] + (r['size'][1] if r['rotate'] else r['size'][0]) > pw
                   or r['xy'][1] + (r['size'][0] if r['rotate'] else r['size'][1]) > ph]
            if oob:
                # B 类: PNG resize 到声明尺寸（atlas 保持原始）
                img2 = img.resize((dw, dh), Image.LANCZOS)
                img2.save(png_path)
                stats['B_png_resize'] += 1
                print(f'B 类 {name}/{png}: PNG {pw}x{ph} → 声明 {dw}x{dh} (resize)')
            else:
                # A 类: 改 atlas 声明为实际 PNG 尺寸
                if info['size_line'] is not None:
                    lines[info['size_line']] = f'size: {pw},{ph}\n'
                    stats['A_atlas_declared'] += 1
                    print(f'A 类 {name}/{png}: atlas 声明 {dw}x{dh} → {pw}x{ph}')
        if any_a:
            with open(atlas, 'w', encoding='utf-8') as f:
                f.writelines(lines)
    print(f'\n统计: B类PNG缩放 {stats["B_png_resize"]}, A类改声明 {stats["A_atlas_declared"]}, 恢复atlas {stats["restored_atlas"]}, 未动 {stats["unchanged"]}')


if __name__ == '__main__':
    main()
