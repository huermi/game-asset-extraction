# -*- coding: utf-8 -*-
"""
步骤 1: 解包游戏本体 APK 与连网包 ZIP 到 00_raw/

用法:
    python tools/01_unpack.py              # 解包两者
    python tools/01_unpack.py --only apk   # 只解 apk
    python tools/01_unpack.py --only zip
    python tools/01_unpack.py --force      # 忽略已存在文件，重新解压
"""
import os, sys, argparse, time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from common import wfbase as W

log = W.log


def main():
    ap = argparse.ArgumentParser(description="解包 APK / 连网包 ZIP")
    ap.add_argument("--only", choices=["apk", "zip"], help="只解包指定包")
    ap.add_argument("--force", action="store_true", help="重新解压（忽略已存在）")
    args = ap.parse_args()

    t0 = time.time()
    results = {}

    if args.only in (None, "apk"):
        if not os.path.exists(W.APK):
            log.error(f"APK 不存在: {W.APK}")
        else:
            log.info(f"解包 APK: {os.path.basename(W.APK)} ({os.path.getsize(W.APK)/1024/1024:.0f}MB)")
            results["apk"] = W.extract_zip(
                W.APK, os.path.join(W.RAW, "apk"), "APK", log, skip_existing=not args.force
            )

    if args.only in (None, "zip"):
        if not os.path.exists(W.ZIP):
            log.error(f"ZIP 不存在: {W.ZIP}")
        else:
            log.info(f"解包 ZIP: {os.path.basename(W.ZIP)} ({os.path.getsize(W.ZIP)/1024/1024:.0f}MB)")
            results["zip"] = W.extract_zip(
                W.ZIP, os.path.join(W.RAW, "zip"), "ZIP", log, skip_existing=not args.force
            )

    log.info(f"完成，耗时 {time.time()-t0:.0f}s: {results}")
    return results


if __name__ == "__main__":
    main()
