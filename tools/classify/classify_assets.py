# -*- coding: utf-8 -*-
"""
步骤 6: 分类归置 + 按角色聚合

输入:
    03_extracted/asset_index.json   导出资源索引（含对象名）
    02_index/by_basename.json       manifest 路径索引（文件名 -> 原始路径）
    03_extracted/audio_manifest.json 音频清单

匹配逻辑（按可靠性降序）:
    1. 对象名(去扩展名,小写) 精确匹配 manifest 的 basename -> 得到原始路径 -> 按路径分类
    2. 对象名的数字 ID 匹配（如 HeroCard_10009 -> 10009）
    3. 名称关键词启发式
    4. 兜底: 99_其他

输出:
    04_classified/按类型/<分类>/        按资源类型分类（Spine 三件套按 basename 分子目录）
    04_classified/按角色/<ID>/<分类>/    按角色 ID 聚合（硬链接，不占额外空间）
    04_classified/分类统计.json

用法:
    python tools/06_classify.py
    python tools/06_classify.py --copy        # 用复制代替硬链接（跨盘时需要）
    python tools/06_classify.py --no-char     # 不做角色聚合
"""
import os, sys, json, argparse, time, collections, shutil, re

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from common import wfbase as W

log = W.log

BY_TYPE = os.path.join(W.CLASSIFIED, "按类型")
BY_CHAR = os.path.join(W.CLASSIFIED, "按角色")

# 骨骼三件套/配套文件按 basename 归入同一子目录的类型
GROUP_BY_BASENAME = {"05_立绘骨骼", "06_CG骨骼", "10_敌人"}

# 角色聚合时排除的分类：这些资源里的数字多为剧情 ID / 关卡 ID，
# 与角色 ID 只是位数巧合，聚合进来会产生大量误关联。
CHAR_AGG_EXCLUDE = {
    "12_剧情文本", "15_配置表", "16_程序集DLL",
    "09_界面UI", "17_图集底图", "18_材质与着色器",
}

# 文件名关键词 -> 分类（manifest 未命中时的启发式，按优先级）
NAME_RULES = [
    ("10_敌人", ["monster", "enemy", "_mon", "boss_"]),
    ("06_CG骨骼", ["hfront", "hspecial", "hcg_", "cg_100", "cutin", "hplay",
                 "inside_", "_ass", "_boob", "_down"]),
    ("05_立绘骨骼", ["_front", "_back", "front_", "back_", "avg_", "_stand"]),
    ("11_战斗中", ["skill", "battle", "effect", "_fx", "fx_", "buff", "crit",
                 "hit", "attack", "ultimate", "passive"]),
    ("04_背景图", ["background", "_bg", "bg_", "scenebg", "areamap", "levelmap"]),
    ("13_角色贴图", ["heroicon", "herocard", "avatar", "kanban", "album",
                  "herofavor", "herocd", "heroselect", "herodraw"]),
    ("07_CG图片", ["hcg", "dialogueimage", "cg_", "_cg"]),
    ("08_道具与普通贴图", ["item", "equip", "prop_", "weapon", "material_",
                     "gift", "shopitem", "currency", "dice"]),
    # UI 元素（图集内的零散 sprite 绝大多数属于此类）
    ("09_界面UI", ["ui_", "_ui", "btn", "button", "window", "panel", "dialog",
                 "img_", "_img", "icon", "title", "frame", "label", "text_",
                 "bar_", "_bar", "tab_", "list_", "arrow", "mask", "glow",
                 "gradient", "shadow", "line_", "dot_", "star", "num_",
                 "bg", "board", "box", "card_", "corner", "slider", "toggle",
                 "progress", "popup", "tip_", "notice", "banner", "close_",
                 "select", "unselect", "normal_", "pressed", "disabled"]),
]


def classify_by_name(name):
    low = str(name).lower()
    for cls, keys in NAME_RULES:
        for k in keys:
            if k in low:
                return cls
    return W.DEFAULT_CLASS


def link_or_copy(src, dst, use_copy):
    """硬链接（优先，省空间）或复制"""
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    if os.path.exists(dst):
        return "skip"
    try:
        if use_copy:
            shutil.copy2(src, dst)
        else:
            os.link(src, dst)
        return "ok"
    except OSError:
        try:
            shutil.copy2(src, dst)
            return "copy_fallback"
        except Exception:
            return "fail"


