# -*- coding: utf-8 -*-
"""
游戏资源提取公共库（game-asset-extraction 标准库）

提供: 路径常量（自包含推导）、日志、进度、ZIP 安全解压、YooAsset manifest
解析、分类规则、角色 ID 提取。

用法:
    import sys; sys.path.insert(0, 'tools/common')
    from wfbase import ROOT, extract_zip, classify_by_path, ...

路径自包含:
    ROOT 由本文件位置自动推导（<项目>/tools/common/wfbase.py -> <项目>），
    因此本库可整体克隆到任意位置运行。
    只需在下方配置 GAME_DIR / APK_NAME / ZIP_NAME 指向目标游戏包。
"""
import os, sys, json, time, logging, zipfile, re, struct, hashlib
import collections

# ============ 路径常量（自包含推导） ============
_LIB_DIR = os.path.dirname(os.path.abspath(__file__))     # <root>/tools/common
TOOLS = os.path.dirname(_LIB_DIR)                          # <root>/tools
ROOT = os.path.dirname(TOOLS)                              # <root>（项目根）
RAW = os.path.join(ROOT, "00_raw")
BUNDLES = os.path.join(ROOT, "01_bundles")
INDEX = os.path.join(ROOT, "02_index")
EXTRACTED = os.path.join(ROOT, "03_extracted")
CLASSIFIED = os.path.join(ROOT, "04_classified")
CONFIG = os.path.join(TOOLS, "config")
LOGS = os.path.join(ROOT, "logs")

# ============ 输入源（★按目标游戏修改此处） ============
GAME_DIR = r"D:/workbuddyproject/cocos/新建文件夹"          # 输入包所在目录
APK_NAME = "6a82acdfa231e0.49424683-蜜桃乌托邦[g18]_obt02_2026081..apk"  # 游戏本体
ZIP_NAME = "不存在的乌托邦..zip"                             # 连网包（可留空字符串）
APK = os.path.join(GAME_DIR, APK_NAME) if APK_NAME else ""
ZIP = os.path.join(GAME_DIR, ZIP_NAME) if ZIP_NAME else ""

UNITY_VERSION = "2022.3.51f1"

for d in (RAW, BUNDLES, INDEX, EXTRACTED, CLASSIFIED, CONFIG, LOGS):
    os.makedirs(d, exist_ok=True)


# ============ 日志 ============
def get_logger(name="wf", to_file=True):
    lg = logging.getLogger(name)
    if lg.handlers:
        return lg
    lg.setLevel(logging.INFO)
    fmt = logging.Formatter("%(asctime)s [%(levelname)s] %(message)s", "%H:%M:%S")
    sh = logging.StreamHandler(sys.stdout)
    sh.setFormatter(fmt)
    lg.addHandler(sh)
    if to_file:
        fh = logging.FileHandler(os.path.join(LOGS, f"{name}.log"), encoding="utf-8")
        fh.setFormatter(fmt)
        lg.addHandler(fh)
    return lg


log = get_logger("workflow")


# ============ 进度 ============
class Progress:
    """简易进度报告（每 n 项或每 interval 秒）"""

    def __init__(self, total, name="", every=200, logger=None):
        self.total = total
        self.name = name
        self.every = every
        self.lg = logger or log
        self.n = 0
        self.t0 = time.time()
        self.errors = 0

    def tick(self, ok=True, note=""):
        self.n += 1
        if not ok:
            self.errors += 1
        if self.n % self.every == 0 or self.n == self.total:
            el = time.time() - self.t0
            rate = self.n / el if el > 0 else 0
            eta = (self.total - self.n) / rate if rate > 0 else 0
            self.lg.info(
                f"[{self.name}] {self.n}/{self.total} "
                f"({self.n*100//max(self.total,1)}%) 错误{self.errors} "
                f"耗时{el:.0f}s 剩余约{eta:.0f}s {note}"
            )


