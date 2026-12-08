#!/usr/bin/env python3
"""content.json -> index.html

문구는 content.json 그대로 쓴다. **x** -> <strong>x</strong>.
레이아웃용 줄바꿈(nowrap 묶음) 외에는 글자를 바꾸지 않는다.
실행: python3 tools/sync_content.py
"""
import html
import json
import math
import re
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
C = json.loads((ROOT / "content.json").read_text(encoding="utf-8"))


def esc(s):
    return html.escape(str(s), quote=True)


def rich(s):
    """escape + **bold** -> <strong>"""
    out = esc(s)
    return re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", out)


def plain(s):
    return re.sub(r"\*\*(.+?)\*\*", r"\1", str(s))


def img_size(src):
    p = ROOT / src
    if p.exists():
        with Image.open(p) as im:
            return im.size
    return (1600, 1000)


# v4 손그림 동그라미 (블루 마커 한 획, 시작과 끝이 살짝 어긋남)
HAND_SVG = ('<svg class="hand-c" viewBox="0 0 200 100" preserveAspectRatio="none" aria-hidden="true" focusable="false">'
            '<path d="M112 9C62 4 14 20 9 49c-5 31 46 45 98 43 50-2 88-17 86-44C191 22 150 6 96 12c-22 3-38 8-50 15"/></svg>')

X_SVG = '<svg class="xmark" viewBox="0 0 12 12" aria-hidden="true" focusable="false"><path d="M2 2L10 10M10 2L2 10"/></svg>'


# ---------------------------------------------------------------- figure
def figure_html(fig, big, face="num", circle=False):
    value = fig["value"]
    parts = value.split(" · ")
    stack = big and len(parts) > 1 and len(value) > 12
    # 숫자 챕터의 긴 수치: 묶음마다 한 행으로 쌓는다. 가운뎃점은 글자로만 남기고 화면에서는 숨김
    if stack:
        ch = max(len(g) for g in parts) + 1
        val = '<span class="fsep"> · </span>'.join(f'<span class="fig-row">{esc(g)}</span>' for g in parts)
    else:
        ch = len(value)
        val = f'<span class="nw">{esc(value)}</span>'
    # 고정폭 서체의 소수점·쉼표 여백을 줄임 (글자는 그대로)
    val = re.sub(r"(?<=\d)([.,])(?=\d)", r'<span class="fp">\1</span>', val)
    unit = fig.get("unit", "")
    unit_html = ""
    if unit:
        is_mono = re.fullmatch(r"[A-Za-z%]+", unit) is not None
        cls = "fig-u num" if is_mono else "fig-u"
        unit_html = f'<span class="{cls}">{esc(unit)}</span>'
        ch += len(unit) * (0.5 if is_mono else 0.9) + 0.6
    if circle:  # v4 손 흔적 1겹(Project Proposal): 사이트 전체에서 Ch9 수치 하나에만
        val = f'<span class="hand">{val}{HAND_SVG}</span>'
    return (
        f'<div class="fig{" fig--stack" if stack else ""}" style="--ch:{ch:.1f}">'
        f'<p class="fig-v {face}">{val}{unit_html}</p>'
        f'<p class="fig-sub">{esc(fig["sub"])}</p>'
        f"</div>"
    )


# ---------------------------------------------------------------- visuals
def vis_chart_bars(v, unit):
    mx = max(d[1] for d in v["data"])
    bars = []
    for i, (k, val) in enumerate(v["data"]):
        est = " is-est" if not k.isdigit() else ""
        bars.append(
            f'<li class="bar{est}" style="--v:{val/mx:.4f};--i:{i}">'
            f'<span class="bar-plot"><span class="bar-fill"></span>'
            f'<span class="bar-val num">{val}</span></span>'
            f'<span class="bar-key num">{esc(k)}</span></li>'
        )
    return (
        f'<div class="bars" role="img" aria-label="{esc(v["alt"])}">'
        f'<p class="vis-unit num" aria-hidden="true">{esc(unit)}</p>'
        f'<ol class="bars-list" aria-hidden="true">{"".join(bars)}</ol></div>'
    )


def vis_positioning_map(v):
    pts = []
    for i, p in enumerate(v["points"]):
        cls = "pt"
        if p.get("self"):
            cls += " is-self"
        if p["x"] > 0.7:
            cls += " lab-l"
        pts.append(
            f'<span class="{cls}" style="--x:{p["x"]};--y:{p["y"]};--i:{i}">'
            f'<i></i><b>{esc(p["label"])}</b></span>'
        )
    ax = v["axes"]
    return (
        f'<div class="pmap" role="img" aria-label="{esc(v["alt"])}">'
        f'<div class="pmap-plot" aria-hidden="true">'
        f'<span class="ax ax-x"></span><span class="ax ax-y"></span>'
        f'<span class="axl axl-top">{esc(ax["y"][1])}</span>'
        f'<span class="axl axl-bot">{esc(ax["y"][0])}</span>'
        f'{"".join(pts)}</div>'
        f'<p class="axl-row" aria-hidden="true"><span>← {esc(ax["x"][0])}</span><span>{esc(ax["x"][1])} →</span></p>'
        f'<p class="vis-note num" aria-hidden="true">{esc(v["note"])}</p></div>'
    )


def vis_etymology(v):
    b = v["branches"]
    return (
        f'<div class="etym" role="img" aria-label="{esc(v["alt"])}">'
        '<svg viewBox="0 0 520 330" aria-hidden="true" focusable="false">'
        f'<text class="etym-root" x="8" y="176">{esc(v["root"])}</text>'
        '<path class="etym-ln" pathLength="1" d="M122 165 C 190 165, 200 62, 268 62"/>'
        '<path class="etym-ln" pathLength="1" d="M122 165 L 268 165"/>'
        '<path class="etym-ln is-main" pathLength="1" d="M122 165 C 190 165, 200 268, 268 268"/>'
        f'<text class="etym-br" x="284" y="69">{esc(b[0])}</text>'
        f'<text class="etym-br" x="284" y="172">{esc(b[1])}</text>'
        f'<text class="etym-wm" x="284" y="282">{esc(b[2])}</text>'
        "</svg></div>"
    )


GROUP_CLS = ["g1", "g2", "g3", "g4", "g5"]


