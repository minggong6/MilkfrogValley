"""Fetch byte-for-byte originals and prepare transparent 2D character textures."""
from concurrent.futures import ThreadPoolExecutor
from io import BytesIO
from pathlib import Path
import hashlib
import json
import re

try:
    from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageOps
except ImportError:
    Image = None

ROOT = Path(__file__).resolve().parents[1]
SOURCES = json.loads((ROOT / "data/character_sources.json").read_text(encoding="utf8"))
SIZE = 68
PORTRAIT = 128
# "B" pixel style for world sprites: a 34-row grid doubled with nearest-neighbour
# scaling, a small palette and a one-grid-cell outline. Dialogue portraits keep
# the smooth originals so players can recognise every speaker.
PIXEL_COLORS = 24
PIXEL_OUTLINE = (54, 37, 30)
PIXEL_SPRITE_SIZE = SIZE // 2
TITLE_PIXEL_HEIGHT = 108
TITLE_PIXEL_SCALE = 2
TITLE_ACTORS = ("naiwa", "naifen")
TITLE_FACINGS = ("down", "up", "right", "left")


def raw_image(data, url):
    """Validate the original. Without Pillow, keep bytes for later processing."""
    pin = re.search(r"/([a-f0-9]{64})/", url)
    if pin and hashlib.sha256(data).hexdigest() != pin[1]:
        raise ValueError("原图散列与网址不符")
    if (len(data) < 20 or data[:4] != b"RIFF" or data[8:12] != b"WEBP"
            or data[12:16] not in (b"VP8 ", b"VP8L", b"VP8X")
            or int.from_bytes(data[4:8], "little") + 8 != len(data)):
        raise ValueError("无效或不完整的 WebP 原图")
    if Image is None:
        return data
    with Image.open(BytesIO(data)) as im:
        if im.format != "WEBP" or im.width * im.height > 12_000_000:
            raise ValueError("无效的 WebP 原图")
        im.load()
        return im.convert("RGBA")


def fetch_raw(key, output, force, fetch, put):
    url = SOURCES[key]
    if not url.startswith("https://naiwahub.com/"):
        raise ValueError("站外来源")
    raw = output / "raw" / (key + ".webp")
    if not force and raw.is_file():
        try:
            return raw_image(raw.read_bytes(), url)
        except (ValueError, OSError):
            pass
    data = fetch(url)
    im = raw_image(data, url)
    put(raw, data)
    return im


def gather(output, force, fetch, put):
    def one(key):
        try:
            return key, fetch_raw(key, output, force, fetch, put)
        except Exception as exc:
            print("角色下载失败", key, str(exc), SOURCES[key])
            return key, None
    with ThreadPoolExecutor(max_workers=4) as pool:
        return dict(pool.map(one, SOURCES))


