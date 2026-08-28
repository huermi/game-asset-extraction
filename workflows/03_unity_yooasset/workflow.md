# 工作流 03：Unity IL2CPP + YooAsset 资源提取（最完整模板）

> 本工作流是**最标准、最完整的模板**，直接基于《蜜桃乌托邦》(com.IdolTime.Cards.game18)
> 实战验证。遇到其他引擎组合时，以此为骨架替换对应步骤。

## 1. 适用场景

- 引擎：Unity 2022.x + IL2CPP
- 打包：YooAsset 1.5.x（`assets/yoo/` + `PackageManifest_*.bytes`）
- 特征：bundle 是标准 UnityFS（头为 `UnityFS\x00`），通常**无加密**
- 纹理：ASTC；精灵图：SpriteAtlas；音频：FMOD（FEV/FSB5/Vorbis）

**识别标志**（前两条命中即判定）：
1. 包内有 `assets/yoo/` 目录或 `PackageManifest_*.bytes` 文件
2. bundle 文件名是 32 位 hex（如 `14993f31c2262689d146b5222b132655.bundle`）
3. 有 `libil2cpp.so` / `global-metadata.dat`

## 2. 输入输出规范

| | 内容 |
|---|---|
| **输入** | 游戏本体 APK + 连网包 ZIP（资源主体通常在连网包，可能是大 zip） |
| **输出** | `04_classified/按类型/`（分类资源）+ `04_classified/按角色/`（角色聚合） |
| **中间产物** | `00_raw/`（解包）→ `01_bundles/`（bundle）→ `02_index/`（manifest 索引）→ `03_extracted/`（原始导出） |

## 3. 步骤流程

> 步骤 2-6 对应 tools/ 下的同名脚本。所有脚本支持断点续传与重复运行。

| 步骤 | 动作 | 工具 | 输入 → 输出 | 验证点 |
|---|---|---|---|---|
| 1 | **探测**（确认引擎/YooAsset/加密） | —（见 workflows/README 决策树） | 包 → 引擎判断 | bundle 头是 `UnityFS`，manifest 头是 `OOY` |
| 2 | **解包** APK + ZIP | `tools/unity/unpack_apk_zip.py` | 包 → `00_raw/` | 解包 0 错误 |
| 3 | **收集 bundle** | `tools/unity/collect_yooasset_bundles.py --verify` | `00_raw/` → `01_bundles/`（N 个 `<hash>.bundle`） | 全部通过 UnityFS 头校验；N 与包内计数一致 |
| 4 | **建索引**（解析 YooAsset manifest） | `tools/classify/build_manifest_index.py` | manifest → `02_index/`（路径/basename/分类） | `asset_paths.json` 路径数 ≈ 数千条 |
| 5 | **提取资源**（核心，耗时最长） | `tools/unity/extract_yooasset_bundles.py --workers 8` | `01_bundles/` → `03_extracted/`（texture/sprite/text/audio） | bundle 失败数 = 0；Sprite 数 > 纹理数 |
| 6 | **音频清单** | `tools/audio/decode_fmod_fev.py` | text/*.bytes → `audio_manifest.json` | 清单含样本名/时长/采样率 |
| 7 | **分类归置** | `tools/classify/classify_assets.py` | `03_extracted/` → `04_classified/` | 分类目录齐全；按角色目录 ≈ 角色数 |
| 8 | **生成报告** | `tools/classify/generate_report.py` | → `04_classified/分类报告.md` | 报告含分类明细与角色排行 |

## 4. 衔接逻辑（关键）

```
步骤2 输出 00_raw/ ──> 步骤3 读入（扫描 .bundle / __data）
步骤3 输出 01_bundles/<hash>.bundle ──> 步骤4 读 manifest 建索引
步骤4 输出 02_index/by_basename.json ──> 步骤7 用对象名匹配分类
步骤5 输出 03_extracted/asset_index.json ──> 步骤7 读入归置
步骤6 输出 audio_manifest.json ──> 步骤7 音频银行归置 + 步骤8 统计
```

**依赖关系**：3 依赖 2；5 依赖 3；7 依赖 4+5+6；8 依赖 7。
**可并行**：步骤 4 与 5 无依赖可并行（4 秒级，无必要）；6 依赖 5 的 text 输出。

## 5. 分类规则（wfbase.py 的 CLASSIFY_RULES）

| 分类 | 判定依据（manifest 路径/名称） |
|---|---|
| `01_语音` | `Audio/Lang/`（多语言角色语音） |
| `02_CG语音` | `Audio/DefaultAVGBank/`（剧情 AVG 语音） |
| `03_音效` | `Audio/AutoBank/`、`Audio/DefaultBank/` |
| `04_背景图` | `DialogueBackground/`、`SandboxSceneBg/`、`StageInfo/` 等 |
| `05_立绘骨骼` | `Prefabs/Spine/{Front,Back,AVG}/` |
| `06_CG骨骼` | `H_Animations/`、`Spine/{HFront,HSpecial,Inside,Cutin}/` |
| `07_CG图片` | `DialogueImage/`、`HPlay/`、`HSpineShadow/` |
| `08_道具与普通贴图` | `Bag/`、`Equip/`、`ShopItem/` 等 |
| `09_界面UI` | `Prefabs/UI/`、`DynamicTextures/{Main,Shop,Mail}/` 等 |
| `10_敌人` | `Spine/{Mesh,UI}/Monster/`、`EnemyIcon/` |
| `11_战斗中` | `Prefabs/Effect/`、`SkillConfig/`、`BattleIcon/`、`Preset/BattleScene/` |
| `12_剧情文本` | `Dialogue/{Conversation,Data}/` |
| `13_角色贴图` | `HeroIcon/`、`HeroFavor/`、`DrawCard/`、`Kanban/` 等 |
| `14_BGM音乐` | 名称含 Music/BGM |
| `15_配置表` | `Configs/` |
| `16_程序集DLL` | `DLL/` |
| `17_图集底图` | sactx-*（SpriteAtlas 原图，可忽略） |

> 新游戏的目录结构不同时，**改 `wfbase.py` 的 `CLASSIFY_RULES`**，不要改分类脚本本身。

## 6. 角色聚合规则

- **角色 ID = 严格 5 位数字**：`1xxxx`=角色、`2xxxx`=怪物、`3xxxx`=其他
- ⚠️ 7 位数字（如 `1000101`）是贴图编号，**不是**角色 ID——误匹配会产生大量假角色目录
- 聚合排除：剧情文本/配置表/程序集DLL/界面UI/图集底图（其中数字是剧情 ID，会误关联）
- 骨骼变体隔离：同一角色多个变体对象名相同，按 `<角色ID>/<bundle前8位>/` 分目录

## 7. 异常分支

| 异常 | 处理 |
|---|---|
| bundle 不是 UnityFS / 解析大量失败 | → `exceptions/02_异常分支.md` §1（加密/假头判断） |
| manifest 路径数异常 | → `exceptions/02_异常分支.md` §2（YooAsset 版本） |
| 纹理导出失败/花屏 | → `exceptions/02_异常分支.md` §3（ASTC/ETC 变体） |
| 音频解码失败 | → `exceptions/02_异常分支.md` §4（FMOD crc32 表） |
| Spine 版本不对 | → `exceptions/02_异常分支.md` §5（3.2/3.8/4.x） |
| 角色目录数量暴增 | → `exceptions/02_异常分支.md` §6（角色 ID 规则） |
| 磁盘不足 / 工具缺失 | → `exceptions/03_人工介入.md` |