# ============ ZIP 安全解压 ============
def safe_name(name):
    """防路径穿越 + 处理 Windows 非法字符"""
    name = name.replace("\\", "/")
    parts = [p for p in name.split("/") if p not in ("", ".", "..")]
    cleaned = []
    for p in parts:
        p = re.sub(r'[<>:"|?*\x00-\x1f]', "_", p)
        cleaned.append(p)
    return "/".join(cleaned)


def extract_zip(zip_path, dest, label="", logger=None, skip_existing=True):
    """安全解压 zip（apk 也是 zip）"""
    lg = logger or log
    zf = zipfile.ZipFile(zip_path)
    infos = zf.infolist()
    os.makedirs(dest, exist_ok=True)
    n, skipped, errors = 0, 0, 0
    pr = Progress(len(infos), f"解压{label}", every=2000, logger=lg)
    for info in infos:
        try:
            name = safe_name(info.filename)
            if not name:
                continue
            out = os.path.join(dest, name.replace("/", os.sep))
            if info.is_dir():
                os.makedirs(out, exist_ok=True)
                pr.tick(True)
                continue
            if skip_existing and os.path.exists(out) and os.path.getsize(out) == info.file_size:
                skipped += 1
                pr.tick(True)
                continue
            os.makedirs(os.path.dirname(out) or dest, exist_ok=True)
            with zf.open(info) as src, open(out, "wb") as dst:
                while True:
                    chunk = src.read(1 << 20)
                    if not chunk:
                        break
                    dst.write(chunk)
            n += 1
            pr.tick(True)
        except Exception as e:
            errors += 1
            pr.tick(False, str(e)[:60])
    lg.info(f"[{label}] 解压完成: 新增{n} 跳过{skipped} 错误{errors} -> {dest}")
    return dict(new=n, skipped=skipped, errors=errors)


# ============ YooAsset Manifest 解析 ============
def parse_yoo_manifest(data):
    """
    鲁棒解析 YooAsset PackageManifest (OOY 格式)。
    不依赖精确二进制结构，而是提取所有 'Assets/...' 资源路径，
    以及其前面相邻的短名(Address)和 32 位 hex(FileHash/bundle 名)。

    返回: {
      'paths': [资源路径...],
      'by_basename': {basename(小写,无扩展): [完整路径...]},
      'hexnames': [32位hex...],
      'meta': {...}
    }
    """
    res = {"paths": [], "by_basename": {}, "hexnames": [], "meta": {}}

    # magic / version
    if data[:3] == b"OOY":
        res["meta"]["sign"] = "OOY"
        # 尝试读版本字符串
        m = re.match(rb"OOY\x00(..)([\x20-\x7e]{1,20})", data[:30])
        if m:
            try:
                ln = struct.unpack("<H", m.group(1))[0]
                res["meta"]["file_version"] = data[6:6 + ln].decode("ascii", "ignore")
            except Exception:
                pass

    # 全部资源路径
    paths = set()
    for m in re.finditer(rb"Assets/[^\x00-\x1f\x7f-\xff]{4,300}", data):
        try:
            paths.add(m.group(0).decode("utf-8", "ignore"))
        except Exception:
            pass
    res["paths"] = sorted(paths)

    # basename -> 完整路径
    byb = collections.defaultdict(list)
    for p in res["paths"]:
        base = os.path.splitext(os.path.basename(p))[0].lower()
        byb[base].append(p)
    res["by_basename"] = {k: v for k, v in byb.items()}

    # 32 位 hex（bundle FileHash，对应实际文件名）
    res["hexnames"] = sorted({h.decode() for h in re.findall(rb"\b[0-9a-f]{32}\b", data)})
    return res


