# -*- coding: utf-8 -*-
"""Spine 3.2.01 完整 skel -> 3.8 JSON 转换器
输入: skel32_full.parse_skel_full 的结果
输出: Spine 3.8 格式 JSON（可被 spine-canvas 3.8 运行时 / 官方编辑器加载）
"""
import os, sys, json, struct
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from skel32_full import parse_skel_full

# ============ 3.8 JSON 构建 ============

def c_hex(color_str):
    """'#rrggbbaa' -> 'rrggbbaa'（3.8 JSON 用）"""
    return color_str.lstrip('#')

def build_meta(d):
    m = {}
    if d.get('hash'):
        m['hash'] = d['hash']
    m['spine'] = '3.8.99'
    w, h = d.get('width') or 0, d.get('height') or 0
    m['width'] = 0 if w != w else w  # NaN -> 0
    m['height'] = 0 if h != h else h
    if d.get('imagesPath'):
        m['images'] = d['imagesPath']
    return m

def build_bones(d):
    bones = []
    for i, b in enumerate(d['bones']):
        bj = {'name': b['name']}
        if b.get('parent') is not None:
            bj['parent'] = d['bones'][b['parent']]['name']
        if b.get('rotation'):
            bj['rotation'] = round(b['rotation'], 6)
        if b.get('x'):
            bj['x'] = round(b['x'], 6)
        if b.get('y'):
            bj['y'] = round(b['y'], 6)
        if b.get('scaleX') not in (None, 1):
            bj['scaleX'] = round(b['scaleX'], 6)
        if b.get('scaleY') not in (None, 1):
            bj['scaleY'] = round(b['scaleY'], 6)
        if b.get('shearX'):
            bj['shearX'] = round(b['shearX'], 6)
        if b.get('shearY'):
            bj['shearY'] = round(b['shearY'], 6)
        if b.get('length'):
            bj['length'] = round(b['length'], 6)
        # 3.2 的 inheritRotation/inheritScale -> 3.8 的 transform 模式
        ir = b.get('inheritRotation', True)
        isc = b.get('inheritScale', True)
        if not ir and not isc:
            bj['transform'] = 'noScaleOrReflection'
        elif not ir:
            bj['transform'] = 'noRotationOrReflection'
        elif not isc:
            bj['transform'] = 'noScale'
        if b.get('color'):
            bj['color'] = c_hex(b['color'])
        bones.append(bj)
    return bones

def build_slots(d):
    slots = []
    for i, s in enumerate(d['slots']):
        sj = {
            'name': s['name'],
            'bone': d['bones'][s['bone']]['name'],
        }
        if s.get('color') and c_hex(s['color']) != 'ffffffff':
            sj['color'] = c_hex(s['color'])
        if s.get('attachmentName'):
            sj['attachment'] = s['attachmentName']
        blend = s.get('blendMode', 0)
        blend_names = ['normal', 'additive', 'multiply', 'screen']
        if blend < len(blend_names) and blend != 0:
            sj['blend'] = blend_names[blend]
        slots.append(sj)
    return slots

def build_ik(d):
    iks = []
    for i, ik in enumerate(d.get('ik', [])):
        ikj = {'name': ik['name'], 'order': i}
        ikj['bones'] = [d['bones'][bi]['name'] for bi in ik['bones']]
        ikj['target'] = d['bones'][ik['target']]['name']
        if ik.get('mix'):
            ikj['mix'] = round(ik['mix'], 6)
        if ik.get('bendDirection', 1) != 1:
            ikj['bendPositive'] = ik['bendDirection'] > 0
        iks.append(ikj)
    return iks

def build_transform(d):
    trs = []
    for i, t in enumerate(d.get('transform', [])):
        tj = {
            'name': t['name'],
            'order': i,
            'bones': [d['bones'][t['bone']]['name']],
            'target': d['bones'][t['target']]['name'],
        }
        for k in ('offsetRotation', 'offsetX', 'offsetY', 'offsetScaleX', 'offsetScaleY',
                  'offsetShearY', 'rotateMix', 'translateMix', 'scaleMix', 'shearMix'):
            v = t.get(k)
            if v:
                tj[k] = round(v, 6)
        trs.append(tj)
    return trs

