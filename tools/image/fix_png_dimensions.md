# fix_png_dimensions.py

**分类**: `image/`

## 功能

精确修正解包图尺寸 = json 附件期望尺寸（消除 dimensions changed 警告）。

## 适用场景

Spine 导入尺寸警告修复。

## 使用示例

```bash
python fix_png_dimensions.py   # 改 ROOT
```

## 路径常量（运行前按目标项目修改）

```python
ROOT='spine38_import'
```

## 依赖

`PIL`（第三方库需 pip install）

