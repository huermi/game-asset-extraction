# derive_xor_keystream.py

**分类**: `crypto/`

## 功能

用标准 UnityFS 明文头假设 XOR 实际密文，反推 XOR 密钥流。

## 适用场景

未知 XOR 密钥的 Unity 资源（fonts.asset 等）密钥推导。

## 使用示例

```bash
python derive_xor_keystream.py   # 指向密文文件
```

## 注意事项

输入为已知明文格式的密文文件；推导结果需验证。