def build_attachment(d, slots, att):
    """3.2 attachment -> 3.8 JSON attachment dict"""
    t = att['type']
    a = {}
    if t == 'region':
        a['type'] = 'region'
        if att.get('path'):
            a['path'] = att['path']
        if att.get('rotation'):
            a['rotation'] = round(att['rotation'], 6)
        if att.get('x'):
            a['x'] = round(att['x'], 6)
        if att.get('y'):
            a['y'] = round(att['y'], 6)
        if att.get('scaleX') not in (None, 1):
            a['scaleX'] = round(att['scaleX'], 6)
        if att.get('scaleY') not in (None, 1):
            a['scaleY'] = round(att['scaleY'], 6)
        if att.get('width'):
            a['width'] = round(att['width'], 6)
        if att.get('height'):
            a['height'] = round(att['height'], 6)
        if att.get('color') and c_hex(att['color']) != 'ffffffff':
            a['color'] = c_hex(att['color'])
    elif t == 'boundingbox':
        a['type'] = 'boundingbox'
        if att.get('vertices'):
            a['vertexCount'] = len(att['vertices']) // 2
            a['vertices'] = [round(v, 6) for v in att['vertices']]
    elif t == 'mesh':
        a['type'] = 'mesh'
        if att.get('path'):
            a['path'] = att['path']
        a['uvs'] = [round(v, 6) for v in att['uvs']]
        a['triangles'] = att['triangles']
        a['vertices'] = [round(v, 6) for v in att['vertices']]
        a['hull'] = att['hullLength'] if att.get('hullLength') else 0
        if att.get('edges'):
            a['edges'] = att['edges']
        if att.get('width'):
            a['width'] = round(att['width'], 6)
        if att.get('height'):
            a['height'] = round(att['height'], 6)
        if att.get('color') and c_hex(att['color']) != 'ffffffff':
            a['color'] = c_hex(att['color'])
    elif t == 'weightedmesh':
        a['type'] = 'mesh'
        if att.get('path'):
            a['path'] = att['path']
        a['uvs'] = [round(v, 6) for v in att['uvs']]
        a['triangles'] = att['triangles']
        # 展平权重: [boneCount, boneIdx, x, y, w, ...]
        flat = []
        for v in att['weights']:
            flat.append(len(v))
            for bw in v:
                flat.extend([bw[0], round(bw[1], 6), round(bw[2], 6), round(bw[3], 6)])
        a['vertices'] = flat
        a['hull'] = att['hullLength'] if att.get('hullLength') else 0
        if att.get('edges'):
            a['edges'] = att['edges']
        if att.get('width'):
            a['width'] = round(att['width'], 6)
        if att.get('height'):
            a['height'] = round(att['height'], 6)
        if att.get('color') and c_hex(att['color']) != 'ffffffff':
            a['color'] = c_hex(att['color'])
    elif t in ('linkedmesh', 'weightedlinkedmesh'):
        a['type'] = 'linkedmesh'
        if att.get('path'):
            a['path'] = att['path']
        if att.get('skin'):
            a['skin'] = att['skin']
        if att.get('parent'):
            a['parent'] = att['parent']
        if att.get('color') and c_hex(att['color']) != 'ffffffff':
            a['color'] = c_hex(att['color'])
    return a

def build_skins(d):
    skins = []
    # default skin
    def skin_entries(skin):
        entries = {}
        if not skin:
            return entries
        for slot_idx, atts in skin['slots'].items():
            slot_name = d['slots'][int(slot_idx)]['name']
            slot_entries = {}
            for att_name, att in atts.items():
                slot_entries[att_name] = build_attachment(d, d['slots'], att)
            entries[slot_name] = slot_entries
        return entries

    default_entries = skin_entries(d.get('defaultSkin'))
    if default_entries:
        skins.append({'name': 'default', 'attachments': default_entries})
    for sk in d.get('skins', []):
        entries = skin_entries(sk['skin'])
        sj = {'name': sk['name']}
        if entries:
            sj['attachments'] = entries
        skins.append(sj)
    return skins

