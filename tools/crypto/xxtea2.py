# -*- coding: utf-8 -*-
"""严格按 xxtea-c 官方源码（cocos2d-x 同款）实现的 XXTEA 加解密"""
import struct

DELTA = 0x9E3779B9
MASK = 0xFFFFFFFF


def _to_uint_array(data, inc_len):
    """xxtea_to_uint_array: bytes -> uint32 list (little endian)"""
    n = (len(data) >> 2) if (len(data) & 3) == 0 else (len(data) >> 2) + 1
    out = list(struct.unpack('<%dI' % n, data.ljust(n * 4, b'\x00')))
    if inc_len:
        out.append(len(data))
    return out


def _to_ubyte_array(data, inc_len):
    """xxtea_to_ubyte_array: uint32 list -> bytes"""
    if not data:
        return b'' if not inc_len else None
    n = len(data) << 2
    if inc_len:
        m = data[-1]
        n -= 4
        if m < n - 3 or m > n:
            return None
        n = m
    out = b''.join(struct.pack('<I', x) for x in data)
    return out[:n]


def _fixed_key(key):
    """FIXED_KEY 宏: 复制前 16 字节，找到第一个 0 字节后清零"""
    fixed = bytearray(16)
    k = bytes(key)
    fixed[:min(16, len(k))] = k[:16]
    for i in range(16):
        if fixed[i] == 0:
            for j in range(i + 1, 16):
                fixed[j] = 0
            break
    return bytes(fixed)


def _uint_encrypt(data, key):
    n = len(data) - 1
    if n < 1:
        return data
    z = data[n]
    y = data[0]
    q = 6 + 52 // (n + 1)
    s = 0
    while q > 0:
        q -= 1
        s = (s + DELTA) & MASK
        e = (s >> 2) & 3
        p = 0
        while p < n:
            y = data[p + 1]
            mx = (((z >> 5 ^ y << 2) + (y >> 3 ^ z << 4)) ^ ((s ^ y) + (key[(p & 3) ^ e] ^ z))) & MASK
            z = data[p] = (data[p] + mx) & MASK
            p += 1
        y = data[0]
        mx = (((z >> 5 ^ y << 2) + (y >> 3 ^ z << 4)) ^ ((s ^ y) + (key[(p & 3) ^ e] ^ z))) & MASK
        z = data[n] = (data[n] + mx) & MASK
    return data


def _uint_decrypt(data, key):
    n = len(data) - 1
    if n < 1:
        return data
    y = data[0]
    q = 6 + 52 // (n + 1)
    s = (q * DELTA) & MASK
    while s != 0:
        e = (s >> 2) & 3
        p = n
        while p > 0:
            z = data[p - 1]
            mx = (((z >> 5 ^ y << 2) + (y >> 3 ^ z << 4)) ^ ((s ^ y) + (key[(p & 3) ^ e] ^ z))) & MASK
            y = data[p] = (data[p] - mx) & MASK
            p -= 1
        z = data[n]
        mx = (((z >> 5 ^ y << 2) + (y >> 3 ^ z << 4)) ^ ((s ^ y) + (key[(p & 3) ^ e] ^ z))) & MASK
        y = data[0] = (data[0] - mx) & MASK
        s = (s - DELTA) & MASK
    return data


def xxtea_encrypt(data, key):
    data_array = _to_uint_array(data, True)
    key_array = _to_uint_array(_fixed_key(key), False)
    ct = _uint_encrypt(data_array, key_array)
    return _to_ubyte_array(ct, False)


def xxtea_decrypt(data, key):
    data_array = _to_uint_array(data, False)
    key_array = _to_uint_array(_fixed_key(key), False)
    pt = _uint_decrypt(data_array, key_array)
    return _to_ubyte_array(pt, True)


if __name__ == '__main__':
    # round-trip 测试
    key = b'2dxLua'
    msg = b'Hello Cocos2d-x XXTEA test 12345'
    ct = xxtea_encrypt(msg, key)
    pt = xxtea_decrypt(ct, key)
    print('roundtrip:', pt == msg, pt)

    # 16 字节 key
    key16 = b'1234567890abcdef'
    ct2 = xxtea_encrypt(msg, key16)
    pt2 = xxtea_decrypt(ct2, key16)
    print('roundtrip16:', pt2 == msg)

    # 尝试解密 StoryInfo.txt（XXTEA 5字节前缀）
    raw = open(r'C:/Users/hp/WorkBuddy/cocos/apk_extract/assets/res/config/StoryInfo.txt', 'rb').read()
    print('head:', raw[:8])
    for k in [b'2dxLua', b'2dxlua', b'XXTEA']:
        out = xxtea_decrypt(raw[5:], k)
        if out:
            print('key', k, '->', out[:100])
