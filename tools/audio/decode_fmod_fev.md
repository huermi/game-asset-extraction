# decode_fmod_fev.py

**分类**: `audio/`

## 功能

FMOD FEV → SND 块提取 FSB5 → 解析样本 → 尝试重建 OGG；产出完整音频清单（名称/时长/采样率/声道）。

## 适用场景

FMOD 音频（FEV/FSB5）解析与清单生成。

## 使用示例

```bash
python decode_fmod_fev.py   # 生成清单
python decode_fmod_fev.py --decode   # 尝试解码
```

## 依赖

`fsb5`, `lib`, `tarfile`, `urllib`, `zlib`, `zstandard`

## 注意事项

解码依赖 libvorbis DLL（tools/lib/ 备好 MSYS2 版）；crc32 查找表不含目标配置时会失败，见 exceptions。

