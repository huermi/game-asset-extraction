# -*- coding: utf-8 -*-
"""
步骤 4: 用 UnityPy 批量导出 bundle 内资源

核心能力:
  - Sprite   -> 独立 PNG（UnityPy 利用 Sprite renderData 自动从图集裁出，
                无需手工处理 rotate/wh 交换，比手工解 atlas 更鲁棒）
  - Texture2D-> PNG（ASTC/ETC 等压缩格式由 UnityPy 解码；保存图集底图）
  - TextAsset-> 原始字节（.bytes/.json/.skel/.atlas/.lua/.txt ...）
  - AudioClip-> 尝试导出 wav；失败则仅记录元数据（转 05 处理 FSB5）
  - 其他类型记录到索引，不导出

特性: 多进程、断点续传（已处理 bundle 跳过）、错误隔离、进度报告。

用法:
    python tools/04_extract.py                    # 全量（默认 6 进程）
    python tools/04_extract.py --workers 8
    python tools/04_extract.py --force            # 忽略断点，重新导出
    python tools/04_extract.py --limit 50         # 只处理前 50 个（测试）
    python tools/04_extract.py --no-sprite        # 不导出 Sprite（只导图集底图）
"""
import os, sys, json, time, argparse, glob, traceback
from multiprocessing import Pool

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from common import wfbase as W

log = W.log

# 导出配置
EXPORT_TYPES = {
    "Texture2D": "texture",
    "Sprite": "sprite",
    "TextAsset": "text",
    "AudioClip": "audio",
    "Font": "font",
    "Shader": "shader",
    "Material": "material",
}
STATE_FILE = os.path.join(W.EXTRACTED, "_state.json")
INDEX_FILE = os.path.join(W.EXTRACTED, "asset_index.json")


def ensure_dirs():
    for sub in ("texture", "sprite", "text", "audio", "font", "other"):
        os.makedirs(os.path.join(W.EXTRACTED, sub), exist_ok=True)


def obj_name(obj, data=None):
    """尽量取对象名"""
    try:
        if data is not None:
            nm = getattr(data, "m_Name", None) or getattr(data, "name", None)
            if nm:
                return str(nm)
    except Exception:
        pass
    try:
        tt = obj.read_typetree()
        if isinstance(tt, dict):
            nm = tt.get("m_Name")
            if nm:
                return str(nm)
    except Exception:
        pass
    return ""


def export_one(args):
    """处理单个 bundle（在子进程中运行）"""
    bpath, do_sprite, do_texture = args
    bhash = os.path.splitext(os.path.basename(bpath))[0]
    out = {"bundle": bhash, "items": [], "error": None, "types": {}}

    import UnityPy
    UnityPy.config.FALLBACK_UNITY_VERSION = W.UNITY_VERSION

    try:
        env = UnityPy.load(bpath)
    except Exception as e:
        out["error"] = f"load: {type(e).__name__}: {str(e)[:150]}"
        return out

    for obj in env.objects:
        tname = obj.type.name
        out["types"][tname] = out["types"].get(tname, 0) + 1
        kind = EXPORT_TYPES.get(tname)

        # 只导出关心的类型
        if tname == "Sprite" and not do_sprite:
            continue
        if tname == "Texture2D" and not do_texture:
            continue
        if kind is None:
            continue

        try:
            data = obj.read()
        except Exception as e:
            out["items"].append({"type": tname, "ok": False,
                                 "err": f"read: {type(e).__name__}: {str(e)[:80]}"})
            continue

        name = obj_name(obj, data) or f"{tname}_{obj.path_id}"
        safe = W.sanitize_filename(name, 100)
        base = f"{safe}__{bhash[:8]}_{obj.path_id}"

        rec = {"type": tname, "name": name, "bundle": bhash,
               "path_id": obj.path_id, "ok": False}

        try:
            if tname in ("Texture2D", "Sprite"):
                img = data.image
                sub = "sprite" if tname == "Sprite" else "texture"
                fp = os.path.join(W.EXTRACTED, sub, base + ".png")
                img.save(fp)
                rec.update(ok=True, file=os.path.join(sub, base + ".png"),
                           size=os.path.getsize(fp), w=img.size[0], h=img.size[1])
            elif tname == "TextAsset":
                raw = data.raw_data if hasattr(data, "raw_data") else data.m_Script.encode("utf-8", "surrogateescape")
                # 猜测扩展名
                ext = guess_text_ext(name, raw)
                sub = "text"
                fp = os.path.join(W.EXTRACTED, sub, base + ext)
                with open(fp, "wb") as f:
                    f.write(raw)
                rec.update(ok=True, file=os.path.join(sub, base + ext),
                           size=len(raw), ext=ext)
            elif tname == "AudioClip":
                # 尝试导出，失败记录元数据
                sub = "audio"
                fp = os.path.join(W.EXTRACTED, sub, base + ".wav")
                try:
                    for k, v in (data.samples or {}).items():
                        with open(fp, "wb") as f:
                            f.write(v)
                        break
                    rec.update(ok=True, file=os.path.join(sub, base + ".wav"),
                               size=os.path.getsize(fp))
                except Exception as ae:
                    rec.update(ok=False, err=f"audio: {type(ae).__name__}: {str(ae)[:80]}",
                               fsb_note=str(getattr(data, "m_Source", ""))[:80])
            elif tname in ("Font",):
                sub = "font"
                raw = data.raw_data if hasattr(data, "raw_data") else b""
                if raw:
                    fp = os.path.join(W.EXTRACTED, sub, base + ".ttf")
                    with open(fp, "wb") as f:
                        f.write(raw)
                    rec.update(ok=True, file=os.path.join(sub, base + ".ttf"), size=len(raw))
            else:
                continue
        except Exception as e:
            rec["err"] = f"export: {type(e).__name__}: {str(e)[:100]}"
        out["items"].append(rec)
    return out