def vis_range_grid(v, lineup=None):
    cells = []
    k = 0
    legend = []
    gi_of = {}
    for gi, (name, cnt) in enumerate(v["groups"]):
        gi_of[name] = gi
        legend.append(f'<li><i class="sw {GROUP_CLS[gi]}"></i>{esc(name)} {cnt}</li>')
        for _ in range(cnt):
            cells.append(f'<li class="cell {GROUP_CLS[gi]}" style="--i:{k}"></li>')
            k += 1
    ss = v["total"] - v["fw"]
    for _ in range(ss):
        cells.append('<li class="cell ss"></li>')
    grid = f'<ol class="rgrid-cells" aria-hidden="true">{"".join(cells)}</ol>'
    if lineup:  # v4 (8강 아이템 구성): 범례 대신 라인업 5줄 = 구분 · 수치 · 아이템
        rows = "".join(
            f'<li><p class="lu-g num"><i class="sw {GROUP_CLS[gi_of.get(r["g"], 0)]}"></i>{esc(r["g"])}</p>'
            f'<p class="lu-s num">{esc(r["s"])}</p><p class="lu-i">{esc(r["items"])}</p></li>'
            for r in lineup
        )
        return (
            f'<div class="rgrid rgrid--lu" role="img" aria-label="{esc(v["alt"])}">{grid}'
            f'<div class="lu"><p class="lu-k num" aria-hidden="true">F/W {v["fw"]} · S/S {ss} · {v["total"]} STYLES</p>'
            f'<ol class="lu-rows">{rows}</ol></div></div>'
        )
    return (
        f'<div class="rgrid" role="img" aria-label="{esc(v["alt"])}">{grid}'
        f'<div class="rgrid-legend num" aria-hidden="true">'
        f'<p class="rgrid-k">F/W {v["fw"]}</p><ul>{"".join(legend)}</ul>'
        f'<p class="rgrid-k">S/S {ss}</p><ul><li><i class="sw ss"></i>{v["total"]} STYLES</li></ul>'
        f"</div></div>"
    )


def vis_environment(env, v, unit):
    """v4 Ch1 (2강 외적 환경): 6영역 표가 주인공. 시장 규모 막대는 표 위 작은 띠로만"""
    mx = max(d[1] for d in v["data"])
    bars = "".join(
        f'<li style="--v:{val / mx:.4f}"><span class="mb-v num">{val}</span><i></i><span class="mb-k num">{esc(k)}</span></li>'
        for k, val in v["data"]
    )
    types = []
    for r in env["rows"]:
        if r["type"] not in types:
            types.append(r["type"])
    dot = lambda t: "is-fill" if t == types[0] else "is-ring"
    rows = "".join(
        f'<li class="env-r"><p class="env-a">{esc(r["area"])}</p><p class="env-f num">{esc(r["figure"])}</p>'
        f'<p class="env-t">{esc(r["fact"])}</p><p class="env-d {dot(r["type"])}"><i aria-hidden="true"></i><span class="sr">{esc(r["type"])}</span></p></li>'
        for r in env["rows"]
    )
    legend = "".join(f'<span><i class="env-dot {dot(t)}"></i>{esc(t)}</span>' for t in types)
    return (
        f'<div class="env">'
        f'<div class="mbars sr" role="img" aria-label="{esc(v["alt"])}"><p class="mb-u num" aria-hidden="true">{esc(unit)}</p>'
        f'<ol aria-hidden="true">{bars}</ol></div>'
        f'<div class="env-head"><p class="env-k num">{esc(env["label"])}</p><p class="env-lg" aria-hidden="true">{legend}</p></div>'
        f'<ol class="env-rows">{rows}</ol>'
        f'<p class="env-note">{esc(env["note"])}</p>'
        f'</div>'
    )


def kfmt(n):
    return f"{n // 1000:,}K" if n % 1000 == 0 else f"{n:,}"


def vis_ladder(pr):
    """v4 08.2 (9강 품목별 가격대): 품목 6행 × 0~350K. 엔트리·메인·프리미엄 3점과 그 사이 선, 축 밖은 화살표"""
    AX = 350_000
    rows = []
    for r in pr["rows"]:
        p = [x for x in r["p"]]
        inside = [x for x in p if x is not None and x <= AX]
        out = [x for x in p if x is not None and x > AX]
        plot = ""
        if inside:
            lo, hi = min(inside), max(inside)
            plot += f'<span class="ld-line" style="--a:{lo / AX:.4f};--b:{hi / AX:.4f}"></span>'
            for j, x in enumerate(p):
                if x is None or x > AX:
                    continue
                role = "lo" if x == lo else ("hi" if x == hi else "mid")
                plot += f'<span class="ld-pt is-{role}" style="--x:{x / AX:.4f}"><b class="num">{kfmt(x)}</b></span>'
        for x in out:
            plot += f'<span class="ld-out"><svg viewBox="0 0 40 12" aria-hidden="true" focusable="false"><path d="M0 6H37M31 1l6 5-6 5"/></svg><b class="num">{won(x)}</b></span>'
        rows.append(
            f'<li class="ld-r{" is-out" if out else ""}"><p class="ld-item">{esc(r["item"])} <span class="ld-code num">{esc(r["code"])}</span></p>'
            f'<div class="ld-ax">{plot}</div></li>'
        )
    ticks = "".join(f'<span style="--x:{x / AX:.4f}">{kfmt(x) if x else "0"}</span>' for x in range(0, AX + 1, 50_000))
    return (
        f'<div class="ladder"><ol class="ld-rows">{"".join(rows)}</ol>'
        f'<p class="ld-scale num" aria-hidden="true">{ticks}</p></div>'
    )


def won(n):
    return f"{n:,}"


def vis_price_map(v, coat_label, note=""):
    MAX = 1_300_000
    rows = []
    shapes = {"a": "pd-a", "b": "pd-b", "c": "pd-c"}
    for r in v["rows"]:
        dots = []
        for key in ("a", "b", "c"):
            if r.get(key):
                dots.append(f'<span class="pd {shapes[key]}" style="--x:{r[key]/MAX:.4f}"></span>')
        dots.append(
            f'<span class="pd pd-texo" style="--x:{r["texo"]/MAX:.4f}"><b class="num">{won(r["texo"])}</b></span>'
        )
        rows.append(
            f'<li class="prow"><p class="prow-item">{esc(r["item"])}</p>'
            f'<div class="paxis">{"".join(dots)}</div></li>'
        )
    rows.append(
        f'<li class="prow is-coat"><p class="prow-item">{esc(coat_label)}</p>'
        f'<div class="paxis"><span class="pd pd-coat" style="--x:{1290000/MAX:.4f}">'
        f'<b class="num">₩1,290,000</b></span></div></li>'
    )
    lg = v["legend"]
    legend = (
        '<li><i class="pd pd-texo"></i>TEXO</li>'
        f'<li><i class="pd pd-a"></i>{esc(lg["a"])}</li>'
        f'<li><i class="pd pd-b"></i>{esc(lg["b"])}</li>'
        f'<li><i class="pd pd-c"></i>{esc(lg["c"])}</li>'
    )
    scale = "".join(
        f'<span style="--x:{x/MAX:.4f}">{lab}</span>'
        for x, lab in [(0, "0"), (500_000, "500K"), (1_000_000, "1M")]
    )
    return (
        f'<div class="price" role="img" aria-label="{esc(v["alt"])}">'
        f'<ul class="plegend num" aria-hidden="true">{legend}</ul>'
        f'<ol class="prows" aria-hidden="true">{"".join(rows)}</ol>'
        f'<p class="pscale num" aria-hidden="true">{scale}</p>'
        f'<p class="pformula num">{esc(v["formula"])}</p>'
        + (f'<p class="pnote num">{esc(note)}</p>' if note else "")
        + "</div>"
    )


