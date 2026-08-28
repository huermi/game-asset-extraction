# tools/ — 工具集（按功能模块分类）

> 全部工具来自三个实战项目的**成熟可用版本**（迭代残留已剔除，只收最终版/权威版）。
> 每个工具目录下都有同名 `.md` 说明：功能 / 适用场景 / 使用示例 / 路径常量 / 依赖 / 注意事项。

## 分类总览

| 分类 | 工具数 | 作用 | 典型工具 |
|---|---|---|---|
| [`common/`](common/) | 1 | 公共库：路径常量/日志/进度/安全解压/manifest解析/分类规则 | `wfbase.py` |
| [`crypto/`](crypto/) | 6 | 加密识别与解密：XXTEA / XOR / UnityFS 假头 | `decrypt_all_xxtea.py`、`extract_unityfs_fakeheader.py` |
| [`spine/`](spine/) | 8 | Spine 骨骼解析 / 转换 / atlas 处理 | `skel32_full.py`、`convert_skel32_to_38.py` |
| [`unity/`](unity/) | 6 | Unity 资源提取（YooAsset / bin/Data / TextAsset） | `extract_yooasset_bundles.py` |
| [`audio/`](audio/) | 2 | 音频：Wwise bnk / FMOD FEV-FSB5 | `extract_wwise_bnk.py`、`decode_fmod_fev.py` |
| [`image/`](image/) | 3 | 图片：RGBA 转换 / 尺寸修正 / rotate 修正 | `convert_png_rgba.py` |
| [`classify/`](classify/) | 3 | 分类归置 / 角色聚合 / 报告生成 | `classify_assets.py` |

## 使用原则

1. **路径配置**：多数工具路径常量硬编码在文件头部（`BASE`/`ROOT`/`APK` 等），
   使用前按目标项目修改（每个工具的 `.md` 已列出）。
2. **依赖安装**：
   ```bash
   pip install UnityPy Pillow   # Unity 提取 + 图片处理
   pip install fsb5 zstandard   # FMOD 音频
   ```
3. **公共库优先**：新工具建议基于 `common/wfbase.py` 封装（统一日志/进度/路径管理）。
4. **组合使用**：工具按 [`workflows/`](../workflows/) 中的步骤串联，不要跳过衔接。

## 工具索引

### common/
| 工具 | 功能 |
|---|---|
| `wfbase.py` | 路径常量/日志/进度/ZIP安全解压/YooAsset manifest解析/分类规则/角色ID提取 |

### crypto/
| 工具 | 功能 |
|---|---|
| `xxtea.py` | XXTEA 加解密实现（参考库） |
| `xxtea2.py` | XXTEA 解密（xxtea_decrypt，含自测） |
| `decrypt_all_xxtea.py` | XXTEA 批量解密全部资源 |
| `decrypt_xor_script.py` | XOR 循环密钥解密 script.asset → ZIP → lua |
| `derive_xor_keystream.py` | 用明文头 XOR 密文反推 XOR 密钥流 |
| `extract_unityfs_fakeheader.py` | UnityFS 剥离变长假头 → UnityPy 全量导出 |

### spine/
| 工具 | 功能 |
|---|---|
| `skel32_full.py` | Spine 3.2 二进制权威解析器 |
| `parse_skel38.py` | Spine 3.8 (3.8.20+) 二进制解析器 |
| `convert_skel32_to_38.py` | Spine 3.2 skel → 3.8 JSON 转换 |
| `build_spine_dirs.py` | 按 atlas 生成 Spine 就绪目录（三件套） |
| `unpack_atlas.py` | atlas 解包器（正确处理 rotate） |
| `fix_atlas_sizes.py` | 修复 atlas 声明尺寸不一致 |
| `finalize_atlas.py` | 以 atlas 为权威对齐 PNG |
| `verify_spine.py` | 验证 Spine 就绪目录完整性 |

### unity/
| 工具 | 功能 |
|---|---|
| `unpack_apk_zip.py` | 解包 APK/ZIP（安全解压） |
| `collect_yooasset_bundles.py` | 收集 YooAsset bundle |
| `extract_yooasset_bundles.py` | YooAsset bundle 批量导出（并行+断点） |
| `extract_bindata.py` | 提取 bin/Data SerializedFile |
| `extract_textassets.py` | 解析 TextAsset |
| `extract_media.py` | 提取未加密媒体 |

### audio/
| 工具 | 功能 |
|---|---|
| `extract_wwise_bnk.py` | Wwise bnk → wem |
| `decode_fmod_fev.py` | FMOD FEV → FSB5 → 清单/OGG |

### image/
| 工具 | 功能 |
|---|---|
| `convert_png_rgba.py` | 调色板/灰度 PNG → RGBA |
| `fix_png_dimensions.py` | 修正解包图尺寸 = json 期望 |
| `patch_rotate_dims.py` | 修正 rotate 附件宽高 |

### classify/
| 工具 | 功能 |
|---|---|
| `build_manifest_index.py` | 解析 YooAsset manifest 建资源索引 |
| `classify_assets.py` | 分类归置 + 按角色聚合 |
| `generate_report.py` | 生成分类报告 |
