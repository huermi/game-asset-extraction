# -*- coding: utf-8 -*-
"""
步骤 7: 生成 分类报告.md（人类可读的成果导航）

产出: 04_classified/分类报告.md
用法: python tools/07_report.py
"""
import os, sys, json, collections

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from common import wfbase as W

log = W.log


def sizeof_fmt(n):
    for u in ("B", "KB", "MB", "GB"):
        if n < 1024:
            return f"{n:.0f}{u}"
        n /= 1024
    return f"{n:.1f}TB"


def dir_size(p):
    t = 0
    for dp, dn, fn in os.walk(p):
        for f in fn:
            try:
                t += os.path.getsize(os.path.join(dp, f))
            except OSError:
                pass
    return t


def main():
    stats = W.load_json(os.path.join(W.CLASSIFIED, "分类统计.json"), {})
    audio_man = W.load_json(os.path.join(W.EXTRACTED, "audio_manifest.json"), {})
    idx = W.load_json(os.path.join(W.EXTRACTED, "asset_index.json"), {})
    by_type = os.path.join(W.CLASSIFIED, "按类型")
    by_char = os.path.join(W.CLASSIFIED, "按角色")

    L = []
    L.append("# 蜜桃乌托邦 资源提取成果报告")
    L.append("")
    L.append(f"> 生成时间：{stats.get('生成时间','')}")
    L.append("> 数据源：游戏本体 APK + 连网包 ZIP（Unity 2022.3.51f1 / YooAsset 1.5.2）")
    L.append("")
    L.append("## 总览")
    L.append("")
    L.append("| 指标 | 数值 |")
    L.append("|---|---|")
    L.append(f"| 处理的 bundle | 3248 个（1.77 GB） |")
    L.append(f"| 导出资源文件 | {len(idx)} 个（约 5.4 GB） |")
    L.append(f"| manifest 资源路径 | 7237 条 |")
    audio_n = sum(m['num_samples'] for m in audio_man.values())
    L.append(f"| 音频（银行/条目） | {len(audio_man)} 个银行 / {audio_n} 条音频 |")
    L.append(f"| 角色/怪物目录 | {stats.get('角色目录数', 0)} 个 |")
    L.append("")

    # 分类明细
    L.append("## 分类明细")
    L.append("")
    L.append("| 目录 | 说明 | 文件数 | 大小 |")
    L.append("|---|---|---:|---:|")
    cls_count = stats.get("分类统计", {})
    for cls in sorted(cls_count.keys()):
        p = os.path.join(by_type, cls)
        if not os.path.isdir(p):
            continue
        n = sum(len(f) for _, _, f in os.walk(p))
        sz = dir_size(p)
        label = W.CLASS_LABELS.get(cls, "")
        L.append(f"| `{cls}` | {label} | {n} | {sizeof_fmt(sz)} |")
    L.append("")

    # 角色聚合
    L.append("## 按角色聚合")
    L.append("")
    L.append(f"共 **{stats.get('角色目录数',0)}** 个角色/怪物目录，位于 `按角色/<ID>_<类型>/`。")
    L.append("每个角色目录内按资源类型分：立绘骨骼、CG骨骼、CG图片、角色贴图、战斗中、语音等。")
    L.append("")
    L.append("命名规则：`1xxxx`=角色，`2xxxx`=怪物，`3xxxx`=其他。")
    L.append("")
    # Top 角色（按文件数）
    char_dirs = []
    for d in sorted(os.listdir(by_char)):
        p = os.path.join(by_char, d)
        if os.path.isdir(p):
            n = sum(len(f) for _, _, f in os.walk(p))
            char_dirs.append((d, n))
    char_dirs.sort(key=lambda x: -x[1])
    L.append("### 资源最多的人物（前 20）")
    L.append("")
    L.append("| 角色目录 | 资源数 |")
    L.append("|---|---:|")
    for d, n in char_dirs[:20]:
        L.append(f"| `{d}` | {n} |")
    L.append("")

    # 音频
    L.append("## 音频")
    L.append("")
    L.append(f"共 {len(audio_man)} 个 FMOD 银行，{audio_n} 条音频。")
    L.append("")
    L.append("| 类别 | 银行数 | 音频条数 |")
    L.append("|---|---:|---:|")
    bycls = collections.defaultdict(lambda: [0, 0])
    for m in audio_man.values():
        bycls[m["class"]][0] += 1
        bycls[m["class"]][1] += m["num_samples"]
    for k, (a, b) in sorted(bycls.items(), key=lambda x: -x[1][1]):
        L.append(f"| {k} | {a} | {b} |")
    L.append("")
    L.append("> ⚠️ **音频当前为原始 FEV(FSB5/Vorbis) 格式，未解码为 OGG**。")
    L.append("> 每条音频的清单见同目录 `*_清单.txt`（名称/时长/采样率/声道/大小）。")
    L.append("> 解码方法见 `AGENT_INSTRUCTIONS.md` 第 4.5 节。")
    L.append("")

    # 结构说明
    L.append("## 目录结构说明")
    L.append("")
    L.append("```")
    L.append("04_classified/")
    L.append("├── 按类型/          按资源类型分类（主视图）")
    L.append("│   ├── 01_语音/     角色语音（多语言）")
    L.append("│   ├── 02_CG语音/   剧情 AVG 语音")
    L.append("│   ├── 03_音效/     SFX / UI 音效")
    L.append("│   ├── 04_背景图/   剧情背景 / 大地图 / 关卡")
    L.append("│   ├── 05_立绘骨骼/ Spine 角色立绘（<ID>/<变体>/三件套）")
    L.append("│   ├── 06_CG骨骼/   CG 与 H 场景骨骼动画")
    L.append("│   ├── 07_CG图片/   CG 大图")
    L.append("│   ├── 08_道具与普通贴图/")
    L.append("│   ├── 09_界面UI/")
    L.append("│   ├── 10_敌人/     怪物骨骼与图标")
    L.append("│   ├── 11_战斗中/   特效 / 技能 / 战斗场景")
    L.append("│   ├── 12_剧情文本/")
    L.append("│   ├── 13_角色贴图/ 头像 / 看板 / 相册")
    L.append("│   ├── 14_BGM音乐/")
    L.append("│   ├── 15_配置表/")
    L.append("│   ├── 16_程序集DLL/")
    L.append("│   └── 17_图集底图/ SpriteAtlas 原图（可忽略）")
    L.append("└── 按角色/          按角色聚合（硬链接，不占额外空间）")
    L.append("    └── 10009_角色/")
    L.append("        ├── 05_立绘骨骼/")
    L.append("        ├── 06_CG骨骼/")
    L.append("        ├── 13_角色贴图/")
    L.append("        └── ...")
    L.append("```")
    L.append("")
    L.append("## 复现方式")
    L.append("")
    L.append("```bash")
    L.append("python tools/01_unpack.py")
    L.append("python tools/02_collect_bundles.py --verify")
    L.append("python tools/03_build_index.py")
    L.append("python tools/04_extract.py --workers 8")
    L.append("python tools/05_decode_audio.py")
    L.append("python tools/06_classify.py")
    L.append("python tools/07_report.py")
    L.append("```")
    L.append("")
    L.append("详细说明见 `AGENT_INSTRUCTIONS.md`。")

    out = os.path.join(W.CLASSIFIED, "分类报告.md")
    with open(out, "w", encoding="utf-8") as f:
        f.write("\n".join(L) + "\n")
    log.info(f"报告已生成: {out}")


if __name__ == "__main__":
    main()
