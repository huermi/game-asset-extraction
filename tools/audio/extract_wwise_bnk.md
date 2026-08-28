# extract_wwise_bnk.py

**分类**: `audio/`

## 功能

从 Wwise bnk 中提取内嵌 wem 音频流（RIFF 块切分）。

## 适用场景

Wwise 音频银行（.bnk）拆出单个 .wem 音频。

## 使用示例

```bash
python extract_wwise_bnk.py   # 改 BNK_DIR/OUT
```

## 路径常量（运行前按目标项目修改）

```python
OUT='C:\\Users\\hp\\WorkBuddy\\cocos\\shaonvhuizhan\\extracted\\audio_bnk'
```

## 注意事项

wem 转 ogg 可用 vgmstream。

