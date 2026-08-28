# extract_bindata.py

**分类**: `unity/`

## 功能

提取 bin/Data 未加密 Unity SerializedFile 资源。

## 适用场景

Unity 游戏 bin/Data 目录资源提取。

## 使用示例

```bash
python extract_bindata.py   # 改 SRC/OUT
```

## 路径常量（运行前按目标项目修改）

```python
SRC='C:\\Users\\hp\\WorkBuddy\\cocos\\shaonvhuizhan\\apk\\assets\\bin\\Data'
OUT='C:\\Users\\hp\\WorkBuddy\\cocos\\shaonvhuizhan\\extracted_bindata'
```

## 依赖

`PIL`, `UnityPy`（第三方库需 pip install）

## 注意事项

需 UnityPy。

