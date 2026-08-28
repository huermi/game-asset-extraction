# -*- coding: utf-8 -*-
"""Spine 3.8 (3.8.20+ 字符串表格式) 二进制 skel 解析器 - 严格按官方 SkeletonBinary.java 翻译"""
import struct, sys

class Reader:
    def __init__(self, data):
        self.d = data
        self.p = 0
        self.strings = []

    def byte(self):
        b = self.d[self.p]; self.p += 1
        return b

    def varint(self):
        result = 0; shift = 0
        while True:
            b = self.d[self.p]; self.p += 1
            result |= (b & 0x7f) << shift
            if (b & 0x80) == 0:
                break
            shift += 7
        return result

    def zigzag(self):
        v = self.varint()
        return (v >> 1) ^ -(v & 1)

    def f(self):
        v = struct.unpack_from('>f', self.d, self.p)[0]; self.p += 4
        return v

    def sh(self):
        v = struct.unpack_from('>h', self.d, self.p)[0]; self.p += 2
        return v

    def i32(self):
        v = struct.unpack_from('>i', self.d, self.p)[0]; self.p += 4
        return v

    def s(self):
        n = self.varint()
        if n == 0: return None
        if n == 1: return ''
        length = n - 1
        s = self.d[self.p:self.p+length].decode('utf-8', 'ignore')
        self.p += length
        return s

    def ref(self):
        i = self.varint()
        if i == 0: return None
        return self.strings[i-1]


def read_curve(r):
    b = r.byte()
    if b == 2:  # bezier
        for _ in range(4): r.f()


def read_vertices(r, vc):
    if not r.byte():
        for _ in range(vc * 2): r.f()
    else:
        for _ in range(vc):
            bc = r.varint()
            for _ in range(bc):
                r.varint()
                for _ in range(3): r.f()


