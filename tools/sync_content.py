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


# ---------------------------------------------------------------- v2 안티그리드 배정 (docs/PLAN-v2.md 3절)
# 패널 폭(× 화면 폭): 인트로·글랜스 1.0, 브리지 0.7, 챕터는 아래 표
WIDTH = {1: 1.0, 2: 1.0, 3: 1.0, 4: 1.0, 5: 1.0, 6: 1.0, 7: 1.0, 8: 1.0, 9: 1.0}  # 2026-12-08 메인: 1.3 패널이 정지 중 HUD 밑·화면 밖으로 흘러 전부 1.0 (규칙 D2·B3)
# (v3.1: Ch4는 1.0. 1.3 패널은 정지 중에도 흘러서, 밑단이 접히는 동안 사진이 화면 끝·세로 HUD 자리에 걸렸음)
# (v2 메인 검수: 0.7 패널은 정지 중 오른쪽 30%가 빈 면으로 보여 브리지·Ch3 모두 1.0으로 되돌림)
# 비주얼 타일 면: 숫자 챕터 중 1·7만 인디고, Ch5는 RAW ECRU(원단 이면), 나머지는 ECRU TINT
TONE = {5: "ecru"}  # v5 §6: 표(Ch1 외적 환경 · Ch7 라인업)를 Figma 장표처럼 밝은 면 위 헤어라인으로. 인디고 타일 없앰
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
YEAR = (re.search(r"\d{4}", C["meta"]["term"]) or re.search(r"\d{4}", "2026")).group(0)
_AS = C["ending"]["assignments"]
LOTS = f'LOT {_AS[0]["lot"]}–{_AS[-1]["lot"]}'
PROC = C["intro"]["process"]
UI = C.get("ui", {})
BL = C.get("board_labels", {})
BOARDS_LABEL = C.get("boards_label", "")
# 과정 단계 → 그 단계의 첫 비트 (#id 딥 링크, §8c)
STEP_HREF = {"정보": "ch-1", "STP": "ch-2", "BI": "ch-3", "시즌 맵": "ch-5", "상품구성": "ch-7", "가격": "ch-8", "생산": "ch-9"}


def step_label(step):
    return f"{PROC.index(step) + 1:02d} {step}" if step in PROC else step


def bands(mid, lot, top=True, bottom=True):
    """v5 §7: 상단 띠 4칸(TEXO · 단계 · 시즌 · 연도), 하단 띠 3칸(이름 · 수업 · LOT + 탭)"""
    t = (f'<p class="band band-top overlap-ok"><span class="b1">{esc(C["intro"]["wordmark"])}</span>'
         f'<span class="b2">{esc(mid)}</span><span class="b3 num">{esc(SEASON)}</span><span class="b4 num">{esc(YEAR)}</span></p>') if top else ""
    b = (f'<p class="band band-bot overlap-ok"><span class="b1">{esc(C["meta"]["author"])}</span>'
         f'<span class="b2">{esc(COURSE)}</span><span class="b3 num">{esc(lot)}<i class="tab" aria-hidden="true"></i></span></p>') if bottom else ""
    return t + b


def sec(num, label):
    return f'<p class="sec"><span class="sec-n num">{esc(num)}</span> {esc(label)}</p>'


def board_stem(src):
    return Path(src).stem


def rail(boards):
    """v5 1-7: 원본 장표 썸네일 줄. 누르면 라이트박스(확대 · 이전/다음 · Esc)"""
    if not boards:
        return ""
    lis = []
    for src in boards:
        st = board_stem(src)
        lab = BL.get(st, st)
        tw, th = img_size(f"assets/img/boards/{st}-t.webp")
        fw, fh = img_size(f"assets/img/boards/{st}.webp")
        lis.append(
            f'<li><button class="rail-b" type="button" aria-haspopup="dialog" data-full="assets/img/boards/{st}.webp" '
            f'data-w="{fw}" data-h="{fh}" data-label="{esc(lab)}">'
            f'<img src="assets/img/boards/{st}-t.webp" alt="{esc(lab)}" width="{tw}" height="{th}" loading="lazy" decoding="async"></button></li>'
        )
    return f'<div class="rail"><p class="rail-k">{esc(BOARDS_LABEL)} <span class="num">{len(boards)}</span></p><ul class="rail-l">{"".join(lis)}</ul></div>'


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


