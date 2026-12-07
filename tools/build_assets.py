#!/usr/bin/env python3
"""TEXO portfolio asset build. Re-runnable.

src-assets/*.png  ->  assets/img/*.webp  (PIL, WebP q=80)
Pretendard: fonttools 없으면 OTF Regular/Bold를 그대로 복사 (PLAN 3장 폴백).
"""
import shutil
from pathlib import Path
from PIL import Image, ImageChops, ImageDraw, ImageFilter

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "src-assets"
OUT = ROOT / "assets" / "img"
FONTS = ROOT / "assets" / "fonts"
Q = 80


def fit(im, long_side):
    w, h = im.size
    s = long_side / max(w, h)
    if s < 1:
        im = im.resize((round(w * s), round(h * s)), Image.LANCZOS)
    return im


def trim_white(im, thresh=245, pad=12):
    rgb = im.convert("RGB")
    bg = Image.new("RGB", rgb.size, (255, 255, 255))
    diff = ImageChops.difference(rgb, bg).convert("L").point(lambda v: 255 if v > 255 - thresh else 0)
    box = diff.getbbox()
    if not box:
        return im
    l, t, r, b = box
    return im.crop((max(0, l - pad), max(0, t - pad), min(im.width, r + pad), min(im.height, b + pad)))


def key_white_background(im, tol=18):
    """흰 배경을 모서리에서 flood fill 해 투명 처리. 옷 안쪽 흰 부분은 유지."""
    rgb = im.convert("RGB")
    w, h = rgb.size
    # near-white mask (255 = near white)
    r, g, b = rgb.split()
    m = ImageChops.darker(ImageChops.darker(r, g), b).point(lambda v: 255 if v >= 255 - tol else 0)
    # flood fill from corners on the mask with value 128 => background region
    for xy in [(0, 0), (w - 1, 0), (0, h - 1), (w - 1, h - 1)]:
        if m.getpixel(xy) == 255:
            ImageDraw.floodfill(m, xy, 128)
    alpha = m.point(lambda v: 0 if v == 128 else 255)
    alpha = alpha.filter(ImageFilter.MinFilter(3)).filter(ImageFilter.GaussianBlur(1.0))
    out = rgb.convert("RGBA")
    out.putalpha(alpha)
    bbox = alpha.point(lambda v: 255 if v > 8 else 0).getbbox()
    if bbox:
        l, t, rr, bb = bbox
        p = 24
        out = out.crop((max(0, l - p), max(0, t - p), min(w, rr + p), min(h, bb + p)))
    return out


