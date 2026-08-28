# -*- coding: utf-8 -*-
"""Spine 3.2.01 完整解析器 v23
覆盖: bones / ik / transform / slots / default skin / skins / events / animations
格式依据: spine-runtimes 3.2.00 SkeletonBinary.java + 实际文件逆向验证
- 字符串: varint 长度(含null), 0=null, 1=空串
- float: 大端 BE
- 骨骼: [name][parentIdx][rotation,x,y,scaleX,scaleY,shearX,shearY,length][inheritRot][inheritScale][color4B if nonessential]
"""
import struct, os, json, sys

ATTACHMENT_TYPES = ['region', 'boundingbox', 'mesh', 'weightedmesh', 'linkedmesh', 'weightedlinkedmesh']
TIMELINE_NAMES = {0: 'rotate', 1: 'translate', 2: 'scale', 3: 'shear', 4: 'attachment', 5: 'color'}


class Reader:
    def __init__(self, data):
        self.d = data
        self.o = 0

    def varint(self, opt=1):
        d, o = self.d, self.o
        b = d[o]; o += 1
        v = b & 0x7F
        if b & 0x80:
            b = d[o]; o += 1
            v |= (b & 0x7F) << 7
            if b & 0x80:
                b = d[o]; o += 1
                v |= (b & 0x7F) << 14
                if b & 0x80:
                    b = d[o]; o += 1
                    v |= (b & 0x7F) << 21
                    if b & 0x80:
                        b = d[o]; o += 1
                        v |= (b & 0x7F) << 28
        if not opt:
            v = ((v >> 1) ^ -(v & 1))
        self.o = o
        return v

    def u8(self):
        v = self.d[self.o]; self.o += 1
        return v

    def f32(self):
        v = struct.unpack('>f', self.d[self.o:self.o+4])[0]
        self.o += 4
        return v

    def i16(self):
        v = struct.unpack('>h', self.d[self.o:self.o+2])[0]
        self.o += 2
        return v

    def s(self):
        n = self.varint()
        if n == 0:
            return None
        if n == 1:
            return ''
        s = self.d[self.o:self.o+n-1].decode('utf-8', 'ignore')
        self.o += n - 1
        return s

    def color(self):
        v = self.d[self.o:self.o+4]
        self.o += 4
        return '#' + ''.join(f'{b:02x}' for b in v)