def vis_photo(v, n, title, lazy=True, link=False, overlay=""):
    w, h = img_size(v["src"])
    img = (
        f'<img src="{esc(v["src"])}" alt="{esc(v["alt"])}" width="{w}" height="{h}" '
        f'loading="lazy" decoding="async">'
    )
    if overlay:  # v3.1 Ch4: 사진 위에 밑단 접기 레이어를 얹음
        img = f'<div class="hem-stage">{img}{overlay}</div>'
    if link:
        img = f'<a class="photo-link" href="{esc(v["src"])}" target="_blank" rel="noopener" aria-label="작업지시서 원본 크기로 보기">{img}</a>'
    ratio = ""
    if v["type"] == "photo+ratio":
        segs = "".join(
            f'<span class="rseg{" is-acc" if c.upper() == "#3D5AFE" else ""}" style="--w:{p};--c:{c}"></span>' for c, p, _ in v["ratio"]
        )
        labs = "".join(
            f'<span style="--w:{p}"><b>{esc(lab)}</b> {p}</span>' for c, p, lab in v["ratio"]
        )
        ratio = (
            f'<div class="ratio" aria-hidden="true"><div class="ratio-bar">{segs}</div>'
            f'<p class="ratio-lab num">{labs}</p></div>'
        )
    cap = f'<figcaption class="num">FIG.{n:02d} {esc(title)}</figcaption>'
    return f'<figure class="photo">{img}{ratio}{cap}</figure>'


# ---------------------------------------------------------------- v2 안티그리드 배정 (docs/PLAN-v2.md 3절)
# 패널 폭(× 화면 폭): 인트로·글랜스 1.0, 브리지 0.7, 챕터는 아래 표
WIDTH = {1: 1.0, 2: 1.0, 3: 1.0, 4: 1.0, 5: 1.0, 6: 1.0, 7: 1.0, 8: 1.0, 9: 1.0}  # 2026-12-08 메인: 1.3 패널이 정지 중 HUD 밑·화면 밖으로 흘러 전부 1.0 (규칙 D2·B3)
# (v3.1: Ch4는 1.0. 1.3 패널은 정지 중에도 흘러서, 밑단이 접히는 동안 사진이 화면 끝·세로 HUD 자리에 걸렸음)
# (v2 메인 검수: 0.7 패널은 정지 중 오른쪽 30%가 빈 면으로 보여 브리지·Ch3 모두 1.0으로 되돌림)
# 비주얼 타일 면: 숫자 챕터 중 1·7만 인디고, Ch5는 RAW ECRU(원단 이면), 나머지는 ECRU TINT
TONE = {1: "indigo", 7: "indigo", 5: "ecru"}
# 타일 시작 높이 계단: 12 / 20 / 8 vh 순환
TT = [12, 20, 8]
# 사진 블리드: 타일 위 또는 아래를 뚫고 나감, 사진 챕터마다 번갈아
BLEED = {4: "bottom", 6: "bottom", 9: "bottom"}  # v4: 패널당 이탈 1곳. 사진은 타일 아래로만 뚫고 나감(위는 헤드라인 바닥선 = 타일 상단), Ch5는 왼쪽 블리드가 이탈


def qhtml(q):
    """헤드라인은 쉼표 뒤(의미 단위)에서만 줄바꿈 (rules C3). 쉼표 단위를 inline-block으로 묶음, 글자는 그대로"""
    parts = q.split(", ")
    if len(parts) == 1:
        return esc(q)
    if len(parts) > 2:  # 2026-12-08 메인: 쉼표 3개 이상이면 마지막 쉼표에서만 끊어 2줄 유지
        parts = [", ".join(parts[:-1]), parts[-1]]
    return " ".join(f'<span class="qseg">{esc(x)}{"," if i < len(parts) - 1 else ""}</span>' for i, x in enumerate(parts))


def segs(t):
    """문장을 쉼표 뒤에서만 끊기게: 쉼표 단위를 inline-block으로 묶음(강조 **x** 유지)"""
    parts = t.split(", ")
    if len(parts) == 1:
        return rich(t)
    return " ".join(f'<span class="qseg">{rich(x)}{"," if i < len(parts) - 1 else ""}</span>' for i, x in enumerate(parts))


def wattr(k):
    return f"{k:.1f}"


