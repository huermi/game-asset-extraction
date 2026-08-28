# unpack_atlas.py

**分类**: `spine/`

## 功能

atlas 解包器：拆包为每附件独立 PNG（正确处理 rotate:true 宽高交换与 ROTATE_270 还原）。

## 适用场景

Spine atlas 图集拆分（Spine 编辑器按 imagesPath+附件名查找图片）。

## 使用示例

```bash
python unpack_atlas.py <atlas_path>
```

## 依赖

`PIL`（第三方库需 pip install）

## 注意事项

依赖 PIL；rotate region 的 size 是旋转前尺寸，需交换宽高。