# ============ 分类规则 ============
# 分类依据: manifest 资源路径的目录语义
# 规则按 priority 升序匹配（数字小=优先）。key 为小写子串，匹配路径全小写。
CLASSIFY_RULES = [
    # ---- 文本 / 配置（最先判定，路径最明确）----
    ("12_剧情文本", ["assets/res/dialogue/conversation/", "assets/res/dialogue/data/"], 10),
    ("15_配置表", ["assets/res/configs/"], 11),
    ("16_程序集DLL", ["assets/res/dll/"], 12),

    # ---- 音频 ----
    ("02_CG语音", ["assets/res/audio/defaultavgbank/"], 20),
    ("01_语音", ["assets/res/audio/lang/"], 21),
    ("03_音效", ["assets/res/audio/autobank/", "assets/res/audio/defaultbank/"], 22),

    # ---- CG（H 场景 / 剧情大图）----
    ("06_CG骨骼", ["assets/res/dialogue/h_animations/"], 30),
    ("07_CG图片", ["textures/dynamictextures/dialogueimage/",
                 "dynamictextures/hcg", "dynamicsingletextures/hplay/",
                 "dynamicsingletextures/hspineshadow/"], 31),

    # ---- 背景图 ----
    ("04_背景图", ["dynamicsingletextures/dialoguebackground/",
                 "dynamicsingletextures/sandboxscenebg/",
                 "dynamicsingletextures/stageinfo/",
                 "dynamicsingletextures/stagepause/",
                 "sandboxareamap", "level/levelmap"], 35),

    # ---- 骨骼（立绘 / 敌人 / CG / 战斗）----
    ("10_敌人", ["prefabs/spine/mesh/monster/", "prefabs/spine/ui/monster/",
               "dynamictextures/enemyicon/", "prefabs/ui/enemy/"], 40),
    ("06_CG骨骼", ["prefabs/spine/mesh/hfront/", "prefabs/spine/mesh/hspecial/",
                 "prefabs/spine/mesh/inside/", "prefabs/spine/mesh/ass/",
                 "prefabs/spine/mesh/boob/", "prefabs/spine/mesh/down/",
                 "prefabs/spine/ui/hfront/", "prefabs/spine/ui/hspecial/",
                 "prefabs/spine/ui/inside/", "prefabs/spine/ui/cutin/"], 41),
    ("11_战斗中", ["prefabs/spine/mesh/skill/", "prefabs/spine/ui/skill/",
                 "prefabs/effect/", "configs/skillconfig/",
                 "preset/battlescene/", "dynamictextures/battleicon/",
                 "dynamictextures/skillicon/", "prefabs/ui/battle"], 42),
    ("05_立绘骨骼", ["prefabs/spine/"], 45),           # 其余 spine 归立绘

    # ---- 贴图 ----
    ("13_角色贴图", ["dynamictextures/heroicon/", "dynamictextures/herofavor/",
                  "dynamictextures/drawcard/", "dynamictextures/sandboxheroicon/",
                  "dynamictextures/addressbook/", "dynamictextures/referenceroom/",
                  "dynamicsingletextures/playerinformation/",
                  "dynamicsingletextures/herocd/",
                  "dynamicsingletextures/heroselectdisplay/",
                  "dynamicsingletextures/addressbook/"], 50),
    ("08_道具与普通贴图", ["dynamictextures/bag/", "prefabs/spine/mesh/equip/",
                     "prefabs/spine/ui/equip/", "shopitem",
                     "dynamictextures/monopoly/", "dynamicsingletextures/init/",
                     "dynamicsingletextures/loading/"], 55),
    ("09_界面UI", ["prefabs/ui/", "prefabs/uibuildin/", "prefabs/buildin/",
                 "dynamictextures/main/", "dynamictextures/shop/",
                 "dynamictextures/mail/", "dynamictextures/community/",
                 "dynamictextures/uichapterpage/", "dynamictextures/subscription/",
                 "dynamictextures/heroupgrade/", "dynamictextures/testbenefits/",
                 "dynamictextures/energy/", "dynamictextures/dialogue/",
                 "dynamicsingletextures/imagelocalization"], 60),

    # ---- 其他 ----
    ("11_战斗中", ["preset/"], 70),
    ("18_材质与着色器", ["dialogue/material/", "dialogue/shader/", "shadervariant",
                    "res/scenes"], 75),
]

