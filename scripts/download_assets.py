#!/usr/bin/env python3
"""Download with the standard library. Pillow enables full decoding and sprites."""

import argparse
import hashlib
import html
import http.client
import io
from pathlib import Path
import re
import stat
import tempfile
import urllib.request
import zipfile
import zlib

if __package__:
    from . import character_assets, family_memes
else:
    import character_assets, family_memes

ASSETS = Path(__file__).resolve().parents[1] / "assets"
SITE = "https://naiwahub.com"
UA = ("Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/132.0.0.0 Safari/537.36")
KIT = SITE + "/brand/character-asset-files/94a7cafec2a2096d991a775b6859f74b004542b68f9453f0376edc2eac5842f5/frog-creator-kit.zip"
SHEET = SITE + "/brand/character-asset-files/d23909bfa805c4628620ea363f6986c503cb1dafd805724b8323004fdda1d80a/sheet.png"
MEDIA = SITE + "/media/naiwa/"
# The two older detail pages use shorter names in their structured media URLs.
ALIASES = {"naiwa-53": "nw53", "naiwa-44": "nw44"}
# local stem -> (page ID, first-choice GIF if given, backup WebP if given, use)
MEMES = {
    "stare_to_laugh": ("dot-naiwa-0826", "dot-naiwa-0826-clean-3d8641454d2074d7-copy.gif", "", "凝视变大笑 · 抽中杂草"),
    "naifen_cry": ("dot-naiwa-1452", "dot-naiwa-1452-clean-efcbcdc8837bd4d2-copy.gif", "", "奶粉哭泣 · 余额不足"),
    "nailong_laugh": ("dot-naiwa-0325", "", "dot-naiwa-0325-view.webp", "捧腹大笑 · 发财种子"),
    "smash_alarm": ("dot-naiwa-0277", "", "dot-naiwa-0277-view.webp", "拍碎闹钟 · 睡觉过夜"),
    "salute_ready": ("naiwa-53", "", "", "奶蛙就位 · 购买种子"),
    "calm_down": ("naiwa-44", "", "", "冷静一下 · 连续撸狗"),
    "show_foot": ("dot-naiwa-0345", "", "dot-naiwa-0345-view.webp", "展示脚掌 · 番茄换攻略"),
    "naidan_sleep": ("dot-naiwa-2044", "", "dot-naiwa-2044-view.webp", "奶蛋眨眼 · 夜间叫醒"),
}
MEMES.update(family_memes.EXTRA_MEMES)
ERRORS = (OSError, ValueError, http.client.HTTPException, zipfile.BadZipFile, zlib.error)


def fetch(url, limit=32 * 1024 * 1024):
    request = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(request, timeout=25) as reply:
        data = reply.read(limit + 1)
        if len(data) > limit:
            raise ValueError("文件过大")
        if reply.headers.get("Content-Length") and len(data) != int(reply.headers["Content-Length"]):
            raise ValueError("下载不完整")
        return data


def put(path, data):
    """A failed or interrupted download never replaces a working file."""
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = tempfile.NamedTemporaryFile(dir=path.parent, delete=False)
    pending = Path(tmp.name)
    try:
        with tmp:
            tmp.write(data)
        pending.chmod(0o644)
        pending.replace(path)
    finally:
        pending.unlink(missing_ok=True)


def extract_kit(data, target, force):
    """Only unpack ordinary files below target. Check all names before writing."""
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        entries = z.infolist()
        if not entries or sum(e.file_size for e in entries) > 128 * 1024 * 1024:
            raise ValueError("资产包为空或超出解压限制")
        files = []
        for info in entries:
            parts = info.filename.rstrip("/").split("/")
            if (not all(parts) or ".." in parts or "\\" in info.filename or ":" in info.filename
                    or stat.S_ISLNK(info.external_attr >> 16)):
                raise ValueError("不安全的 ZIP 路径")
            path = target.joinpath(*parts)
            if target.is_symlink() or target.resolve() not in path.resolve().parents:
                raise ValueError("ZIP 路径超出目标目录")
            if not info.is_dir():
                files.append((info, path))
        for info, path in files:
            if (force or not path.is_file() or path.stat().st_size != info.file_size
                    or zlib.crc32(path.read_bytes()) != info.CRC):
                put(path, z.read(info))


def character(url, path, force):
    expected = url.split("/")[-2]
    data = path.read_bytes() if path.is_file() and not force else b""
    new = hashlib.sha256(data).hexdigest() != expected
    if new:
        data = fetch(url)
        if hashlib.sha256(data).hexdigest() != expected:
            raise ValueError("SHA-256 不匹配")
    if path.suffix == ".zip":
        extract_kit(data, path.with_suffix(""), force)
    if new:
        put(path, data)
    print("已下载" if new else "已跳过", path.relative_to(ASSETS))


def gif_frames(data):
    """Count image descriptors, skipping palettes and length-prefixed subblocks."""
    if data[:6] not in (b"GIF87a", b"GIF89a") or len(data) < 13:
        return 0

    def palette(flags):
        return (6 << (flags & 7)) if flags & 128 else 0

    pos = 13 + palette(data[10])
    count = 0
    while pos < len(data):
        tag = data[pos]
        if tag == 0x3B:
            return count
        if tag == 0x21:  # extension introducer and label
            pos += 2
        elif tag == 0x2C and pos + 10 < len(data):
            count += 1
            pos += 11 + palette(data[pos + 9])  # includes LZW code size
        else:
            return 0
        while pos < len(data) and data[pos]:
            pos += 1 + data[pos]
        pos += 1
    return 0


