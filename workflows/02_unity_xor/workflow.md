# 工作流 02：Unity IL2CPP + XOR 加密 + UnityFS 假头 资源提取

> 基于《少女回战 H365》(com.wh.sn.h365) 实战验证。核心难点：
> **XOR 循环密钥推导** + **UnityFS 变长假头剥离** + **Wwise 音频**。

## 1. 适用场景

- 引擎：Unity 2019.x + IL2CPP（`libil2cpp.so` + `global-metadata.dat`）
- 打包：AssetBundle（无 YooAsset）
- 加密：部分资源 XOR 加密（如 script.asset）+ UnityFS 变长假头
- 骨骼：Spine 3.8（标准，直接用）
- 音频：Wwise（bnk/wem）

**识别标志**：
1. 有 `libil2cpp.so` / `bin/Data/` / `global-metadata.dat`
2. 无 `assets/yoo/`（区别于工作流 03）
3. `.asset` 文件开头不是标准 UnityFS（有假头），或 script.asset 是密文

## 2. 输入输出规范

| | 内容 |
|---|---|
| **输入** | 游戏 APK + 连网包 ZIP |
| **输出** | `assets_extracted/`（全部资源）+ `script_extracted/`（lua）+ `spine_ready/` |
| **中间产物** | XOR 密钥 → 剥离假头的 .asset → UnityPy 导出 |

## 3. 步骤流程

| 步骤 | 动作 | 工具 | 输入 → 输出 | 验证点 |
|---|---|---|---|---|
| 1 | **探测**（Unity 版本 + 加密） | 决策树 + 头部扫描 | 包 → 判断 | libil2cpp + 假头/XOR 确认 |
| 2 | **解包** | `tools/unity/unpack_apk_zip.py` | 包 → `apk/` + `zip/` | 0 错误 |
| 3 | **XOR 密钥推导** | `tools/crypto/derive_xor_keystream.py` | 密文（fonts.asset）→ 密钥流 | 用密钥解密 script.asset 得 ZIP 魔数 |
| 4 | **lua 解密** | `tools/crypto/decrypt_xor_script.py` | script.asset → ZIP → lua | 5912 个明文 lua |
| 5 | **剥离假头 + 全量提取** | `tools/crypto/extract_unityfs_fakeheader.py` | 全部 .asset → `assets_extracted/` | 15 类资源导出，失败为 0 |
| 6 | **Spine 目录构建** | `tools/spine/build_spine_dirs.py` | atlas+skel+贴图 → `spine_ready/` | 三件套齐全 |
| 7 | **atlas 校验修复** | `check_atlas`/`finalize_atlas.py` | → 尺寸对齐 | 无越界/无尺寸不匹配 |
| 8 | **atlas 解包** | `tools/spine/unpack_atlas.py` | → `spine_unpacked/` | 独立 PNG |
| 9 | **音频提取** | `tools/audio/extract_wwise_bnk.py` | bnk → wem | wem 数量 = bnk 内计数 |
| 10 | **报告** | `generate_report.py` 逻辑 | → 报告 | 统计完整 |

## 4. 衔接逻辑

```
步骤2 解包 → 步骤3-4 推导 XOR 密钥并解密 lua（密钥可复用）
步骤5 剥离假头 + UnityPy 提取（核心，依赖引擎版本配置）
步骤6-8 Spine 三件套处理 → 步骤9 音频 → 步骤10 报告
```

## 5. UnityFS 假头格式（破译成果）

- 每文件前有**变长假头**：`"UnityFS\0" + BE version(4) + "5.x.x\0"(6) + 变长版本字符串(0~9B)`
- 长度 0x12~0x1B 因文件而异
- **第二个 "UnityFS\0" 起是真头**，真头数字字段为**大端**
- 剥离假头 → UnityPy（默认 BE 读）直接解析

## 6. 异常分支

| 异常 | 处理 |
|---|---|
| 密钥推导失败 | → 检查明文头假设是否正确；尝试其他已知明文（`exceptions/02` §7） |
| UnityPy 版本错误 | → `FALLBACK_UNITY_VERSION` 设为实际版本；`pip install -U UnityPy` |
| 大纹理导出缺失 | → 用文件路径模式加载（依赖 .resS），不用字节模式 |
| Wwise wem 无法播放 | → wem 转 ogg 用 vgmstream |

## 7. 历史教训

1. **引擎版本判断要准**：曾误判 2021.3，实际 2019.4.28（看 bundle 头版本字符串）。
2. **UnityPy 字节模式 vs 路径模式**：大纹理依赖 .resS 外部文件，必须路径模式。
3. 假头剥离后**验证头部结构**（版本字符串可读、大端数字合理）再批量。
4. XOR 密钥流用「已知明文假设」推导：标准 UnityFS 头 XOR 实际密文 = 密钥流。
