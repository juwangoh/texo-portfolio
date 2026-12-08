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

    build_v5(front)

    # PDF 인쇄용 JPEG (크롬이 WebP를 무손실로 넣어 PDF가 커지는 것 방지). 사이트에서는 안 씀.
    PR = OUT / "print"
    PR.mkdir(exist_ok=True)
    for wp in sorted(OUT.glob("*.webp")) + sorted((OUT / "boards").glob("*-t.webp")) + [OUT / "boards" / "w13_worksheet_full.webp"]:
        if wp.name.startswith("hero-bg-") and "1000" not in wp.name:
            continue
        im = Image.open(wp)
        im.thumbnail((1800, 1800) if "worksheet_full" in wp.name else (1400, 1400), Image.LANCZOS)
        if im.mode == "RGBA":
            bg = Image.new("RGB", im.size, (0xED, 0xE4, 0xD3))
            bg.paste(im, (0, 0), im)
            im = bg
        dst = PR / wp.relative_to(OUT).with_suffix(".jpg")
        dst.parent.mkdir(exist_ok=True)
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


# v5 (docs/PLAN-v5.md 1절 3·6·7)
BOARDS = ["w3_market", "w4_cover", "w4_brand_name", "w4_signature_x", "w5_season_theme", "w5_image_board",
          "w5_color_board", "w5_material_board", "w12_range_plan", "w12_lineup", "w12_assortment",
          "w12_price_range", "w12_style_pricing", "w12_competitor", "w13_product_intro", "w13_worksheet_full",
          "w13_revisions"]
THISTLE = (870, 430, 1190, 830)  # coat_front.png(1635) 안 가슴 엉겅퀴 레이저 워싱


def on_white(im):
    if im.mode in ("RGBA", "LA", "P"):
        im = im.convert("RGBA")
        bg = Image.new("RGB", im.size, (255, 255, 255))
        bg.paste(im, (0, 0), im)
        return bg
    return im.convert("RGB")


def cover(im, W, H, py=.5):
    s = max(W / im.width, H / im.height)
    im = im.resize((round(im.width * s), round(im.height * s)), Image.LANCZOS)
    x = (im.width - W) // 2
    y = round((im.height - H) * py)
    return im.crop((x, y, x + W, y + H))


def duotone(im, dark=(0x1F, 0x2F, 0x4A), light=(0x3D, 0x5A, 0xFE)):
    g = im.convert("L").point(lambda v: min(255, int(((v / 255) ** 1.6) * 255 * 1.08)))
    return Image.merge("RGB", [g.point(lambda v, a=a, b=b: round(a + (b - a) * v / 255)) for a, b in zip(dark, light)])