# 分类目录展示名（编号与 CLASSIFY_RULES 严格对应）
CLASS_LABELS = {
    "01_语音": "角色语音（多语言 Audio/Lang）",
    "02_CG语音": "剧情 AVG 语音（含 H 场景）",
    "03_音效": "音效（SFX / UI / Master）",
    "04_背景图": "背景图（剧情背景 / 大地图 / 关卡）",
    "05_立绘骨骼": "角色立绘骨骼 Spine（Front/Back/AVG）",
    "06_CG骨骼": "CG 与 H 场景骨骼 / 动画",
    "07_CG图片": "CG 大图（DialogueImage / HPlay）",
    "08_道具与普通贴图": "道具图标与通用贴图",
    "09_界面UI": "界面 UI（预制体与贴图）",
    "10_敌人": "敌人 / 怪物（骨骼与图标）",
    "11_战斗中": "战斗相关（特效 / 技能 / 战斗场景）",
    "12_剧情文本": "剧情对话文本",
    "13_角色贴图": "角色相关贴图（头像 / 看板 / 相册）",
    "14_BGM音乐": "背景音乐 BGM",
    "15_配置表": "游戏配置表 JSON",
    "16_程序集DLL": ".NET 程序集",
    "17_图集底图": "SpriteAtlas 图集原图（供参考，可忽略）",
    "18_材质与着色器": "材质 / 着色器 / 场景",
    "99_其他": "未分类",
}


def clean_asset_name(name):
    """
    清洗资源对象名，提高与 manifest 路径的匹配率。
    Unity 图集 Sprite 常见后缀形式的干扰:
      "img_arrow2 3"          -> "img_arrow2"（尾部空格+序号）
      "Btn_Login 1x 956371211" -> "Btn_Login"（" 1x <hash>"）
      "Group 1x -509537251"    -> "Group"
    """
    s = str(name or "")
    # 去 " 1x <数字>" / " 2x <数字>" 形式
    s = re.sub(r"\s+\dx\s+-?\d+\s*$", "", s)
    # 去尾部 " <数字>"
    s = re.sub(r"\s+\d+\s*$", "", s)
    return s.strip()

DEFAULT_CLASS = "99_其他"


def classify_by_path(path):
    """按资源路径返回分类目录名"""
    if not path:
        return DEFAULT_CLASS
    low = path.lower().replace("\\", "/")
    for cls, keys, _pri in sorted(CLASSIFY_RULES, key=lambda x: x[2]):
        for k in keys:
            if k in low:
                return cls
    return DEFAULT_CLASS


# ============ 角色 ID 提取 ============
# 观察: 1xxxx=角色(Hero), 2xxxx=怪物(Monster), 3xxxx=其他/NPC
def extract_char_id(name):
    """
    从名称中提取角色/怪物 ID。
    本作 ID 规范: 5 位数字，首位 1=角色(Hero) / 2=怪物(Monster) / 3=其他。
    注意: 7 位数字(如 1000101)是贴图编号(相册/道具)，不是角色 ID，必须排除，
          否则会生成大量无效角色目录（已实测：宽松匹配会产生 600+ 个假角色）。
    """
    if not name:
        return None
    s = str(name)
    for m in re.finditer(r"(?<!\d)(\d{5})(?!\d)", s):
        v = m.group(1)
        if v[0] in "123":
            return v
    return None


def char_id_type(cid):
    if not cid:
        return "unknown"
    return {"1": "角色", "2": "怪物", "3": "其他"}.get(cid[0], "其他")


# ============ 工具 ============
def load_json(p, default=None):
    if not os.path.exists(p):
        return default
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def save_json(p, obj, indent=1):
    os.makedirs(os.path.dirname(p) or ".", exist_ok=True)
    with open(p, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=indent)


def sanitize_filename(name, maxlen=120):
    """Windows 安全文件名"""
    s = re.sub(r'[<>:"|?*\x00-\x1f/\\]', "_", str(name))
    s = s.strip().rstrip(".")
    if len(s) > maxlen:
        s = s[:maxlen]
    return s or "unnamed"