def build_events(d):
    evs = {}
    for ev in d.get('events', []):
        evj = {}
        if ev.get('intValue'):
            evj['int'] = ev['intValue']
        if ev.get('floatValue'):
            evj['float'] = round(ev['floatValue'], 6)
        if ev.get('stringValue') is not None:
            evj['string'] = ev['stringValue']
        evs[ev['name']] = evj
    return evs

def build_curve(curve):
    """curve dict -> 3.8 curve 表示

    3.8 JSON 曲线格式（spine-ts 与 spine-libgdx 一致）:
      {"curve": cx1, "c2": cy1, "c3": cx2, "c4": cy2}
    注意: 不是数组 [x1,y1,x2,y2]——数组会导致编辑器抛
    "Value cannot be converted to float: array"。
    """
    if not curve:
        return None
    t = curve.get('type')
    if t == 'stepped':
        return {'curve': 'stepped'}
    if t == 'bezier':
        pts = [round(v, 6) for v in curve['points']]
        return {'curve': pts[0], 'c2': pts[1], 'c3': pts[2], 'c4': pts[3]}
    return None  # linear -> 省略

def build_animations(d):
    anims = {}
    for anim in d.get('animations', []):
        aj = {'slots': {}, 'bones': {}, 'ik': {}, 'transform': {}, 'deform': {},
              'drawOrder': {}, 'events': {}}
        for tl in anim['timelines']:
            t = tl['type']
            if t == 'color':
                slot_name = d['slots'][tl['slot']]['name']
                frames = []
                for f in tl['frames']:
                    fj = {'time': round(f['time'], 6), 'color': c_hex(f['color'])}
                    cv = build_curve(f.get('curve'))
                    if cv is not None:
                        fj.update(cv)
                    frames.append(fj)
                aj['slots'].setdefault(slot_name, {})['color'] = frames
            elif t == 'attachment':
                slot_name = d['slots'][tl['slot']]['name']
                frames = []
                for f in tl['frames']:
                    frames.append({'time': round(f['time'], 6), 'name': f['name']})
                aj['slots'].setdefault(slot_name, {})['attachment'] = frames
            elif t == 'rotate':
                bone_name = d['bones'][tl['bone']]['name']
                frames = []
                for f in tl['frames']:
                    fj = {'time': round(f['time'], 6), 'angle': round(f['angle'], 6)}
                    cv = build_curve(f.get('curve'))
                    if cv is not None:
                        fj.update(cv)
                    frames.append(fj)
                aj['bones'].setdefault(bone_name, {})['rotate'] = frames
            elif t in ('translate', 'scale', 'shear'):
                bone_name = d['bones'][tl['bone']]['name']
                frames = []
                for f in tl['frames']:
                    fj = {'time': round(f['time'], 6), 'x': round(f['x'], 6), 'y': round(f['y'], 6)}
                    cv = build_curve(f.get('curve'))
                    if cv is not None:
                        fj.update(cv)
                    frames.append(fj)
                aj['bones'].setdefault(bone_name, {})[t] = frames
            elif t == 'ik':
                ik_name = d['ik'][tl['ik']]['name']
                frames = []
                for f in tl['frames']:
                    fj = {'time': round(f['time'], 6), 'mix': round(f['mix'], 6),
                          'bendPositive': f['bendDirection'] > 0}
                    cv = build_curve(f.get('curve'))
                    if cv is not None:
                        fj.update(cv)
                    frames.append(fj)
                aj['ik'][ik_name] = frames
            elif t == 'transform':
                tr_name = d['transform'][tl['transform']]['name']
                frames = []
                for f in tl['frames']:
                    fj = {'time': round(f['time'], 6)}
                    for k in ('rotateMix', 'translateMix', 'scaleMix', 'shearMix'):
                        fj[k] = round(f[k], 6)
                    cv = build_curve(f.get('curve'))
                    if cv is not None:
                        fj.update(cv)
                    frames.append(fj)
                aj['transform'][tr_name] = frames
            elif t == 'ffd':
                skin_name = None
                # 3.2 ffd: skin 索引引用 skins 数组（含 default? 索引从 0 开始）
                si = tl['skin']
                all_skins = []
                if d.get('defaultSkin'):
                    all_skins.append('default')
                all_skins += [s['name'] for s in d.get('skins', [])]
                if si < len(all_skins):
                    skin_name = all_skins[si]
                else:
                    skin_name = 'default'
                slot_name = d['slots'][tl['slot']]['name']
                frames = []
                for f in tl['frames']:
                    fj = {'time': round(f['time'], 6)}
                    if f.get('vertices'):
                        fj['vertices'] = [round(v, 6) for v in f['vertices']]
                        if f.get('start'):
                            fj['offset'] = f['start']
                    cv = build_curve(f.get('curve'))
                    if cv is not None:
                        fj.update(cv)
                    frames.append(fj)
                # 3.8 deform 按 skin 分组
                aj['deform'].setdefault(skin_name, {}).setdefault(slot_name, {})[
                    tl['attachment']] = frames
            elif t == 'draworder':
                frames = []
                for f in tl['frames']:
                    fj = {'time': round(f['time'], 6)}
                    offsets = []
                    for si, amt in f['offsets']:
                        offsets.append({'slot': d['slots'][si]['name'], 'offset': amt})
                    fj['offsets'] = offsets
                    frames.append(fj)
                aj['drawOrder'] = frames
            elif t == 'event':
                frames = []
                for f in tl['frames']:
                    fj = {'time': round(f['time'], 6)}
                    if f.get('event') is not None and f['event'] < len(d.get('events', [])):
                        fj['name'] = d['events'][f['event']]['name']
                    if f.get('intValue') is not None:
                        fj['int'] = f['intValue']
                    if f.get('floatValue') is not None:
                        fj['float'] = round(f['floatValue'], 6)
                    if f.get('stringValue') is not None:
                        fj['string'] = f['stringValue']
                    frames.append(fj)
                aj['events'] = frames
        # 清理空段
        for k in ('slots', 'bones', 'ik', 'transform', 'deform', 'drawOrder', 'events'):
            if not aj[k]:
                del aj[k]
        anims[anim['name']] = aj
    return anims


