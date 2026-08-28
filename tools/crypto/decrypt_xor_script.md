# decrypt_xor_script.py

**分类**: `crypto/`

## 功能

XOR 循环密钥解密 script.asset → 得到 ZIP → 解压提取全部 lua。

## 适用场景

Unity IL2CPP 游戏加密的 lua 脚本（XOR 加密的 asset 文件）。

## 使用示例

```bash
python decrypt_xor_script.py   # 改 sources/outdir
```

## 路径常量（运行前按目标项目修改）

```python
KEY=b'e43645094ac7bac2c286e9eba1827390'
```

## 注意事项

KEY 为 32 ASCII 字符；sources 可加多个输入源。