def guess_text_ext(name, raw):
    """根据名称与内容猜测 TextAsset 扩展名"""
    low = name.lower()
    for ext in (".skel", ".atlas", ".json", ".lua", ".bytes", ".txt", ".csv", ".xml", ".proto"):
        if low.endswith(ext):
            return ext
    head = raw[:16]
    if head[:4] == b"PK\x03\x04":
        return ".zip"
    if head[:2] == b"{'" or head[:1] == b"{":
        return ".json"
    if b"spine" in raw[:200].lower():
        return ".json"
    return ".bytes"


def main():
    ap = argparse.ArgumentParser(description="批量导出 bundle 资源")
    ap.add_argument("--workers", type=int, default=6, help="并行进程数")
    ap.add_argument("--force", action="store_true", help="忽略断点重新导出")
    ap.add_argument("--limit", type=int, default=0, help="只处理前 N 个")
    ap.add_argument("--no-sprite", action="store_true", help="不导出 Sprite")
    ap.add_argument("--no-texture", action="store_true", help="不导出 Texture2D")
    args = ap.parse_args()

    ensure_dirs()
    bundles = sorted(glob.glob(os.path.join(W.BUNDLES, "*.bundle")))
    if not bundles:
        log.error(f"未找到 bundle，请先运行 02_collect_bundles.py（目录: {W.BUNDLES}）")
        return
    if args.limit:
        bundles = bundles[:args.limit]
    log.info(f"待处理 bundle: {len(bundles)}  输出: {W.EXTRACTED}")

    # 断点
    state = {} if args.force else W.load_json(STATE_FILE, {})
    todo = [b for b in bundles
            if os.path.splitext(os.path.basename(b))[0] not in state]
    log.info(f"已完成 {len(bundles)-len(todo)}，待处理 {len(todo)}")

    t0 = time.time()
    index = W.load_json(INDEX_FILE, {})
    jobs = [(b, not args.no_sprite, not args.no_texture) for b in todo]

    done = 0
    errors = 0
    if args.workers > 1 and len(jobs) > 1:
        with Pool(processes=args.workers) as pool:
            for out in pool.imap_unordered(export_one, jobs, chunksize=1):
                done += 1
                state[out["bundle"]] = {"types": out["types"],
                                        "error": out["error"],
                                        "n": len(out["items"])}
                if out["error"]:
                    errors += 1
                for it in out["items"]:
                    if it.get("ok"):
                        index[it["file"]] = it
                if done % 100 == 0:
                    el = time.time() - t0
                    W.save_json(STATE_FILE, state, indent=0)
                    W.save_json(INDEX_FILE, index, indent=0)
                    log.info(f"进度 {done}/{len(jobs)} 错误{errors} "
                             f"耗时{el:.0f}s 预计剩余{(len(jobs)-done)*el/done:.0f}s")
    else:
        for j in jobs:
            out = export_one(j)
            done += 1
            state[out["bundle"]] = {"types": out["types"], "error": out["error"],
                                    "n": len(out["items"])}
            if out["error"]:
                errors += 1
            for it in out["items"]:
                if it.get("ok"):
                    index[it["file"]] = it
            if done % 50 == 0:
                log.info(f"进度 {done}/{len(jobs)} 错误{errors}")

    W.save_json(STATE_FILE, state, indent=0)
    W.save_json(INDEX_FILE, index, indent=0)

    # 统计
    tc = {}
    for v in state.values():
        for k, n in (v.get("types") or {}).items():
            tc[k] = tc.get(k, 0) + n
    log.info(f"完成: 处理{done} bundle，失败{errors}，导出文件 {len(index)} 个")
    log.info(f"对象类型统计: {dict(sorted(tc.items(), key=lambda x:-x[1])[:15])}")
    log.info(f"总耗时 {time.time()-t0:.0f}s")


if __name__ == "__main__":
    main()
