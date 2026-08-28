# -*- coding: utf-8 -*-
"""全量解密提取: 所有 .asset (剥离假头 → UnityPy 解析 → 导出全部资源)"""
import os, sys, json
import UnityPy

UnityPy.config.FALLBACK_UNITY_VERSION = '2019.4.28f1'

BASE = r'C:\Users\hp\WorkBuddy\cocos\shaonvhuizhan'
OUT = os.path.join(BASE, 'assets_extracted')
TMP_DIR = os.path.join(BASE, 'assets_extracted', '_tmp')
os.makedirs(OUT, exist_ok=True)

# 要导出的对象类型
EXPORT_TYPES = {
    'Texture2D': 'texture',
    'Sprite': 'sprite',
    'TextAsset': 'textasset',
    'Font': 'font',
    'AudioClip': 'audio',
    'VideoClip': 'video',
    'Mesh': 'mesh',
    'Shader': 'shader',
    'Material': 'material',
    'AnimationClip': 'animation',
    'AnimatorController': 'animator',
    'ScriptableObject': 'scriptableobject',
    'MonoBehaviour': 'monobehaviour',
    'GameObject': 'gameobject',
    'Prefab': 'prefab',
}

import re
def sanitize(name):
    return re.sub(r'[\\/:*?"<>|\x00-\x1f]', '_', str(name))

def strip_fake_header(data):
    """找第二个 UnityFS\0, 剥离假头"""
    pos = []
    s = 0
    while True:
        i = data.find(b'UnityFS\x00', s)
        if i < 0: break
        pos.append(i); s = i + 1
    if len(pos) < 2:
        return None
    return data[pos[1]:]

def process_file(relpath, src_path, stats, stripped_root):
    with open(src_path, 'rb') as f:
        raw = f.read()
    if raw[:8] != b'UnityFS\x00':
        # 可能是 script.asset 之类, 跳过(单独处理)
        stats['skipped_not_unityfs'] += 1
        return
    data = strip_fake_header(raw)
    if data is None:
        stats['skipped_no_header'] += 1
        return
    # 写剥离文件到 _stripped/<relpath> (保持目录结构, 依赖 .resS 同目录解析)
    stripped_path = os.path.join(stripped_root, relpath)
    os.makedirs(os.path.dirname(stripped_path), exist_ok=True)
    with open(stripped_path, 'wb') as f:
        f.write(data)
    try:
        from UnityPy.streams import EndianBinaryReader
        env = UnityPy.Environment(path=os.path.dirname(stripped_path))
        env.load_file(stripped_path)
        # 导出内部 .resS 数据到磁盘, 供依赖解析 (load_file -> fs.open)
        for name, cab in env.cabs.items():
            if isinstance(cab, EndianBinaryReader) and name.lower().endswith('.ress'):
                with open(os.path.join(os.path.dirname(stripped_path), name), 'wb') as f:
                    f.write(cab.read())
    except Exception as e:
        stats['parse_fail'] += 1
        return
    count = 0
    for obj in env.objects:
        tname = obj.type.name
        if tname not in EXPORT_TYPES:
            continue
        subdir = EXPORT_TYPES[tname]
        out_dir = os.path.join(OUT, subdir)
        os.makedirs(out_dir, exist_ok=True)
        try:
            data_obj = obj.read()
            name = sanitize(getattr(data_obj, 'm_Name', None) or getattr(data_obj, 'name', None) or '')
            # 文件名: 类型_资源名
            fname = f"{tname}_{name}.dat" if name else f"{tname}_{obj.path_id}.dat"
            # 特殊处理
            if tname == 'Texture2D':
                img = data_obj.image
                if img:
                    fname = f"{tname}_{name}.png" if name else f"{tname}_{obj.path_id}.png"
                    img.save(os.path.join(OUT, subdir, fname))
                    count += 1
                    continue
                fname = f"{tname}_{name}.dat" if name else f"{tname}_{obj.path_id}.dat"
            elif tname == 'Sprite':
                img = data_obj.image
                if img:
                    fname = f"{tname}_{name}.png" if name else f"{tname}_{obj.path_id}.png"
                    img.save(os.path.join(OUT, subdir, fname))
                    count += 1
                    continue
            elif tname == 'TextAsset':
                script = data_obj.m_Script
                fname = f"{tname}_{name}.txt" if name else f"{tname}_{obj.path_id}.txt"
                d = os.path.join(OUT, subdir)
                os.makedirs(d, exist_ok=True)
                with open(os.path.join(d, fname), 'wb') as fout:
                    fout.write(script)
                count += 1
                continue
            elif tname == 'Font':
                fdata = data_obj.m_FontData
                if fdata:
                    d = os.path.join(OUT, subdir)
                    os.makedirs(d, exist_ok=True)
                    with open(os.path.join(d, f"{tname}_{name}.ttf"), 'wb') as fout:
                        fout.write(fdata)
                    count += 1
                    continue
            elif tname == 'AudioClip':
                audio = data_obj.m_AudioData
                if audio:
                    d = os.path.join(OUT, subdir)
                    os.makedirs(d, exist_ok=True)
                    with open(os.path.join(d, f"{tname}_{name}.bin"), 'wb') as fout:
                        fout.write(audio)
                    count += 1
                    continue
            elif tname == 'Mesh':
                # 导出 obj
                try:
                    from UnityPy.export import OBJExporter
                    obj_str = OBJExporter.export_mesh(data_obj)
                    d = os.path.join(OUT, subdir)
                    os.makedirs(d, exist_ok=True)
                    with open(os.path.join(d, f"{tname}_{name}.obj"), 'w', encoding='utf-8') as fout:
                        fout.write(obj_str)
                    count += 1
                    continue
                except Exception:
                    pass
            # 默认导出原始数据
            d = os.path.join(OUT, subdir)
            os.makedirs(d, exist_ok=True)
            try:
                raw_data = data_obj.get_raw_data() or data_obj.raw_data
            except Exception:
                raw_data = None
            if raw_data:
                with open(os.path.join(d, fname), 'wb') as fout:
                    fout.write(raw_data)
                count += 1
        except Exception as e:
            stats['export_fail'] += 1
    if count:
        stats['exported'] += count

def walk_assets(root):
    out = []
    for dirpath, dirnames, filenames in os.walk(root):
        for fn in filenames:
            if fn.endswith('.asset'):
                full = os.path.join(dirpath, fn)
                rel = os.path.relpath(full, root)
                out.append((rel, full))
    return out

if __name__ == '__main__':
    stats = dict(exported=0, parse_fail=0, skipped_not_unityfs=0, skipped_no_header=0, export_fail=0)
    # apk + zip 两个资源目录
    for tag, root in [('apk', os.path.join(BASE, 'apk', 'assets', 'assets')),
                      ('zip', os.path.join(BASE, 'zip', 'com.wh.sn.h365', 'files', 'assets'))]:
        stripped_root = os.path.join(OUT, '_stripped', tag)
        assets = walk_assets(root)
        print(f'{tag} .asset 数量: {len(assets)}')
        for i, (rel, full) in enumerate(assets):
            process_file(rel, full, stats, stripped_root)
            if (i + 1) % 500 == 0:
                print(f'  {tag} 进度 {i+1}/{len(assets)}, 已导出 {stats["exported"]}')
        print(f'{tag} 完成: {stats}')