# ---------------------------------------------------------------- v3.1 Ch4 밑단 접기 (docs/PLAN-v3.md 2-1, 사진이 주인공)
# 실제 사진(ch4-selvedge-x, 1264×848) 위에 레이어를 얹어 "펴진 밑단 → 접힌 밑단"을 만든다. 좌표는 모두 사진 px.
#   cover : 접힌 커프(에크루) 자리를 덮는 인디고 면. 같은 사진의 다리 부분을 확대해 가져오고(주름선 위의 점을 중심으로 확대해
#           주름이 이어짐), 위쪽 경계는 마스크로 흐리게 섞음
#   bg    : 커프가 다리보다 왼쪽으로 불룩한 부분을 사진 배경으로 덮어 다리 윤곽을 곧게 함
#   flap  : 접히는 밑단. 앞면 = 인디고 겉(커프 아래로 펴진 부분), 뒷면 = 사진의 커프 그대로(셀비지와 블루 X).
#           커프 아래 가장자리를 축으로 0 → 180deg 돌면 뒷면이 사진의 커프 자리에 정확히 겹친다
#   음영 그라디언트와 마스크는 이 한 곳에서만 쓰고, 값은 #hem의 인라인 변수로 넣는다(style.css에는 그라디언트·rgba 없음)
HEM_W, HEM_H = 1264, 848
HEM_SIL = [  # 커프 윤곽 (시계 방향)
    (305, 211), (340, 212), (400, 227), (455, 244), (560, 273), (650, 298), (680, 312), (725, 342), (800, 377),
    (900, 432), (990, 495), (1012, 540), (1017, 560), (1005, 590), (980, 635), (940, 720), (900, 765), (880, 770),
    (840, 750), (790, 720), (740, 685), (640, 640), (540, 605), (440, 575), (340, 530), (265, 490), (215, 460),
    (180, 430), (170, 405), (190, 380), (240, 325), (280, 255),
]
HEM_EXT = [(346, 192), (396, 124), (520, 150), (650, 190), (750, 230), (850, 280), (940, 335), (1076, 452), (1036, 506), (1020, 540)]  # cover 위쪽 연장(다리 위)
HEM_BG = [(296, 184), (349, 184), (340, 208), (190, 448), (184, 458), (146, 458), (150, 400), (180, 368), (230, 314), (270, 246)]
HEM_AXIS = ((570, 629), 24.5)   # 접는 축: 커프 아래 가장자리 위의 점, 기울기(deg)
HEM_DEPTH, HEM_UP = 270, 60     # 펴진 밑단 길이, 축 위로 겹치는 폭(마스크로 흐림)


def _hem_offset(poly, d):
    out, n = [], len(poly)
    for i in range(n):
        (x0, y0), (x1, y1), (x2, y2) = poly[i - 1], poly[i], poly[(i + 1) % n]

        def nrm(ax, ay, bx, by):
            dx, dy = bx - ax, by - ay
            ln = math.hypot(dx, dy) or 1
            return dy / ln, -dx / ln

        n1, n2 = nrm(x0, y0, x1, y1), nrm(x1, y1, x2, y2)
        mx, my = n1[0] + n2[0], n1[1] + n2[1]
        ln = math.hypot(mx, my) or 1
        out.append((x1 + d * mx / ln, y1 + d * my / ln))
    return out


def _hem_poly(poly):
    return "polygon(" + ",".join(f"{x / HEM_W * 100:.2f}% {y / HEM_H * 100:.2f}%" for x, y in poly) + ")"


def _hem_grad(a, b, d0, d1):
    """직선 a→b의 아래쪽으로 가는 linear-gradient 각도, 직선에서 d0·d1 px 떨어진 곳의 정지점(%)"""
    dx, dy = b[0] - a[0], b[1] - a[1]
    ln = math.hypot(dx, dy)
    m = (-dy / ln, dx / ln)
    g = math.atan2(m[0], -m[1])
    gl = abs(HEM_W * math.sin(g)) + abs(HEM_H * math.cos(g))

    def pos(d):
        px, py = a[0] + d * m[0], a[1] + d * m[1]
        return ((px - HEM_W / 2) * m[0] + (py - HEM_H / 2) * m[1]) / gl * 100 + 50

    return f"{math.degrees(g) % 360:.2f}deg", f"{pos(d0):.2f}%", f"{pos(d1):.2f}%"


def _hem_tex(pivot, s):
    """사진을 pivot 중심으로 s배 확대해 다리 원단을 가져오는 transform"""
    return f"translate({pivot[0] * (1 - s) / HEM_W * 100:.2f}%,{pivot[1] * (1 - s) / HEM_H * 100:.2f}%) scale({s})"


def hem_html():
    (hx, hy), deg = HEM_AXIS
    ang = math.radians(deg)
    e = (math.cos(ang), math.sin(ang))
    nv = (-e[1], e[0])

    def axis(x):
        return (x, hy + (x - hx) * e[1] / e[0])

    f1, f2 = axis(190), axis(896)
    front = [
        (224, 398),
        (f2[0] - HEM_UP * nv[0], f2[1] - HEM_UP * nv[1]),
        (f2[0] + HEM_DEPTH * nv[0], f2[1] + HEM_DEPTH * nv[1]),
        (f1[0] + HEM_DEPTH * nv[0] - 18, f1[1] + HEM_DEPTH * nv[1] - 2),
        f1,
    ]
    cov = _hem_offset(HEM_SIL, 5)
    cover = cov[:1] + HEM_EXT + cov[HEM_SIL.index((1017, 560)):]
    g1 = _hem_grad((305, 211), (640, 300), -94, -40)     # 커프 위 가장자리 왼쪽 구간
    g2 = _hem_grad((725, 342), (1012, 540), -94, -40)    # 오른쪽 구간
    gf = _hem_grad(axis(0), axis(1000), -50, -5)         # 접는 축
    dark = "rgba(10,16,30,{})"
    var = {
        "ox": f"{hx / HEM_W * 100:.2f}%", "oy": f"{hy / HEM_H * 100:.2f}%", "ex": f"{e[0]:.4f}", "ey": f"{e[1]:.4f}",
        "m-cover": f"linear-gradient({g1[0]},transparent {g1[1]},#000 {g1[2]}),linear-gradient({g2[0]},transparent {g2[1]},#000 {g2[2]})",
        "m-front": f"linear-gradient({gf[0]},transparent {gf[1]},#000 {gf[2]})",
        "sh-cover": f"linear-gradient({gf[0]},{dark.format(0)} 35%,{dark.format('.7')})",
        "sh-front": f"linear-gradient({gf[0]},{dark.format('.5')},{dark.format(0)} 60%)",
        "sh-back": f"linear-gradient({gf[0]},{dark.format('.15')},{dark.format('.6')})",
        "sh-cast": dark.format(1),
    }
    style = ";".join(f"--{k}:{val}" for k, val in var.items())
    stitch = (
        f"left:{(front[3][0] - 20 * nv[0]) / HEM_W * 100:.2f}%;top:{(front[3][1] - 20 * nv[1]) / HEM_H * 100:.2f}%;"
        f"width:{(f2[0] - f1[0]) / e[0] / HEM_W * 100:.2f}%;transform:rotate({deg}deg)"
    )
    fp, cp, bp, pp = _hem_poly(front), _hem_poly(cover), _hem_poly(_hem_offset(HEM_SIL, -1.5)), _hem_poly(HEM_BG)
    return (
        f'<div class="hem" id="hem" tabindex="0" role="button" aria-pressed="false" '
        f'aria-label="밑단 접기. 접으면 안쪽 셀비지 라인과 블루 X가 보인다" style="{style}">'
        f'<span class="hem-cast" aria-hidden="true"><i style="clip-path:{fp}"></i></span>'
        f'<span class="hem-under" aria-hidden="true">'
        f'<span class="hem-cover" style="clip-path:{cp}"><i style="transform:{_hem_tex((1098, -233), 1.6)}"></i><em></em></span>'
        f'<span class="hem-bg" style="clip-path:{pp}"><i style="transform:translate({80 / HEM_W * 100:.2f}%,{-20 / HEM_H * 100:.2f}%)"></i></span>'
        f'</span>'
        f'<span class="hem-flap" aria-hidden="true">'
        f'<span class="hem-face hem-front" style="clip-path:{fp}"><i style="transform:{_hem_tex((1460, -805), 1.5)}"></i><em></em><u style="{stitch}"></u></span>'
        f'<span class="hem-face hem-back" style="clip-path:{bp}"><i></i><em></em></span>'
        f'</span>'
        f'</div>'
    )


