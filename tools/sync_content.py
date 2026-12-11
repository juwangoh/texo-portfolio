#!/usr/bin/env python3
"""content.json -> index.html

문구는 content.json 그대로 쓴다. **x** -> <strong>x</strong>.
레이아웃용 줄바꿈(nowrap 묶음) 외에는 글자를 바꾸지 않는다.
실행: python3 tools/sync_content.py
"""
import hashlib
import html
import json
import math
import re
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parent.parent


def asset_ver(rel):
    """캐시 무효화: 파일 내용 해시 8자리를 ?v=로 붙여 새 배포 때 옛 CSS·JS가 섞이지 않게 한다."""
    return hashlib.sha1((ROOT / rel).read_bytes()).hexdigest()[:8]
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
    if lineup:  # v5 §7 큰 숫자 열 + §8b 연결 강조 (v4의 격자 + 라인업 5줄을 대체)
        return vis_lineup(v, lineup, ss)
    return (
        f'<div class="rgrid" role="img" aria-label="{esc(v["alt"])}">{grid}'
        f'<div class="rgrid-legend num" aria-hidden="true">'
        f'<p class="rgrid-k">F/W {v["fw"]}</p><ul>{"".join(legend)}</ul>'
        f'<p class="rgrid-k">S/S {ss}</p><ul><li><i class="sw ss"></i>{v["total"]} STYLES</li></ul>'
        f"</div></div>"
    )


def lu_stats(s):
    """6 STYLES · 2,090 PCS · 2.83억 → 큰 수 6 + 작은 단위. 글자 순서는 그대로(가운뎃점은 글자로 남기고 화면에서 숨김)"""
    parts = s.split(" · ")
    m = re.match(r"(\d+)(\s.+)$", parts[0])
    big = f'<span class="lu-n num">{esc(m.group(1))}</span><span class="lu-u num">{esc(m.group(2))}</span>' if m else esc(parts[0])
    rest = "".join(f'<span class="fsep"> · </span><span class="lu-s num">{esc(x)}</span>' for x in parts[1:])
    return big, rest


