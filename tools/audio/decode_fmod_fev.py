# -*- coding: utf-8 -*-
"""
步骤 5: 音频处理 —— FEV(FMOD) -> FSB5 -> OGG

格式链:
    TextAsset (.bytes)
      -> RIFF/FEV 容器 (FMT + LIST + SND 块)
        -> SND 块内嵌 FSB5 音频银行
          -> Vorbis 样本 (mode=15)

解码依赖:
    pip install fsb5 zstandard
    tools/lib/ 下需要: libvorbis-0.dll, libvorbisenc-2.dll, libogg-0.dll, libvorbisfile-3.dll
    (来自 MSYS2 mingw-w64-x86_64-libvorbis / libogg 包；缺失时脚本会自动尝试下载)

已知限制（重要）:
    fsb5 的 rebuild_sample 需要 vorbis 编码参数（quality/channels/rate），
    它通过 VORBISDATA.crc32 在一张静态查找表(fsb5.vorbis_headers.lookup)中查询。
    该表是为《炉石传说》生成的（164 条），**本游戏的 2 种 crc32 均不在表内**，
    因此本脚本默认**只导出清单，不解码音频**。
    → 若需真正解码，见 AGENT_INSTRUCTIONS.md「音频解码」章节。

产出:
    03_extracted/audio_manifest.json   音频清单（每个银行的样本列表）
    03_extracted/audio/               （若解码成功）ogg 文件

用法:
    python tools/05_decode_audio.py              # 只生成清单
    python tools/05_decode_audio.py --decode     # 尝试解码（缺表时大部分会失败）
    python tools/05_decode_audio.py --dump-fsb   # 同时导出原始 FSB5
"""
import os, sys, json, struct, glob, argparse, time, collections, zlib

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from common import wfbase as W

log = W.log
TXT = os.path.join(W.EXTRACTED, "text")
AUDIO_DIR = os.path.join(W.EXTRACTED, "audio")
os.makedirs(AUDIO_DIR, exist_ok=True)


# ============ DLL 加载（可选） ============
def setup_fsb5(verbose=True):
    """加载 vorbis/ogg DLL 并 patch fsb5.utils.load_lib。返回 True/False"""
    try:
        import ctypes
        import fsb5.utils as U
    except ImportError as e:
        if verbose:
            log.warning(f"fsb5 未安装，跳过解码: {e}")
        return False

    libdir = W.TOOLS + "/lib"
    files = {"vorbis": "libvorbis-0.dll", "vorbisenc": "libvorbisenc-2.dll",
             "ogg": "libogg-0.dll", "vorbisfile": "libvorbisfile-3.dll"}
    # 缺失时自动下载（MSYS2 官方镜像）
    missing = [f for f in files.values() if not os.path.exists(os.path.join(libdir, f))]
    if missing:
        log.info(f"缺少 DLL {missing}，尝试从 MSYS2 镜像获取…")
        try:
            download_vorbis_dlls(libdir)
        except Exception as e:
            log.warning(f"DLL 获取失败: {type(e).__name__}: {str(e)[:120]}")
            return False

    try:
        os.add_dll_directory(libdir)
        LIBS = {n: ctypes.CDLL(os.path.join(libdir, f)) for n, f in files.items()}
    except Exception as e:
        log.warning(f"DLL 加载失败: {type(e).__name__}: {str(e)[:120]}")
        return False

    U.load_lib = lambda *names, _L=LIBS: next((_L[n] for n in names if n in _L), None)
    if verbose:
        log.info("vorbis/ogg DLL 加载成功")
    return True


def download_vorbis_dlls(libdir):
    """从 MSYS2 官方镜像下载 vorbis/ogg DLL（开源官方构建，可信）"""
    import urllib.request, io, tarfile
    os.makedirs(libdir, exist_ok=True)
    pkgs = [
        ("https://mirror.msys2.org/mingw/mingw64/mingw-w64-x86_64-libvorbis-1.3.7-3-any.pkg.tar.zst",
         ["mingw64/bin/libvorbis-0.dll", "mingw64/bin/libvorbisenc-2.dll", "mingw64/bin/libvorbisfile-3.dll"]),
        ("https://mirror.msys2.org/mingw/mingw64/mingw-w64-x86_64-libogg-1.3.5-1-any.pkg.tar.zst",
         ["mingw64/bin/libogg-0.dll"]),
    ]
    import zstandard
    dctx = zstandard.ZstdDecompressor()
    for url, want in pkgs:
        data = urllib.request.urlopen(url, timeout=90).read()
        with dctx.stream_reader(io.BytesIO(data)) as r:
            tf = tarfile.open(fileobj=io.BytesIO(r.read()), mode="r:")
        for n in want:
            try:
                open(os.path.join(libdir, os.path.basename(n)), "wb").write(tf.extractfile(n).read())
                log.info(f"  获取 {os.path.basename(n)}")
            except Exception as e:
                log.warning(f"  提取 {n} 失败: {e}")