# ---------------------------------------------------------------- v4 메타 띠 · 섹션 번호 · 탭 (study-3, LUMI·RUE)
# 모든 패널 같은 좌표: 상단 띠 3칸(브랜드 · 단계 · 시즌), 하단 띠 3칸(이름 · 수업 · LOT) + 우하단 블루 탭, 좌하단 섹션 번호.
# 글자는 전부 content.json에서 가져온다(시즌은 meta.season, 없으면 챕터 수치 설명에서 AW27-28 같은 시즌 코드를 찾음)
def _season():
    if C["meta"].get("season"):
        return C["meta"]["season"]
    for c in C["chapters"]:
        m = re.search(r"\b[SAFW]{2}\d{2}-\d{2}\b", c.get("figure", {}).get("sub", "") if not c.get("bridge") else "")
        if m:
            return m.group(0)
    return C["meta"]["term"]


SEASON = _season()
COURSE = C["meta"]["course"].split(" · ")[0]
_AS = C["ending"]["assignments"]
LOTS = f'LOT {_AS[0]["lot"]}–{_AS[-1]["lot"]}' 
PROC = C["intro"]["process"]


def step_label(step):
    return f"{PROC.index(step) + 1:02d} {step}" if step in PROC else step


def bands(mid, lot, top=True, bottom=True):
    t = (f'<p class="band band-top overlap-ok"><span class="b1">{esc(C["intro"]["wordmark"])}</span>'
         f'<span class="b2">{esc(mid)}</span><span class="b3 num">{esc(SEASON)}</span></p>') if top else ""
    b = (f'<p class="band band-bot overlap-ok"><span class="b1">{esc(C["meta"]["author"])}</span>'
         f'<span class="b2">{esc(COURSE)}</span><span class="b3 num">{esc(lot)}<i class="tab" aria-hidden="true"></i></span></p>') if bottom else ""
    return t + b


def sec(num, label):
    return f'<p class="sec"><span class="sec-n num">{esc(num)}</span> {esc(label)}</p>'


# 한 화면 블루 2곳 이하(study-3 규칙): 우하단 탭 + 패널마다 신호 1곳. fig = 수치, data = 비주얼 안의 점·선·손그림, strong = 답의 강조
SIG = {1: "fig", 2: "data", 3: "strong", 4: "strong", 5: "strong", 6: "data", 7: "fig", 8: "data", 9: "data"}


def dtype_html(fig):
    """v4 Ch2 데이터를 타이포로(RUE Demographics): 수치 설명을 묶음마다 큰 수치 + 작은 라벨 한 줄로.
    글자 순서는 content.json 그대로(가운뎃점은 글자로 남기고 화면에서 숨김), 수치는 CSS로 앞에 놓음"""
    parts = fig["sub"].split(" · ")
    rows = []
    for k, part in enumerate(parts):
        sep = '<span class="fsep"> · </span>' if k else ""
        m = re.match(r"(.*\S)\s+([\d.,]+%)$", part)
        if k == 0:
            rows.append(f'<p class="dt-r"><span class="dt-v num">{esc(fig["value"])}</span><span class="dt-k">{esc(part)}</span></p>')
        elif m:
            rows.append(f'<p class="dt-r">{sep}<span class="dt-k">{esc(m.group(1))}</span> <span class="dt-v num">{esc(m.group(2))}</span></p>')
        else:
            rows.append(f'<p class="dt-r">{sep}<span class="dt-k">{esc(part)}</span></p>')
    return f'<div class="fig fig--dtype">{"".join(rows)}</div>'


# ---------------------------------------------------------------- panels
def chapter(c, coat_label):
    n = c["n"]
    v = c["visual"]
    t = v["type"]
    big = c["kind"] in ("number", "map")
    split = t in ("chart-bars", "positioning-map", "etymology", "range-grid", "price-map")
    layout = "split" if split else "photo"
    if n == 5:
        layout = "wide"
    if t == "chart-bars":
        vis = vis_environment(c["environment"], v, c["figure"]["unit"]) if c.get("environment") else vis_chart_bars(v, c["figure"]["unit"])
    elif t == "positioning-map":
        vis = vis_positioning_map(v)
    elif t == "etymology":
        vis = vis_etymology(v)
    elif t == "range-grid":
        vis = vis_range_grid(v, c.get("lineup"))
    elif t == "price-map":
        vis = vis_price_map(v, coat_label, c.get("note", ""))
    else:
        vis = vis_photo(v, n, c["title"], link=(n == 9), overlay=hem_html() if n == 4 else "")
    w = WIDTH.get(n, 1.0)
    tone = TONE.get(n, "tile")
    tone_r = "paper" if layout == "wide" else tone  # 화면 오른쪽 가운데(과정 HUD 자리)의 면
    bleed = BLEED.get(n, "")
    bleed_cls = f" bleed-{bleed}" if bleed else ""
    size = "fig--big" if big else "fig--small"
    fig = dtype_html(c["figure"]) if c["kind"] == "map" else figure_html(c["figure"], big, circle=(n == 9))
    bi = ""
    if c.get("bi_parts"):  # v4 Ch4 (3강 BI 구성요소 6칸)
        bi = '<ul class="bi">' + "".join(
            f'<li><span class="bi-k">{esc(x["name"])}</span><span class="bi-v">{esc(x["v"])}</span></li>' for x in c["bi_parts"]
        ) + "</ul>"
    # 글 블록 3개(헤드라인 · 수치 · 답 묶음): 답 · 구성요소 · 강의/출처는 한 열
    txt = (
        f"{fig}\n"
        f"  <div class=\"body\"><p class=\"ans\">{rich(c['answer'])}</p>{bi}\n"
        f"  <div class=\"meta\"><p><span class=\"meta-k\">LECTURE</span> {esc(c['lecture'])}</p>"
        + (f"<p class=\"lens\" id=\"lens-{n}\">{esc(c['lens'])}</p>" if c.get("lens") else "")
        + f"<p><span class=\"meta-k\">SOURCE</span> {esc(c['source'])}</p></div></div>"
    )
    if layout == "wide":
        txt = f'<div class="txt">\n  {txt}\n  </div>'
    return f"""
<article class="panel ch ch--{layout} {size}{bleed_cls}" id="ch-{n}" data-beat data-chapter="{n}" data-sig="{SIG.get(n, 'strong')}" data-w="{wattr(w)}" data-tone="{tone}" data-step="{esc(c['step'])}" data-lot="{esc(c['lot'])}" data-l="paper" data-r="{tone_r}" style="--ql:{len(c['question'].split(', '))}" aria-labelledby="q-{n}">
  {bands(step_label(c['step']), c['lot'])}
  <h2 class="q" id="q-{n}">{qhtml(c['question'])}</h2>
  {txt}
  <div class="vis vis--{t.replace('+', '-')}{' vis--hem' if n == 4 else ''}{' vis--env' if c.get('environment') else ''} overlap-ok">{vis}</div>
  {sec(f"{n:02d}.1", c['title'])}
</article>"""


