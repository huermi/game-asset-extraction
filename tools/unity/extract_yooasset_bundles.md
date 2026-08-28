# extract_yooasset_bundles.py

**分类**: `unity/`

## 功能

YooAsset bundle 批量导出：Sprite 独立图（自动拆图集）/Texture2D(ASTC)/TextAsset/AudioClip，多进程+断点续传+错误隔离。

## 适用场景

Unity 2022 + YooAsset 游戏资源全量提取（核心步骤）。

## 使用示例

```bash
python extract_yooasset_bundles.py --workers 8
```

## 依赖

`UnityPy`, `lib`（第三方库需 pip install）

## 注意事项

需 UnityPy；依赖 wfbase 的常量。

