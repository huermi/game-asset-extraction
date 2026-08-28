# decrypt_all_xxtea.py

**分类**: `crypto/`

## 功能

用 key 批量解密 XXTEA 加密资源：遍历 assets/src 与 assets/res，识别 XXTEA 头并解密，非加密文件直接复制。

## 适用场景

Cocos2d-x 游戏全套资源解密（lua/txt/dat/png/json 等）。

## 使用示例

```bash
python decrypt_all_xxtea.py   # 改 BASE 与 KEY 后运行
```

## 路径常量（运行前按目标项目修改）

```python
KEY=b'kyopkm'
BASE='C:/Users/hp/WorkBuddy/cocos/apk_extract'
```

## 依赖

`xxtea2`

## 注意事项

BASE 与 KEY 硬编码，需按目标游戏修改；依赖同目录 xxtea2.py。

