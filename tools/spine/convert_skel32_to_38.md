# convert_skel32_to_38.py

**分类**: `spine/`

## 功能

Spine 3.2.01 skel → 3.8 JSON 转换器（含 inherit→transform 映射、NaN 处理）。

## 适用场景

Cocos 3.2 骨骼升级到 Spine 3.8 编辑器可打开。

## 使用示例

```bash
python convert_skel32_to_38.py   # 依赖 skel32_full
```

## 依赖

`skel32_full`

## 注意事项

输出 3.8 JSON 供 integrate 或编辑器加载。

