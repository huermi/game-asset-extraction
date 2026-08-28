# wfbase.py

**分类**: `common/`

## 功能

统一公共库：路径常量、日志、进度报告、ZIP 安全解压、YooAsset manifest 鲁棒解析、分类规则、角色 ID 提取、文件名清理。

## 适用场景

作为其他工具的共同依赖（`from wfbase import ...`），集中管理输入路径、输出目录与通用函数。

## 使用示例

```bash
python -c "import sys; sys.path.insert(0,'tools/common'); from wfbase import ROOT, extract_zip"
```

## 路径常量（运行前按目标项目修改）

```python
ROOT='D:/workbuddyproject/cocos/蜜桃乌托邦'
```

## 依赖

`logging`

## 注意事项

ROOT/APK/ZIP 常量需改为目标项目实际路径；CLASSIFY_RULES 可按新游戏目录结构调整。