def sub_beat(c):
    """v4 새 비트 08.2: Ch8 뒤, 같은 LOT. price_range 사다리"""
    pr = c["price_range"]
    title = pr.get("title") or pr["label"].split(" · ")[0]
    n = c["n"]
    return f"""
<article class="panel ch ch--split ch--ladder fig--small" id="ch-{n}-2" data-beat data-sub="{n}.2" data-sig="data" data-w="1.0" data-tone="tile" data-step="{esc(c['step'])}" data-lot="{esc(c['lot'])}" data-l="paper" data-r="tile" style="--ql:{len(title.split(', '))}" aria-labelledby="q-{n}-2">
  {bands(step_label(c['step']), c['lot'])}
  <h2 class="q" id="q-{n}-2">{qhtml(title)}</h2>
  <div class="body"><p class="ans">{rich(pr['note'])}</p></div>
  <div class="vis vis--ladder overlap-ok">{vis_ladder(pr)}</div>
  {sec(f"{n:02d}.2", pr['label'])}
</article>"""


def bridge(b, step, lot):
    return f"""
<aside class="panel bridge" data-beat data-w="1.0" data-step="{esc(step)}" data-lot="{esc(lot)}" data-l="ecru" data-r="ecru" aria-label="연결">
  {bands(step_label(step), lot)}
  <p class="bridge-t">{segs(b['text'])}</p>
</aside>"""


# v3.2 인트로 원단 롤(45R 인디고 백서의 두루마리, study-2 §1A·§4). 장식이라 aria-hidden.
# 세로로 선 데님 볼트: 인디고 트윌 + 원통 음영 + 위아래 에크루 셀비지(블루 X) + 양 끝 어두운 지관 캡.
# 스크롤로 풀리면 트윌이 옆으로 흐르고(회전), 볼트 폭이 1→0.55, 바닥 셀비지 쪽으로 평평한 원단 띠가 왼쪽으로 나온다.
# 움직임은 main.js(introRoll)가 transform만 바꾼다. 롤 모드·폭 1100px 이상에서만 보인다(style.css).
BOLT_W, BOLT_H = 200, 500


def _bolt_x(cy, ths):
    """앞쪽 호(셀비지 띠) 위 θ 위치마다 작은 X"""
    out = []
    for th in ths:
        a = math.radians(th)
        x, y = 100 - 90 * math.cos(a), cy + 14 * math.sin(a)
        k = 2.6
        out.append(f'M{x - k:.1f} {y - k:.1f}L{x + k:.1f} {y + k:.1f}M{x + k:.1f} {y - k:.1f}L{x - k:.1f} {y + k:.1f}')
    return "".join(out)


def bolt_html():
    tw = ('<pattern id="{id}" patternUnits="userSpaceOnUse" width="4" height="8">'
          '<path d="M0 8L4 0M-1 2L1 -2M3 10L5 6" stroke="#5F7FA8" stroke-width="1.5" stroke-opacity=".6"/>'
          '<path d="M1.6 8L5.6 0M-2.4 8L1.6 0" stroke="#1F2F4A" stroke-width=".7" stroke-opacity=".45"/></pattern>')
    rings = "".join(f'<ellipse cx="100" cy="34" rx="{r}" ry="{r * 14 / 90:.2f}"/>' for r in (80, 70, 60, 50, 40, 31))
    body = "M10 34V470A90 14 0 0 0 190 470V34Z"
    return f"""  <div class="bolt" aria-hidden="true">
    <div class="bolt-strip"><div class="bolt-strip-in"><svg focusable="false"><defs>{tw.format(id="tw-s")}</defs>
      <rect width="100%" height="100%" fill="#2E4A7A"/><rect width="100%" height="100%" fill="url(#tw-s)"/>
      <rect width="100%" height="1" fill="#A9BCD4" fill-opacity=".35"/></svg><i></i></div></div>
    <div class="bolt-roll"><svg class="bolt-body" viewBox="0 0 {BOLT_W} {BOLT_H}" focusable="false">
      <defs>{tw.format(id="tw-b")}
        <clipPath id="bolt-clip"><path d="{body}"/></clipPath>
        <linearGradient id="bolt-shade" x1="10" x2="190" y1="0" y2="0" gradientUnits="userSpaceOnUse">
          <stop offset="0" stop-color="#1F2F4A" stop-opacity=".8"/><stop offset=".26" stop-color="#1F2F4A" stop-opacity=".12"/>
          <stop offset=".4" stop-color="#A9BCD4" stop-opacity=".26"/><stop offset=".56" stop-color="#1F2F4A" stop-opacity="0"/>
          <stop offset="1" stop-color="#1F2F4A" stop-opacity=".85"/></linearGradient>
      </defs>
      <g clip-path="url(#bolt-clip)">
        <rect x="10" y="20" width="180" height="480" fill="#2E4A7A"/>
        <g class="bolt-tex"><rect x="10" y="20" width="660" height="480" fill="url(#tw-b)"/></g>
        <path d="M10 53A90 14 0 0 0 190 53M10 455A90 14 0 0 0 190 455" fill="none" stroke="#EDE4D3" stroke-width="8"/>
        <path d="{_bolt_x(53, (40, 72, 104, 136))}{_bolt_x(455, (56, 88, 120))}" fill="none" stroke="#3D5AFE" stroke-width="1.3"/>
        <rect x="10" y="20" width="180" height="480" fill="url(#bolt-shade)"/>
      </g>
      <g class="bolt-label"><rect x="74" y="190" width="52" height="128" fill="#EDE4D3"/>
        <rect x="78" y="194" width="44" height="120" fill="none" stroke="#1F2F4A" stroke-width=".6" stroke-dasharray="2 2"/>
        <text x="100" y="222" text-anchor="middle" font-family="Syncopate,sans-serif" font-weight="700" font-size="11" fill="#1F2F4A">TEXO</text>
        <text x="100" y="250" text-anchor="middle" font-family="Pretendard Variable,Pretendard,sans-serif" font-weight="500" font-size="7" fill="#1F2F4A">LOT X-001</text>
        <text x="100" y="262" text-anchor="middle" font-family="Pretendard Variable,Pretendard,sans-serif" font-weight="500" font-size="7" fill="#1F2F4A">13.5OZ</text>
        <text x="100" y="274" text-anchor="middle" font-family="Pretendard Variable,Pretendard,sans-serif" font-weight="500" font-size="7" fill="#1F2F4A">SELVEDGE</text>
        <path d="M94 290l12 12M106 290l-12 12" stroke="#3D5AFE" stroke-width="2"/></g>
      <ellipse cx="100" cy="34" rx="90" ry="14" fill="#2E4A7A" stroke="#A9BCD4" stroke-width="1" stroke-opacity=".8"/>
      <g fill="none" stroke="#A9BCD4" stroke-width=".7" stroke-opacity=".5">{rings}</g>
      <ellipse cx="100" cy="34" rx="22" ry="3.6" fill="#EDE4D3"/>
      <ellipse cx="100" cy="34.6" rx="16" ry="2.6" fill="#1F2F4A"/>
    </svg></div>
  </div>"""


