# classify_assets.py

**分类**: `classify/`

## 功能

分类归置 + 按角色聚合：manifest 路径匹配 > 名称启发式 > 类型兜底；骨骼按 bundle 隔离变体；硬链接省空间。

## 适用场景

导出资源 → 用户可用的分类目录（按类型 + 按角色）。

## 使用示例

```bash
python classify_assets.py   # 或 --copy 用复制代替硬链接
```

## 依赖

`lib`

## 注意事项

角色 ID 严格 5 位（1xxxx=角色/2xxxx=怪物）；分类规则在 wfbase 的 CLASSIFY_RULES。