def cutout(im, key="", tolerance=31):
    """Remove only the corner-connected background, preserving white bellies."""
    im = im.convert("RGBA")
    w, h = im.size
    a = im.getchannel("A")
    corners = ((0, 0), (w-1, 0), (0, h-1), (w-1, h-1))
    if a.getextrema()[0] == 255 or any(a.getpixel(p) > 240 for p in corners):
        rgb = im.convert("RGB")
        if key == "feidudu":
            # The poster is a scene with a blue sky, neutral snow, and a
            # distant red lighthouse. Only the warm foreground is connected.
            from PIL import ImageFilter
            red, _, blue = rgb.split()
            mask = ImageChops.subtract(red, blue).point(lambda v: 255 if v >= 20 else 0)
            mask.paste(0, (0, 0, w*24//100, h*36//100))
            mask = mask.filter(ImageFilter.MedianFilter(3))
            for p in corners:
                if mask.getpixel(p) == 0:
                    ImageDraw.floodfill(mask, p, 128, thresh=0)
            mask = mask.point(lambda v: 0 if v == 128 else 255)
            mask = mask.filter(ImageFilter.MinFilter(3)).filter(ImageFilter.GaussianBlur(.84))
            a = ImageChops.multiply(a, mask)
        else:
            # Build an L mask per representative corner to use max-channel
            # distance. Only fill from the matching corner, never the centre.
            for p in corners:
                if a.getpixel(p) == 0:
                    continue
                sample = rgb.getpixel(p)
                if min(sample) < 175 or max(sample) - min(sample) > 30:
                    continue
                diff = ImageChops.difference(rgb, Image.new("RGB", im.size, sample))
                r, g, b = diff.split()
                field = ImageChops.lighter(ImageChops.lighter(r, g), b)
                field = field.point(lambda v: 0 if v <= tolerance else 255)
                ImageDraw.floodfill(field, p, 128, thresh=0)
                a = ImageChops.multiply(a, field.point(lambda v: 0 if v == 128 else 255))
        im.putalpha(a)
    box = a.getbbox()
    if box is None:
        raise ValueError("去背后图像为空")
    return im.crop(box)


def square_portrait(img):
    # Centre the full silhouette, with a little safety margin for the UI frame.
    pic = ImageOps.contain(img, (PORTRAIT-4, PORTRAIT-4), Image.Resampling.LANCZOS)
    out = Image.new("RGBA", (PORTRAIT, PORTRAIT))
    out.alpha_composite(pic, ((PORTRAIT-pic.width)//2, (PORTRAIT-pic.height)//2))
    return out


def _quantize(im, colors):
    """Limit colours while keeping crisp, fully transparent or opaque pixels."""
    art = im.convert("RGB").quantize(
        colors=colors, method=Image.Quantize.MEDIANCUT,
        dither=Image.Dither.NONE).convert("RGBA")
    art.putalpha(im.getchannel("A"))
    return art


def _pixel_outline(art):
    """Draw a one-pixel dark outline around the silhouette."""
    solid = art.getchannel("A")
    border = ImageChops.subtract(solid.filter(ImageFilter.MaxFilter(3)), solid)
    line = Image.new("RGBA", art.size, PIXEL_OUTLINE + (0,))
    line.putalpha(border)
    canvas = Image.new("RGBA", art.size, (0, 0, 0, 0))
    canvas.alpha_composite(line)
    canvas.alpha_composite(art)
    return canvas


def _pixel_art(img, grid_height, scale):
    inner_height = grid_height - 2
    width = max(1, round(img.width * inner_height / img.height))
    base = img.resize((width, inner_height), Image.Resampling.BOX)
    base.putalpha(base.getchannel("A").point(lambda a: 255 if a >= 128 else 0))
    base = _quantize(base, PIXEL_COLORS)
    canvas = Image.new("RGBA", (width + 2, grid_height), (0, 0, 0, 0))
    canvas.alpha_composite(base, (1, 1))
    canvas = _pixel_outline(canvas)
    return canvas.resize((canvas.width * scale, canvas.height * scale),
                         Image.Resampling.NEAREST)


def pixel_sprite(img):
    """B-style sprite: 34-row grid (32 character rows + outline), 24 colours, 68 px output."""
    return _pixel_art(img, PIXEL_SPRITE_SIZE, 2)


def pixel_title(img):
    """Title-screen pixel art: 108-row grid, 24 colours, 2x nearest, 216 px output."""
    return _pixel_art(img, TITLE_PIXEL_HEIGHT, TITLE_PIXEL_SCALE)


def png(im, path, put, force):
    buf = BytesIO()
    im.save(buf, "PNG")
    data = buf.getvalue()
    if force or not path.is_file() or path.read_bytes() != data:
        put(path, data)


def process(output, force, fetch, put):
    originals = gather(output, force, fetch, put)
    failures = [key for key, im in originals.items() if im is None]
    if Image is None:
        print(f"角色原图已保存到 {output / 'raw'}。")
        print("未找到 Pillow，已跳过贴图制作。运行 python -m pip install -r requirements.txt "
              "后重新执行 python scripts/download_assets.py 即可处理已有原图。")
        return failures
    sources = {}
    for key, im in originals.items():
        if im is None:
            continue
        try:
            sources[key] = cutout(im, key)
        except ValueError as exc:
            print(key, exc)
            failures.append(key)
    # The exclusive avatar has its own original. The front view remains the
    # source of the world sprite. Left profiles are mirrors of right profiles.
    cheek = sources.pop("naiwa_portrait", None)
    if "naiwa_down" in sources:
        sources["naiwa"] = sources["naiwa_down"]
    if "naifen" in sources:
        sources["naifen_down"] = sources["naifen"]
    for actor in ("naiwa", "naifen"):
        if actor + "_right" in sources:
            sources[actor + "_left"] = ImageOps.mirror(sources[actor + "_right"])
    for key, im in sources.items():
        avatar = cheek if key == "naiwa" and cheek else im
        png(im, output / (key + ".png"), put, force)
        png(pixel_sprite(im), output / (key + "_sprite.png"), put, force)
        png(square_portrait(avatar), output / (key + "_portrait.png"), put, force)
    for actor in TITLE_ACTORS:
        for facing in TITLE_FACINGS:
            key = actor + "_" + facing
            if key in sources:
                png(pixel_title(sources[key]), output / "title" / (key + ".png"), put, force)
    print(f"角色贴图就绪  {len(sources)} 组  ·  68 px 像素精灵、128 × 128 清晰头像"
          f"和 {len(TITLE_ACTORS) * len(TITLE_FACINGS)} 张标题像素大立绘")
    return failures
