# extract_textassets.py

**分类**: `unity/`

## 功能

解析 bin/Data TextAsset（name 4 字节对齐），导出文本。

## 适用场景

Unity TextAsset（配置/文本）提取。

## 使用示例

```bash
python extract_textassets.py   # 改 SRC/OUT
```

## 路径常量（运行前按目标项目修改）

```python
SRC='C:\\Users\\hp\\WorkBuddy\\cocos\\shaonvhuizhan\\apk\\assets\\bin\\Data'
OUT='C:\\Users\\hp\\WorkBuddy\\cocos\\shaonvhuizhan\\extracted_bindata\\text_parsed'
```

## 依赖

`UnityPy`（第三方库需 pip install）