def read_attachment(r, nonessential):
    r.ref()  # name (可能 null)
    t = r.byte()
    if t == 0:  # region
        r.ref()  # path
        for _ in range(7): r.f()
        r.i32()
    elif t == 1:  # boundingbox
        vc = r.varint()
        read_vertices(r, vc)
        if nonessential: r.i32()
    elif t == 2:  # mesh
        r.ref()  # path
        r.i32()   # color
        vc = r.varint()
        for _ in range(vc * 2): r.f()      # uvs
        n = r.varint()
        for _ in range(n): r.sh()          # triangles
        read_vertices(r, vc)
        r.varint()                          # hullLength
        if nonessential:
            n = r.varint()
            for _ in range(n): r.sh()
            r.f(); r.f()
    elif t == 3:  # linkedmesh
        r.ref(); r.i32(); r.ref(); r.ref(); r.byte()
        if nonessential: r.f(); r.f()
    elif t == 4:  # path
        r.byte(); r.byte()
        vc = r.varint()
        read_vertices(r, vc)
        for _ in range(vc // 3): r.f()
        if nonessential: r.i32()
    elif t == 5:  # point
        for _ in range(3): r.f()
        if nonessential: r.i32()
    elif t == 6:  # clipping
        r.varint()
        vc = r.varint()
        read_vertices(r, vc)
        if nonessential: r.i32()


def read_skin(r, default_skin, nonessential):
    if default_skin:
        slot_count = r.varint()
        if slot_count == 0:
            return None, 0
        name = 'default'
    else:
        name = r.ref()
        n = r.varint()
        for _ in range(n): r.varint()
        for _ in range(3):
            n = r.varint()
            for _ in range(n): r.varint()
        slot_count = r.varint()
    for _ in range(slot_count):
        r.varint()  # slotIndex
        nn = r.varint()
        for _ in range(nn):
            r.ref()  # attachment name
            read_attachment(r, nonessential)
    return name, slot_count


def read_animation(r, events_audio):
    """解析动画，返回 (时间轴数量, 最大时长)"""
    tl_count = 0
    duration = 0.0
    # Slot timelines
    n = r.varint()
    for _ in range(n):
        r.varint()  # slotIndex
        nn = r.varint()
        for _ in range(nn):
            tt = r.byte(); fc = r.varint()
            tl_count += 1
            last = 0.0
            if tt == 0:  # attachment
                for _ in range(fc):
                    t = r.f(); r.ref(); last = t
            elif tt == 1:  # color
                for f in range(fc):
                    t = r.f(); r.i32(); last = t
                    if f < fc - 1: read_curve(r)
            elif tt == 2:  # two color
                for f in range(fc):
                    t = r.f(); r.i32(); r.i32(); last = t
                    if f < fc - 1: read_curve(r)
            duration = max(duration, last)
    # Bone timelines
    n = r.varint()
    for _ in range(n):
        r.varint()
        nn = r.varint()
        for _ in range(nn):
            tt = r.byte(); fc = r.varint()
            tl_count += 1
            last = 0.0
            if tt == 0:  # rotate
                for f in range(fc):
                    t = r.f(); r.f(); last = t
                    if f < fc - 1: read_curve(r)
            elif tt in (1, 2, 3):  # translate/scale/shear
                for f in range(fc):
                    t = r.f(); r.f(); r.f(); last = t
                    if f < fc - 1: read_curve(r)
            duration = max(duration, last)
    # IK
    n = r.varint()
    for _ in range(n):
        r.varint(); fc = r.varint()
        tl_count += 1
        last = 0.0
        for f in range(fc):
            t = r.f(); r.f(); r.f(); r.byte(); r.byte(); r.byte(); last = t
            if f < fc - 1: read_curve(r)
        duration = max(duration, last)
    # Transform constraint
    n = r.varint()
    for _ in range(n):
        r.varint(); fc = r.varint()
        tl_count += 1
        last = 0.0
        for f in range(fc):
            t = r.f()
            for _ in range(4): r.f()
            last = t
            if f < fc - 1: read_curve(r)
        duration = max(duration, last)
    # Path constraint
    n = r.varint()
    for _ in range(n):
        r.varint()
        nn = r.varint()
        for _ in range(nn):
            tt = r.byte(); fc = r.varint()
            tl_count += 1
            last = 0.0
            if tt in (0, 1):  # position/spacing
                for f in range(fc):
                    t = r.f(); r.f(); last = t
                    if f < fc - 1: read_curve(r)
            elif tt == 2:  # mix
                for f in range(fc):
                    t = r.f(); r.f(); r.f(); last = t
                    if f < fc - 1: read_curve(r)
            duration = max(duration, last)
    # Deform
    n = r.varint()
    for _ in range(n):
        r.varint()  # skin
        nn = r.varint()
        for _ in range(nn):
            r.varint()  # slotIndex
            nnn = r.varint()
            for _ in range(nnn):
                r.ref()  # attachment name
                fc = r.varint()
                tl_count += 1
                last = 0.0
                for f in range(fc):
                    t = r.f(); last = t
                    end = r.varint()
                    if end:
                        start = r.varint(); end += start
                        for _ in range(end - start): r.f()
                    if f < fc - 1: read_curve(r)
                duration = max(duration, last)
    # Draw order
    dc = r.varint()
    if dc > 0:
        tl_count += 1
    for _ in range(dc):
        t = r.f(); duration = max(duration, t)
        oc = r.varint()
        for _ in range(oc):
            r.varint(); r.varint()
    # Event timeline
    ec = r.varint()
    if ec > 0:
        tl_count += 1
    for _ in range(ec):
        t = r.f(); duration = max(duration, t)
        idx = r.varint()
        r.zigzag()
        r.f()
        if r.byte(): r.s()
        if idx < len(events_audio) and events_audio[idx] is not None:
            r.f(); r.f()
    return tl_count, duration


def parse(path):
    r = Reader(open(path, 'rb').read())
    hash_ = r.s()
    version = r.s()
    x, y, w, h = r.f(), r.f(), r.f(), r.f()
    nonessential = r.byte()
    fps = images = audio = None
    if nonessential:
        fps = r.f(); images = r.s(); audio = r.s()

    ns = r.varint()
    r.strings = [r.s() for _ in range(ns)]

    nb = r.varint()
    bones = []
    for i in range(nb):
        name = r.s()
        if i > 0: r.varint()  # parent
        for _ in range(8): r.f()
        r.varint()  # transformMode
        r.byte()    # skinRequired
        if nonessential: r.i32()
        bones.append(name)

    nsl = r.varint()
    slots = []
    for _ in range(nsl):
        name = r.s()
        r.varint(); r.i32()
        dc = r.i32()
        if dc != -1: pass
        r.ref()      # attachmentName
        r.varint()   # blendMode
        slots.append(name)

    nik = r.varint()
    for _ in range(nik):
        r.s(); r.varint(); r.byte()
        nn = r.varint()
        for _ in range(nn): r.varint()
        r.varint()
        r.f(); r.f(); r.byte(); r.byte(); r.byte(); r.byte()

    ntc = r.varint()
    for _ in range(ntc):
        r.s(); r.varint(); r.byte()
        nn = r.varint()
        for _ in range(nn): r.varint()
        r.varint()
        for _ in range(2): r.byte()
        for _ in range(10): r.f()

    npc = r.varint()
    for _ in range(npc):
        r.s(); r.varint(); r.byte()
        nn = r.varint()
        for _ in range(nn): r.varint()
        r.varint()
        for _ in range(3): r.varint()
        for _ in range(5): r.f()

    # Default skin
    default_skin, default_slots = read_skin(r, True, nonessential)
    # Skins
    nsk = r.varint()
    skins = []
    for _ in range(nsk):
        name, sc = read_skin(r, False, nonessential)
        skins.append(name)

    # Events
    nev = r.varint()
    events = []
    events_audio = []
    for _ in range(nev):
        name = r.ref()
        r.zigzag(); r.f()
        r.s()       # stringValue
        ap = r.s()  # audioPath
        if ap is not None:
            r.f(); r.f()
        events.append(name)
        events_audio.append(ap)

    # Animations
    nan = r.varint()
    anims = []
    for _ in range(nan):
        name = r.s()
        tl, dur = read_animation(r, events_audio)
        anims.append(name)
        flag = '动态' if tl > 0 and dur > 0 else '静态(无帧数据)'
        print(f'    - {name:12s} 时间轴={tl:4d} 时长={dur:6.2f}s [{flag}]')

    print(f'=== {path.split("/")[-1]} ===')
    print(f'  版本: {version}  hash: {hash_!r}')
    print(f'  x={x} y={y} w={w} h={h}  nonessential={nonessential}  fps={fps}')
    print(f'  imagesPath: {images!r}  audioPath: {audio!r}')
    print(f'  字符串表: {ns} 项')
    print(f'  骨骼: {nb}  (前8: {bones[:8]})')
    print(f'  插槽: {nsl}  IK: {nik}  Transform约束: {ntc}  Path约束: {npc}')
    print(f'  默认皮肤: {default_skin!r} 其他皮肤: {len(skins)} {skins[:8]}')
    print(f'  事件: {nev}  {events[:8]}')
    print(f'  动画: {nan}')
    for a in anims:
        print(f'    - {a}')
    return dict(version=version, bones=nb, slots=nsl, anims=anims)


if __name__ == '__main__':
    for p in sys.argv[1:]:
        try:
            parse(p)
        except Exception as e:
            import traceback
            print(f'=== {p.split("/")[-1]} ===')
            print(f'  解析异常: {e}')
