# convert_png_rgba.py

**分类**: `image/`

## 功能

批量转换调色板/灰度 PNG 为 RGBA（libGDX Spine 编辑器不支持调色板 PNG）。

## 适用场景

Spine 资源贴图格式兼容处理。

## 使用示例

```bash
python convert_png_rgba.py   # 改 TARGETS
```

## 路径常量（运行前按目标项目修改）

```python
TARGETS=['spine38_import', 'decrypted/assets/res/spine']
```

## 依赖

`PIL`（第三方库需 pip install）

## 注意事项

依赖 PIL。

