# -*- coding: utf-8 -*-
"""
步骤 2: 从 00_raw/ 收集所有 UnityFS bundle 到 01_bundles/

两种来源:
  - APK: assets/yoo/DefaultPackage/<hash>.bundle
  - ZIP: com.IdolTime.Cards.game18/files/yoo/DefaultPackage/CacheBundleFiles/xx/<hash>/__data

输出: 01_bundles/<hash>.bundle （统一命名，hash 与 manifest 的 FileHash 对应）
      01_bundles/_manifest.json —— 来源映射表

用法:
    python tools/02_collect_bundles.py            # 收集全部
    python tools/02_collect_bundles.py --verify   # 校验 UnityFS 头
"""
import os, sys, json, argparse, time, shutil, collections

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from common import wfbase as W

log = W.log
UNITYFS_MAGIC = b"UnityFS"


def is_unityfs(path):
    try:
        with open(path, "rb") as f:
            return f.read(7) == UNITYFS_MAGIC
    except Exception:
        return False


def find_bundle_candidates(root):
    """扫描目录，返回疑似 bundle 的文件（按命名规则 + 头部校验）"""
    cands = []
    for dirpath, dirnames, filenames in os.walk(root):
        for fn in filenames:
            full = os.path.join(dirpath, fn)
            low = fn.lower()
            # 规则 1: APK 的 <hash>.bundle
            if low.endswith(".bundle"):
                cands.append((full, os.path.splitext(fn)[0]))
            # 规则 2: ZIP 缓存的 __data（父目录名是 hash）
            elif fn == "__data":
                parent = os.path.basename(dirpath)
                if len(parent) == 32 and all(c in "0123456789abcdef" for c in parent.lower()):
                    cands.append((full, parent))
    return cands


def main():
    ap = argparse.ArgumentParser(description="收集 UnityFS bundle")
    ap.add_argument("--verify", action="store_true", help="校验每个文件的 UnityFS 头")
    ap.add_argument("--force", action="store_true", help="覆盖已收集")
    args = ap.parse_args()

    t0 = time.time()
    os.makedirs(W.BUNDLES, exist_ok=True)

    sources = collections.Counter()
    manifest = {}   # hash -> {file, src, size}
    copied, skipped, bad = 0, 0, 0

    for src_tag, raw_dir in [("apk", os.path.join(W.RAW, "apk")),
                             ("zip", os.path.join(W.RAW, "zip"))]:
        if not os.path.isdir(raw_dir):
            log.warning(f"目录不存在，跳过: {raw_dir}（先运行 01_unpack.py）")
            continue
        cands = find_bundle_candidates(raw_dir)
        log.info(f"[{src_tag}] 发现候选 bundle: {len(cands)}")
        pr = W.Progress(len(cands), f"收集{src_tag}", every=500)
        for full, bhash in cands:
            try:
                if args.verify and not is_unityfs(full):
                    bad += 1
                    pr.tick(False, "非 UnityFS")
                    continue
                out = os.path.join(W.BUNDLES, bhash + ".bundle")
                if os.path.exists(out) and not args.force:
                    skipped += 1
                    pr.tick(True)
                    continue
                shutil.copy2(full, out)
                size = os.path.getsize(out)
                manifest[bhash] = {"file": bhash + ".bundle", "src": src_tag,
                                   "size": size, "origin": os.path.relpath(full, W.RAW)}
                sources[src_tag] += 1
                copied += 1
                pr.tick(True)
            except Exception as e:
                bad += 1
                pr.tick(False, str(e)[:50])

    # 合并已有 manifest
    old = W.load_json(os.path.join(W.BUNDLES, "_manifest.json"), {})
    old.update(manifest)
    W.save_json(os.path.join(W.BUNDLES, "_manifest.json"), old)

    log.info(f"收集完成: 新增{copied} 跳过{skipped} 异常{bad} 共{len(old)} 个 bundle")
    log.info(f"  来源分布: {dict(sources)}")
    log.info(f"  总大小: {sum(v.get('size',0) for v in old.values())/1024/1024/1024:.2f} GB")
    log.info(f"  耗时 {time.time()-t0:.0f}s")
    return old


if __name__ == "__main__":
    main()
