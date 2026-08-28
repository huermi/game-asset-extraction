# skel32_full.py

**分类**: `spine/`

## 功能

Spine 3.2 二进制权威解析器（parse_skel_full），完整破译 3.2 格式。

## 适用场景

Cocos 游戏 Spine 3.2 骨骼解析（骨骼/插槽/皮肤/动画）。

## 使用示例

```bash
from skel32_full import parse_skel_full; d = parse_skel_full('a.skel')
```

## 注意事项

float 大端；被 convert_skel32_to_38.py 依赖。