def parse_skel_full(path):
    raw = open(path, 'rb').read()
    r = Reader(raw)

    # ============ 头部 ============
    # 3.2.01 变体: hash string + version string + width + height + nonessential + [imagesPath]
    # hash 是 28 字节 base64（固定长度），但我们用标准字符串读取
    # 注: hash 段在 3.2.00 源码中读为 string。实际文件 hash 长度固定 28。
    hlen = r.varint()
    hash_val = raw[r.o:r.o+hlen-1].decode('ascii', 'ignore') if hlen > 1 else ''
    r.o += hlen - 1

    version = r.s()
    width = r.f32()      # BE
    height = r.f32()     # BE
    nonessential = bool(r.u8())
    images_path = None
    if nonessential:
        images_path = r.s()

    # ============ Bones ============
    bones = []
    n = r.varint()
    for i in range(n):
        name = r.s()
        parent = None if i == 0 else r.varint()
        bone = {
            'name': name,
            'parent': parent,
            'rotation': r.f32(),
            'x': r.f32(),
            'y': r.f32(),
            'scaleX': r.f32(),
            'scaleY': r.f32(),
            'shearX': r.f32(),
            'shearY': r.f32(),
            'length': r.f32(),
            'inheritRotation': bool(r.u8()),
            'inheritScale': bool(r.u8()),
        }
        if nonessential:
            bone['color'] = r.color()
        bones.append(bone)

    # ============ IK constraints ============
    iks = []
    for i in range(r.varint()):
        ik = {
            'name': r.s(),
            'bones': [r.varint() for _ in range(r.varint())],
            'target': r.varint(),
            'mix': r.f32(),
            'bendDirection': struct.unpack('>b', bytes([r.u8()]))[0],
        }
        iks.append(ik)

    # ============ Transform constraints ============
    transforms = []
    for i in range(r.varint()):
        t = {
            'name': r.s(),
            'bone': r.varint(),
            'target': r.varint(),
            'offsetRotation': r.f32(),
            'offsetX': r.f32(),
            'offsetY': r.f32(),
            'offsetScaleX': r.f32(),
            'offsetScaleY': r.f32(),
            'offsetShearY': r.f32(),
            'rotateMix': r.f32(),
            'translateMix': r.f32(),
            'scaleMix': r.f32(),
            'shearMix': r.f32(),
        }
        transforms.append(t)

    # ============ Slots ============
    slots = []
    for i in range(r.varint()):
        sl = {
            'name': r.s(),
            'bone': r.varint(),
            'color': r.color(),
            'attachmentName': r.s(),
            'blendMode': r.varint(),
        }
        slots.append(sl)

    # ============ readSkin / readAttachment ============
    def read_attachment():
        name = r.s()
        typ = r.u8()
        att = {'type': ATTACHMENT_TYPES[typ] if typ < 6 else f'unknown{typ}', 'name': name}
        if typ == 0:  # region
            att.update({
                'path': r.s(),
                'rotation': r.f32(),
                'x': r.f32(),
                'y': r.f32(),
                'scaleX': r.f32(),
                'scaleY': r.f32(),
                'width': r.f32(),
                'height': r.f32(),
                'color': r.color(),
            })
        elif typ == 1:  # boundingbox
            vc = r.varint()
            att['vertices'] = [r.f32() for _ in range(vc * 2)]
        elif typ == 2:  # mesh
            path = r.s()
            color = r.color()
            vl = r.varint() * 2
            uvs = [r.f32() for _ in range(vl)]
            tc = r.varint()
            triangles = [r.i16() for _ in range(tc)]
            vertices = [r.f32() for _ in range(vl)]
            hull = r.varint()
            att.update({'path': path, 'color': color, 'uvs': uvs, 'triangles': triangles,
                        'vertices': vertices, 'hullLength': hull})
            if nonessential:
                ec = r.varint()
                att['edges'] = [r.i16() for _ in range(ec)]
                att['width'] = r.f32()
                att['height'] = r.f32()
        elif typ == 3:  # weightedmesh
            path = r.s()
            color = r.color()
            vc = r.varint()
            uvs = [r.f32() for _ in range(vc * 2)]
            tc = r.varint()
            triangles = [r.i16() for _ in range(tc)]
            weights = []
            for _ in range(vc):
                bc = int(r.f32())
                bones_w = []
                for _ in range(bc):
                    bones_w.append([int(r.f32()), r.f32(), r.f32(), r.f32()])
                weights.append(bones_w)
            hull = r.varint()
            att.update({'path': path, 'color': color, 'vertexCount': vc, 'uvs': uvs,
                        'triangles': triangles, 'weights': weights, 'hullLength': hull})
            if nonessential:
                ec = r.varint()
                att['edges'] = [r.i16() for _ in range(ec)]
                att['width'] = r.f32()
                att['height'] = r.f32()
        elif typ in (4, 5):  # linkedmesh / weightedlinkedmesh
            att.update({
                'path': r.s(),
                'color': r.color(),
                'skin': r.s(),
                'parent': r.s(),
            })
        return att

    def read_skin():
        slot_count = r.varint()
        if slot_count == 0:
            return None
        skin = {'slots': {}}
        for _ in range(slot_count):
            slot_idx = r.varint()
            for _ in range(r.varint()):
                att_name = r.s()
                skin['slots'].setdefault(str(slot_idx), {})[att_name] = read_attachment()
        return skin

    # Default skin
    default_skin = read_skin()
    skins = []
    for i in range(r.varint()):
        sk_name = r.s()
        sk = read_skin()
        skins.append({'name': sk_name, 'skin': sk})

    # ============ Events ============
    events = []
    for i in range(r.varint()):
        ev = {
            'name': r.s(),
            'intValue': r.varint(opt=0),
            'floatValue': r.f32(),
            'stringValue': r.s(),
        }
        events.append(ev)

    # ============ Animations ============
    def read_curve():
        c = r.u8()
        if c == 2:
            return {'type': 'bezier', 'points': [r.f32(), r.f32(), r.f32(), r.f32()]}
        return {'type': 'linear' if c == 0 else 'stepped'}

    def read_animation():
        anim = {'timelines': []}
        # Slot timelines
        for _ in range(r.varint()):
            slot_idx = r.varint()
            for _ in range(r.varint()):
                tl_type = r.u8()
                frame_count = r.varint()
                frames = []
                if tl_type == 5:  # COLOR
                    for fi in range(frame_count):
                        frames.append({'time': r.f32(), 'color': r.color()})
                        if fi < frame_count - 1:
                            frames[-1]['curve'] = read_curve()
                elif tl_type == 4:  # ATTACHMENT
                    for fi in range(frame_count):
                        frames.append({'time': r.f32(), 'name': r.s()})
                anim['timelines'].append({
                    'slot': slot_idx,
                    'type': TIMELINE_NAMES.get(tl_type, f'unknown{tl_type}'),
                    'frames': frames,
                })
        # Bone timelines
        for _ in range(r.varint()):
            bone_idx = r.varint()
            for _ in range(r.varint()):
                tl_type = r.u8()
                frame_count = r.varint()
                frames = []
                if tl_type == 0:  # ROTATE: time, angle
                    for fi in range(frame_count):
                        frames.append({'time': r.f32(), 'angle': r.f32()})
                        if fi < frame_count - 1:
                            frames[-1]['curve'] = read_curve()
                elif tl_type in (1, 2, 3):  # TRANSLATE/SCALE/SHEAR: time, x, y
                    for fi in range(frame_count):
                        frames.append({'time': r.f32(), 'x': r.f32(), 'y': r.f32()})
                        if fi < frame_count - 1:
                            frames[-1]['curve'] = read_curve()
                anim['timelines'].append({
                    'bone': bone_idx,
                    'type': TIMELINE_NAMES.get(tl_type, f'unknown{tl_type}'),
                    'frames': frames,
                })
        # IK constraint timelines
        for _ in range(r.varint()):
            ik_idx = r.varint()
            frame_count = r.varint()
            frames = []
            for fi in range(frame_count):
                frames.append({'time': r.f32(), 'mix': r.f32(),
                               'bendDirection': struct.unpack('>b', bytes([r.u8()]))[0]})
                if fi < frame_count - 1:
                    frames[-1]['curve'] = read_curve()
            anim['timelines'].append({'ik': ik_idx, 'type': 'ik', 'frames': frames})
        # Transform constraint timelines
        for _ in range(r.varint()):
            tc_idx = r.varint()
            frame_count = r.varint()
            frames = []
            for fi in range(frame_count):
                frames.append({'time': r.f32(), 'rotateMix': r.f32(), 'translateMix': r.f32(),
                               'scaleMix': r.f32(), 'shearMix': r.f32()})
                if fi < frame_count - 1:
                    frames[-1]['curve'] = read_curve()
            anim['timelines'].append({'transform': tc_idx, 'type': 'transform', 'frames': frames})
        # FFD timelines
        for _ in range(r.varint()):
            skin_idx = r.varint()
            for _ in range(r.varint()):
                slot_idx = r.varint()
                for _ in range(r.varint()):
                    att_name = r.s()
                    frame_count = r.varint()
                    frames = []
                    for fi in range(frame_count):
                        time = r.f32()
                        end = r.varint()
                        verts = []
                        start = 0
                        if end != 0:
                            start = r.varint()
                            end += start
                            verts = [r.f32() for _ in range(end - start)]
                        frames.append({'time': time, 'start': start, 'vertices': verts})
                        if fi < frame_count - 1:
                            frames[-1]['curve'] = read_curve()
                    anim['timelines'].append({
                        'skin': skin_idx, 'slot': slot_idx, 'attachment': att_name,
                        'type': 'ffd', 'frames': frames,
                    })
        # Draw order
        draw_count = r.varint()
        if draw_count > 0:
            do_frames = []
            for _ in range(draw_count):
                time = r.f32()
                offset_count = r.varint()
                offsets = []
                for _ in range(offset_count):
                    slot_i = r.varint()
                    amt = r.varint()
                    if amt >= 0x80000000:
                        amt -= 0x100000000  # signed int32 (负偏移, 如 -1)
                    offsets.append([slot_i, amt])
                do_frames.append({'time': time, 'offsets': offsets})
            anim['timelines'].append({'type': 'draworder', 'frames': do_frames})
        # Events
        ev_count = r.varint()
        if ev_count > 0:
            ev_frames = []
            for _ in range(ev_count):
                time = r.f32()
                ev_idx = r.varint()
                iv = r.varint(opt=0)
                fv = r.f32()
                has_str = bool(r.u8())
                sv = r.s() if has_str else None
                ev_frames.append({'time': time, 'event': ev_idx, 'intValue': iv,
                                  'floatValue': fv, 'stringValue': sv})
            anim['timelines'].append({'type': 'event', 'frames': ev_frames})
        return anim

    animations = []
    for i in range(r.varint()):
        an_name = r.s()
        animations.append({'name': an_name, **read_animation()})

    return {
        'hash': hash_val,
        'version': version,
        'width': width,
        'height': height,
        'imagesPath': images_path,
        'bones': bones,
        'ik': iks,
        'transform': transforms,
        'slots': slots,
        'defaultSkin': default_skin,
        'skins': skins,
        'events': events,
        'animations': animations,
        '_consumed': r.o,
        '_total': len(raw),
    }


if __name__ == '__main__':
    if len(sys.argv) > 1:
        paths = sys.argv[1:]
    else:
        base = r'extracted/spine'
        paths = []
        for root, dirs, fs in os.walk(base):
            for f in fs:
                if f.endswith('.skel'):
                    paths.append(os.path.join(root, f))
    ok, fail = 0, []
    for p in paths:
        try:
            d = parse_skel_full(p)
            if d['_consumed'] == d['_total']:
                ok += 1
            else:
                fail.append((p, f"consumed {d['_consumed']}/{d['_total']}"))
        except Exception as e:
            fail.append((p, f'{type(e).__name__}: {e}'))
    print(f'完全解析(到EOF): {ok}, 失败: {len(fail)}')
    for f in fail[:15]:
        print('  ', f)
