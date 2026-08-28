# patch_rotate_dims.py

**分类**: `image/`

## 功能

批量修正 json 中 rotate region/mesh 附件的 width/height（交换为原图方向）。

## 适用场景

手工解 atlas 的 rotate 附件尺寸修正。

## 使用示例

```bash
python patch_rotate_dims.py   # 改 ROOT
```

## 路径常量（运行前按目标项目修改）

```python
ROOT='spine38_import'
```

## 依赖

`unpack_atlas`

