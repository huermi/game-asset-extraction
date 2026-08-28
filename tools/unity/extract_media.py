# -*- coding: utf-8 -*-
"""提取未加密资源: mp4视频 + wem音频 + bnk音频银行"""
import os, glob, shutil

BASE = r'C:\Users\hp\WorkBuddy\cocos\shaonvhuizhan'
APK = os.path.join(BASE, 'apk', 'assets', 'assets')
OUT = os.path.join(BASE, 'extracted')
os.makedirs(OUT, exist_ok=True)

# 1. mp4 视频
mv = os.path.join(OUT, 'video')
os.makedirs(mv, exist_ok=True)
n_mp4 = 0
for p in glob.glob(os.path.join(APK, 'movie', '*.mp4')):
    shutil.copy2(p, os.path.join(mv, os.path.basename(p)))
    n_mp4 += 1
print(f'mp4 视频: {n_mp4}')

# 2. wem 音频 (RIFF 头 = Wwise Vorbis)
au = os.path.join(OUT, 'audio')
os.makedirs(au, exist_ok=True)
n_wem = 0
for p in glob.glob(os.path.join(APK, 'sound', '**', '*.wem'), recursive=True):
    shutil.copy2(p, os.path.join(au, os.path.basename(p)))
    n_wem += 1
print(f'wem 音频: {n_wem}')

# 3. bnk 音频银行 (复制, 后续可解析)
bn = os.path.join(OUT, 'bnk')
os.makedirs(bn, exist_ok=True)
n_bnk = 0
for p in glob.glob(os.path.join(APK, '**', '*.bnk'), recursive=True):
    shutil.copy2(p, os.path.join(bn, os.path.basename(p)))
    n_bnk += 1
print(f'bnk 音频银行: {n_bnk}')
print('完成')
