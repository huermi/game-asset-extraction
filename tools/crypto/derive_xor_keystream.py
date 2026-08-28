# -*- coding: utf-8 -*-
"""推导 fonts.asset 的 XOR 密钥流: 用标准 UnityFS 明文头假设 XOR 实际密文"""
import struct

d = open(r'C:\Users\hp\WorkBuddy\cocos\shaonvhuizhan\apk\assets\assets\fonts.asset', 'rb').read()
real_size = len(d)
print(f'文件大小: {real_size} = {real_size:#x}')

# 明文头假设 A: 标准 UnityFS v7 (len-prefixed strings)
def build_plain_header(version_str=b'5.x.x', revision_str=b'2019.4.28f1', size=0):
    h = b'UnityFS\x00'
    h += struct.pack('<I', 7)  # version
    # unityVersion: len + data + pad4
    h += struct.pack('<I', len(version_str)) + version_str
    while len(h) % 4: h += b'\x00'
    # unityRevision
    h += struct.pack('<I', len(revision_str)) + revision_str
    while len(h) % 4: h += b'\x00'
    # size, cbs, ubs, flags (占位)
    h += struct.pack('<Q', size)      # 8
    h += struct.pack('<I', 0x11111111)  # cbs
    h += struct.pack('<I', 0x22222222)  # ubs
    h += struct.pack('<I', 0x33333333)  # flags
    return h

plain = build_plain_header(size=real_size)
print('明文头长度:', len(plain))
print('明文头:', plain.hex())

# 取密文前 len(plain) 字节
cipher = d[:len(plain)]
print('密文头:', cipher.hex())

# 逐字节 XOR
key_stream = bytes(a ^ b for a, b in zip(plain, cipher))
print('密钥流(前64):', key_stream[:64].hex())
ks = key_stream[:64]
print('密钥流ASCII:', ''.join(chr(b) if 32 <= b < 127 else '.' for b in ks))

# 检查周期性
def period_of(s, maxp=64):
    for p in range(1, maxp + 1):
        ok = True
        for i in range(len(s) - p):
            if s[i] != s[i + p]:
                ok = False
                break
        if ok:
            return p
    return None

print('密钥流周期(前48):', period_of(key_stream[:48]))
print('密钥流周期(前64):', period_of(key_stream[:64]))

# 每段 key 流的 hex
for i in range(0, min(len(key_stream), 64), 16):
    print(f'  key[{i:02x}:{i+16:02x}]: {key_stream[i:i+16].hex()}')
