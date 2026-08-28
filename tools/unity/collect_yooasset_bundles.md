# collect_yooasset_bundles.py

**分类**: `unity/`

## 功能

收集 YooAsset bundle：APK 的 <hash>.bundle + ZIP 的 CacheBundleFiles/xx/<hash>/__data，统一命名，可选校验 UnityFS 头。

## 适用场景

YooAsset 打包的 Unity 游戏 bundle 收集。

## 使用示例

```bash
python collect_yooasset_bundles.py --verify
```

## 依赖

`lib`

## 注意事项

输出 hash 与 manifest FileHash 对应。

