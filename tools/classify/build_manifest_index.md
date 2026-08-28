# build_manifest_index.py

**分类**: `classify/`

## 功能

解析 YooAsset PackageManifest（OOY 格式），提取全部资源原始路径 + basename 索引 + bundle hash。

## 适用场景

YooAsset 游戏资源路径知识库构建（分类的基础）。

## 使用示例

```bash
python build_manifest_index.py
```

## 依赖

`lib`

## 注意事项

鲁棒字符串提取，不依赖精确二进制结构。