# ============ FEV / FSB5 解析 ============
def fsb_from_fev(data):
    """从 RIFF/FEV 提取 SND 块内的 FSB5"""
    if data[:4] != b"RIFF":
        return None
    rsz = struct.unpack_from("<I", data, 4)[0]
    off = 12
    while off + 8 <= min(len(data), rsz + 8):
        cid = data[off:off + 4]
        csz = struct.unpack_from("<I", data, off + 4)[0]
        if cid == b"SND ":
            chunk = data[off + 8: off + 8 + csz]
            p = chunk.find(b"FSB5")
            return chunk[p:] if p >= 0 else chunk
        if csz == 0:
            break
        off += 8 + csz + (csz & 1)
    return None


def guess_audio_class(fname):
    """按文件名猜测音频类别"""
    low = fname.lower()
    if low.startswith("music") or "bgm" in low:
        return "BGM"
    if low.startswith("avg"):
        return "语音/AVG"
    if low.startswith("sfx"):
        return "音效"
    if "ui" in low:
        return "UI音效"
    return "其他音频"


def main():
    ap = argparse.ArgumentParser(description="FEV/FSB5 音频处理")
    ap.add_argument("--decode", action="store_true", help="尝试解码为 ogg")
    ap.add_argument("--dump-fsb", action="store_true", help="导出原始 FSB5")
    ap.add_argument("--limit", type=int, default=0)
    args = ap.parse_args()

    t0 = time.time()
    fevs = sorted(glob.glob(os.path.join(TXT, "*.bytes")))
    fevs = [f for f in fevs if open(f, "rb").read(4) == b"RIFF"]
    if args.limit:
        fevs = fevs[:args.limit]
    log.info(f"FEV 音频文件: {len(fevs)}")

    ok_decode = setup_fsb5()
    if args.decode and not ok_decode:
        log.warning("解码依赖不可用，将只生成清单")
        args.decode = False

    manifest = {}
    stats = collections.Counter()
    crc_stats = collections.Counter()
    decoded = 0

    pr = W.Progress(len(fevs), "音频解析", every=50)
    for fp in fevs:
        name = os.path.basename(fp)
        try:
            data = open(fp, "rb").read()
            fsbd = fsb_from_fev(data)
            if not fsbd or fsbd[:4] != b"FSB5":
                stats["无FSB5"] += 1
                pr.tick(True)
                continue
            import fsb5
            bank = fsb5.FSB5(fsbd)
            samples = []
            for s in bank.samples:
                crc = None
                for k, v in (s.metadata or {}).items():
                    if hasattr(v, "crc32"):
                        crc = v.crc32
                crc_stats[crc] += 1
                samples.append({
                    "name": s.name,
                    "freq": s.frequency,
                    "channels": s.channels,
                    "samples": s.samples,
                    "seconds": round(s.samples / s.frequency, 2) if s.frequency else None,
                    "crc32": crc,
                    "data_size": len(s.data),
                })
            manifest[name] = {
                "bank": name,
                "class": guess_audio_class(name),
                "size": len(data),
                "num_samples": len(bank.samples),
                "samples": samples,
            }
            stats["已解析"] += 1

            if args.dump_fsb:
                open(os.path.join(AUDIO_DIR, name + ".fsb"), "wb").write(fsbd)

            if args.decode:
                # 尝试解码（绝大多数会因 crc32 不在查找表而失败）
                ext = bank.get_sample_extension()
                sub = os.path.join(AUDIO_DIR, guess_audio_class(name))
                os.makedirs(sub, exist_ok=True)
                for s in bank.samples:
                    try:
                        ogg = bank.rebuild_sample(s)
                        open(os.path.join(sub, f"{s.name}{ext}"), "wb").write(ogg)
                        decoded += 1
                    except Exception:
                        stats["解码失败"] += 1
            pr.tick(True)
        except Exception as e:
            stats["异常"] += 1
            pr.tick(False, str(e)[:60])

    W.save_json(os.path.join(W.EXTRACTED, "audio_manifest.json"), manifest, indent=0)
    total = sum(m["num_samples"] for m in manifest.values())
    log.info(f"音频清单: {len(manifest)} 个银行 / {total} 条音频 -> audio_manifest.json")
    log.info(f"  类别分布: {dict(collections.Counter(m['class'] for m in manifest.values()))}")
    log.info(f"  crc32 配置: {dict(crc_stats)}")
    if args.decode:
        log.info(f"  解码成功: {decoded}")
    log.info(f"  统计: {dict(stats)}  耗时 {time.time()-t0:.0f}s")


if __name__ == "__main__":
    main()