def webp_frames(data):
    if (data[:4] != b"RIFF" or data[8:12] != b"WEBP"
            or int.from_bytes(data[4:8], "little") + 8 != len(data)):
        return 0
    pos, count, animated = 12, 0, False
    while pos + 8 <= len(data):
        tag = data[pos:pos + 4]
        size = int.from_bytes(data[pos + 4:pos + 8], "little")
        if tag == b"ANIM":
            animated = True
        if tag == b"ANMF" and size > 16:
            count += 1
        pos += 8 + size + (size & 1)
    return count if animated and pos == len(data) else 0


def frame_count(data, suffix):
    count = gif_frames(data) if suffix == ".gif" else webp_frames(data)
    if count < 2:
        return count
    try:
        from PIL import Image, ImageSequence
    except ImportError:
        return count
    # Check cached files too. A complete container can hold damaged image data.
    try:
        with Image.open(io.BytesIO(data)) as im:
            if im.n_frames != count:
                return 0
            decoded = 0
            for frame in ImageSequence.Iterator(im):
                frame.load()
                decoded += 1
            return count if decoded == count else 0
    except (OSError, ValueError, EOFError, SyntaxError, Image.DecompressionBombError):
        return 0


def detail_page(slug):
    return SITE + "/zh/memes/" + slug


def media_urls(document, slug):
    # Ignore posters and media from recommendations. Normalize next.js escapes.
    document = html.unescape(document).replace("\\/", "/").replace("\\u002F", "/")
    ids = "|".join(map(re.escape, {slug, ALIASES.get(slug, slug)}))
    pattern = (r'(?<![\w/.])(?:https?://naiwahub\.com)?/media/naiwa/((?:' + ids
               + r')(?:-clean-[A-Za-z0-9_-]+)?-(?:copy\.gif|view\.webp))')
    return list(dict.fromkeys(MEDIA + found for found in re.findall(pattern, document)))


def candidates(slug, direct, fallback):
    if direct:
        yield MEDIA + direct
    try:
        urls = media_urls(fetch(detail_page(slug), 4 * 1024 * 1024).decode("utf-8", "replace"), slug)
    except ERRORS as exc:
        print(f"详情页访问失败 {detail_page(slug)}  {exc}")
        urls = []
    for url in urls:
        if url.endswith(".gif") and url != MEDIA + direct:
            yield url
    if fallback:
        yield MEDIA + fallback
    for url in urls:
        if url.endswith(".webp") and url != MEDIA + fallback:
            yield url
    # A client-rendered page may omit all media URLs. Try its known stem once.
    default = MEDIA + ALIASES.get(slug, slug) + "-view.webp"
    if not fallback and default not in urls:
        yield default


def manual(name, slug):
    print(detail_page(slug))
    print(f"手动打开详情页点击「保存干净版动图 · GIF」并重命名为 {name}.gif 放入 assets/memes/")


def meme(name, slug, direct, fallback, force):
    directory = ASSETS / "memes"
    if not force:
        for ext in (".gif", ".webp"):
            local = directory / (name + ext)
            if local.is_file() and frame_count(local.read_bytes(), ext) > 1:
                print("已跳过", local.name)
                return True
    for url in candidates(slug, direct, fallback):
        ext = Path(url).suffix
        try:
            data = fetch(url)
            count = frame_count(data, ext)
            if count < 2:
                raise ValueError("非动图或文件损坏")
            local = directory / (name + ext)
            put(local, data)
            print(f"已下载 {local.name}  ·  {count} 帧  ·  {url}")
            if ext == ".webp":
                print("已使用动态 WebP，可直接播放。以下为可选的 GIF 获取方式。")
                manual(name, slug)
            return True
        except ERRORS as exc:
            print(f"无法获取 {url}  {exc}")
    manual(name, slug)
    return False


def readme():
    lines = ["# 奶娃谷物语表情包", "",
             "在项目根目录执行 `python scripts/download_assets.py`。加 `--force` 重新下载。",
             "缺少 GIF 时自动播放同名动态 WebP。可从详情页保存干净版动图并按下表命名。",
             "", "| GIF 文件名 | 备用 WebP 文件名 | 用途 | 来源 |", "| --- | --- | --- | --- |"]
    for name, (slug, _, _, note) in MEMES.items():
        lines.append(f"| `{name}.gif` | `{name}.webp` | {note} | [{slug}]({detail_page(slug)}) |")
    path = ASSETS / "memes" / "README_ASSETS.md"
    data = ("\n".join(lines) + "\n").encode("utf-8")
    if not path.is_file() or path.read_bytes() != data:
        put(path, data)


def main():
    parser = argparse.ArgumentParser(description="下载奶蛙原图、角色包和动图，制作地图精灵和头像")
    parser.add_argument("--force", action="store_true", help="重新下载已有资产")
    args = parser.parse_args()
    readme()
    failed = character_assets.process(ASSETS / "characters", args.force, fetch, put)
    for url, path in ((KIT, "raw/frog-creator-kit.zip"), (SHEET, "characters/frog-turnaround.png")):
        try:
            character(url, ASSETS / path, args.force)
        except ERRORS as exc:
            print(f"角色资产失败 {url}  {exc}")
            failed.append(path)
    for name, (slug, direct, fallback, _) in MEMES.items():
        try:
            if meme(name, slug, direct, fallback, args.force):
                continue
        except ERRORS as exc:
            print(name, exc)
            manual(name, slug)
        failed.append(name)
    if failed:
        print("下次运行会重试", "、".join(failed))
        return 1
    print(f"下载检查完成  {len(character_assets.SOURCES)} 张原图、2 项角色素材、{len(MEMES)} 段动图")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