def save(im, name, keep_alpha=False, q=None):
    if not keep_alpha:
        im = im.convert("RGB")
    path = OUT / name
    im.save(path, "WEBP", quality=q or Q, method=6)
    print(f"{name:24s} {im.size[0]}x{im.size[1]}  {path.stat().st_size/1024:.0f} KB")
    return im


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    mood = SRC / "mood"
    save(fit(Image.open(mood / "a73416e8-3243-425a-bd5e-e095303f2773.png"), 1400), "ch4-selvedge-x.webp")
    save(fit(Image.open(mood / "6a34bb72-cf4c-473c-9dc4-5d8a5ba91f5a.png"), 1600), "ch5-inside-out.webp")
    save(fit(Image.open(mood / "8ea145be-c630-44a1-aa8a-e5ff0ed74f31.png"), 1000), "ch6-swatch.webp", q=66)
    save(fit(trim_white(Image.open(SRC / "w13_worksheet.png")), 1800), "ch9-worksheet.webp")
    front = save(fit(key_white_background(Image.open(SRC / "coat_front.png")), 1200), "coat-front.webp", keep_alpha=True, q=74)
    save(fit(key_white_background(Image.open(SRC / "coat_back.png")), 1200), "coat-back.webp", keep_alpha=True, q=74)

    # PDF 인쇄용 JPEG (크롬이 WebP를 무손실로 넣어 PDF가 커지는 것 방지). 사이트에서는 안 씀.
    PR = OUT / "print"
    PR.mkdir(exist_ok=True)
    for wp in sorted(OUT.glob("*.webp")):
        im = Image.open(wp)
        im.thumbnail((1400, 1400), Image.LANCZOS)
        if im.mode == "RGBA":
            bg = Image.new("RGB", im.size, (0xED, 0xE4, 0xD3))
            bg.paste(im, (0, 0), im)
            im = bg
        dst = PR / (wp.stem + ".jpg")
        im.convert("RGB").save(dst, "JPEG", quality=80, optimize=True, progressive=True)
        print(f"print/{dst.name:22s} {dst.stat().st_size/1024:.0f} KB")

    # OG 1200x630: ecru ground + coat front. 텍스트 워드마크는 HTML/CSS 몫이라 이미지에는 넣지 않음.
    og = Image.new("RGB", (1200, 630), (0xED, 0xE4, 0xD3))
    c = front.copy()
    c.thumbnail((600, 600), Image.LANCZOS)
    og.paste(c, (1200 - c.width - 80, (630 - c.height) // 2), c)
    d = ImageDraw.Draw(og)
    d.rectangle((0, 600, 1200, 602), fill=(0xED, 0xE4, 0xD3))
    d.line((0, 606, 1200, 606), fill=(0x3D, 0x5A, 0xFE), width=3)
    og.save(OUT / "og.jpg", "JPEG", quality=82, optimize=True)
    print(f"{'og.jpg':24s} 1200x630  {(OUT/'og.jpg').stat().st_size/1024:.0f} KB")

    build_fonts()


def ks_x_1001_hangul():
    """KS X 1001 완성형 한글 2,350자 (EUC-KR 0xB0A1–0xC8FE)."""
    out = []
    for hi in range(0xB0, 0xC9):
        for lo in range(0xA1, 0xFF):
            try:
                out.append(bytes([hi, lo]).decode("euc-kr"))
            except UnicodeDecodeError:
                pass
    return "".join(out)


def build_fonts():
    """2026-12-08부터 Pretendard는 jsDelivr dynamic-subset CSS <link>로 로드한다(자체 호스팅 없음).
    아래 OTF 복사·서브셋 코드는 쓰지 않는다(기록용으로만 남김)."""
    print("fonts: Pretendard는 CDN dynamic-subset 사용, 자체 호스팅 생략")
    return
    FONTS.mkdir(parents=True, exist_ok=True)
    lib = Path.home() / "Library" / "Fonts"
    css_path = ROOT / "assets" / "css" / "style.css"
    try:
        from fontTools import subset  # noqa: F401
        have_ft = True
    except ImportError:
        have_ft = False
    if not have_ft:
        print("fontTools 없음 -> Pretendard OTF Regular/Bold 복사 (PLAN 3장 폴백)")
        for f in ["Pretendard-Regular.otf", "Pretendard-Bold.otf"]:
            src = lib / f
            if src.exists():
                shutil.copy2(src, FONTS / f)
                print(f"{f:24s} {src.stat().st_size/1024:.0f} KB")
            else:
                print("missing", src)
        return
    # --- 서브셋 경로 (이 환경에서는 미검증: fonttools 미설치) ---
    from fontTools import subset
    try:
        import brotli  # noqa: F401
        flavor, ext = "woff2", "woff2"
    except ImportError:
        flavor, ext = "woff", "woff"
    text = (ROOT / "index.html").read_text(encoding="utf-8")
    chars = set(ks_x_1001_hangul()) | set(chr(c) for c in range(0x20, 0x7F)) | set(text)
    chars |= set("·—–→←↓↑−×÷₩~…%")
    css = css_path.read_text(encoding="utf-8")
    for w in ["Regular", "Bold"]:
        src = lib / f"Pretendard-{w}.otf"
        dst = FONTS / f"Pretendard-{w}.subset.{ext}"
        opts = subset.Options()
        opts.flavor = flavor
        opts.layout_features = ["kern", "liga", "calt", "ccmp", "locl", "mark", "mkmk", "tnum"]
        opts.name_IDs = ["*"]
        font = subset.load_font(str(src), opts)
        sub = subset.Subsetter(opts)
        sub.populate(text="".join(sorted(chars)))
        sub.subset(font)
        subset.save_font(font, str(dst), opts)
        print(f"{dst.name:30s} {dst.stat().st_size/1024:.0f} KB")
        css = css.replace(f'url("../fonts/Pretendard-{w}.otf") format("opentype")',
                          f'url("../fonts/{dst.name}") format("{flavor}")')
        (FONTS / f"Pretendard-{w}.otf").unlink(missing_ok=True)
    css_path.write_text(css, encoding="utf-8")
    idx = ROOT / "index.html"
    idx.write_text(idx.read_text(encoding="utf-8").replace(
        'href="assets/fonts/Pretendard-Bold.otf" as="font" type="font/otf"',
        f'href="assets/fonts/Pretendard-Bold.subset.{ext}" as="font" type="font/{ext}"'), encoding="utf-8")


if __name__ == "__main__":
    main()
