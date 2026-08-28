# -*- coding: utf-8 -*-
"""XXTEA 解密（兼容 cocos2d-x 格式：XXTEA 前缀 + 密文，末尾 4 字节为明文长度）"""
import struct

DELTA = 0x9E3779B9
MASK = 0xFFFFFFFF


def _key_to_uint32(key):
    k = bytearray(key)
    # XXTEA 固定使用 key 前 16 字节（4 个 uint32）
    k = k[:16]
    while len(k) % 4:
        k.append(0)
    return list(struct.unpack('<%dI' % (len(k) // 4), bytes(k)))


def _pad4(data):
    d = bytearray(data)
    while len(d) % 4:
        d.append(0)
    return bytes(d)


def xxtea_decrypt(data, key):
    """data: 密文（不含 XXTEA 前缀）。key: bytes"""
    if not data or not key:
        return None
    data = _pad4(data)
    v = list(struct.unpack('<%dI' % (len(data) // 4), data))
    n = len(v)
    if n < 2:
        return None
    k = _key_to_uint32(key)
    if len(k) < 4:
        return None  # XXTEA 需要至少 16 字节 key
    z = v[n - 1]
    y = v[0]
    q = 6 + 52 // n
    s = (q * DELTA) & MASK
    while s != 0:
        e = (s >> 2) & 3
        for i in range(n - 1, 0, -1):
            z = v[i - 1]
            mx = (((z >> 5 ^ y << 2) + (y >> 3 ^ z << 4)) ^ ((s ^ y) + (k[(i & 3) ^ e] ^ z))) & MASK
            y = v[i] = (v[i] - mx) & MASK
        z = v[n - 1]
        mx = (((z >> 5 ^ y << 2) + (y >> 3 ^ z << 4)) ^ ((s ^ y) + (k[(0) ^ e] ^ z))) & MASK
        y = v[0] = (v[0] - mx) & MASK
        s = (s - DELTA) & MASK

    # 末尾 uint32 为原始明文长度
    orig_len = v[n - 1]
    if orig_len > (n - 1) * 4 or orig_len < 0:
        return None
    out = b''.join(struct.pack('<I', x) for x in v[:-1])
    return out[:orig_len]


def decrypt_file_bytes(raw, key):
    """处理带 XXTEA 前缀的完整文件内容"""
    if raw[:6] == b'XXTEA\x00' or raw[:5] == b'XXTEA':
        return xxtea_decrypt(raw[6:] if raw[:6] == b'XXTEA\x00' else raw[5:], key)
    return None


if __name__ == '__main__':
    import sys
    raw = open(r'C:/Users/hp/WorkBuddy/cocos/apk_extract/assets/res/config/StoryInfo.txt', 'rb').read()
    cipher = raw[6:]  # XXTEA 前缀 6 字节（含可能结构）
    for key in [b'2dxLua', b'2dxlua', b'QuickGame', b'quickgame', b'cocos2d-x', b'cocos2dx',
                b'1234567890123456', b'game', b'xyh', b'xiaoyuan', b'Key', b'Cocos2dX']:
        out = xxtea_decrypt(cipher, key)
        if out:
            print('KEY FOUND:', key, '=>', out[:120])
            break
    else:
        print('no key matched in test list')