def main():
    ap = argparse.ArgumentParser(description="分类归置与角色聚合")
    ap.add_argument("--copy", action="store_true", help="用复制代替硬链接")
    ap.add_argument("--no-char", action="store_true", help="跳过角色聚合")
    args = ap.parse_args()

    t0 = time.time()
    idx = W.load_json(os.path.join(W.EXTRACTED, "asset_index.json"), {})
    byb = W.load_json(os.path.join(W.INDEX, "by_basename.json"), {})
    audio_man = W.load_json(os.path.join(W.EXTRACTED, "audio_manifest.json"), {})
    if not idx:
        log.error("未找到 asset_index.json，请先运行 04_extract.py")
        return
    log.info(f"待分类文件: {len(idx)}   manifest 索引: {len(byb)}   音频银行: {len(audio_man)}")

    os.makedirs(BY_TYPE, exist_ok=True)
    os.makedirs(BY_CHAR, exist_ok=True)

    stats = collections.Counter()
    matched_by_path = 0
    class_count = collections.Counter()
    char_files = collections.defaultdict(lambda: collections.Counter())
    unmatched = []

    pr = W.Progress(len(idx), "分类", every=2000)
    for file_rel, meta in idx.items():
        src = os.path.join(W.EXTRACTED, file_rel)
        if not os.path.exists(src):
            stats["源文件缺失"] += 1
            pr.tick(False)
            continue

        name = meta.get("name", "")
        cls = None
        src_path = None
        clean = W.clean_asset_name(name)

        # --- 1. manifest 路径精确匹配（原始名 / 清洗名） ---
        for key in {os.path.splitext(os.path.basename(str(name)))[0].lower(),
                    clean.lower()}:
            cands = byb.get(key)
            if cands:
                src_path = cands[0]
                cls = W.classify_by_path(src_path)
                matched_by_path += 1
                break
        # --- 2. 名称启发式（清洗名优先，其次原始名） ---
        if cls is None or cls == W.DEFAULT_CLASS:
            c2 = classify_by_name(clean) or classify_by_name(name)
            if c2 and c2 != W.DEFAULT_CLASS:
                cls = c2
        # --- 3. 兜底：按导出类型 ---
        if cls is None or cls == W.DEFAULT_CLASS:
            t = meta.get("type")
            if t == "Texture2D":
                # sactx-* 是 SpriteAtlas 的图集底图，单独归置
                cls = "17_图集底图" if str(name).lower().startswith("sactx") \
                    else "08_道具与普通贴图"
            elif t == "Sprite":
                cls = "09_界面UI"
            elif t == "TextAsset":
                cls = "12_剧情文本"
            else:
                cls = W.DEFAULT_CLASS
            if cls == W.DEFAULT_CLASS:
                unmatched.append(name)

        # --- 归置 ---
        sub = os.path.basename(src)
        if cls in GROUP_BY_BASENAME:
            # 骨骼类: 按 basename 分子目录（skel/atlas/png 放一起）
            #   - 必须去掉扩展名，否则 1.skel / 1.atlas 会被分到两个不同目录
            #   - 再按 bundle 分一层：同一角色有 Front/Back/AVG/Skill 等多个变体，
            #     它们的对象名相同（都是 10001.atlas），只有 bundle 不同。
            gstem = os.path.splitext(clean)[0] or "unnamed"
            gname = W.sanitize_filename(gstem, 80)
            variant = (meta.get("bundle") or "unknown")[:8]
            rel = os.path.join(cls, gname, variant, sub)
        else:
            rel = os.path.join(cls, sub)
        dst = os.path.join(BY_TYPE, rel)
        r = link_or_copy(src, dst, args.copy)
        stats[r] += 1
        class_count[cls] += 1

        # --- 角色聚合 ---
        if not args.no_char and cls not in CHAR_AGG_EXCLUDE:
            cid = W.extract_char_id(clean) or W.extract_char_id(name)
            if cid:
                ctype = W.char_id_type(cid)
                cdir = f"{cid}_{ctype}"
                # 角色目录内按分类分
                subdir = cls
                cpath = os.path.join(BY_CHAR, cdir, subdir, sub)
                if link_or_copy(src, cpath, args.copy) == "ok":
                    char_files[cdir][subdir] += 1
        pr.tick(True)

    # --- 音频银行归置 ---
    log.info("归置音频银行…")
    audio_stat = collections.Counter()
    for bank, info in audio_man.items():
        cls = {"BGM": "14_BGM音乐", "音效": "03_音效", "UI音效": "03_音效",
               "语音/AVG": "02_CG语音"}.get(info["class"], "01_语音")
        src = os.path.join(W.EXTRACTED, "text", bank)
        if not os.path.exists(src):
            continue
        dst = os.path.join(BY_TYPE, cls, bank)
        link_or_copy(src, dst, args.copy)
        audio_stat[cls] += 1
        class_count[cls] += 1
        # 写清单（每个银行一个 txt，列出包含的音频）
        try:
            lst = os.path.join(BY_TYPE, cls, os.path.splitext(bank)[0] + "_清单.txt")
            with open(lst, "w", encoding="utf-8") as f:
                f.write(f"# {bank}  共 {info['num_samples']} 条\n")
                for s in info["samples"]:
                    f.write(f"{s['name']}\t{s['seconds']}s\t{s['freq']}Hz\t"
                            f"{s['channels']}ch\t{s['data_size']}B\n")
        except Exception:
            pass

    # --- 统计输出 ---
    summary = {
        "生成时间": time.strftime("%Y-%m-%d %H:%M:%S"),
        "文件总数": len(idx),
        "manifest路径匹配": matched_by_path,
        "分类统计": dict(class_count),
        "操作统计": dict(stats),
        "音频银行": dict(audio_stat),
        "角色目录数": len(char_files),
        "角色目录": {k: dict(v) for k, v in sorted(char_files.items())[:200]},
    }
    W.save_json(os.path.join(W.CLASSIFIED, "分类统计.json"), summary, indent=1)

    log.info(f"\n{'='*60}\n分类完成，耗时 {time.time()-t0:.0f}s")
    log.info(f"  manifest 路径匹配成功: {matched_by_path}/{len(idx)} "
             f"({matched_by_path*100//max(len(idx),1)}%)")
    log.info("  分类分布:")
    for k, v in class_count.most_common():
        label = W.CLASS_LABELS.get(k, "")
        log.info(f"    {v:6d}  {k}  {label}")
    log.info(f"  角色目录: {len(char_files)} 个")
    log.info(f"  操作: {dict(stats)}")
    if unmatched[:5]:
        log.info(f"  未匹配样本: {unmatched[:5]}")


if __name__ == "__main__":
    main()