def meta_html(c):
    return (f"<div class=\"meta\"><p><span class=\"meta-k\">LECTURE</span> {esc(c['lecture'])}</p>"
            + (f"<p class=\"lens\" id=\"lens-{c['n']}\"><span class=\"web num\">{esc(UI.get('web_only', ''))}</span> {esc(c['lens'])}</p>" if c.get("lens") else "")
            + f"<p><span class=\"meta-k\">SOURCE</span> {esc(c['source'])}</p></div>")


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
    elif t == "range-grid":
        vis = vis_range_grid(v, c.get("lineup"))
    elif t == "positioning-map":
        vis = vis_positioning_map(v)
    elif t == "etymology":
        vis = vis_etymology(v)
    elif t == "price-map":
        vis = vis_price_map(v, coat_label, c.get("note", ""))
    else:
        vis = vis_photo(v, n, c["title"], overlay=hem_html() if n == 4 else "")
    w = WIDTH.get(n, 1.0)
    tone = TONE.get(n, "tile")
    tone_r = "paper" if layout == "wide" else tone  # 화면 오른쪽 가운데(과정 HUD 자리)의 면
    bleed = BLEED.get(n, "")
    bleed_cls = f" bleed-{bleed}" if bleed else ""
    size = "fig--big" if big else "fig--small"
    fig = dtype_html(c["figure"]) if c["kind"] == "map" else figure_html(c["figure"], big)
    bi = ""
    if c.get("bi_parts"):  # v4 Ch4 (3강 BI 구성요소 6칸), v5 §6 헤어라인 칸 + 강조 칸 하나
        hl = c.get("bi_hl", -1)
        bi = '<ul class="bi">' + "".join(
            f'<li{" class=hl" if k == hl else ""}><span class="bi-k">{esc(x["name"])}</span><span class="bi-v">{esc(x["v"])}</span></li>' for k, x in enumerate(c["bi_parts"])
        ) + "</ul>"
    txt = (
        f"{fig}\n"
        f"  <div class=\"body\"><p class=\"ans\">{rich(c['answer'])}</p>{bi}\n"
        f"  {meta_html(c)}{rail(c.get('boards'))}</div>"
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
  <div class="body"><p class="ans">{rich(pr['note'])}</p>{rail(pr.get('boards'))}</div>
  <div class="vis vis--ladder overlap-ok">{vis_ladder(pr)}</div>
  {sec(f"{n:02d}.2", pr['label'])}
</article>"""


def tb(head, rows, hl_col=-1, num_cols=(), cls=""):
    """v5 §6 Figma 장표 표: 헤어라인, 작은 머리 행, 숫자 오른쪽 정렬, 강조 열 하나"""
    th = "".join(f'<th class="{"hl " if k == hl_col else ""}{"n" if k in num_cols else ""}">{esc(h)}</th>' for k, h in enumerate(head))
    body = "".join("<tr>" + "".join(f'<td class="{"hl " if k == hl_col else ""}{"n num" if k in num_cols else ""}">{cell}</td>' for k, cell in enumerate(r)) + "</tr>" for r in rows)
    return f'<table class="tb {cls}"><thead><tr>{th}</tr></thead><tbody>{body}</tbody></table>'


def laser(b, step, lot):
    """v5 2절 레이저 비트: Ch9 바로 앞. 위 연결 문장 · 헤드라인 · 본문 · 이유 · 출처 / 엉겅퀴 크롭(짜임 마스크) + 비교 4행"""
    L = b["laser"]
    im = L["image"]
    w, h = img_size("assets/img/laser-thistle.webp")
    rows = [[esc(r["k"]), esc(r["wash"]), esc(r["laser"])] for r in L["compare"]]
    box = ",".join(f"{x:.4f}" for x in im.get("box", []))
    return f"""
<section class="panel ch lz" id="laser" data-beat data-sig="lead" data-w="1.0" data-tone="tile" data-step="{esc(step)}" data-lot="{esc(lot)}" data-l="paper" data-r="tile" style="--ql:{len(L['title'].split(', '))}" aria-labelledby="q-laser">
  {bands(step_label(step), lot)}
  <p class="lz-lead">{segs(b['text'])}</p>
  <h2 class="q" id="q-laser">{qhtml(L['title'])}</h2>
  <div class="body"><p class="ans">{rich(L['body'])}</p><p class="lz-why">{rich(L['why'])}</p>
  <div class="meta"><p><span class="meta-k">SOURCE</span> {esc(L['source'])}</p></div></div>
  <div class="vis vis--lz overlap-ok">
    <figure class="lz-fig"><div class="lz-img" data-weave data-box="{box}"><img src="assets/img/laser-thistle.webp" alt="{esc(im['alt'])}" width="{w}" height="{h}" loading="lazy" decoding="async"></div><figcaption class="num">{esc(im['crop'])}</figcaption></figure>
    {tb(L.get('compare_head', ['', '', '']), rows, hl_col=2, cls='lz-tb')}
  </div>
</section>"""


def act(a, step):
    """v5 §7 막 표지: 전면 루미너스 블루 + 인디고 듀오톤 무드 사진. 블루 면의 유일한 예외"""
    return f"""
<section class="panel act" id="act-{int(a['n'])}" data-beat data-w="1.0" data-step="{esc(step)}" data-lot="" data-l="blue" data-r="blue" aria-labelledby="act-t-{int(a['n'])}">
  <img class="act-bg" src="{esc(a['img'])}" alt="" aria-hidden="true" width="1600" height="1000" loading="lazy" decoding="async">
  <p class="act-from num">{esc(a['from'])}</p>
  <h2 class="act-t" id="act-t-{int(a['n'])}"><span class="act-n num">{esc(a['n'])}</span> {esc(a['word'])}</h2>
</section>"""


def ch9_product(c):
    """09.1 대표상품: 수치 50(손 흔적) · 답 · 왜 이 코트인가 / 코트 앞판(레이저 → Ch9 연결의 도착점)"""
    n = c["n"]
    fv = C["finale"]["front"]
    fig = figure_html(c["figure"], False, circle=True)
    sel = c.get("selection")
    sel_html = ""
    if sel:
        sel_html = (f'<div class="sel"><p class="sel-k">{esc(sel["title"])}</p><ol class="sel-rows">'
                    + "".join(f'<li><span class="sel-n num">{k + 1:02d}</span><span>{esc(r)}</span></li>' for k, r in enumerate(sel["rows"]))
                    + f'</ol><p class="sel-cost num">{esc(sel["cost"])}</p></div>')
    vis = vis_photo({"type": "photo", "src": fv["src"], "alt": fv["alt"]}, n, c["title"])
    return f"""
<article class="panel ch ch--photo fig--small bleed-bottom" id="ch-{n}" data-beat data-chapter="{n}" data-sig="data" data-w="1.0" data-tone="tile" data-step="{esc(c['step'])}" data-lot="{esc(c['lot'])}" data-l="paper" data-r="tile" style="--ql:{len(c['question'].split(', '))}" aria-labelledby="q-{n}">
  {bands(step_label(c['step']), c['lot'])}
  <h2 class="q" id="q-{n}">{qhtml(c['question'])}</h2>
  {fig}
  <div class="body"><p class="ans">{rich(c['answer'])}</p>{sel_html}</div>
  <div class="vis vis--photo vis--coat overlap-ok">{vis}</div>
  {sec(f"{n:02d}.1", c['title'])}
</article>"""


def ch9_sheet(c):
    """09.2 생산지시서: 왼쪽 시방 7줄(HTML 글자) + 강의/출처 + 원본 장표, 오른쪽 지시서를 위아래 띠 사이 높이로. 돋보기 + 클릭 확대"""
    n = c["n"]
    name = next((a["name"] for a in _AS if a["lot"] in c["lot"]), c["title"])
    rows = []
    for line in c.get("spec_notes", []):
        m = re.match(r"(\[[^\]]+\])(\s.*)$", line)
        k, t = (m.group(1), m.group(2)) if m else ("", line)
        rows.append(f'<tr><td class="ws-k num">{esc(k)}</td><td>{esc(t)}</td></tr>')
    st = "w13_worksheet_full"
    rd = "assets/img/ws-read.webp"   # v5.1 읽기용 2배 해상도(2200px)
    rw, rh = img_size(rd)
    alt = esc(c['visual']['alt'])
    return f"""
<article class="panel ch ws" id="ch-{n}-2" data-beat data-sub="{n}.2" data-sig="none" data-w="1.0" data-tone="tile" data-step="{esc(c['step'])}" data-lot="{esc(c['lot'])}" data-l="paper" data-r="tile" style="--ql:1" aria-labelledby="q-{n}-2">
  {bands(step_label(c['step']), c['lot'])}
  <h2 class="q" id="q-{n}-2">{esc(name)}</h2>
  <div class="body"><table class="tb ws-tb"><tbody>{''.join(rows)}</tbody></table>
  {meta_html(c)}{rail(c.get('boards'))}</div>
  <div class="vis vis--sheet overlap-ok"><div class="sheet" id="sheet"><div class="sheet-win" id="sheet-win"><button class="sheet-b" type="button" aria-haspopup="dialog" data-full="{rd}" data-w="{rw}" data-h="{rh}" data-label="{esc(BL.get(st, name))}"><img src="{rd}" alt="{alt}" width="{rw}" height="{rh}" loading="lazy" decoding="async"></button><span class="loupe" id="loupe" aria-hidden="true"></span></div><div class="sheet-pg" aria-hidden="true"><span class="sheet-pg-k num">TOP</span><span class="sheet-pg-t"><i id="sheet-pg"></i></span><span class="sheet-pg-k num">END</span></div></div></div>
  {sec(f"{n:02d}.2", name)}
</article>
<section class="ws-page" aria-label="{alt}"><img src="{rd}" alt="{alt}" width="{rw}" height="{rh}" loading="lazy" decoding="async"></section>"""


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


def targets(t):
    """v5 2절 MD 목표치 + §7 Financial Targets 배치: 왼쪽 거대 제목, 오른쪽 라벨 + 큰 숫자, 아래 표(TEXO 목표 열 강조)"""
    big = [r for r in t["rows"] if re.fullmatch(r"[\d.]+(%|배)", r["texo"])][:3]
    stack = "".join(f'<li><span class="mdt-bl">{esc(r["kpi"])}</span><span class="mdt-bn num">{esc(r["texo"])}</span></li>' for r in big)
    key = t.get("key", -1)
    rows = []
    for k, r in enumerate(t["rows"]):
        src = f'<span class="mdt-src">{esc(r["bench_src"])}</span>' if r.get("bench_src") and r["bench_src"] != "—" else ""
        rows.append([esc(r["kpi"]), f'{esc(r["bench"])}{src}', f'<b class="mdt-tx{" is-key" if k == key else ""}">{esc(r["texo"])}</b>', esc(r["why"])])
    return f"""
<section class="panel mdt" id="targets" data-beat data-sig="key" data-w="1.0" data-step="생산" data-lot="{esc(LOTS)}" data-l="paper" data-r="paper" style="--ql:{len(t['title'].split(', '))}" aria-labelledby="q-targets">
  {bands(step_label('생산'), LOTS)}
  <h2 class="q" id="q-targets">{qhtml(t['title'])}</h2>
  <p class="mdt-lead">{esc(t['lead'])}</p>
  <ul class="mdt-big">{stack}</ul>
  {tb(t.get('head', ['', '', '', '']), rows, hl_col=2, cls='mdt-tb')}
  <p class="mdt-note">{esc(t['note'])}</p>
</section>"""


def sim(t):
    """v5 §8a MD 시뮬레이터: 슬라이더 3개 → 출력 5개. 기본값은 여기서 계산해 HTML에 넣음(인쇄 · JS 없음)"""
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
<section class="panel ch sim" id="sim" data-beat data-sig="none" data-w="1.0" data-tone="tile" data-step="생산" data-lot="{esc(LOTS)}" data-l="paper" data-r="tile" data-sim="{data}" style="--ql:{len(S['title'].split(', '))}" aria-labelledby="q-sim">
  {bands(step_label('생산'), LOTS)}
  <h2 class="q" id="q-sim">{qhtml(S['title'])}</h2>
  <div class="body"><p class="sim-k"><span class="web num">{esc(S['web_only'])}</span> {esc(S['label'])}</p>
  <div class="sim-ins">{ins}</div>
  <p class="sim-note">{esc(S['note'])}</p><p class="sim-src">{esc(S['source'])}</p></div>
  <div class="vis vis--sim overlap-ok"><dl class="sim-outs" aria-live="polite">{''.join(outs)}</dl><p class="sim-note sim-gap">{esc(S.get('gap_note', ''))}</p></div>
</section>"""


def intro(i, m):
    steps = []
    for k, s in enumerate(i["process"], 1):
        steps.append(f'<li><a href="#{STEP_HREF.get(s, "ch-1")}"><span class="num">{k:02d}</span>{esc(s)}</a></li>')
    q = f'<h1 class="intro-q">{esc(i["question"])}</h1>' if i.get("question") else f'<h1 class="sr">{esc(m["title"])}</h1>'
    bg = i.get("bg")
    hero = ""
    if bg:  # v5 1-3: 전면 블리드 배경 + 글자 대비용 인디고 그라데이션(왼쪽 아래 짙게). 그라데이션은 인라인 SVG(style.css에는 없음)
        hero = (
            '<div class="hero">'
            '<img class="hero-img" src="assets/img/hero-bg-1600.webp" srcset="assets/img/hero-bg-1000.webp 1000w, assets/img/hero-bg-1600.webp 1600w" '
            f'sizes="100vw" alt="{esc(bg["alt"])}" width="1600" height="1076" fetchpriority="high" decoding="async">'
            '<svg class="hero-scrim" viewBox="0 0 100 100" preserveAspectRatio="none" aria-hidden="true" focusable="false"><defs>'
            '<linearGradient id="hs-l" x1="0" x2="1" y1="0" y2="0"><stop offset="0" stop-color="#1F2F4A" stop-opacity=".78"/><stop offset=".42" stop-color="#1F2F4A" stop-opacity=".42"/><stop offset=".8" stop-color="#1F2F4A" stop-opacity=".08"/></linearGradient>'
            '<linearGradient id="hs-b" x1="0" x2="0" y1="0" y2="1"><stop offset="0" stop-color="#1F2F4A" stop-opacity=".35"/><stop offset=".3" stop-color="#1F2F4A" stop-opacity="0"/><stop offset=".62" stop-color="#1F2F4A" stop-opacity="0"/><stop offset="1" stop-color="#1F2F4A" stop-opacity=".88"/></linearGradient>'
            '</defs><rect width="100" height="100" fill="url(#hs-l)"/><rect width="100" height="100" fill="url(#hs-b)"/></svg></div>'
        )
    return f"""
<header class="panel intro{' has-bg' if bg else ''}" id="top" data-beat data-w="1.0" data-lot="" data-l="indigo" data-r="indigo">
  {hero}
  <p class="intro-by band band-top"><span class="b1 nw">{esc(m['author'])}</span><span class="fsep"> · </span><span class="b2 nw">{esc(m['course'])}</span><span class="fsep"> · </span><span class="b3 nw num">{esc(m['term'])}</span></p>
  {q}
  <div class="intro-mark">
    <p class="wordmark" aria-label="{esc(i['wordmark'])}">{esc(i['wordmark'])}{HALFTONE}</p>
    <p class="intro-sub num">{esc(i['sub'])}</p>
    <p class="intro-line">{esc(i['line'])}</p>
  </div>
  <nav class="intro-proc" aria-label="과정">
    <ol>{''.join(steps)}</ol>
    <p class="intro-hint num" aria-hidden="true">{esc(i['hint'])}</p>
  </nav>
</header>"""


# 지표 → 근거 챕터 (메인 검수 지시)
KPI_CH = {"10억": 7, "25": 7, "7,520": 7, "64.6%": 8}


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
    # v6 브랜드 개요 표: glance.facts {k, v} 5칸(헤어라인 표, 머리 행 = 항목, 아래 행 = 내용)
    fs = g.get("facts") or []
    ths = "".join('<th scope="col">' + esc(x["k"]) + "</th>" for x in fs)
    tds = "".join('<td data-k="' + esc(x["k"]) + '">' + esc(x["v"]) + "</td>" for x in fs)   # data-k: 모바일에서 항목명을 칸 앞에
    facts = f'<table class="tb gl-facts"><thead><tr>{ths}</tr></thead><tbody><tr>{tds}</tr></tbody></table>' if fs else ""
    return f"""
<section class="panel glance" id="glance" data-beat data-w="1.0" data-lot="" data-l="paper" data-r="paper" aria-labelledby="gl-role">
  {bands('00 ' + g['label'], LOTS)}
  <h2 class="gl-role" id="gl-role">{esc(g['role'])}</h2>
  <div class="gl-scope"><p>{esc(g['scope'])}</p>{f'<p class="gl-cat">{esc(C["meta"]["category"])}</p>' if C["meta"].get("category") and not g.get("facts") else ''}</div>
  {facts}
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
    note = f'<p class="end-pdfnote">{esc(e["pdf_note"])}</p>' if e.get("pdf_note") else ""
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
      <p><a href="{esc(e['pdf'])}" download>{esc(e['pdf'])}</a></p>{note}
    </div>
  </div>
  <ol class="end-src num">{src}</ol>
</footer>"""


# v6: 셀비지 두루마리(UNROLL) 삭제(사용자 지시)

# v5 §5 Ch4 → Ch5 연결: 밑단으로 다가감 → 바지가 접혀 글라신 봉투로 → 인디고 폴더 덮개가 rotate3d로 열리며 Ch5
LK45 = (
    '<div class="lk45" id="lk45" aria-hidden="true">'
    '<i class="lk-bd"></i>'
    '<div class="lk-p"><i class="lk-p1"></i><i class="lk-p2"><em></em></i></div>'
    '<i class="lk-env"><em></em></i>'
    f'<div class="lk-lid"><i class="lk-lid-x">{X_SVG}</i><em></em></div>'
    '</div>'
)


def lightbox():
    return f"""
<dialog class="lb" id="lb" aria-labelledby="lb-cap">
  <div class="lb-stage" id="lb-stage"><img id="lb-img" alt="{esc(BOARDS_LABEL)}" loading="lazy" decoding="async"></div>
  <div class="lb-bar"><p class="lb-cap"><span id="lb-cap">{esc(BOARDS_LABEL)}</span> <span class="lb-n num" id="lb-n"></span></p>
    <p class="lb-btns"><button class="lb-btn" type="button" id="lb-prev">{esc(UI.get('prev', ''))}</button><button class="lb-btn" type="button" id="lb-next">{esc(UI.get('next', ''))}</button><button class="lb-btn" type="button" id="lb-close">{esc(UI.get('close', ''))}</button></p></div>
</dialog>"""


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
<section class="panel ch ls" id="ch-8-3" data-beat data-sub="8.3" data-sig="none" data-w="1.0" data-tone="tile" data-step="{esc(step)}" data-lot="{esc(lot)}" data-l="paper" data-r="tile" style="--ql:1" aria-labelledby="q-8-3">
  {bands(step_label(step), lot)}
  <h2 class="q" id="q-8-3">{esc(L['title'])}</h2>
  <div class="ls-tabs" role="group" aria-label="구분">{''.join(tabs)}</div>
  {card}
  <div class="ls-stage overlap-ok"><div class="ls-rail" aria-hidden="true"></div><ol class="ls-grps">{''.join(groups)}</ol>{folder}</div>
  {sec('08.3', L['label'])}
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
<section class="panel ch ps" id="ch-8-4" data-beat data-sub="8.4" data-sig="none" data-w="1.0" data-tone="tile" data-step="{esc(step)}" data-lot="{esc(lot)}" data-l="paper" data-r="paper" style="--ql:1" aria-labelledby="q-8-4">
  {bands(step_label(step), lot)}
  <h2 class="q" id="q-8-4">{esc(P['title'])}</h2>
  {tabs}
  <div class="ps-body overlap-ok"><div class="ps-p" id="ps-p1" role="tabpanel" aria-labelledby="ps-t1">{t1}</div><div class="ps-p ps-p2" id="ps-p2" role="tabpanel" aria-labelledby="ps-t2">{t2}</div></div>
  {sec('08.4', P['label'])}
</section>"""


# ---------------------------------------------------------------- v7 인트로 하프톤 워드마크 (21st Halftone Wordmark Footer 구조, 바닐라 재구현은 main.js)
HALFTONE = '<canvas class="wm-dots" id="wm-dots" aria-hidden="true"></canvas>'


def build():
    m = C["meta"]
    chs = C["chapters"]
    coat_label = "데님 초어 코트"  # content.json ch9 figure.sub 앞부분
    real = [c for c in chs if not c.get("bridge")]
    assert coat_label in real[-1]["figure"]["sub"]
    br = next((c for c in chs if c.get("bridge")), None)
    acts = {a["before"]: a for a in C.get("acts", [])}
    panels = [intro(C["intro"], m), glance(C["glance"])]
    for c in real:
        n = c["n"]
        if n in acts:
            panels.append(act(acts[n], c["step"]))
        if n == 9:
            if "laser" in acts:
                panels.append(act(acts["laser"], c["step"]))
            if br and br.get("laser"):
                panels.append(laser(br, c["step"], c["lot"]))  # v5: 브리지를 Ch9 바로 앞 레이저 비트로
            panels.append(ch9_product(c))
            panels.append(ch9_sheet(c))
            continue
        panels.append(chapter(c, coat_label))
        if c.get("price_range"):
            panels.append(sub_beat(c))  # v4 08.2
            if C.get("line_sheet"):
                panels.append(line_sheet(C["line_sheet"], c["step"], c["lot"]))  # v7 08.3
                if C.get("price_sheet"):
                    panels.append(price_sheet(C["price_sheet"], C["line_sheet"], c["step"], c["lot"]))  # v7 08.4
    if C.get("md_targets"):
        panels.append(targets(C["md_targets"]))
        if C["md_targets"].get("sim"):
            panels.append(sim(C["md_targets"]))
    # v5.1 비트 길이(스크롤 배수): Ch4 · Ch5는 연결 전환을 화면 높이 60~80% 스크롤에 걸쳐 보이게, 09.2는 지시서를 위→아래로 읽게
    LENS_ = {"ch-4": 1.4, "ch-5": 1.4, "ch-9-2": 3.0}
    for k, v in LENS_.items():
        for j, ph in enumerate(panels):
            if f'id="{k}" data-beat' in ph:
                panels[j] = ph.replace(f'id="{k}" data-beat', f'id="{k}" data-beat data-len="{v}"', 1)
    beats = round(len(panels) + sum(v - 1 for v in LENS_.values()), 2)
    marks = "".join(f'<span class="sv-x" data-x="{c["n"]}">{X_SVG}</span>' for c in real)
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
<link rel="preload" href="assets/img/hero-bg-1600.webp" as="image" type="image/webp" imagesrcset="assets/img/hero-bg-1000.webp 1000w, assets/img/hero-bg-1600.webp 1600w" imagesizes="100vw">
<link rel="stylesheet" href="https://cdn.jsdelivr.net/gh/orioncactus/pretendard@v1.3.9/dist/web/variable/pretendardvariable-dynamic-subset.min.css">
<link rel="stylesheet" href="assets/css/style.css">
<script>document.documentElement.classList.add('js')</script>
</head>
<body>
<a class="skip" href="#ch-1">본문으로</a>
<div class="hud" id="hud" data-l="indigo" data-r="indigo" aria-hidden="true">
  <p class="hud-lot num" id="hud-lot"></p>
  <ol class="hud-proc num" id="hud-proc">{''.join(f'<li data-step="{esc(st)}"><a href="#{STEP_HREF.get(st, "ch-1")}" tabindex="-1">{esc(st)}</a></li>' for st in C['intro']['process'])}</ol>
  <p class="hud-count num">{X_SVG}<span id="hud-n">00</span> / {len(real):02d}</p>
</div>
<button class="lens-btn num" id="lens-btn" type="button" aria-pressed="false" aria-controls="main" title="강의 렌즈 (L)">LENS</button>
<p class="lens-hint num" id="lens-hint" aria-hidden="true">L · 강의 렌즈 · {esc(UI.get('web_only', ''))}</p>
<div class="selvedge" id="selvedge" aria-hidden="true">
  <span class="sv-rule"></span><span class="sv-rule"></span>
  <span class="sv-prog" id="sv-prog"></span>
  <span class="sv-marks">{marks}</span>
</div>
<main id="main">
<section class="roll" id="roll" style="--beats:{beats}">
  <div class="stage" id="stage">
    <div class="track" id="track">{''.join(panels)}
    </div>
    {LK45}
  </div>
</section>
{finale(C['finale'])}
</main>
{ending(C['ending'], m)}
{lightbox()}
<script src="assets/js/main.js" defer></script>
</body>
</html>
"""
    (ROOT / "index.html").write_text(doc, encoding="utf-8")
    print(f"index.html written, beats={beats}, {len(doc)/1024:.1f} KB")


if __name__ == "__main__":
    build()
