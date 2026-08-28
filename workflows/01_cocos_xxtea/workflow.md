# 工作流 01：Cocos2d-lua + XXTEA + Spine 3.2 资源提取

> 基于《某 Cocos 卡牌游戏》实战验证。核心难点：**XXTEA 密钥挖掘** + **Spine 3.2 二进制破译**。

## 1. 适用场景

- 引擎：Cocos2d-lua（Android：`libcocos2dlua.so`）
- 加密：XXTEA（资源头部带 `XXTEA` 魔数或自定义头）
- 骨骼：Spine 3.2 二进制（.skel 带自定义头部，float 大端）
- 音频：通常无（若有一般为 bnk/wav）

**识别标志**：
1. 包内有 `lib/arm64-v8a/libcocos2dlua.so`（或 armeabi-v7a）
2. `assets/res/` + `assets/src/` 结构（src 存 lua）
3. 资源文件头部是 `XXTEA` 或自定义格式

## 2. 输入输出规范

| | 内容 |
|---|---|
| **输入** | 游戏 APK |
| **输出** | 解密后的 `decrypted/` + Spine 3.8 可导入的 `spine38_import/` |
| **中间产物** | 密钥（key）→ 解密资源 → skel 解析 → 3.8 JSON |

## 3. 步骤流程

| 步骤 | 动作 | 工具 | 输入 → 输出 | 验证点 |
|---|---|---|---|---|
| 1 | **探测**（确认 Cocos/XXTEA） | 决策树 | APK → 判断 | 有 libcocos2dlua.so + assets/res |
| 2 | **解包 APK** | `tools/unity/unpack_apk_zip.py` | APK → 工作目录 | 解包 0 错误 |
| 3 | **密钥挖掘**（静态分析 so/dex） | `tools/crypto/` 下的扫描脚本（find_key*/scan_*/disasm_*） | libcocos2dlua.so → key | 拿到可解密样本的 key |
| 4 | **密钥爆破**（若挖不到） | `tools/crypto/` 字典攻击 | so + 密文样本 → key | 用 `XXTEA` 头验证解密结果 |
| 5 | **批量解密** | `tools/crypto/decrypt_all_xxtea.py` | assets/src + res → `decrypted/` | 解密后文件可读（lua 为明文） |
| 6 | **skel 解密**（剥离自定义头） | 按 3.2 头格式写剥离脚本 | decrypted skel → 标准 3.2 | 版本字符串 `3.2` + 可读骨骼名 |
| 7 | **skel 解析验证** | `tools/spine/skel32_full.py` | 标准 3.2 skel → 解析 dict | `_consumed == _total`（解析到 EOF） |
| 8 | **3.2 → 3.8 转换** | `tools/spine/convert_skel32_to_38.py` | 解析结果 → 3.8 JSON | JSON 可被 Spine 3.8 编辑器加载 |
| 9 | **atlas 解包** | `tools/spine/unpack_atlas.py` | .atlas → 独立 PNG | 每附件一图，rotate 正确 |
| 10 | **整合三件套** | 参照 `build_spine_dirs.py` 逻辑 | JSON+atlas+png → `spine38_import/` | 目录可整体导入 Spine 3.8.75 |
| 11 | **验证** | `verify_spine.py` 逻辑 | → 校验报告 | 无缺失附件 |

## 4. 衔接逻辑

```
步骤2 解包 → 步骤3-4 挖 key（so 静态分析失败则爆破）
步骤5 解密全部资源（依赖 key）→ 步骤6-7 解密+解析 skel
步骤8 转换 3.8 JSON → 步骤9 解包 atlas → 步骤10 整合三件套 → 步骤11 验证
```

## 5. Spine 3.2 格式要点（破译成果，直接复用）

- 数据头：`[0x1c][28B][verLen][version][w LE][4B][imagesPath?][bones]`
- float **大端**（3.8 是小端，转换时注意）
- 版本验证：`raw[0]==0x1c`、`ver_len 5~10`、版本前缀 `3.2`
- 解密剥离头部长度：`29+verLen` 字节
- 转换要点：3.2 的 `inheritRotation/inheritScale` → 3.8 的 `transform` 模式

## 6. 异常分支

| 异常 | 处理 |
|---|---|
| 静态分析找不到 key | → 爆破（字典+偏移扫描）；参考 `exceptions/02_异常分支.md` §7 |
| skel 解析不到 EOF | → 检查头部剥离长度是否正确（v4/v5 迭代的教训） |
| 3.8 编辑器报尺寸警告 | → 用 `fix_png_dimensions.py` / `finalize_atlas.py` 对齐 |
| rotate 附件方向错 | → `patch_rotate_dims.py`（手工解 atlas 时） |

## 7. 历史教训（避免重踩）

1. **精灵图拆分优先用 UnityPy `Sprite.image`**（若资源在 Unity 环境），
   手工解 atlas 的 rotate 处理极易出错（曾需要 `patch_rotate_dims.py` 补丁）。
2. skel 解析器迭代了 16+ 个版本才破译——**先用小样本（单骨骼）验证格式**，再批量。
3. 解密后必须验证（可读字符串+合理 float），否则解出来是垃圾数据。