def intro(i, m):
    steps = []
    target = {"정보": 1, "STP": 2, "BI": 3, "시즌 맵": 5, "상품구성": 7, "가격": 8, "생산": 9}
    for k, s in enumerate(i["process"], 1):
        steps.append(
            f'<li><a href="#ch-{target.get(s, 1)}"><span class="num">{k:02d}</span>{esc(s)}</a></li>'
        )
    return f"""
<header class="panel intro" id="top" data-beat data-w="1.0" data-lot="" data-l="indigo" data-r="indigo">
  <p class="intro-by band band-top"><span class="b1 nw">{esc(m['author'])}</span><span class="fsep"> · </span><span class="b2 nw">{esc(m['course'])}</span><span class="fsep"> · </span><span class="b3 nw num">{esc(m['term'])}</span></p>
  <h1 class="intro-q">{esc(i['question'])}</h1>
  <div class="intro-mark">
    <p class="wordmark" aria-label="{esc(i['wordmark'])}">{esc(i['wordmark'])}</p>
    <p class="intro-sub num">{esc(i['sub'])}</p>
    <p class="intro-line">{esc(i['line'])}</p>
  </div>
  <nav class="intro-proc" aria-label="과정">
    <ol>{''.join(steps)}</ol>
    <p class="intro-hint num" aria-hidden="true">{esc(i['hint'])}</p>
  </nav>
{bolt_html()}
</header>"""


# 지표 → 근거 챕터 (메인 검수 지시)
KPI_CH = {"10억": 7, "25": 7, "7,440": 7, "80.8%": 8}


def glance(g):
    steps = {c["n"]: c["step"] for c in C["chapters"] if not c.get("bridge")}
    kpis = []
    for k in g["kpis"]:
        val = re.sub(r"(?<=\d)([.,])(?=\d)", r'<span class="fp">\1</span>', esc(k["value"]))
        n = KPI_CH[k["value"]]
        kpis.append(
            f'<li class="kpi"><a class="kpi-a" href="#ch-{n}">'
            f'<span class="kpi-l num">{esc(k["label"])}</span>'
            f'<span class="kpi-v num">{val}</span>'
            f'<span class="kpi-src num">→ {n:02d} {esc(steps[n])}</span></a></li>'
        )
    return f"""
<section class="panel glance" id="glance" data-beat data-w="1.0" data-lot="" data-l="paper" data-r="paper" aria-labelledby="gl-role">
  {bands('00 ' + g['label'], LOTS)}
  <h2 class="gl-role" id="gl-role">{esc(g['role'])}</h2>
  <div class="gl-scope"><p>{esc(g['scope'])}</p>{f'<p class="gl-cat">{esc(C["meta"]["category"])}</p>' if C["meta"].get("category") else ''}</div>
  <ul class="gl-kpis">{''.join(kpis)}</ul>
</section>"""


def finale(f):
    fw, fh = img_size(f["front"]["src"])
    bw, bh = img_size(f["back"]["src"])
    return f"""
<section class="finale" id="finale" data-lot="LOT S-001" data-step="생산" aria-label="대표상품 데님 초어 코트">
  <div class="fin-stage">
    <div class="fin-zoom" aria-hidden="true"><span class="fin-zoom-x">{X_SVG}</span></div>
    <div class="fin-coat">
      <img class="fin-img fin-front" src="{esc(f['front']['src'])}" alt="{esc(f['front']['alt'])}" width="{fw}" height="{fh}" loading="lazy" decoding="async">
      <img class="fin-img fin-back" src="{esc(f['back']['src'])}" alt="{esc(f['back']['alt'])}" width="{bw}" height="{bh}" loading="lazy" decoding="async">
    </div>
    <p class="fin-cap num">{esc(f['caption'])}</p>
  </div>
</section>"""


def md_map(ms):
    cells = []
    for i, st in enumerate(ms["steps"], 1):
        if st.get("lot"):
            first = st["ch"][0]
            chs = " · ".join(f"{x:02d}" for x in st["ch"])
            cells.append(
                f'<li class="mds-cell is-on"><a href="#ch-{first}" aria-label="{esc(st["name"])}, LOT {esc(st["lot"])}, 챕터 {chs}로 이동">'
                f'<span class="mds-n num">{i:02d}</span><span class="mds-name">{esc(st["name"])}</span>'
                f'<span class="mds-lot num">LOT {esc(st["lot"])} → {chs}</span></a></li>'
            )
        else:
            cells.append(
                f'<li class="mds-cell is-off"><span class="mds-n num">{i:02d}</span><span class="mds-name">{esc(st["name"])}</span>'
                '<span class="mds-lot num">다음 단계</span></li>'
            )
    return f"""
  <div class="mds">
    <p class="mds-k num">{esc(ms['label'])}</p>
    <ol class="mds-cells">{''.join(cells)}</ol>
    <p class="mds-note">{esc(ms['note'])}</p>
  </div>"""


