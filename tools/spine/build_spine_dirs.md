# build_spine_dirs.py

**分类**: `spine/`

## 功能

按 atlas 生成 Spine 就绪目录：{角色}/{角色}.atlas + .skel + 引用图 三件套。

## 适用场景

Unity 游戏导出的散落 atlas/skel/贴图整理成角色目录。

## 使用示例

```bash
python build_spine_dirs.py   # 改 BASE（assets_extracted）
```

## 路径常量（运行前按目标项目修改）

```python
BASE='C:\\Users\\hp\\WorkBuddy\\cocos\\shaonvhuizhan\\assets_extracted'
```

## 注意事项

atlas 引用图在 texture/ 下按 Texture2D_<name> 匹配。

