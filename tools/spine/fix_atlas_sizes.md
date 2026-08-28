# fix_atlas_sizes.py

**分类**: `spine/`

## 功能

修复 atlas 声明尺寸与实际 PNG 尺寸不一致（自动备份原始 atlas）。

## 适用场景

Spine 资源导入报尺寸不匹配警告时。

## 使用示例

```bash
python fix_atlas_sizes.py   # 改 BASE/BACKUP
```

## 路径常量（运行前按目标项目修改）

```python
BASE='C:\\Users\\hp\\WorkBuddy\\cocos\\shaonvhuizhan\\assets_extracted\\spine_ready'
```

## 依赖

`PIL`（第三方库需 pip install）

