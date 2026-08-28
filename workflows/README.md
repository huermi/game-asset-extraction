# workflows/ — 标准化可执行工作流

> 新接入的 AI 应遵循本目录的工作流逐步执行。
> **第一步永远是引擎识别**（见下方决策树），再进入对应工作流。
> 异常处理见 [`../exceptions/`](../exceptions/)，务必先读。

## 引擎识别决策树（第一个动作）

拿到新游戏包（APK / ZIP / 文件夹）后，先判断引擎与打包方式：

```
检查包内文件
├─ 有 libil2cpp.so 或 global-metadata.dat 或 bin/Data
│   ├─ 有 assets/yoo/ 或 PackageManifest_*.bytes（YooAsset）
│   │   └─ → 工作流 03_unity_yooasset   （Unity 2022 + YooAsset）
│   └─ 无 YooAsset，直接 .asset/.bundle
│       └─ → 工作流 02_unity_xor        （Unity IL2CPP 经典）
├─ 有 libcocos2dlua.so 或 assets/res/ + assets/src/
│   └─ → 工作流 01_cocos_xxtea          （Cocos2d-lua）
├─ 其他引擎（Unreal / Godot / 自研）→ 见 exceptions/04_未知引擎.md
└─ 无特征 → 先做「头部扫描」（见 exceptions/01_错误识别.md 的探测步骤）
```

**探测命令**（改路径后直接跑）：
```bash
# 列出包内结构
python -c "import zipfile; z=zipfile.ZipFile('game.apk'); print('\n'.join(z.namelist()[:50]))"
# 识别关键特征
python -c "import zipfile; n=zipfile.ZipFile('game.apk').namelist(); print([x for x in n if 'il2cpp' in x or 'cocos' in x or 'yoo' in x.lower() or 'Data' in x][:10])"
```

## 工作流列表

| 工作流 | 引擎 | 加密特征 | 入口 | 复杂度 |
|---|---|---|---|---|
| [`01_cocos_xxtea/`](01_cocos_xxtea/) | Cocos2d-lua | XXTEA (key 可从 so 挖) + Spine 3.2 自定义头 | `workflow.md` | ★★★ |
| [`02_unity_xor/`](02_unity_xor/) | Unity 2019 IL2CPP | XOR 循环密钥 + UnityFS 变长假头 + Wwise | `workflow.md` | ★★★ |
| [`03_unity_yooasset/`](03_unity_yooasset/) | Unity 2022 IL2CPP | 无加密（YooAsset 1.5.2）+ ASTC + FMOD | `workflow.md` | ★★（最完整模板） |

## 通用流程骨架（所有工作流一致）

```
输入包 ──①──> 解包 ──②──> 引擎探测/密钥破解 ──③──> 资源提取
   └────────────────────────────────────────────────────────┘
                ──④──> 格式解码（骨骼/音频/纹理）
                ──⑤──> 分类归置 + 角色聚合
                ──⑥──> 报告 + 验证清单
```

每个工作流文档按 `步骤表` 格式定义：**步骤号 | 动作 | 工具 | 输入 | 输出 | 验证点**。

## 核心原则

1. **先探测再动手**：任何加密假设都要先验证（头部扫描），不要照抄历史脚本。
2. **断点续传**：所有批量脚本必须支持中断恢复（记录处理状态）。
3. **错误隔离**：单文件失败不阻塞整体（记录并继续）。
4. **验证每个步骤**：每步结束用「验证点」确认，不满足不进下一步。
5. **异常即数据**：遇到异常先判断类型（exceptions/01），能自动处理则处理，
   否则按上报流程（exceptions/03）转人工，不要盲目重试。