def vis_lineup(v, lineup, ss):
    ch7 = next(c for c in C["chapters"] if c.get("n") == 7)
    hl = ch7.get("lineup_hl", -1)
    cols, strip = [], ""
    for k, r in enumerate(lineup):
        big, rest = lu_stats(r["s"])
        codes = " ".join(r.get("codes", []))
        inner = (f'<span class="lu-g num">{esc(r["g"])}</span><span class="lu-b">{big}</span>'
                 f'<span class="lu-st">{rest}</span><span class="lu-i">{esc(r["items"])}</span>')
        btn = f'<button class="lu-c{" hl" if k == hl else ""}" type="button" aria-pressed="false" data-line="{esc(r["g"])}" data-codes="{esc(codes)}">{inner}</button>'
        if k == hl:
            strip = btn
        else:
            cols.append(btn)
    return (
        f'<div class="lu5" role="group" aria-label="{esc(v["alt"])}">'
        f'<p class="lu-k num">F/W {v["fw"]} · S/S {ss} · {v["total"]} STYLES</p>'
        f'<div class="lu-cols">{"".join(cols)}</div>{strip}</div>'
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
    hl = env.get("hl", -1)
    hd = env.get("head")
    head = (f'<thead><tr><th>{esc(hd[0])}</th><th class="n">{esc(hd[1])}</th><th>{esc(hd[2])}</th><th class="c">{esc(hd[3])}</th></tr></thead>') if hd else ""
    rows = "".join(
        f'<tr class="env-r{" hl" if k == hl else ""}"><td class="env-a">{esc(r["area"])}</td><td class="n env-f num">{esc(r["figure"])}</td>'
        f'<td class="env-t">{esc(r["fact"])}</td><td class="c env-d {dot(r["type"])}"><i aria-hidden="true"></i><span class="sr">{esc(r["type"])}</span></td></tr>'
        for k, r in enumerate(env["rows"])
    )
    legend = "".join(f'<span><i class="env-dot {dot(t)}"></i>{esc(t)}</span>' for t in types)
    return (
        f'<div class="env">'
        f'<div class="mbars sr" role="img" aria-label="{esc(v["alt"])}"><p class="mb-u num" aria-hidden="true">{esc(unit)}</p>'
        f'<ol aria-hidden="true">{bars}</ol></div>'
        f'<div class="env-head"><p class="env-k num">{esc(env["label"])}</p><p class="env-lg" aria-hidden="true">{legend}</p></div>'
        f'<table class="tb env-rows">{head}<tbody>{rows}</tbody></table>'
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
            f'<li class="ld-r{" is-out" if out else ""}" data-code="{esc(r["code"])}"><p class="ld-item">{esc(r["item"])} <span class="ld-code num">{esc(r["code"])}</span></p>'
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
    MAX = 1_300_000  # 경쟁사 최대 1,245,000(아워레가시 트러커)까지 들어가야 해서 유지
    COAT = next(c for c in C["chapters"] if c.get("n") == 8)["price_range"]["rows"][-1]["p"][2]  # content.json 단일 소스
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
        f'<div class="paxis"><span class="pd pd-coat" style="--x:{COAT/MAX:.4f}">'
        f'<b class="num">₩{COAT:,}</b></span></div></li>'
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


def vis_photo(v, n, title, lazy=True, link=False, overlay="", extra=""):
    w, h = img_size(v["src"])
    img = (
        f'<img src="{esc(v["src"])}" alt="{esc(v["alt"])}" width="{w}" height="{h}" '
        f'loading="lazy" decoding="async">'
    )
    if overlay:  # v3.1 Ch4: 사진 위에 밑단 접기 레이어를 얹음
        img = f'<div class="hem-stage" data-weave>{img}{overlay}</div>'  # v5 1-6 짜임 마스크 대상
    if link:
        img = f'<a class="photo-link" href="{esc(v["src"])}" target="_blank" rel="noopener" aria-label="작업지시서 원본 크기로 보기">{img}</a>'
    ratio = ""
    if v["type"] == "photo+ratio":  # v5 §7: 면적 비례 블록, 칸 왼쪽 위에 이름 (MAIN 왼쪽 65 · 오른쪽 열 SUB 27 / ACCENT 8)
        (c0, p0, l0), (c1, p1, l1), (c2, p2, l2) = v["ratio"]
        ratio = (
            f'<div class="blocks" aria-hidden="true" style="grid-template-columns:{p0}fr {p1 + p2}fr;grid-template-rows:{p1}fr {p2}fr">'
            f'<span class="bk bk-0"><b class="num">{esc(l0)}</b> <span class="num">{p0}</span></span>'
            f'<span class="bk bk-1"><b class="num">{esc(l1)}</b> <span class="num">{p1}</span></span>'
            f'<span class="bk bk-2"><b class="num">{esc(l2)}</b> <span class="num">{p2}</span></span></div>'
        )
    cap = f'<figcaption class="num">FIG.{n:02d} {esc(title)}</figcaption>'
    if v["type"] == "photo+ratio":
        return f'<figure class="photo photo--blocks"><div class="pb">{img}{ratio}</div>{cap}</figure>'
    return f'<figure class="photo"{extra}>{img}{ratio}{cap}</figure>'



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


def dtype_html(fig, skip_first=False):
    """v4 Ch2 데이터를 타이포로(RUE Demographics): 수치 설명을 묶음마다 큰 수치 + 작은 라벨 한 줄로.
    글자 순서는 content.json 그대로(가운뎃점은 글자로 남기고 화면에서 숨김), 수치는 CSS로 앞에 놓음"""
    parts = fig["sub"].split(" · ")
    rows = []
    for k, part in enumerate(parts):
        sep = '<span class="fsep"> · </span>' if k else ""
        m = re.match(r"(.*\S)\s+([\d.,]+%)$", part)
        if k == 0 and skip_first:
            continue
        if k == 0:
            rows.append(f'<p class="dt-r"><span class="dt-v num">{esc(fig["value"])}</span><span class="dt-k">{esc(part)}</span></p>')
        elif m:
            rows.append(f'<p class="dt-r">{sep}<span class="dt-k">{esc(m.group(1))}</span> <span class="dt-v num">{esc(m.group(2))}</span></p>')
        else:
            rows.append(f'<p class="dt-r">{sep}<span class="dt-k">{esc(part)}</span></p>')
    return f'<div class="fig fig--dtype">{"".join(rows)}</div>'


def tb(head, rows, hl_col=-1, num_cols=(), cls=""):
    """v5 §6 Figma 장표 표: 헤어라인, 작은 머리 행, 숫자 오른쪽 정렬, 강조 열 하나"""
    th = "".join(f'<th class="{"hl " if k == hl_col else ""}{"n" if k in num_cols else ""}">{esc(h)}</th>' for k, h in enumerate(head))
    body = "".join("<tr>" + "".join(f'<td class="{"hl " if k == hl_col else ""}{"n num" if k in num_cols else ""}">{cell}</td>' for k, cell in enumerate(r)) + "</tr>" for r in rows)
    return f'<table class="tb {cls}"><thead><tr>{th}</tr></thead><tbody>{body}</tbody></table>'


def sim_calc(lines, st, sell, disc):
    tag = sum(l["pcs"] * l["price"] for l in lines)
    full = tag * st / 100
    sale = tag * max(0, sell - st) / 100 * (1 - disc / 100)
    carry = sum(l["pcs"] for l in lines) * (1 - sell / 100)
    cogs = sum(l["pcs"] * l["cost"] for l in lines) * sell / 100
    rev = full + sale
    gm = (rev - cogs) / rev * 100 if rev else 0
    return {"tag": tag, "full": full, "sale": sale, "carry": carry, "gm": gm}


def sim_fmt(k, v):
    if k == "carry":
        return f"{round(v):,}", "PCS"
    if k == "gm":
        return f"{v:.1f}", "%"
    return f"{v / 1e8:.2f}", "억"


# ---------------------------------------------------------------- v7 08.3 라인시트 · 08.4 가격 표 (docs/PLAN-v7.md §2 · §3 · §4-3 · §8 · §9)
# 수치는 content.json line_sheet.styles(엑셀 2번 시트 + PLAN §3 수정: 코트 원가 W13 247,600, 블랙 → X 레이저 스트레이트)에서 계산한다.
# 원가 = 요척 × 원단 단가 + 부자재 + 임가공 (코트는 W13 지시서 원가 cost 그대로), 계산 판매가 = 원가 ÷ 목표 원가율, 마크업률 = (판매가 − 원가) ÷ 판매가
def st_cost(s):
    return s["cost"] if s.get("cost") else round(s["yd"] * s["fab"] + s["trim"] + s["cmt"])


def st_calc(s):
    return st_cost(s) / s["target"]


def st_mu(s):
    return (s["price"] - st_cost(s)) / s["price"]


def pct(x, d=1):
    return f"{x * 100:.{d}f}%"


def yd_txt(v):
    return "—" if v is None else f"{v:.1f}"


def won_txt(v):
    return "—" if v is None else f"{round(v):,}"


def st_formula(s):
    if s.get("cost"):
        return f"W13 생산지시서 원가 = {s['cost']:,}"
    return f"{s['yd']:.1f}yd × {s['fab']:,} + {s['trim']:,} + {s['cmt']:,} = {st_cost(s):,}"


# 행거 길이(레일에서 늘어지는 비율): 팬츠 · 코트 1.0 기준
KIND_H = {"pants": 1.0, "coat": 1.0, "jacket": .62, "shirt": .72, "sweat": .58, "tee": .5, "tote": .58, "cap": .24}
KIND_A = {"pants": .42, "coat": .87, "jacket": .95, "shirt": .95, "sweat": 1.0, "tee": 1.17, "tote": .75, "cap": 1.5}   # 사진이 없을 때 도식 비율
# 행거 모양: 어깨 삼각 / 바지 집게 바 / 고리만
HANGER = {
    "top": '<path d="M40 2c-4 0-6 3-6 6s3 5 6 5v7L5 36h70L40 20"/>',
    "bar": '<path d="M40 2c-4 0-6 3-6 6s3 5 6 5v13M10 26h60M14 26v8M66 26v8"/>',
    "hook": '<path d="M40 2c-4 0-6 3-6 6s3 5 6 5v21"/>',
}
KIND_HANGER = {"pants": "bar", "tote": "hook", "cap": "hook"}
# 사진이 아직 없는 스타일: 같은 자리에 도식(작업지시서 선화 톤). 원본이 생기면 build_assets.py가 사진으로 바꿈
SKETCH = {
    "sweat": '<svg class="ls-sk" viewBox="0 0 100 100" aria-hidden="true" focusable="false"><path d="M36 6c4 5 24 5 28 0l22 10 10 34-12 4-6-18v58H22V36l-6 18-12-4L14 16z"/><path d="M36 6c3 9 25 9 28 0M22 86h56M40 6v4M60 6v4"/></svg>',
    "pants": '<svg class="ls-sk" viewBox="0 0 42 100" aria-hidden="true" focusable="false"><path d="M4 2h34l3 96H25L21 30 17 98H1z"/><path d="M4 8h34M21 8v22"/></svg>',
}


def ls_img(s):
    """행거 사진(-t 480 / 900 srcset). 없으면 도식"""
    ref = s["ref"]
    if s.get("img"):
        w, h = img_size(s["img"])
        bw, bh = img_size(s["back"]) if s.get("back") else (w, h)
        back = (f'<span class="ls-back"><img src="{esc(s["back"])}" alt="{esc(C["finale"]["back"]["alt"])}" width="{bw}" height="{bh}" loading="lazy" decoding="async"></span>'
                if s.get("back") else "")
        return (w / h, f'<img class="ls-img" src="{esc(s["img"])}" alt="{esc(s["alt"])}" width="{w}" height="{h}" loading="lazy" decoding="async">{back}')
    t = f"assets/img/refs/{ref}-t.webp"
    if (ROOT / t).exists():
        w, h = img_size(t)
        return (w / h, f'<img class="ls-img" src="{t}" srcset="{t} {w}w, assets/img/refs/{ref}.webp {round(w * 900 / max(w, h))}w" sizes="180px" '
                       f'alt="{esc(s["alt"])}" width="{w}" height="{h}" loading="lazy" decoding="async">')
    return (KIND_A.get(s["kind"], 1.0), f'<span class="ls-img ls-ph" role="img" aria-label="{esc(s["alt"])}">{SKETCH.get(s["kind"], SKETCH["sweat"])}</span>')


def line_sheet(L, step, lot):
    styles = L["styles"]
    order = L["group_order"]
    cnt = {g: sum(1 for s in styles if s["g"] == g) for g in order}
    tabs = [f'<button class="ls-tab" type="button" aria-pressed="true" data-f="*">{esc(L["all"])} <span class="num">{len(styles)}</span></button>']
    tabs += [f'<button class="ls-tab" type="button" aria-pressed="false" data-f="{esc(g)}">{esc(g)} <span class="num">{cnt[g]}</span></button>' for g in order]
    # 레일 순서: 구분별 묶음, 묶음 안은 긴 하의와 넓은 상의를 번갈아(옆 행거와 덜 겹치게)
    groups = []
    for g in order:
        sts = [s for s in styles if s["g"] == g]
        lo = [s for s in sts if s["kind"] in ("pants", "coat")]
        hi = [s for s in sts if s["kind"] not in ("pants", "coat")]
        seq = []
        while lo or hi:
            if lo:
                seq.append(lo.pop(0))
            if hi:
                seq.append(hi.pop(0))
        lis = []
        for s in seq:
            a, im = ls_img(s)
            hg = HANGER[KIND_HANGER.get(s["kind"], "top")]
            cost, mu = st_cost(s), st_mu(s)
            coat = s["kind"] == "coat"
            cmp = ""
            if coat and s.get("back"):
                fa, fb = L["compare"]
                cmp = (f'<span class="ls-cmp" aria-hidden="true"><i class="ls-cmp-h"></i><span class="ls-cmp-l num">{esc(fa)}</span><span class="ls-cmp-r num">{esc(fb)}</span></span>'
                       f'<input class="ls-cmp-in" type="range" min="0" max="100" value="50" aria-label="{esc(fa)} ↔ {esc(fb)}" tabindex="-1">')
            lis.append(
                f'<li class="ls-h{" ls-h--coat" if coat else ""}" data-g="{esc(s["g"])}" data-ref="{esc(s["ref"])}" style="--a:{a:.3f};--kf:{KIND_H.get(s["kind"], .7)}">'
                f'<button class="ls-hb" type="button" aria-pressed="false" data-ref="{esc(s["ref"])}" data-g="{esc(s["g"])}" data-name="{esc(s["name"])}" '
                f'data-price="{s["price"]:,}" data-cost="{cost:,}" data-mu="{pct(mu)}">'
                f'<svg class="ls-hg" viewBox="0 0 80 40" aria-hidden="true" focusable="false">{hg}</svg>'
                f'<span class="ls-g">{im}</span><i class="ls-str" aria-hidden="true"></i>'
                f'<span class="ls-tag"><span class="ls-tag-g num">{esc(s["g"])}</span><span class="ls-tag-p num">{s["price"]:,}</span></span></button>{cmp}</li>'
            )
        groups.append(f'<li class="ls-grp" data-g="{esc(g)}"><ol class="ls-row">{"".join(lis)}</ol></li>')
    k = L["stat_k"]
    card = (
        f'<div class="ls-card" id="ls-card"><p class="ls-hint">{esc(L["hint"])}</p>'
        f'<div class="ls-d"><p class="ls-dk"><span class="ls-dg num" id="ls-dg"></span><span class="ls-dn" id="ls-dn"></span></p>'
        f'<dl class="ls-ds"><div><dt>{esc(k[0])}</dt><dd class="num" id="ls-dp"></dd></div><div><dt>{esc(k[1])}</dt><dd class="num" id="ls-dc"></dd></div>'
        f'<div><dt>{esc(k[2])}</dt><dd class="num" id="ls-dm"></dd></div></dl>'
        f'<a class="ls-go" id="ls-go" href="#ch-8-4">{esc(L["go"])} <svg viewBox="0 0 40 12" aria-hidden="true" focusable="false"><path d="M0 6H37M31 1l6 5-6 5"/></svg></a></div></div>'
    )
    folder = (f'<div class="ls-folder" id="ls-folder" aria-hidden="true"><div class="ls-lid"><span class="ls-lid-t num">{esc(L["folder"])}</span>'
              f'<i class="ls-lid-x">{X_SVG}</i><em></em></div></div>')
    return f"""
<section class="sec ls" id="ch-8-3" data-step="{esc(step)}" aria-labelledby="q-8-3">
  <div class="wrap">
    <div class="ls-head">
      {kicker("08.3", L["label"], lot)}
      <h2 class="kt" id="q-8-3">{kt(L["title"])}</h2>
      <p class="web-tag num">{esc(UI.get("web_only", ""))}</p>
    </div>
    <div class="ls-bar"><div class="ls-tabs" role="group" aria-label="구분">{"".join(tabs)}</div>
    {card}</div>
  </div>
  <div class="ls-stage" data-rv><div class="ls-rail" aria-hidden="true"></div><ol class="ls-grps">{"".join(groups)}</ol>{folder}</div>
</section>"""


CHEV = '<svg class="ps-chev" viewBox="0 0 12 12" aria-hidden="true" focusable="false"><path d="M3 4.5l3 3 3-3"/></svg>'
SORT_I = '<svg class="ps-si" viewBox="0 0 10 12" aria-hidden="true" focusable="false"><path d="M5 1v10M1.5 7.5L5 11l3.5-3.5"/></svg>'


def ps_th(label, key=None, cls=""):
    if key:
        return f'<th class="{cls}" aria-sort="none"><button class="ps-sort" type="button" data-k="{key}">{esc(label)}{SORT_I}</button></th>'
    return f'<th class="{cls}">{esc(label)}</th>'


def price_sheet(P, L, step, lot):
    H = P["head"]
    styles = L["styles"]
    # 열: 0 스타일 1 품목 2 가격대 3 요척 4 원단 단가 5 부자재 6 임가공 7 원가 8 목표 원가율 9 계산 판매가 10 최종 판매가 11 마크업률
    sortk = {7: "cost", 10: "price", 11: "mu"}
    ths = []
    for i, h in enumerate(H):
        cls = ("n" if i >= 3 else "") + (" hl" if i == 10 else "")
        ths.append(ps_th(h, sortk.get(i), cls.strip()))
    rows = []
    for k, s in enumerate(styles):
        cost, mu = st_cost(s), st_mu(s)
        cells = [
            f'<td class="ps-name"><button class="ps-ex" type="button" aria-expanded="false" aria-controls="ps-d-{s["ref"]}">{CHEV}<span>{esc(s["name"])}</span></button></td>',
            f'<td data-k="{esc(H[1])}">{esc(s["item"])}</td>', f'<td data-k="{esc(H[2])}">{esc(s["band"])}</td>',
            f'<td class="n num" data-k="{esc(H[3])}">{yd_txt(s["yd"])}</td>', f'<td class="n num" data-k="{esc(H[4])}">{won_txt(s["fab"])}</td>',
            f'<td class="n num" data-k="{esc(H[5])}">{won_txt(s["trim"])}</td>', f'<td class="n num" data-k="{esc(H[6])}">{won_txt(s["cmt"])}</td>',
            f'<td class="n num ps-key" data-k="{esc(H[7])}">{cost:,}</td>', f'<td class="n num" data-k="{esc(H[8])}">{pct(s["target"], 0)}</td>',
            f'<td class="n num" data-k="{esc(H[9])}">{round(st_calc(s)):,}</td>', f'<td class="n num hl ps-key" data-k="{esc(H[10])}">{s["price"]:,}</td>',
            f'<td class="n num ps-key" data-k="{esc(H[11])}">{pct(mu)}</td>',
        ]
        rows.append(f'<tr class="ps-r" id="ps-r-{s["ref"]}" data-i="{k}" data-cost="{cost}" data-price="{s["price"]}" data-mu="{mu:.5f}">{"".join(cells)}</tr>'
                    f'<tr class="ps-d" id="ps-d-{s["ref"]}"><td colspan="{len(H)}"><span class="ps-dk">{esc(P["formula_k"])}</span> <span class="ps-f num">{esc(st_formula(s))}</span>'
                    f'<span class="ps-dk">{esc(P["memo_k"])}</span> <span class="ps-m">{esc(s["memo"])}</span></td></tr>')
    t1 = f'<table class="tb ps-tb" id="ps-tb1"><thead><tr>{"".join(ths)}</tr></thead><tbody>{"".join(rows)}</tbody></table>'
    Cp = P["competitor"]
    ch = Cp["head"]
    cth = [ps_th(ch[0])] + [ps_th(h, "texo" if i == 1 else None, "n" + (" hl" if i == 1 else "")) for i, h in enumerate(ch) if i] 
    cth[-1] = ps_th(ch[-1], "vs", "n")
    crow = []
    for k, r in enumerate(Cp["rows"]):
        vals = [r[x] for x in ("a", "b", "c") if r.get(x)]
        avg = sum(vals) / len(vals)
        vs = r["texo"] / avg - 1
        rid = f"ps-c{k}"
        cells = [f'<td class="ps-name"><button class="ps-ex" type="button" aria-expanded="false" aria-controls="{rid}-d">{CHEV}<span>{esc(r["item"])}</span></button></td>',
                 f'<td class="n num hl ps-key" data-k="{esc(ch[1])}">{r["texo"]:,}</td>']
        cells += [f'<td class="n num" data-k="{esc(ch[2 + j])}">{won_txt(r.get(x))}</td>' for j, x in enumerate(("a", "b", "c"))]
        cells += [f'<td class="n num" data-k="{esc(ch[5])}">{round(avg):,}</td>',
                  f'<td class="n num ps-key" data-k="{esc(ch[6])}">{"+" if vs > 0 else "−"}{abs(vs) * 100:.1f}%</td>']
        crow.append(f'<tr class="ps-r" id="{rid}" data-i="{k}" data-texo="{r["texo"]}" data-vs="{vs:.5f}">{"".join(cells)}</tr>'
                    f'<tr class="ps-d" id="{rid}-d"><td colspan="{len(ch)}"><span class="ps-dk">{esc(P["memo_k"])}</span> <span class="ps-m">{esc(r["memo"])}</span></td></tr>')
    t2 = (f'<table class="tb ps-tb ps-tb2" id="ps-tb2"><thead><tr>{"".join(cth)}</tr></thead><tbody>{"".join(crow)}</tbody></table>'
          f'<p class="ps-note">{esc(Cp["strategy"])}</p><p class="ps-note ps-src">{esc(Cp["source"])}</p>')
    tabs = (f'<div class="ps-tabs" role="tablist">'
            f'<button class="ps-tab" type="button" role="tab" id="ps-t1" aria-selected="true" aria-controls="ps-p1">{esc(P["tabs"][0])} <span class="num">{len(styles)}</span></button>'
            f'<button class="ps-tab" type="button" role="tab" id="ps-t2" aria-selected="false" aria-controls="ps-p2" tabindex="-1">{esc(P["tabs"][1])} <span class="num">{len(Cp["rows"])}</span></button></div>')
    return f"""
<section class="sec ps" id="ch-8-4" data-step="{esc(step)}" aria-labelledby="q-8-4">
  <div class="wrap">
    <div class="ps-head">
      {kicker("08.4", P["label"], lot)}
      <h2 class="kt" id="q-8-4">{kt(P["title"])}</h2>
      <p class="web-tag num">{esc(UI.get("web_only", ""))}</p>
      {tabs}
    </div>
    <div class="ps-body"><div class="ps-p" id="ps-p1" role="tabpanel" aria-labelledby="ps-t1">{t1}</div><div class="ps-p ps-p2" id="ps-p2" role="tabpanel" aria-labelledby="ps-t2">{t2}</div></div>
  </div>
</section>"""



# ================================================================ v8 세로 에디토리얼 (docs/PLAN-v8.md)
# 21st 구조 레퍼런스(구조 · 동작만, 바닐라 재구현): 27428 내비 · 45464 단계 레일 · 46649 + 37628 히어로 · 25311 벤토
# 19075 막 표지 · 18041 sticky 스크롤 · 19074 콜라주 · 44528 룩북 · 1466 비교 슬라이더 · 37628 푸터
PROC = C["intro"]["process"]
UI = C.get("ui", {})
BL = C.get("board_labels", {})
BOARDS_LABEL = C.get("boards_label", "")
_AS = C["ending"]["assignments"]
LOTS = f'LOT {_AS[0]["lot"]}–{_AS[-1]["lot"]}'
STEP_HREF = {"정보": "ch-1", "STP": "ch-2", "BI": "ch-3", "시즌 맵": "ch-5", "상품구성": "ch-7", "가격": "ch-8", "생산": "act-4"}
X_SVG = '<svg class="xmark" viewBox="0 0 12 12" aria-hidden="true" focusable="false"><path d="M2 2L10 10M10 2L2 10"/></svg>'
ARROW = '<svg class="arw" viewBox="0 0 40 12" aria-hidden="true" focusable="false"><path d="M0 6H37M31 1l6 5-6 5"/></svg>'


def chap(n):
    return next(c for c in C["chapters"] if c.get("n") == n)


def step_no(step):
    return f"{PROC.index(step) + 1:02d}" if step in PROC else "00"


def kt(t):
    """키워드 타이틀: 가운뎃점 구분자만 옅게(글자는 그대로)"""
    parts = str(t).split(" · ")
    # 가운뎃점은 앞 낱말에 붙여 줄 끝에 남긴다(다음 줄 첫머리에 · 가 오지 않게)
    last = len(parts) - 1
    sep = '<span class="kt-sep"> ·</span>'
    return " ".join(f'<span class="kt-w">{esc(p)}{"" if i == last else sep}</span>' for i, p in enumerate(parts))


def kicker(num, label, lot="", step=""):
    st = f'<span class="kk-s">{esc(step_no(step))} {esc(step)}</span>' if step else ""
    lt = f'<span class="kk-lot num">{esc(lot)}</span>' if lot else ""
    return f'<p class="kk"><span class="kk-n num">{esc(num)}</span><span class="kk-t">{esc(label)}</span>{st}{lt}</p>'


def meta_html(c):
    return (f'<div class="meta"><p><span class="meta-k num">LECTURE</span> {esc(c["lecture"])}</p>'
            + (f'<p class="lens" id="lens-{c["n"]}"><span class="meta-k num">LENS</span> {esc(c["lens"])}</p>' if c.get("lens") else "")
            + f'<p><span class="meta-k num">SOURCE</span> {esc(c["source"])}</p></div>')


def board_btn(src, cls="rail-b", sizes="96px", big=False):
    st = Path(src).stem
    lab = BL.get(st, st)
    tw, th = img_size(f"assets/img/boards/{st}-t.webp")
    fw, fh = img_size(f"assets/img/boards/{st}.webp")
    srcset = f' srcset="assets/img/boards/{st}-t.webp {tw}w, assets/img/boards/{st}.webp {fw}w" sizes="{sizes}"' if big else ""
    return (f'<button class="{cls}" type="button" aria-haspopup="dialog" data-full="assets/img/boards/{st}.webp" data-w="{fw}" data-h="{fh}" data-label="{esc(lab)}">'
            f'<img src="assets/img/boards/{st}-t.webp"{srcset} alt="{esc(lab)}" width="{tw}" height="{th}" loading="lazy" decoding="async"></button>')


def rail(boards):
    """원본 장표 썸네일 줄. 누르면 라이트박스(확대 · 이전/다음 · Esc)"""
    if not boards:
        return ""
    lis = "".join(f"<li>{board_btn(b)}</li>" for b in boards)
    return f'<div class="rail"><p class="rail-k">{esc(BOARDS_LABEL)} <span class="num">{len(boards)}</span></p><ul class="rail-l">{lis}</ul></div>'


def photo(src, alt, cls="", sizes="100vw", eager=False):
    w, h = img_size(src)
    return (f'<img class="{cls}" src="{esc(src)}" alt="{esc(alt)}" width="{w}" height="{h}" '
            f'loading="{"eager" if eager else "lazy"}" decoding="async">')


FADE_SVG = ('<svg class="fade" viewBox="0 0 100 100" preserveAspectRatio="none" aria-hidden="true" focusable="false"><defs>'
            '<linearGradient id="{id}" x1="0" x2="0" y1="0" y2="1"><stop offset="0" stop-color="#FAF8F4" stop-opacity="0"/>'
            '<stop offset=".55" stop-color="#FAF8F4" stop-opacity=".35"/><stop offset="1" stop-color="#FAF8F4"/></linearGradient></defs>'
            '<rect width="100" height="100" fill="url(#{id})"/></svg>')


# ---------------------------------------------------------------- 0 상단 내비 (21st 27428 Morphing Scroll Navbar) · 0' 단계 레일 (45464)
def nav():
    steps = "".join(f'<li><a href="#{STEP_HREF[s]}" data-step="{esc(s)}"><span class="num">{k:02d}</span> {esc(s)}</a></li>' for k, s in enumerate(PROC, 1))
    wm = esc(C["intro"]["wordmark"])
    return f"""
<header class="nav" id="nav">
  <div class="nav-full">
    <a class="nav-logo" href="#top" aria-label="{wm}">{wm}</a>
    <button class="nav-menu" id="nav-menu" type="button" aria-expanded="false" aria-controls="nav-steps"><span class="nav-menu-n num" id="nav-mn">00</span> <span id="nav-ms">{esc(C["glance"]["label"])}</span>{CHEV}</button>
    <nav class="nav-steps" id="nav-steps" aria-label="과정"><ol>{steps}</ol></nav>
    <a class="nav-pdf num" href="{esc(C['ending']['pdf'])}" download>PDF</a>
  </div>
  <div class="nav-mini" aria-hidden="true">
    <span class="nav-mini-logo">{wm}</span>
    <span class="nav-cur"><span class="num" id="nav-n">00</span> <span id="nav-s">{esc(C["glance"]["label"])}</span></span>
    <span class="nav-bar"><i id="nav-prog"></i></span>
  </div>
</header>
<nav class="srail" id="srail" aria-label="과정">
  <ol>{"".join(f'<li><a href="#{STEP_HREF[s]}" data-step="{esc(s)}"><i aria-hidden="true"></i><span class="srail-t"><span class="num">{k:02d}</span><span class="srail-n"> {esc(s)}</span></span></a></li>' for k, s in enumerate(PROC, 1))}</ol>
</nav>"""


# ---------------------------------------------------------------- 1 히어로 (46649 KNOCKOUT 거대 타이틀 + 37628 하프톤 워드마크)
def hero(i, m):
    """v8.2 히어로: 메시 그라디언트(21st 33527) 배경 + 하프톤 TEXO 한 줄(모바일 TE / XO 두 줄).
    스크롤하면 워드마크가 위로 빠지며 흐려지고, 다음 장면은 전폭 사진 + WEAVE · CUT · MARK"""
    word = i["wordmark"]
    half = len(word) // 2
    l, r = word[:half], word[half:]
    bg = i["bg"]
    # 정적 메시(WebGL 없음 · 감속 · 인쇄): SVG 방사형 그라디언트 덩어리. CSS 그라디언트 대신(히어로 예외도 SVG로 한정)
    blobs = [("#3D5AFE", 18, 30, 62), ("#2E4A7A", 78, 22, 58), ("#EDE4D3", 86, 88, 34), ("#3D5AFE", 52, 96, 44), ("#1F2F4A", 40, 60, 50)]
    defs = "".join(f'<radialGradient id="mb{k}"><stop offset="0" stop-color="{c}" stop-opacity="{.85 if c != "#EDE4D3" else .5}"/><stop offset="1" stop-color="{c}" stop-opacity="0"/></radialGradient>' for k, (c, x, y, rr) in enumerate(blobs))
    circ = "".join(f'<circle cx="{x}" cy="{y}" r="{rr}" fill="url(#mb{k})"/>' for k, (c, x, y, rr) in enumerate(blobs))
    mesh_svg = f'<svg class="mesh-fb" viewBox="0 0 100 100" preserveAspectRatio="none" aria-hidden="true" focusable="false"><defs>{defs}</defs><rect width="100" height="100" fill="#1F2F4A"/>{circ}</svg>'
    return f"""
<header class="hero" id="top">
  <div class="hero-pin">
    <div class="mesh" aria-hidden="true">{mesh_svg}<canvas class="mesh-gl" id="mesh-gl"></canvas></div>
    <div class="wrap hero-top">
      <p class="hero-by"><span>{esc(m['author'])}</span><span>{esc(m['course'])}</span><span class="num">{esc(m['term'])}</span></p>
    </div>
    <h1 class="sr">{esc(m['title'])}</h1>
    <div class="wrap hero-word" role="img" aria-label="{esc(word)}">
      <p class="hw hw-l" aria-hidden="true"><span class="hw-t">{esc(l)}</span><canvas class="ht" data-word="{esc(l)}" data-ink="paper"></canvas></p>
      <p class="hw hw-r" aria-hidden="true"><span class="hw-t">{esc(r)}</span><canvas class="ht" data-word="{esc(r)}" data-ink="paper"></canvas></p>
    </div>
    <div class="wrap hero-note">
      <p class="hero-line">{esc(i['line'])}</p>
      <p class="hero-sub num">{esc(i['sub'])}</p>
      <p class="hero-season num">{esc(C['glance']['facts'][3]['v'])}</p>
      <p class="hero-hint num">{esc(i['hint'])}</p>
    </div>
  </div>
  <figure class="hero-photo"><img src="assets/img/hero-bg-1600.webp" srcset="assets/img/hero-bg-1000.webp 1000w, assets/img/hero-bg-1600.webp 1600w" sizes="100vw" alt="{esc(bg['alt'])}" width="1600" height="1076" loading="lazy" decoding="async"><svg class="hero-scrim" viewBox="0 0 100 100" preserveAspectRatio="none" aria-hidden="true" focusable="false"><defs><linearGradient id="hs-b" x1="0" x2="0" y1="0" y2="1"><stop offset=".45" stop-color="#1F2F4A" stop-opacity="0"/><stop offset="1" stop-color="#1F2F4A" stop-opacity=".82"/></linearGradient></defs><rect width="100" height="100" fill="url(#hs-b)"/></svg><figcaption class="hero-cap"><span class="hero-cap-t num">{esc(i['sub'])}</span></figcaption></figure>
</header>"""


# ---------------------------------------------------------------- 2 한눈에 (25311 Stats Bento)
KPI_CH = {"10억": 7, "25": 7, "7,520": 7, "64.6%": 8}


def glance(g):
    steps = {c["n"]: c["step"] for c in C["chapters"] if not c.get("bridge")}
    fs = g.get("facts") or []
    ths = "".join('<th scope="col">' + esc(x["k"]) + "</th>" for x in fs)
    tds = "".join('<td data-k="' + esc(x["k"]) + '">' + esc(x["v"]) + "</td>" for x in fs)
    facts = f'<table class="tb gl-facts"><thead><tr>{ths}</tr></thead><tbody><tr>{tds}</tr></tbody></table>'
    tiles = []
    for k, x in enumerate(g["kpis"]):
        val = re.sub(r"(?<=\d)([.,])(?=\d)", r'<span class="fp">\1</span>', esc(x["value"]))
        n = KPI_CH[x["value"]]
        extra = ""
        if k == 0:
            extra = f'<p class="bt-scope">{esc(g["scope"])}</p>'
        if k == 1:   # 25칸 격자(F/W 15 · S/S 10)
            v7 = chap(7)["visual"]
            extra = '<ol class="bt-grid" aria-hidden="true">' + "".join(f'<li{" class=fw" if j < v7["fw"] else ""}></li>' for j in range(v7["total"])) + "</ol>"
        tiles.append(
            f'<li class="bt bt-{k}" data-rv><a class="bt-a" href="#ch-{n}">'
            f'<span class="bt-l num">{esc(x["label"])}</span><span class="bt-v num">{val}</span>{extra}'
            f'<span class="bt-src num">{n:02d} {esc(steps[n])} {ARROW}</span></a></li>'
        )
    return f"""
<section class="sec glance" id="glance" aria-labelledby="gl-role">
  <div class="wrap">
    <div class="gl-head" data-rv>
      {kicker("00", g['label'], LOTS)}
      <h2 class="gl-role" id="gl-role">{kt(g['role'])}</h2>
    </div>
    <div class="gl-facts-w" data-rv>{facts}</div>
    <ul class="bento">{''.join(tiles)}</ul>
  </div>
</section>"""


# ---------------------------------------------------------------- 3 막 표지 (19075 Editorial Hero)
def act(a, step):
    n = int(a["n"])
    w, h = img_size(a["img"])
    return f"""
<section class="act" id="act-{n}" data-step="{esc(step)}" aria-labelledby="act-t-{n}">
  <div class="wrap act-top" data-rv>
    <p class="act-from num"><span>{esc(a['from'])}</span>{ARROW}</p>
    <h2 class="act-t" id="act-t-{n}"><span class="act-n num">{esc(a['n'])}</span> <span class="act-w">{esc(a['word'])}</span></h2>
  </div>
  <div class="act-img"><img class="act-bg" src="{esc(a['img'])}" alt="" aria-hidden="true" width="{w}" height="{h}" loading="lazy" decoding="async">{FADE_SVG.format(id=f"fd-{n}")}</div>
</section>"""


# ---------------------------------------------------------------- 4 Ch1 · Ch2 (18041 Scroll 01: 왼쪽 sticky, 오른쪽 항목이 넘어감)
def sx_item(k, n, label, body, cls=""):
    lab = f' <span class="sx-lab">{esc(label)}</span>' if label else ""
    return f'<div class="sx-it{(" " + cls) if cls else ""}" data-sx><p class="sx-cap"><span class="num">{n:02d}.{k}</span>{lab}</p>{body}</div>'


def ch_sticky(c):
    n = c["n"]
    v = c["visual"]
    items = [sx_item(1, n, "", f'<p class="ans ans--lg">{rich(c["answer"])}</p>', "sx-it--txt")]
    if v["type"] == "chart-bars":
        fig = figure_html(c["figure"], True)
        items.append(sx_item(2, n, c["figure"]["unit"], f'<div class="tile">{vis_chart_bars(v, c["figure"]["unit"])}</div>'))
        if c.get("environment"):
            items.append(sx_item(3, n, c["environment"]["label"], f'<div class="tile tile--paper">{vis_environment(c["environment"], v, c["figure"]["unit"])}</div>'))
    else:
        fig = figure_html(c["figure"], True)   # 큰 66% → 39%는 왼쪽 수치 한 번만, 02.2는 나머지 수치(47%)
        items.append(sx_item(2, n, "", f'<div class="tile tile--paper">{dtype_html(c["figure"], skip_first=True)}</div>'))
        items.append(sx_item(3, n, "", f'<div class="tile">{vis_positioning_map(v)}</div>'))
    items.append(sx_item(len(items) + 1, n, "", meta_html(c) + rail(c.get("boards")), "sx-it--txt"))
    return f"""
<article class="sec sx" id="ch-{n}" data-step="{esc(c['step'])}" data-chapter="{n}" aria-labelledby="q-{n}">
  <div class="wrap sx-grid">
    <div class="sx-l"><div class="sx-pin" data-rv>
      {kicker(f"{n:02d}", c['title'], c['lot'], c['step'])}
      <h2 class="kt" id="q-{n}">{kt(c['question'])}</h2>
      {fig}
    </div></div>
    <div class="sx-r">{''.join(items)}</div>
  </div>
</article>"""


# ---------------------------------------------------------------- 5 Ch3 · Ch4 (19074 Editorial Collage)
def ch_collage(c):
    n = c["n"]
    v = c["visual"]
    boards = c.get("boards") or []
    if v["type"] == "etymology":
        main = f'<div class="cl-p cl-a tile">{vis_etymology(v)}</div>'
    else:
        w, h = img_size(v["src"])
        main = (f'<figure class="cl-p cl-a photo"><div class="hem-stage"><img src="{esc(v["src"])}" alt="{esc(v["alt"])}" width="{w}" height="{h}" loading="lazy" decoding="async">{hem_html()}</div>'
                f'<figcaption class="num">FIG.{n:02d} {esc(c["title"])}</figcaption></figure>')
    pieces = [main] + [f'<div class="cl-p cl-{"bcd"[k]}">{board_btn(b, "rail-b cl-b", "(min-width: 769px) 30vw, 70vw", big=True)}<p class="cl-cap num">{esc(BL.get(Path(b).stem, ""))}</p></div>' for k, b in enumerate(boards)]
    bi = ""
    if c.get("bi_parts"):
        hl = c.get("bi_hl", -1)
        bi = '<ul class="bi">' + "".join(
            f'<li{" class=hl" if k == hl else ""}><span class="bi-k">{esc(x["name"])}</span><span class="bi-v">{esc(x["v"])}</span></li>' for k, x in enumerate(c["bi_parts"])) + "</ul>"
    side = "cl--rev" if n % 2 == 0 else ""
    return f"""
<article class="sec cl {side}" id="ch-{n}" data-step="{esc(c['step'])}" data-chapter="{n}" aria-labelledby="q-{n}">
  <div class="wrap cl-grid">
    <div class="cl-txt" data-rv>
      {kicker(f"{n:02d}", c['title'], c['lot'], c['step'])}
      <h2 class="kt" id="q-{n}">{kt(c['question'])}</h2>
      {figure_html(c['figure'], False)}
      <p class="ans">{rich(c['answer'])}</p>{bi}
      {meta_html(c)}
    </div>
    <div class="cl-art cl-art--{len(pieces)} overlap-ok" data-rv>{''.join(pieces)}</div>
  </div>
</article>"""


# ---------------------------------------------------------------- 6 Ch5 · Ch6 (44528 Runway Lookbook: 큰 메인 + 세로 썸네일 열)
def ratio_bar(v):
    segs_ = "".join(f'<span class="rb rb-{k}" style="flex:{p}"><b class="num">{esc(l)}</b><span class="num">{p}</span></span>' for k, (col, p, l) in enumerate(v["ratio"]))
    return f'<div class="ratio" aria-hidden="true">{segs_}</div>'


def lookbook(n, looks):
    mains, thumbs = [], []
    for k, (src, alt, label, full) in enumerate(looks):
        w, h = img_size(src)
        ln = f"LOOK {k + 1:02d}"
        attrs = (f' data-full="{esc(full[0])}" data-w="{full[1]}" data-h="{full[2]}" data-label="{esc(label)}"' if full else "")
        mains.append(f'<figure class="lk-m{" is-on" if k == 0 else ""}" data-look="{k}"><img src="{esc(src)}" alt="{esc(alt)}" width="{w}" height="{h}" loading="lazy" decoding="async"></figure>')
        tsrc = src.replace(".webp", "-t.webp") if "/boards/" in src else src
        tw, th = img_size(tsrc)
        thumbs.append(f'<li><button class="lk-t" type="button" aria-pressed="{"true" if k == 0 else "false"}" data-look="{k}"{attrs}>'
                      f'<span class="lk-ti"><img src="{esc(tsrc)}" alt="" aria-hidden="true" width="{tw}" height="{th}" loading="lazy" decoding="async"></span>'
                      f'<span class="lk-tl"><span class="num">{ln}</span> {esc(label)}</span></button></li>')
    total = len(looks)
    first = looks[0]
    return f"""
    <div class="lk" data-rv>
      <div class="lk-stage">
        <div class="lk-main" id="lk-main-{n}">{''.join(mains)}</div>
        <p class="lk-count"><span class="lk-no num"><span class="lk-cur">01</span> / {total:02d}</span> <span class="lk-name">{esc(first[2])}</span></p>
      </div>
      <ol class="lk-thumbs" aria-label="LOOK">{''.join(thumbs)}</ol>
    </div>"""


def ch_lookbook(c):
    n = c["n"]
    v = c["visual"]
    looks = []
    def bd(b):
        st = Path(b).stem
        fw, fh = img_size(f"assets/img/boards/{st}.webp")
        return (f"assets/img/boards/{st}.webp", BL.get(st, st), BL.get(st, st), (f"assets/img/boards/{st}.webp", fw, fh))
    boards = c.get("boards") or []
    photo_look = (v["src"], v["alt"], c["title"], None)
    if n == 5:   # 이미지 보드가 메인, 그다음 사진 · 시즌 테마
        img_b = [b for b in boards if "image_board" in b]
        rest = [b for b in boards if "image_board" not in b]
        looks = [bd(b) for b in img_b] + [photo_look] + [bd(b) for b in rest]
    else:
        looks = [photo_look] + [bd(b) for b in boards]
    extra = ratio_bar(v) if v["type"] == "photo+ratio" else ""
    return f"""
<article class="sec lb-sec" id="ch-{n}" data-step="{esc(c['step'])}" data-chapter="{n}" aria-labelledby="q-{n}">
  <div class="wrap">
    <div class="lk-head" data-rv>
      <div class="lk-h1">
        {kicker(f"{n:02d}", c['title'], c['lot'], c['step'])}
        <h2 class="kt" id="q-{n}">{kt(c['question'])}</h2>
      </div>
      <div class="lk-h2">
        {figure_html(c['figure'], False)}{extra}
        <p class="ans">{rich(c['answer'])}</p>
        {meta_html(c)}
      </div>
    </div>
{lookbook(n, looks)}
  </div>
</article>"""


# ---------------------------------------------------------------- 7 Ch7 (25311 Stats Bento로 상품구성)
def ch_bento(c):
    n = c["n"]
    v = c["visual"]
    hl = c.get("lineup_hl", -1)
    tiles = []
    for k, r in enumerate(c["lineup"]):
        big, rest = lu_stats(r["s"])
        codes = " ".join(r.get("codes", []))
        tiles.append(
            f'<li class="bn-t bn-{k}{" bn-hl" if k == hl else ""}" data-rv><button class="lu-c{" hl" if k == hl else ""}" type="button" aria-pressed="false" data-line="{esc(r["g"])}" data-codes="{esc(codes)}">'
            f'<span class="lu-g num">{esc(r["g"])}</span><span class="lu-b">{big}</span>'
            f'<span class="lu-st">{rest}</span><span class="lu-i">{esc(r["items"])}</span></button></li>'
        )
    ss = v["total"] - v["fw"]
    cells = []
    gi = 0
    for gname, cnt in v["groups"]:
        for _ in range(cnt):
            cells.append(f'<li class="cell g{gi + 1}"></li>')
        gi += 1
    cells += ['<li class="cell ss"></li>'] * ss
    grid = (f'<li class="bn-t bn-grid" data-rv><div class="rgrid" role="img" aria-label="{esc(v["alt"])}">'
            f'<p class="lu-k num">F/W {v["fw"]} · S/S {ss} · {v["total"]} STYLES</p>'
            f'<ol class="rgrid-cells" aria-hidden="true">{"".join(cells)}</ol></div></li>')
    return f"""
<article class="sec bn" id="ch-{n}" data-step="{esc(c['step'])}" data-chapter="{n}" aria-labelledby="q-{n}">
  <div class="wrap">
    <div class="bn-head" data-rv>
      <div>
        {kicker(f"{n:02d}", c['title'], c['lot'], c['step'])}
        <h2 class="kt" id="q-{n}">{kt(c['question'])}</h2>
      </div>
      <div>
        {figure_html(c['figure'], True)}
        <p class="ans">{rich(c['answer'])}</p>
      </div>
    </div>
    <div class="lu5" role="group" aria-label="{esc(v['alt'])}"><ul class="bento bento--lu">{grid}{''.join(tiles)}</ul></div>
    <div class="bn-foot" data-rv>{meta_html(c)}{rail(c.get('boards'))}</div>
  </div>
</article>"""


def lu_stats(s):
    parts = s.split(" · ")
    m = re.match(r"(\d+)(\s.+)$", parts[0])
    big = f'<span class="lu-n num">{esc(m.group(1))}</span><span class="lu-u num">{esc(m.group(2))}</span>' if m else esc(parts[0])
    rest = "".join(f'<span class="fsep"> · </span><span class="lu-s num">{esc(x)}</span>' for x in parts[1:])
    return big, rest


# ---------------------------------------------------------------- 8 Ch8 가격 + 08.2 사다리
def ch_price(c, coat_label):
    n = c["n"]
    v = c["visual"]
    return f"""
<article class="sec pr" id="ch-{n}" data-step="{esc(c['step'])}" data-chapter="{n}" aria-labelledby="q-{n}">
  <div class="wrap">
    <div class="pr-head" data-rv>
      <div>
        {kicker(f"{n:02d}", c['title'], c['lot'], c['step'])}
        <h2 class="kt" id="q-{n}">{kt(c['question'])}</h2>
        {figure_html(c['figure'], True)}
      </div>
      <div class="pr-side">
        <p class="ans">{rich(c['answer'])}</p>
        {meta_html(c)}{rail(c.get('boards'))}
      </div>
    </div>
    <div class="tile tile--wide pr-map" data-rv>{vis_price_map(v, coat_label, c.get('note', ''))}</div>
  </div>
</article>"""


def sub_beat(c):
    pr = c["price_range"]
    title = pr.get("title") or pr["label"].split(" · ")[0]
    n = c["n"]
    return f"""
<section class="sec ld-sec" id="ch-{n}-2" data-step="{esc(c['step'])}" aria-labelledby="q-{n}-2">
  <div class="wrap">
    <div class="ld-head" data-rv>
      <div>
        {kicker(f"{n:02d}.2", pr['label'], c['lot'])}
        <h2 class="kt" id="q-{n}-2">{kt(title)}</h2>
      </div>
      <div><p class="ans">{rich(pr['note'])}</p>{rail(pr.get('boards'))}</div>
    </div>
    <div class="tile tile--wide" data-rv>{vis_ladder(pr)}</div>
  </div>
</section>"""


# ---------------------------------------------------------------- 레이저 (04 생산 막 다음)
def laser(b, step, lot):
    L = b["laser"]
    im = L["image"]
    w, h = img_size("assets/img/laser-thistle.webp")
    rows = [[esc(r["k"]), esc(r["wash"]), esc(r["laser"])] for r in L["compare"]]
    return f"""
<section class="sec lz" id="laser" data-step="{esc(step)}" aria-labelledby="q-laser">
  <div class="wrap lz-grid">
    <div class="lz-txt" data-rv>
      {kicker("09.0", im['crop'], lot)}
      <p class="lz-lead">{rich(b['text'])}</p>
      <h2 class="kt" id="q-laser">{kt(L['title'])}</h2>
      <p class="ans">{rich(L['body'])}</p>
      <p class="lz-why">{rich(L['why'])}</p>
      <div class="meta"><p><span class="meta-k num">SOURCE</span> {esc(L['source'])}</p></div>
    </div>
    <div class="lz-vis" data-rv>
      <figure class="lz-fig"><div class="lz-img"><img src="assets/img/laser-thistle.webp" alt="{esc(im['alt'])}" width="{w}" height="{h}" loading="lazy" decoding="async"></div><figcaption class="num">{esc(im['crop'])}</figcaption></figure>
      {tb(L.get('compare_head', ['', '', '']), rows, hl_col=2, cls='lz-tb')}
    </div>
  </div>
</section>"""


# ---------------------------------------------------------------- 9 Ch9 대표상품 (1466 Image Comparison)
def ch9_product(c):
    n = c["n"]
    F = C["finale"]
    fw, fh = img_size(F["front"]["src"])
    bw, bh = img_size(F["back"]["src"])
    fa, fb = C["line_sheet"]["compare"]
    sel = c["selection"]
    sel_html = (f'<div class="sel"><p class="sel-k">{esc(sel["title"])}</p><ol class="sel-rows">'
                + "".join(f'<li><span class="sel-n num">{k + 1:02d}</span><span>{esc(r)}</span></li>' for k, r in enumerate(sel["rows"]))
                + f'</ol><p class="sel-cost num">{esc(sel["cost"])}</p></div>')
    return f"""
<article class="sec cp" id="ch-{n}" data-step="{esc(c['step'])}" data-chapter="{n}" aria-labelledby="q-{n}">
  <div class="wrap cp-grid">
    <figure class="cmp-f" data-rv>
      <div class="cmp" id="cmp" style="--c:50%">
        <img class="cmp-b" src="{esc(F['back']['src'])}" alt="{esc(F['back']['alt'])}" width="{bw}" height="{bh}" loading="lazy" decoding="async">
        <img class="cmp-a" src="{esc(F['front']['src'])}" alt="{esc(F['front']['alt'])}" width="{fw}" height="{fh}" loading="lazy" decoding="async">
        <span class="cmp-h" aria-hidden="true"><i></i></span>
        <span class="cmp-l num" aria-hidden="true">{esc(fa)}</span><span class="cmp-r num" aria-hidden="true">{esc(fb)}</span>
        <input class="cmp-in" id="cmp-in" type="range" min="0" max="100" value="50" aria-label="{esc(fa)} ↔ {esc(fb)}">
      </div>
      <figcaption class="cmp-cap num"><span>{esc(F['caption'])}</span><span class="web-tag">{esc(UI.get('web_only', ''))}</span></figcaption>
    </figure>
    <div class="cp-txt" data-rv>
      {kicker(f"{n:02d}", c['title'], c['lot'], c['step'])}
      <h2 class="kt" id="q-{n}">{kt(c['question'])}</h2>
      {figure_html(c['figure'], False, circle=True)}
      <p class="ans">{rich(c['answer'])}</p>
      {sel_html}
    </div>
  </div>
</article>"""


def ch9_sheet(c):
    n = c["n"]
    name = next((a["name"] for a in _AS if a["lot"] in c["lot"]), c["title"])
    rows = []
    for line in c.get("spec_notes", []):
        m = re.match(r"(\[[^\]]+\])(\s.*)$", line)
        k, t = (m.group(1), m.group(2)) if m else ("", line)
        rows.append(f'<tr><td class="ws-k num">{esc(k)}</td><td>{esc(t)}</td></tr>')
    st = "w13_worksheet_full"
    rd = "assets/img/ws-read.webp"
    rw, rh = img_size(rd)
    alt = esc(c['visual']['alt'])
    return f"""
<section class="sec ws" id="ch-{n}-2" data-step="{esc(c['step'])}" aria-labelledby="q-{n}-2">
  <div class="wrap ws-grid">
    <div class="ws-l"><div class="ws-pin" data-rv>
      {kicker(f"{n:02d}.2", name, c['lot'])}
      <h2 class="kt" id="q-{n}-2">{esc(name)}</h2>
      <table class="tb ws-tb"><tbody>{''.join(rows)}</tbody></table>
      {meta_html(c)}{rail(c.get('boards'))}
    </div></div>
    <div class="ws-r" data-rv>
      <div class="sheet" id="sheet"><button class="sheet-b" type="button" aria-haspopup="dialog" data-full="{rd}" data-w="{rw}" data-h="{rh}" data-label="{esc(BL.get(st, name))}"><img src="{rd}" alt="{alt}" width="{rw}" height="{rh}" loading="lazy" decoding="async"></button><span class="loupe" id="loupe" aria-hidden="true"></span></div>
    </div>
  </div>
</section>"""


# ---------------------------------------------------------------- MD 목표치 · 시뮬레이터
def targets(t):
    big = [r for r in t["rows"] if re.fullmatch(r"[\d.]+(%|배)", r["texo"])][:3]
    stack = "".join(f'<li><span class="mdt-bl">{esc(r["kpi"])}</span><span class="mdt-bn num">{esc(r["texo"])}</span></li>' for r in big)
    key = t.get("key", -1)
    rows = []
    for k, r in enumerate(t["rows"]):
        src = f'<span class="mdt-src">{esc(r["bench_src"])}</span>' if r.get("bench_src") and r["bench_src"] != "—" else ""
        rows.append([esc(r["kpi"]), f'{esc(r["bench"])}{src}', f'<b class="mdt-tx{" is-key" if k == key else ""}">{esc(r["texo"])}</b>', esc(r["why"])])
    return f"""
<section class="sec mdt" id="targets" data-step="생산" aria-labelledby="q-targets">
  <div class="wrap">
    <div class="mdt-head" data-rv>
      <div>
        {kicker("10", t['head'][2] if t.get('head') else '', LOTS)}
        <h2 class="kt" id="q-targets">{kt(t['title'])}</h2>
        <p class="mdt-lead">{esc(t['lead'])}</p>
      </div>
      <ul class="mdt-big">{stack}</ul>
    </div>
    <div data-rv>{tb(t.get('head', ['', '', '', '']), rows, hl_col=2, cls='mdt-tb')}
    <p class="mdt-note">{esc(t['note'])}</p></div>
  </div>
</section>"""


def sim(t):
    S = t["sim"]
    d = {i["k"]: i["v"] for i in S["inputs"]}
    res = sim_calc(S["lines"], d["st"], d["sell"], d["disc"])
    ins = "".join(
        f'<div class="sim-r"><label class="sim-n" for="sim-{i["k"]}">{esc(i["name"])}</label>'
        f'<output class="sim-v num" id="sim-v-{i["k"]}" for="sim-{i["k"]}">{i["v"]}%</output>'
        f'<input class="sim-in" type="range" id="sim-{i["k"]}" data-k="{i["k"]}" min="{i["min"]}" max="{i["max"]}" step="1" value="{i["v"]}">'
        f'<span class="sim-mm num" aria-hidden="true"><span>{i["min"]}</span><span>{i["max"]}</span></span></div>'
        for i in S["inputs"]
    )
    outs = []
    for o in S["outputs"]:
        v, u = sim_fmt(o["k"], res[o["k"]])
        outs.append(f'<div class="sim-o sim-o--{o["k"]}"><dt>{esc(o["name"])}</dt><dd><span class="num" id="sim-o-{o["k"]}">{v}</span><span class="sim-u">{esc(u)}</span></dd></div>')
    data = esc(json.dumps([[l["pcs"], l["price"], l["cost"]] for l in S["lines"]]))
    return f"""
<section class="sec sim" id="sim" data-step="생산" data-sim="{data}" aria-labelledby="q-sim">
  <div class="wrap sim-grid">
    <div class="sim-l" data-rv>
      {kicker("10.1", S['label'], LOTS)}
      <h2 class="kt" id="q-sim">{kt(S['title'])}</h2>
      <p class="web-tag num">{esc(UI.get('web_only', ''))} · {esc(S['web_only'])}</p>
      <div class="sim-ins">{ins}</div>
      <p class="sim-note">{esc(S['note'])}</p><p class="sim-src">{esc(S['source'])}</p>
    </div>
    <div class="sim-rr" data-rv><dl class="sim-outs" aria-live="polite">{''.join(outs)}</dl><p class="sim-note sim-gap">{esc(S.get('gap_note', ''))}</p></div>
  </div>
</section>"""


# ---------------------------------------------------------------- 11 푸터 (37628 Halftone Wordmark Footer)
def md_map(ms):
    cells = []
    for i, st in enumerate(ms["steps"], 1):
        if st.get("lot"):
            first = st["ch"][0]
            chs = " · ".join(f"{x:02d}" for x in st["ch"])
            cells.append(
                f'<li class="mds-cell is-on"><a href="#ch-{first}" aria-label="{esc(st["name"])}, LOT {esc(st["lot"])}, 챕터 {chs}로 이동">'
                f'<span class="mds-n num">{i:02d}</span><span class="mds-name">{esc(st["name"])}</span>'
                f'<span class="mds-lot num">LOT {esc(st["lot"])} → {chs}</span></a></li>')
        else:
            cells.append(f'<li class="mds-cell is-off"><span class="mds-n num">{i:02d}</span><span class="mds-name">{esc(st["name"])}</span><span class="mds-lot num">다음 단계</span></li>')
    return f"""
    <div class="mds">
      <p class="ft-k num">{esc(ms['label'])}</p>
      <ol class="mds-cells">{''.join(cells)}</ol>
      <p class="mds-note">{esc(ms['note'])}</p>
    </div>"""


def footer(e, m):
    asg = "".join(f'<li><span class="num">LOT {esc(a["lot"])}</span> {esc(a["name"])}</li>' for a in e["assignments"])
    src = "".join(f"<li>{esc(s)}</li>" for s in e["sources"])
    wm = esc(C["intro"]["wordmark"])
    return f"""
<footer class="ft" id="ending">
  <div class="wrap">
    <div class="ft-top">
      <div class="ft-brand">
        <p class="ft-slogan">{esc(e['slogan'])}</p>
        <p class="ft-en num">{esc(m['slogan_en'])}</p>
      </div>
      <div class="ft-col">
        <p class="ft-k num">{esc(m['author'])}</p>
        <p>{esc(m['school'])}</p><p>{esc(m['course'])}</p><p class="num">{esc(m['term'])}</p>
      </div>
      <div class="ft-col">
        <ol class="ft-asg">{asg}</ol>
        <p class="ft-note">{esc(e['lot_note'])}</p>
      </div>
      <div class="ft-col">
        <p class="ft-k num">PDF</p>
        <p><a class="ft-pdf" href="{esc(e['pdf'])}" download>{esc(e['pdf'])} {ARROW}</a></p>
        <p class="ft-note">{esc(e['pdf_note'])}</p>
      </div>
    </div>
{md_map(e['md_system'])}
    <ol class="ft-src">{src}</ol>
  </div>
  <div class="ft-mark" aria-hidden="true"><p class="hw hw-f"><span class="hw-t">{wm}</span><canvas class="ht" data-word="{wm}" data-ink="ecru" data-crop="1"></canvas></p></div>
</footer>"""


def lightbox():
    return f"""
<dialog class="lb" id="lb" aria-labelledby="lb-cap">
  <div class="lb-stage" id="lb-stage"><img id="lb-img" alt="{esc(BOARDS_LABEL)}" loading="lazy" decoding="async"></div>
  <div class="lb-bar"><p class="lb-cap"><span id="lb-cap">{esc(BOARDS_LABEL)}</span> <span class="lb-n num" id="lb-n"></span></p>
    <p class="lb-btns"><button class="lb-btn" type="button" id="lb-prev">{esc(UI.get('prev', ''))}</button><button class="lb-btn" type="button" id="lb-next">{esc(UI.get('next', ''))}</button><button class="lb-btn" type="button" id="lb-close">{esc(UI.get('close', ''))}</button></p></div>
</dialog>"""


def build():
    m = C["meta"]
    chs = C["chapters"]
    coat_label = "데님 초어 코트"
    real = [c for c in chs if not c.get("bridge")]
    assert coat_label in real[-1]["figure"]["sub"]
    br = next((c for c in chs if c.get("bridge")), None)
    acts = {a["before"]: a for a in C.get("acts", [])}
    S = [hero(C["intro"], m), glance(C["glance"])]
    for c in real:
        n = c["n"]
        if n in acts:
            S.append(act(acts[n], c["step"]))
        if n == 9:
            if "laser" in acts:
                S.append(act(acts["laser"], c["step"]))
            if br and br.get("laser"):
                S.append(laser(br, c["step"], c["lot"]))
            S.append(ch9_product(c))
            S.append(ch9_sheet(c))
            continue
        if n in (1, 2):
            S.append(ch_sticky(c))
        elif n in (3, 4):
            S.append(ch_collage(c))
        elif n in (5, 6):
            S.append(ch_lookbook(c))
        elif n == 7:
            S.append(ch_bento(c))
        elif n == 8:
            S.append(ch_price(c, coat_label))
            S.append(sub_beat(c))
            S.append(line_sheet(C["line_sheet"], c["step"], c["lot"]))
            S.append(price_sheet(C["price_sheet"], C["line_sheet"], c["step"], c["lot"]))
    if C.get("md_targets"):
        S.append(targets(C["md_targets"]))
        S.append(sim(C["md_targets"]))
    desc = C["intro"]["line"]
    doc = f"""<!DOCTYPE html>
<html lang="ko">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(m['title'])}</title>
<meta name="description" content="{esc(desc)}">
<meta name="theme-color" content="#FAF8F4">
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
<link rel="stylesheet" href="assets/css/style.css?v={asset_ver('assets/css/style.css')}">
<script>document.documentElement.classList.add('js')</script>
</head>
<body>
<a class="skip" href="#glance">본문으로</a>
{nav()}
<main id="main">
{''.join(S)}
</main>
{footer(C['ending'], m)}
{lightbox()}
<script src="assets/js/main.js?v={asset_ver('assets/js/main.js')}" defer></script>
</body>
</html>
"""
    (ROOT / "index.html").write_text(doc, encoding="utf-8")
    print(f"index.html written, sections={len(S)}, {len(doc)/1024:.1f} KB")


if __name__ == "__main__":
    build()
