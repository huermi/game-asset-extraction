# extract_unityfs_fakeheader.py

**分类**: `crypto/`

## 功能

UnityFS 剥离变长假头 → UnityPy 全量导出 15 类资源（Texture2D/Sprite/TextAsset/Font/AudioClip 等）。

## 适用场景

Unity 2019 IL2CPP 游戏（带假头加密的 .asset 资源全量提取）。

## 使用示例

```bash
python extract_unityfs_fakeheader.py   # 改 BASE
```

## 路径常量（运行前按目标项目修改）

```python
BASE='C:\\Users\\hp\\WorkBuddy\\cocos\\shaonvhuizhan'
```

## 依赖

`UnityPy`（第三方库需 pip install）

## 注意事项

需 pip install UnityPy；大纹理依赖 .resS 用文件路径模式加载；FALLBACK_UNITY_VERSION 按游戏版本设置。