def build_v5(front):
    # 인트로 배경: 원본 1606px라 2400은 만들지 않음(업스케일 무의미)
    hero = Image.open(SRC / "hero_bg.png").convert("RGB")
    for w in (1600, 1000):
        save(fit(hero, w), f"hero-bg-{w}.webp", q=78)
    # 레이저 비트 엉겅퀴 크롭 + 코트 앞판 webp 안에서의 위치(레이저 → Ch9 연결용)
    src = Image.open(SRC / "coat_front.png")
    save(src.crop(THISTLE), "laser-thistle.webp", keep_alpha=True, q=82)
    keyed = key_white_background(src)
    # key_white_background는 bbox(pad 24)로 자른다: 같은 bbox를 다시 계산해 좌표를 옮긴다
    rgb = src.convert("RGB"); w, h = rgb.size
    r, g, b = rgb.split()
    m = ImageChops.darker(ImageChops.darker(r, g), b).point(lambda v: 255 if v >= 255 - 18 else 0)
    for xy in [(0, 0), (w - 1, 0), (0, h - 1), (w - 1, h - 1)]:
        if m.getpixel(xy) == 255:
            ImageDraw.floodfill(m, xy, 128)
    alpha = m.point(lambda v: 0 if v == 128 else 255).filter(ImageFilter.MinFilter(3)).filter(ImageFilter.GaussianBlur(1.0))
    l, t, rr, bb = alpha.point(lambda v: 255 if v > 8 else 0).getbbox()
    ox, oy = max(0, l - 24), max(0, t - 24)
    kw, kh = keyed.size
    box = [(THISTLE[0] - ox) / kw, (THISTLE[1] - oy) / kh, (THISTLE[2] - ox) / kw, (THISTLE[3] - oy) / kh]
    print("thistle box in coat-front.webp:", [round(x, 4) for x in box])
    # v5 §7 막 표지: 무드 이미지를 인디고 → 루미너스 블루 듀오톤으로 (밝은 곳 = 블루 면, 어두운 곳 = 인디고)
    for name, srcp, pos in (("act-2", SRC / "mood" / "a73416e8-3243-425a-bd5e-e095303f2773.png", .5),
                            ("act-3", SRC / "coat_front.png", .42),
                            # v6 03 상품 기획 막 표지: 자카드 셀비지 원단 스와치 근접(큰 글자 뒤에서 조용한 결)
                            ("act-4", SRC / "mood" / "8ea145be-c630-44a1-aa8a-e5ff0ed74f31.png", .62)):
        save(duotone(cover(on_white(Image.open(srcp)), 1600, 1000, pos)), f"{name}.webp", q=74)
    # Figma 원본 장표: 라이트박스 2000px + 썸네일 480px
    bd = OUT / "boards"
    bd.mkdir(exist_ok=True)
    for name in BOARDS:
        im = on_white(Image.open(SRC / f"{name}.png"))
        big = fit(im, 2000)
        big.save(bd / f"{name}.webp", "WEBP", quality=80, method=6)
        th = fit(im, 480)
        th.save(bd / f"{name}-t.webp", "WEBP", quality=74, method=6)
        print(f"boards/{name:20s} {big.size[0]}x{big.size[1]} {(bd / f'{name}.webp').stat().st_size/1024:.0f} KB · t {(bd / f'{name}-t.webp').stat().st_size/1024:.0f} KB")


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


def build_ws2x():
    """v5.1 09.2 읽기용 생산지시서: src-assets/w13_worksheet_2x.png(3176×4490) → 2200px webp(화면 1100 CSS px × 2배 밀도)
    + 인쇄 전용 한 쪽 JPG(1600px). 원본 PNG는 배포 경로에 넣지 않는다"""
    src = ROOT / "src-assets" / "w13_worksheet_2x.png"
    if not src.exists():
        return
    im = on_white(Image.open(src))
    w = 2200
    out = ROOT / "assets" / "img" / "ws-read.webp"
    im.resize((w, round(im.height * w / im.width)), Image.LANCZOS).save(out, "WEBP", quality=80, method=6)
    pr = ROOT / "assets" / "img" / "print" / "ws-read.jpg"
    pr.parent.mkdir(parents=True, exist_ok=True)
    im.resize((1600, round(im.height * 1600 / im.width)), Image.LANCZOS).save(pr, "JPEG", quality=82, optimize=True, progressive=True)
    print(f"{out.name} {out.stat().st_size/1024:.0f} KB · {pr.name} {pr.stat().st_size/1024:.0f} KB")


if __name__ == "__main__":
    import sys
    if sys.argv[1:] == ["ws"]:
        build_ws2x()
    elif sys.argv[1:] == ["act4"]:
        save(duotone(cover(on_white(Image.open(SRC / "mood" / "8ea145be-c630-44a1-aa8a-e5ff0ed74f31.png")), 1600, 1000, .62)), "act-4.webp", q=74)
        im = Image.open(OUT / "act-4.webp").convert("RGB"); (OUT / "print").mkdir(exist_ok=True)
        im.save(OUT / "print" / "act-4.jpg", "JPEG", quality=80, optimize=True)
    else:
        main()
        build_ws2x()
