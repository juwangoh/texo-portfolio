#!/usr/bin/env python3
"""content.json -> index.html

문구는 content.json 그대로 쓴다. **x** -> <strong>x</strong>.
레이아웃용 줄바꿈(nowrap 묶음) 외에는 글자를 바꾸지 않는다.
실행: python3 tools/sync_content.py
"""
import html
import json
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


X_SVG = '<svg class="xmark" viewBox="0 0 12 12" aria-hidden="true" focusable="false"><path d="M2 2L10 10M10 2L2 10"/></svg>'


# ---------------------------------------------------------------- figure
def figure_html(fig, big, face="mono"):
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
        cls = "fig-u mono" if is_mono else "fig-u"
        unit_html = f'<span class="{cls}">{esc(unit)}</span>'
        ch += len(unit) * (0.5 if is_mono else 0.9) + 0.6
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
            f'<span class="bar-val mono">{val}</span></span>'
            f'<span class="bar-key mono">{esc(k)}</span></li>'
        )
    return (
        f'<div class="bars" role="img" aria-label="{esc(v["alt"])}">'
        f'<p class="vis-unit mono" aria-hidden="true">{esc(unit)}</p>'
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
        f'<p class="vis-note mono" aria-hidden="true">{esc(v["note"])}</p></div>'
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


def vis_range_grid(v):
    cells = []
    k = 0
    legend = []
    for gi, (name, cnt) in enumerate(v["groups"]):
        legend.append(f'<li><i class="sw {GROUP_CLS[gi]}"></i>{esc(name)} {cnt}</li>')
        for _ in range(cnt):
            cells.append(f'<li class="cell {GROUP_CLS[gi]}" style="--i:{k}"></li>')
            k += 1
    ss = v["total"] - v["fw"]
    for _ in range(ss):
        cells.append('<li class="cell ss"></li>')
    return (
        f'<div class="rgrid" role="img" aria-label="{esc(v["alt"])}">'
        f'<ol class="rgrid-cells" aria-hidden="true">{"".join(cells)}</ol>'
        f'<div class="rgrid-legend mono" aria-hidden="true">'
        f'<p class="rgrid-k">F/W {v["fw"]}</p><ul>{"".join(legend)}</ul>'
        f'<p class="rgrid-k">S/S {ss}</p><ul><li><i class="sw ss"></i>{v["total"]} STYLES</li></ul>'
        f"</div></div>"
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
            f'<span class="pd pd-texo" style="--x:{r["texo"]/MAX:.4f}"><b class="mono">{won(r["texo"])}</b></span>'
        )
        rows.append(
            f'<li class="prow"><p class="prow-item">{esc(r["item"])}</p>'
            f'<div class="paxis">{"".join(dots)}</div></li>'
        )
    rows.append(
        f'<li class="prow is-coat"><p class="prow-item">{esc(coat_label)}</p>'
        f'<div class="paxis"><span class="pd pd-coat" style="--x:{1290000/MAX:.4f}">'
        f'<b class="mono">₩1,290,000</b></span></div></li>'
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
        f'<ul class="plegend mono" aria-hidden="true">{legend}</ul>'
        f'<ol class="prows" aria-hidden="true">{"".join(rows)}</ol>'
        f'<p class="pscale mono" aria-hidden="true">{scale}</p>'
        f'<p class="pformula mono">{esc(v["formula"])}</p>'
        + (f'<p class="pnote mono">{esc(note)}</p>' if note else "")
        + "</div>"
    )


def vis_photo(v, n, title, lazy=True, link=False):
    w, h = img_size(v["src"])
    img = (
        f'<img src="{esc(v["src"])}" alt="{esc(v["alt"])}" width="{w}" height="{h}" '
        f'loading="lazy" decoding="async">'
    )
    if link:
        img = f'<a class="photo-link" href="{esc(v["src"])}" target="_blank" rel="noopener" aria-label="작업지시서 원본 크기로 보기">{img}</a>'
    ratio = ""
    if v["type"] == "photo+ratio":
        segs = "".join(
            f'<span class="rseg" style="--w:{p};--c:{c}"></span>' for c, p, _ in v["ratio"]
        )
        labs = "".join(
            f'<span style="--w:{p}"><b>{esc(lab)}</b> {p}</span>' for c, p, lab in v["ratio"]
        )
        ratio = (
            f'<div class="ratio" aria-hidden="true"><div class="ratio-bar">{segs}</div>'
            f'<p class="ratio-lab mono">{labs}</p></div>'
        )
    cap = f'<figcaption class="mono">FIG.{n:02d} {esc(title)}</figcaption>'
    return f'<figure class="photo">{img}{ratio}{cap}</figure>'


# ---------------------------------------------------------------- v2 안티그리드 배정 (docs/PLAN-v2.md 3절)
# 패널 폭(× 화면 폭): 인트로·글랜스 1.0, 브리지 0.7, 챕터는 아래 표
WIDTH = {1: 1.3, 2: 1.0, 3: 0.7, 4: 1.3, 5: 1.3, 6: 1.0, 7: 1.3, 8: 1.0, 9: 1.0}
# 비주얼 타일 면: 숫자 챕터 중 1·7만 인디고, Ch5는 RAW ECRU(원단 이면), 나머지는 ECRU TINT
TONE = {1: "indigo", 7: "indigo", 5: "ecru"}
# 타일 시작 높이 계단: 12 / 20 / 8 vh 순환
TT = [12, 20, 8]
# 사진 블리드: 타일 위 또는 아래를 뚫고 나감, 사진 챕터마다 번갈아
BLEED = {4: "bottom", 5: "top", 6: "bottom", 9: "top"}


def qhtml(q):
    """헤드라인은 쉼표 뒤(의미 단위)에서만 줄바꿈 (rules C3). 쉼표 단위를 inline-block으로 묶음, 글자는 그대로"""
    parts = q.split(", ")
    if len(parts) == 1:
        return esc(q)
    return " ".join(f'<span class="qseg">{esc(x)}{"," if i < len(parts) - 1 else ""}</span>' for i, x in enumerate(parts))


def wattr(k):
    return f"{k:.1f}"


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
        vis = vis_chart_bars(v, c["figure"]["unit"])
    elif t == "positioning-map":
        vis = vis_positioning_map(v)
    elif t == "etymology":
        vis = vis_etymology(v)
    elif t == "range-grid":
        vis = vis_range_grid(v)
    elif t == "price-map":
        vis = vis_price_map(v, coat_label, c.get("note", ""))
    else:
        vis = vis_photo(v, n, c["title"], link=(n == 9))
    w = WIDTH.get(n, 1.0)
    tone = TONE.get(n, "tile")
    if w < 1:
        layout_x = " ch--narrow"
    else:
        layout_x = ""
    # HUD 오른쪽 글자색 기준: 정지 때 화면 오른쪽 끝에 오는 면
    tone_r = "paper" if (layout == "wide" or w < 1) else tone  # 화면 오른쪽 가운데(과정 HUD 자리)의 면
    tt = TT[(n - 1) % 3]
    bleed = BLEED.get(n, "")
    bleed_cls = f" bleed-{bleed}" if bleed else ""
    size = "fig--big" if big else "fig--small"
    # wide(Ch5): 영문 헤드라인 수치는 Syncopate, 수치·답·강의/출처를 한 열(.txt)로 묶음
    txt = (
        f"{figure_html(c['figure'], big, 'wm' if layout == 'wide' else 'mono')}\n"
        f"  <p class=\"ans\">{rich(c['answer'])}</p>\n"
        f"  <div class=\"meta mono\"><p><span class=\"meta-k\">LECTURE</span> {esc(c['lecture'])}</p>"
        f"<p><span class=\"meta-k\">SOURCE</span> {esc(c['source'])}</p></div>"
    )
    if layout == "wide":
        txt = f'<div class="txt">\n  {txt}\n  </div>'
    return f"""
<article class="panel ch ch--{layout}{layout_x} {size}{bleed_cls}" id="ch-{n}" data-beat data-chapter="{n}" data-w="{wattr(w)}" data-tone="{tone}" data-step="{esc(c['step'])}" style="--tt:{tt}" data-lot="{esc(c['lot'])}" data-l="paper" data-r="{tone_r}" aria-labelledby="q-{n}">
  <p class="lot mono">{esc(c['lot'])}</p>
  <p class="kick"><span class="mono">{n:02d}</span> {esc(c['step'])} <span class="kick-sep">/</span> {esc(c['title'])}</p>
  <h2 class="q" id="q-{n}">{qhtml(c['question'])}</h2>
  {txt}
  <div class="vis vis--{t.replace('+', '-')} overlap-ok">{vis}</div>
</article>"""


def bridge(b, step):
    return f"""
<aside class="panel bridge" data-beat data-w="0.7" data-step="{esc(step)}" data-lot="" data-l="ecru" data-r="paper" aria-label="연결">
  <p class="bridge-t">{rich(b['text'])}</p>
</aside>"""


def intro(i, m):
    steps = []
    target = {"정보": 1, "STP": 2, "BI": 3, "시즌 맵": 5, "상품구성": 7, "가격": 8, "생산": 9}
    for k, s in enumerate(i["process"], 1):
        steps.append(
            f'<li><a href="#ch-{target.get(s, 1)}"><span class="mono">{k:02d}</span>{esc(s)}</a></li>'
        )
    return f"""
<header class="panel intro" id="top" data-beat data-w="1.0" data-lot="" data-l="indigo" data-r="indigo">
  <p class="intro-by mono"><span class="nw">{esc(m['author'])}</span> · <span class="nw">{esc(m['course'])}</span> · <span class="nw">{esc(m['term'])}</span></p>
  <h1 class="intro-q">{esc(i['question'])}</h1>
  <div class="intro-mark">
    <p class="wordmark" aria-label="{esc(i['wordmark'])}">{esc(i['wordmark'])}</p>
    <p class="intro-sub mono">{esc(i['sub'])}</p>
    <p class="intro-line">{esc(i['line'])}</p>
  </div>
  <nav class="intro-proc" aria-label="과정">
    <ol>{''.join(steps)}</ol>
    <p class="intro-hint mono" aria-hidden="true">{esc(i['hint'])}</p>
  </nav>
</header>"""


def glance(g):
    kpis = []
    for k in g["kpis"]:
        val = re.sub(r"(?<=\d)([.,])(?=\d)", r'<span class="fp">\1</span>', esc(k["value"]))
        kpis.append(
            f'<li class="kpi"><p class="kpi-v mono">{val}</p>'
            f'<p class="kpi-l mono">{esc(k["label"])}</p></li>'
        )
    return f"""
<section class="panel glance" id="glance" data-beat data-w="1.0" data-lot="" data-l="paper" data-r="paper" aria-labelledby="gl-role">
  <p class="gl-label mono">{esc(g['label'])}</p>
  <h2 class="gl-role" id="gl-role">{esc(g['role'])}</h2>
  <p class="gl-scope">{esc(g['scope'])}</p>
  <ul class="gl-kpis">{''.join(kpis)}</ul>
</section>"""


def finale(f):
    fw, fh = img_size(f["front"]["src"])
    bw, bh = img_size(f["back"]["src"])
    return f"""
<section class="finale" id="finale" data-lot="LOT S-001" data-step="생산" aria-label="대표상품 데님 초어 코트">
  <div class="fin-stage">
    <div class="fin-fold" aria-hidden="true"><span></span><span></span></div>
    <div class="fin-coat">
      <img class="fin-img fin-front" src="{esc(f['front']['src'])}" alt="{esc(f['front']['alt'])}" width="{fw}" height="{fh}" loading="lazy" decoding="async">
      <img class="fin-img fin-back" src="{esc(f['back']['src'])}" alt="{esc(f['back']['alt'])}" width="{bw}" height="{bh}" loading="lazy" decoding="async">
    </div>
    <p class="fin-cap mono">{esc(f['caption'])}</p>
  </div>
</section>"""


def ending(e, m):
    asg = "".join(
        f'<li><span class="mono">LOT {esc(a["lot"])}</span>{esc(a["name"])}</li>' for a in e["assignments"]
    )
    src = "".join(f"<li>{esc(s)}</li>" for s in e["sources"])
    return f"""
<footer class="ending" id="ending" data-l="indigo" data-r="indigo">
  <p class="end-slogan">{esc(e['slogan'])}</p>
  <p class="end-en mono">{esc(m['slogan_en'])}</p>
  <div class="end-grid">
    <div class="end-who">
      <p class="end-name">{esc(m['author'])}</p>
      <p>{esc(m['school'])}</p>
      <p>{esc(m['course'])}</p>
      <p class="mono">{esc(m['term'])}</p>
    </div>
    <div class="end-list">
      <ol>{asg}</ol>
      <p class="end-note">{esc(e['lot_note'])}</p>
    </div>
    <div class="end-pdf">
      <p class="mono end-k">PDF</p>
      <p><a href="{esc(e['pdf'])}" download>{esc(e['pdf'])}</a></p>
    </div>
  </div>
  <ol class="end-src mono">{src}</ol>
</footer>"""


def build():
    m = C["meta"]
    chs = C["chapters"]
    coat_label = "데님 초어 코트"  # content.json ch9 figure.sub 앞부분
    assert coat_label in chs[-1]["figure"]["sub"]
    panels = [intro(C["intro"], m), glance(C["glance"])]
    prev_step = ""
    for c in chs:
        if c.get("bridge"):
            panels.append(bridge(c, prev_step))  # 브리지는 앞 챕터 단계에 머묾
        else:
            panels.append(chapter(c, coat_label))
            prev_step = c["step"]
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
<link rel="preload" href="assets/fonts/IBMPlexMono-400-latin.woff2" as="font" type="font/woff2" crossorigin>
<link rel="stylesheet" href="https://cdn.jsdelivr.net/gh/orioncactus/pretendard@v1.3.9/dist/web/variable/pretendardvariable-dynamic-subset.min.css">
<link rel="stylesheet" href="assets/css/style.css">
<script>document.documentElement.classList.add('js')</script>
</head>
<body>
<a class="skip" href="#ch-1">본문으로</a>
<div class="hud" id="hud" data-l="indigo" data-r="indigo" aria-hidden="true">
  <p class="hud-lot mono" id="hud-lot"></p>
  <p class="hud-slogan">{esc(m['slogan'])}</p>
  <ol class="hud-proc mono" id="hud-proc">{''.join(f'<li data-step="{esc(st)}">{esc(st)}</li>' for st in C['intro']['process'])}</ol>
  <p class="hud-count mono">{X_SVG}<span id="hud-n">00</span> / {len(chs) - 1:02d}</p>
</div>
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