def works(e):
    """v4 엔딩 썸네일 줄(WORK EXAMPLES): 산출물 5장 + 아래 LOT · 과제명. 이미지·글자는 챕터와 피날레에서 가져옴"""
    names = {a["lot"]: a["name"] for a in e["assignments"]}
    items = []
    for c in C["chapters"]:
        if c.get("bridge") or not c["visual"]["type"].startswith("photo"):
            continue
        lot = c["lot"].replace("LOT ", "")
        items.append((c["visual"], c["lot"], names.get(lot, c["title"])))
    fin = C["finale"]
    m = re.search(r"LOT [A-Z]-?\d+", fin["caption"])
    ch9 = [c for c in C["chapters"] if not c.get("bridge") and c["n"] == 9][0]
    items.append((fin["front"], m.group(0) if m else ch9["lot"], ch9["title"]))
    lis = []
    for v, lot, name in items:
        w, h = img_size(v["src"])
        lis.append(
            f'<li><div class="wk-img"><img src="{esc(v["src"])}" alt="{esc(v["alt"])}" width="{w}" height="{h}" loading="lazy"></div>'
            f'<p class="wk-lot num">{esc(lot)}</p><p class="wk-name">{esc(name)}</p></li>'
        )
    return f'\n  <ol class="works">{"".join(lis)}</ol>'


def ending(e, m):
    asg = "".join(
        f'<li><span class="num">LOT {esc(a["lot"])}</span>{esc(a["name"])}</li>' for a in e["assignments"]
    )
    src = "".join(f"<li>{esc(s)}</li>" for s in e["sources"])
    return f"""
<footer class="ending" id="ending" data-l="indigo" data-r="indigo">
  <p class="end-slogan">{esc(e['slogan'])}</p>
  <p class="end-en num">{esc(m['slogan_en'])}</p>{works(e)}{md_map(e['md_system']) if e.get('md_system') else ''}
  <div class="end-grid">
    <div class="end-who">
      <p class="end-name">{esc(m['author'])}</p>
      <p>{esc(m['school'])}</p>
      <p>{esc(m['course'])}</p>
      <p class="num">{esc(m['term'])}</p>
    </div>
    <div class="end-list">
      <ol>{asg}</ol>
      <p class="end-note">{esc(e['lot_note'])}</p>
    </div>
    <div class="end-pdf">
      <p class="num end-k">PDF</p>
      <p><a href="{esc(e['pdf'])}" download>{esc(e['pdf'])}</a></p>
    </div>
  </div>
  <ol class="end-src num">{src}</ol>
</footer>"""


def build():
    m = C["meta"]
    chs = C["chapters"]
    coat_label = "데님 초어 코트"  # content.json ch9 figure.sub 앞부분
    assert coat_label in chs[-1]["figure"]["sub"]
    panels = [intro(C["intro"], m), glance(C["glance"])]
    prev_step = prev_lot = ""
    for c in chs:
        if c.get("bridge"):
            panels.append(bridge(c, prev_step, prev_lot))  # 브리지는 앞 챕터 단계에 머묾
        else:
            panels.append(chapter(c, coat_label))
            prev_step, prev_lot = c["step"], c["lot"]
            if c.get("price_range"):
                panels.append(sub_beat(c))  # v4 08.2
    beats = len(panels)
    marks = "".join(f'<span class="sv-x" data-x="{c["n"]}">{X_SVG}</span>' for c in chs if not c.get("bridge"))
    desc = C["intro"]["line"]
    doc = f"""<!DOCTYPE html>
<html lang="ko">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(m['title'])}</title>
<meta name="description" content="{esc(desc)}">
<meta name="theme-color" content="#1F2F4A">
<meta property="og:type" content="website">
<meta property="og:title" content="{esc(m['title'])}">
<meta property="og:description" content="{esc(desc)}">
<meta property="og:image" content="https://juwangoh.github.io/texo-portfolio/assets/img/og.jpg">
<meta property="og:url" content="https://juwangoh.github.io/texo-portfolio/">
<meta property="og:locale" content="ko_KR">
<meta name="twitter:card" content="summary_large_image">
<link rel="preconnect" href="https://cdn.jsdelivr.net" crossorigin>
<link rel="preload" href="assets/fonts/Syncopate-700-latin.woff2" as="font" type="font/woff2" crossorigin>
<link rel="stylesheet" href="https://cdn.jsdelivr.net/gh/orioncactus/pretendard@v1.3.9/dist/web/variable/pretendardvariable-dynamic-subset.min.css">
<link rel="stylesheet" href="assets/css/style.css">
<script>document.documentElement.classList.add('js')</script>
</head>
<body>
<a class="skip" href="#ch-1">본문으로</a>
<div class="hud" id="hud" data-l="indigo" data-r="indigo" aria-hidden="true">
  <p class="hud-lot num" id="hud-lot"></p>
  <ol class="hud-proc num" id="hud-proc">{''.join(f'<li data-step="{esc(st)}">{esc(st)}</li>' for st in C['intro']['process'])}</ol>
  <p class="hud-count num">{X_SVG}<span id="hud-n">00</span> / {len(chs) - 1:02d}</p>
</div>
<button class="lens-btn num" id="lens-btn" type="button" aria-pressed="false" aria-controls="main" title="강의 렌즈 (L)">LENS</button>
<p class="lens-hint num" id="lens-hint" aria-hidden="true">L · 강의 렌즈</p>
<div class="selvedge" id="selvedge" aria-hidden="true">
  <span class="sv-rule"></span><span class="sv-rule"></span>
  <span class="sv-prog" id="sv-prog"></span>
  <span class="sv-marks">{marks}</span>
</div>
<main id="main">
<section class="roll" id="roll" style="--beats:{beats}">
  <div class="stage">
    <div class="track" id="track">{''.join(panels)}
    </div>
  </div>
</section>
{finale(C['finale'])}
</main>
{ending(C['ending'], m)}
<script src="assets/js/main.js" defer></script>
</body>
</html>
"""
    (ROOT / "index.html").write_text(doc, encoding="utf-8")
    print(f"index.html written, beats={beats}, {len(doc)/1024:.1f} KB")


if __name__ == "__main__":
    build()
