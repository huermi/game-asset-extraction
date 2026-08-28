# -*- coding: utf-8 -*-
"""验证 spine_ready 目录完整性"""
import os, glob

os.chdir(r'C:\Users\hp\WorkBuddy\cocos\shaonvhuizhan\assets_extracted\spine_ready')

missing_skel = []
no_atlas = []
for d in sorted(os.listdir('.')):
    if not os.path.isdir(d):
        continue
    files = os.listdir(d)
    has_atlas = any(f.endswith('.atlas') for f in files)
    has_skel = any(f.endswith('.skel') for f in files)
    if not has_skel:
        missing_skel.append(d)
    if not has_atlas:
        no_atlas.append(d)

print(f'目录总数: {len([d for d in os.listdir(".") if os.path.isdir(d)])}')
print(f'缺 skel 的目录: {len(missing_skel)}')
for m in missing_skel[:20]:
    print(f'  {m}')
print(f'缺 atlas 的目录: {len(no_atlas)}')

# 统计每个目录的文件构成
samples = ['Ashi01', 'Anhuofeng01', 'Diaochan01']
for s in samples:
    if os.path.isdir(s):
        fs = os.listdir(s)
        print(f'{s}: {len(fs)} 个文件 - {fs[:6]}')
