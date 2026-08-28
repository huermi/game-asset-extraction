# -*- coding: utf-8 -*-
"""按 atlas 生成 Spine 就绪目录: {角色}/{角色}.atlas + .skel + 引用图"""
import os, glob, shutil

BASE = r'C:\Users\hp\WorkBuddy\cocos\shaonvhuizhan\assets_extracted'
TEXTASSET = os.path.join(BASE, 'textasset')
TEXTURE = os.path.join(BASE, 'texture')
OUT = os.path.join(BASE, 'spine_ready')
os.makedirs(OUT, exist_ok=True)

def atlas_images(atlas_path):
    """解析 atlas 引用的图片名"""
    imgs = []
    try:
        with open(atlas_path, encoding='utf-8', errors='ignore') as f:
            lines = f.readlines()
    except Exception:
        return imgs
    i = 0
    while i < len(lines):
        line = lines[i].strip()
        if line and ':' not in line and i + 1 < len(lines) and lines[i + 1].strip().startswith('size:'):
            imgs.append(line)
            i += 2
        else:
            i += 1
    return imgs

def find_texture(img_name):
    """在 texture/ 找 Texture2D_{img} 或变体"""
    base = img_name.rsplit('.', 1)[0]
    cands = glob.glob(os.path.join(TEXTURE, f'Texture2D_{base}*.png'))
    # 优先精确匹配
    for c in cands:
        if os.path.basename(c) == f'Texture2D_{img_name}':
            return c
    return cands[0] if cands else None

stats = dict(dirs=0, skel_copied=0, skel_missing=0, img_copied=0, img_missing=0)
atlas_files = sorted(glob.glob(os.path.join(TEXTASSET, '*.atlas')))
for a in atlas_files:
    name = os.path.splitext(os.path.basename(a))[0]
    d = os.path.join(OUT, name)
    os.makedirs(d, exist_ok=True)
    # 1. atlas
    shutil.copy2(a, os.path.join(d, os.path.basename(a)))
    # 2. 同名 skel
    skel = os.path.join(TEXTASSET, f'{name}.skel')
    if os.path.exists(skel):
        shutil.copy2(skel, os.path.join(d, f'{name}.skel'))
        stats['skel_copied'] += 1
    else:
        stats['skel_missing'] += 1
    # 3. 引用图
    for img in atlas_images(a):
        src = find_texture(img)
        if src:
            shutil.copy2(src, os.path.join(d, img))
            stats['img_copied'] += 1
        else:
            stats['img_missing'] += 1
            print(f'  缺失图: {name} -> {img}')
    stats['dirs'] += 1

print(f"完成: {stats['dirs']} 个角色目录")
print(f"skel: 复制 {stats['skel_copied']}, 缺失 {stats['skel_missing']}")
print(f"图片: 复制 {stats['img_copied']}, 缺失 {stats['img_missing']}")
print(f"输出: {OUT}")
