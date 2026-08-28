# finalize_atlas.py

**分类**: `spine/`

## 功能

最终对齐方案：以 atlas 声明为权威，把所有 PNG 调整为声明尺寸。

## 适用场景

atlas 与 PNG 尺寸不一致时的最终修复。

## 使用示例

```bash
python finalize_atlas.py   # 改 SPINE/TEXTASSET
```

## 路径常量（运行前按目标项目修改）

```python
SPINE='C:\\Users\\hp\\WorkBuddy\\cocos\\shaonvhuizhan\\assets_extracted\\spine_ready'
```

## 依赖

`PIL`（第三方库需 pip install）

## 注意事项

用户确认的权威方案（原始 atlas 不动，改 PNG）。