def convert_to_38(d):
    out = {'skeleton': build_meta(d)}
    if d.get('bones'):
        out['bones'] = build_bones(d)
    if d.get('slots'):
        out['slots'] = build_slots(d)
    if d.get('ik'):
        out['ik'] = build_ik(d)
    if d.get('transform'):
        out['transform'] = build_transform(d)
    skins = build_skins(d)
    if skins:
        out['skins'] = skins
    evs = build_events(d)
    if evs:
        out['events'] = evs
    anims = build_animations(d)
    if anims:
        out['animations'] = anims
    return out


def sanitize(obj):
    """递归替换 NaN/Infinity 为 0（JSON 不支持这些值）"""
    if isinstance(obj, float):
        return 0 if (obj != obj or obj in (float('inf'), float('-inf'))) else obj
    if isinstance(obj, dict):
        return {k: sanitize(v) for k, v in obj.items()}
    if isinstance(obj, list):
        return [sanitize(v) for v in obj]
    return obj


if __name__ == '__main__':
    base = r'extracted/spine'
    out_root = r'converted_3_8_full'
    os.makedirs(out_root, exist_ok=True)
    total = 0
    for root, dirs, fs in os.walk(base):
        for f in fs:
            if not f.endswith('.skel'):
                continue
            p = os.path.join(root, f)
            rel = os.path.relpath(p, base)
            rel_out = os.path.splitext(rel)[0] + '.json'
            out_path = os.path.join(out_root, rel_out)
            try:
                d = parse_skel_full(p)
                if d['_consumed'] != d['_total']:
                    print(f'SKIP(不完整) {rel}: {d["_consumed"]}/{d["_total"]}')
                    continue
                j = convert_to_38(d)
                j = sanitize(j)
                os.makedirs(os.path.dirname(out_path), exist_ok=True)
                with open(out_path, 'w', encoding='utf-8') as fp:
                    json.dump(j, fp, ensure_ascii=False, separators=(',', ':'))
                total += 1
            except Exception as e:
                print(f'FAIL {rel}: {type(e).__name__} {e}')
    print(f'转换完成: {total} 个文件 -> {out_root}')
