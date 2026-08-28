# -*- coding: utf-8 -*-
"""
步骤 3: 解析 YooAsset PackageManifest，建立资源索引（分类的知识基础）

产出 02_index/:
  - asset_paths.json      全部资源原始路径 (Assets/Res/...)
  - by_basename.json      文件名(无扩展,小写) -> 完整路径[]  ← 分类匹配的关键
  - bundle_hashes.json    manifest 中出现的 32 位 hash（对应 bundle 文件名）
  - dir_stats.json        目录分布统计
  - classify_map.json     路径 -> 分类（按规则预计算）

用法:
    python tools/03_build_index.py
    python tools/03_build_index.py --manifest <路径>   # 指定 manifest 文件
"""
import os, sys, re, json, argparse, collections, zipfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from common import wfbase as W

log = W.log


def find_manifests():
    """在 00_raw 中查找 manifest 文件（.bytes 且头部为 OOY）"""
    found = []
    for dirpath, dirnames, filenames in os.walk(W.RAW):
        for fn in filenames:
            if not fn.endswith(".bytes"):
                continue
            if "PackageManifest" not in fn:
                continue
            full = os.path.join(dirpath, fn)
            try:
                with open(full, "rb") as f:
                    if f.read(3) == b"OOY":
                        found.append(full)
            except Exception:
                pass
    return sorted(found)


def main():
    ap = argparse.ArgumentParser(description="解析 YooAsset manifest 建立资源索引")
    ap.add_argument("--manifest", help="指定 manifest 文件路径（可多个，逗号分隔）")
    args = ap.parse_args()

    os.makedirs(W.INDEX, exist_ok=True)

    if args.manifest:
        mans = args.manifest.split(",")
    else:
        mans = find_manifests()
    if not mans:
        log.error("未找到 manifest，请先运行 01_unpack.py")
        return None
    log.info(f"发现 manifest: {len(mans)} 个")
    for m in mans:
        log.info(f"   {os.path.relpath(m, W.RAW)}  ({os.path.getsize(m)/1024:.0f}KB)")

    all_paths = set()
    all_hex = set()
    metas = []
    for mp in mans:
        data = open(mp, "rb").read()
        r = W.parse_yoo_manifest(data)
        all_paths.update(r["paths"])
        all_hex.update(r["hexnames"])
        metas.append({"file": os.path.relpath(mp, W.RAW), **r["meta"]})
        log.info(f"   解析 {os.path.basename(mp)}: 路径{len(r['paths'])} hash{len(r['hexnames'])}")

    paths = sorted(all_paths)
    log.info(f"合并后资源路径总数: {len(paths)}")

    # basename 索引
    byb = collections.defaultdict(list)
    for p in paths:
        base = os.path.splitext(os.path.basename(p))[0].lower()
        byb[base].append(p)
    byb = dict(byb)
    dup = {k: v for k, v in byb.items() if len(v) > 1}
    log.info(f"basename 索引: {len(byb)} 个（其中 {len(dup)} 个重名）")

    # 目录统计
    dir_stats = collections.Counter()
    for p in paths:
        parts = p.split("/")
        if len(parts) >= 4:
            dir_stats["/".join(parts[:4])] += 1
    top = dict(dir_stats.most_common(60))
    log.info("目录分布 Top15:")
    for k, v in list(top.items())[:15]:
        log.info(f"   {v:5d}  {k}")

    # 预计算分类
    classify_map = {p: W.classify_by_path(p) for p in paths}
    cls_count = collections.Counter(classify_map.values())
    log.info("预计算分类分布:")
    for k, v in cls_count.most_common():
        log.info(f"   {v:5d}  {k}")

    # 保存
    W.save_json(os.path.join(W.INDEX, "asset_paths.json"), paths, indent=0)
    W.save_json(os.path.join(W.INDEX, "by_basename.json"), byb, indent=0)
    W.save_json(os.path.join(W.INDEX, "bundle_hashes.json"), sorted(all_hex), indent=0)
    W.save_json(os.path.join(W.INDEX, "dir_stats.json"), top, indent=1)
    W.save_json(os.path.join(W.INDEX, "classify_map.json"), classify_map, indent=0)
    W.save_json(os.path.join(W.INDEX, "_meta.json"), {"manifests": metas,
                                                      "total_paths": len(paths)}, indent=1)
    log.info(f"索引已写入 {W.INDEX}")
    return paths


if __name__ == "__main__":
    main()
